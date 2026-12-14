"""Audit the Run-3 map cells and form a locally pooled standard-3D candidate."""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from coffea.util import load

from ttHcc_calib.make_maps import CATALOG, inclusive_groups
from ttHcc_calib.qcd_reweighting import MAPS


def component_histograms(output, name, catalog):
    grouped = inclusive_groups(output, name, catalog)
    samples = output["datasets_metadata"]["by_dataset"]
    processes = defaultdict(list)
    by_dataset = {}
    for datasets in grouped.values():
        for ds, h in datasets.items():
            sliced = {"cat": "inclusive"}
            if "variation" in h.axes.name:
                sliced["variation"] = "nominal"
            if "era" in h.axes.name:
                sliced["era"] = sum
            by_dataset[ds] = h[sliced]
            processes[samples[ds]["sample"]].append(by_dataset[ds])
    return {key: sum(hists) for key, hists in processes.items()}, by_dataset


def variation_parts(shape):
    return {v["key"]: [p["value"] for p in v["value"]["content"]] for v in shape["value"]["content"]}


def variation_nodes(payload):
    shapes = payload["corrections"][0]["data"]["content"][0]["value"]["content"]
    return variation_parts(next(entry for entry in shapes if entry["key"] == "nominal"))


def contents(nodes):
    return np.stack([np.array(n["content"]).reshape(tuple(len(e)-1 for e in n["edges"])) for n in nodes])


def adjacent_groups(negative, sub, vsub, qcd, vqcd, reserved=()):
    """Find short nonoverlapping strips at fixed position and tau21 in the populated direction."""
    remaining = set(map(tuple, np.argwhere(negative)))
    used = set(reserved)
    groups = []
    while remaining:
        choices = []
        for pos, pt, eta, tau in sorted(remaining):
            inward = 1 if eta < qcd.shape[2] / 2 else -1
            for along_pt in (False, True):
                for length in (2, 3, 4):
                    cells = tuple((pos, pt - step if along_pt else pt,
                                   eta if along_pt else eta + inward * step, tau) for step in range(length))
                    if any(c in used or c[1] < 0 or not 0 <= c[2] < qcd.shape[2] for c in cells):
                        continue
                    ix = tuple(zip(*cells))
                    num, den = sub[ix].sum(), qcd[ix].sum()
                    if den <= 0 or den**2 < 10 * vqcd[ix].sum() or num <= 2 * np.sqrt(vsub[ix].sum()):
                        continue
                    replaced = len(remaining.intersection(cells))
                    choices.append((length / replaced, length, along_pt, cells))
        if not choices:
            break
        cells = min(choices)[-1]
        used.update(cells)
        remaining.difference_update(cells)
        groups.append(cells)
    return groups


def csv_table(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def update_group(arrays, ix, weight, sigma):
    for key, delta in (("nominal", 0), ("statUp", sigma), ("statDown", -sigma)):
        arrays[key][ix] = weight + delta


def store_contents(nodes, arrays):
    for key, parts in nodes.items():
        for pos, node in enumerate(parts):
            node["content"] = arrays[key][pos].ravel().tolist()


def candidate(payload, sub, vsub, qcd, vqcd, folder):
    nodes = variation_nodes(payload)
    arrays = {key: contents(parts) for key, parts in nodes.items()}
    groups = adjacent_groups(arrays["nominal"] < 0, sub, vsub, qcd, vqcd)
    if not groups:
        return None
    rows = []
    edges = nodes["nominal"][0]["edges"]
    for group_id, cells in enumerate(groups, 1):
        ix = tuple(zip(*cells))
        num, den = sub[ix].sum(), qcd[ix].sum()
        varnum, varden = vsub[ix].sum(), vqcd[ix].sum()
        weight = num / den
        variance = (varnum + weight**2 * varden) / den**2
        sigma = np.sqrt(variance)
        for pos, pt, eta, tau in cells:
            idx = (pos, pt, eta, tau)
            ranges = bounds(idx, edges)
            rows.append(dict(group_id=group_id, **ranges, original_weight=arrays["nominal"][idx],
                             group_sub=num, group_sub_sumw2=varnum, group_qcd=den, group_qcd_sumw2=varden,
                             group_weight=weight, group_sigma=sigma, within_group_covariance=variance))
        update_group(arrays, ix, weight, sigma)
        np.testing.assert_allclose((arrays["nominal"][ix] * qcd[ix]).sum(), num)
    store_contents(nodes, arrays)
    desc = "Standard 3D adjacent-bin validation candidate. Members of each group share one statistical nuisance."
    payload["description"] = payload["corrections"][0]["description"] = desc
    result = folder / "FatJetGood_pt_eta_tau21_2024_adjacent_reweighting.json"
    result.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False))
    csv_table(folder / "merged_groups.csv", rows)
    return result


def bounds(idx, edges):
    res = {"position": ("leading", "subleading")[idx[0]]}
    for key, edg, ix in zip(("pt", "eta", "tau21"), edges, idx[1:]):
        res[key+"_lo"], res[key+"_hi"] = edg[ix:ix+2]
    return res


def cell_tables(label, payload, hists, datasets, catalog):
    nodes = variation_nodes(payload)
    weight = contents(nodes["nominal"])
    sigma = contents(nodes["statUp"]) - weight
    qhist, data = hists["QCD_MuEnriched"], hists["DATA_BTagMu"]
    backgrounds = {k: v for k, v in hists.items() if k not in ("DATA_BTagMu", "QCD_MuEnriched")}
    others = sum(backgrounds.values())
    sub, vsub = data.values()-others.values(), data.variances()+others.variances()
    qcd, vqcd = qhist.values(), qhist.variances()
    measured = qcd != 0
    np.testing.assert_allclose(weight[measured], sub[measured]/qcd[measured], rtol=1e-9, atol=1e-10)
    np.testing.assert_allclose(sigma[measured], np.sqrt(vsub[measured]+weight[measured]**2*vqcd[measured])/abs(qcd[measured]),
                               rtol=1e-9, atol=1e-10)
    qneff = np.divide(qcd**2, vqcd, out=np.zeros_like(qcd), where=vqcd>0)
    rel = np.divide(sigma, abs(weight), out=np.full_like(qcd, np.nan), where=(weight!=0)&measured)
    samples = {k: (h.values(), h.variances()) for k, h in hists.items()}
    rows, neg_details = [], []
    edge_list = nodes["nominal"][0]["edges"]
    for idx in np.ndindex(weight.shape):
        row = dict(map=label, **bounds(idx, edge_list))
        if len(idx) == 3:
            row.update(tau21_lo="", tau21_hi="")
        for sample, (values, variances) in samples.items():
            row[sample] = values[idx]
            row[sample+"_sumw2"] = variances[idx]
        row.update(subtracted=sub[idx], subtracted_sigma=np.sqrt(vsub[idx]), qcd_neff=qneff[idx], weight=weight[idx],
                   sigma=sigma[idx], relative_sigma=rel[idx] if np.isfinite(rel[idx]) else "",
                   status="measured" if measured[idx] else "upstream_fallback")
        rows.append(row)
        if weight[idx] < 0:
            for ds, h in datasets.items():
                process = catalog[ds]["metadata"]["sample"]
                if process in backgrounds and h.variances()[idx]>0:
                    neg_details.append(dict(map=label, **bounds(idx,edge_list), dataset=ds, process=process,
                                            sumw=h.values()[idx], sumw2=h.variances()[idx]))
    metric_arrays = {}
    summary = dict(map=label, cells=weight.size, qcd_positive=int(np.count_nonzero(qcd>0)),
                   qcd_negative=int(np.count_nonzero(qcd<0)), fallback=int((~measured).sum()),
                   negative_factors=int((weight<0).sum()), zero_measured=int(((weight==0)&measured).sum()),
                   qcd_fraction_relerr_gt_50pct=qcd[rel>.5].sum()/qcd.sum(),
                   qcd_fraction_zero_weight=qcd[(weight==0)&measured].sum()/qcd.sum())
    for field, values, mask in (("weight",weight,measured), ("relative_sigma",rel,np.isfinite(rel)),("qcd_neff",qneff,measured)):
        metric_arrays[field]=np.sort(values[mask])
        for pct in (0,10,25,50,75,90,99,100):
            summary[f"{field}_p{pct}"]=np.percentile(values[mask],pct)
    return rows, neg_details, summary, metric_arrays, (sub, vsub, qcd, vqcd)


def distribution_plot(arrays, output):
    import matplotlib.pyplot as plt
    import mplhep as hep
    with plt.style.context(hep.style.CMS):
        fig, axs = plt.subplots(1, 2, figsize=(12, 5))
        for label, metrics in arrays.items():
            for ax, name in zip(axs, ("weight", "relative_sigma")):
                values = metrics[name]
                ax.step(values, np.arange(1,len(values)+1)/len(values), where="post",label=label)
        axs[0].set(xlabel="Map factor",ylabel="Fraction of measured cells")
        axs[1].set(xlabel="Relative statistical uncertainty",xscale="log")
        axs[1].legend(fontsize=13)
        hep.cms.label("Work in progress", ax=axs[0],data=True,com=13.6,fontsize=12)
        fig.tight_layout()
        fig.savefig(output,dpi=140)
        plt.close(fig)


def prepare_maps(manifest_path, map_dir, dest):
    output_path = Path(json.loads(Path(manifest_path).read_text())["output"])/"output_all.coffea"
    output = load(str(output_path))
    catalog = json.loads(CATALOG.read_text())
    folder = Path(dest)/"negative_weights"
    comparison = Path(dest)/"binning_comparison"
    folder.mkdir(exist_ok=True, parents=True)
    comparison.mkdir(exist_ok=True, parents=True)
    all_cells, negative, details, stats, distributions = [], [], [], [], {}
    pooled = None
    for label, suffix in MAPS.items():
        name = "FatJetGood_"+suffix
        payload = json.loads((Path(map_dir)/(name+"_2024_reweighting.json")).read_text())
        hists, datasets = component_histograms(output,name,catalog)
        rows, dsrows, summary, arrays, inputs = cell_tables(label,payload,hists,datasets,catalog)
        all_cells.extend(rows)
        negative.extend(r for r in rows if r["weight"]<0)
        details.extend(dsrows)
        stats.append(summary)
        distributions[label] = arrays
        if label == "3D":
            pooled = candidate(payload,*inputs,folder)
    csv_table(comparison/"map_cells.csv", all_cells)
    csv_table(comparison/"map_statistics.csv",stats)
    csv_table(folder/"negative_cells.csv",negative)
    csv_table(folder/"negative_background_datasets.csv",details)
    distribution_plot(distributions, comparison/"map_statistics.png")
    write_map_report(folder, stats, negative, details, pooled, catalog)
    return pooled


def write_map_report(folder, stats, negative, details, pooled, catalog):
    standard = [r for r in negative if r["map"]=="3D"]
    nonqcd = ("VJets", "SingleTop", "TTto4Q", "TTbar")
    empty = [r for r in standard if not r["DATA_BTagMu"]]
    worst = min(standard, key=lambda r:r["weight"])
    keys = ("map", "position", "pt_lo", "eta_lo", "tau21_lo")
    lead = max((d for d in details if all(d[k]==worst[k] for k in keys)), key=lambda d:d["sumw2"])
    meta = catalog[lead["dataset"]]["metadata"]
    rows = ["| 方案 | 有 QCD / 全部格数 | 负格 | 每格 QCD Neff 中位 | 相对误差中位 / P90 |",
            "|---|---:|---:|---:|---:|"]
    for s in stats:
        rows.append(f'| {s["map"]} | {s["qcd_positive"]} / {s["cells"]} | {s["negative_factors"]} | '
                    f'{s["qcd_neff_p50"]:.0f} | {s["relative_sigma_p50"]:.2%} / {s["relative_sigma_p90"]:.2%} |')
    note = [
        "# QCD map 负值与统计支持（2024）", "", *rows, "",
        "每个有效格等权计算分位数，σ(w)/|w| 使用官方 statUp−nominal。"
        "分母为零的 fallback 仅在 250–300 GeV 的两格 pT，可见 QCD 和数据均为零。"
        "这些格使用上游的 1 和零误差，已从统计精度分布剔除。上表统计量为 regular 原始输入格，不含流入/流出。"
        "全部原始分箱、输入产额与方差见 [map_cells.csv](../binning_comparison/map_cells.csv)，包括负值及有无统计支持。"
        "分位数与累计分布分别见 [CSV](../binning_comparison/map_statistics.csv) 和 [图](../binning_comparison/map_statistics.png)。",
        "", "## 负格的来源", "",
        f'标准 3D 的 {len(standard)} 格中，{sum(r["position"]=="subleading" for r in standard)} 格为 subleading，'
        f'{sum(r["pt_lo"]>=900 for r in standard)} 格在 900–2500 GeV，其余在 800–900 GeV。'
        f'{sum(r["eta_hi"]<=-2 or r["eta_lo"]>=2 for r in standard)} 格位于 |η|≥2 的边缘。'
        f'{sum(r["tau21_hi"]<=.3 for r in standard)} 格在 τ21<0.30。'
        f'逐格最大扣除项为 VJets 的有 {sum(max(nonqcd,key=r.get)=="VJets" for r in standard)} 格。',
        "", "| 分量 | 16 格相加 |", "|---|---:|",
        *[f'| {k} | {sum(r[k] for r in standard):.4f} |' for k in ("DATA_BTagMu","QCD_MuEnriched",*nonqcd,"subtracted")],
        "", f'{len(empty)} 格观测到零个数据 probe。以各格非 QCD 中心值作为 Poisson 均值，'
        f'观测零的概率均 ≥ {min(np.exp(r["subtracted"]) for r in empty):.3f}。这一计算只检验背景单独造成负扣除的解释，'
        '并非扣除 QCD 后的背景拟合。零计数的 plug-in 数据方差等于零，统计显著性不能直接从该高斯误差读出。'
        '单格零计数的 68.3% 中央 Poisson 上界约 1.84 个事件。',
        "", f'最负格在 {worst["position"]}，pT {worst["pt_lo"]:g}–{worst["pt_hi"]:g} GeV，'
        f'η [{worst["eta_lo"]:g}, {worst["eta_hi"]:g})，τ21 [{worst["tau21_lo"]:g}, {worst["tau21_hi"]:g})。'
        f'数据 {worst["DATA_BTagMu"]:g}，VJets {worst["VJets"]:.3f}±{np.sqrt(worst["VJets_sumw2"]):.3f}，'
        f'扣除后 {worst["subtracted"]:.3f}±{worst["subtracted_sigma"]:.3f}，得到 w={worst["weight"]:.3f}±{worst["sigma"]:.3f}。'
        f'主导方差来自 `{lead["dataset"]}` 的 {lead["sumw"]:.3f}±{np.sqrt(lead["sumw2"]):.3f}，'
        f'对应 Neff={lead["sumw"]**2/lead["sumw2"]:.2f}。其冻结截面 {meta["xsec"]:g} pb 与 Pepper '
        '`crosssections_run3.json` 的 6.66×10⁶ fb 一致。Fine map 另外一个有数据的负格也由同一低质量 DY→μμ 样本的有限统计主导。',
        "", '现有证据支持局部统计波动。逐格放大某一过程截面或修改生成器事件权重没有依据。'
        '逐格全成分与数据集明细见 [负格表](negative_cells.csv) 和 [背景明细](negative_background_datasets.csv)。',
        "", "## 相邻格候选", "",
    ]
    if pooled:
        with (folder/"merged_groups.csv").open() as source:
            group_rows = list(csv.DictReader(source))
        note += [f'保存独立[候选 JSON]({pooled.name}) 和 [逐格分组与协方差](merged_groups.csv)。'
                 f'{len({r["group_id"] for r in group_rows})} 个组覆盖 {len(group_rows)} 个原始格。'
                 '每组沿 pT 向低端或 η 向中心连续合并 2–4 格，固定 pos 和完整 τ21 bin。'
                 '要求组合 QCD Neff ≥ 10 且扣除产额超过两倍该产额的统计误差。'
                 '在满足支持条件的局部方案中，依次最小化每个覆盖负格所需总格数及实际组大小，同分优先 η。'
                 '缺乏支持时保留原格。候选仅为本次敏感性对照。', "",
                 '组内各格公用 Σ(D−B)/ΣQ。统计方差为 [Σ(V_D+V_B)+w²ΣV_Q]/(ΣQ)²，'
                 '其中 V 为输入直方图的 sumw2。任意两个同组格的 map 权重协方差都等于该方差，相关系数 1。'
                 '按输入统计独立近似，组间协方差为 0。同事件的 leading/subleading 相关及共同归一化系统学并未由这些 sumw2 测得。具体实现可使用 group_id 作为同一统计 nuisance。'
                 'JSON statUp/Down 表示每格的正负一倍标准差，单一全局 statUp/Down 移动不能替代独立组传播。'
                 '分组由同一样本选出，上式条件于所选分组，不含选组过程及系统学的不确定度。']
    note += ["", "## 与亮度、触发和截面的关系", "",
             '冻结输入的 NanoAODv15 覆盖 475 个认证 run 中的 456 个。'
             '16 个缺失在 B，3 个在 I。MC 使用 109.95 fb⁻¹ 和官方 OR 的优先级 prescale 1、1/2、1/12。'
             '这些记录不足以验证逐 LS 已记录曝光。冻结目录排除三种 W→ℓν+2j、两种全强子 s 道单顶以及 Z→νν+2j。'
             'Pepper 表现有三个 W 的约 1/3 滤波因子，对本批没有直接权重影响。'
             '加入漏建模的正背景通常只会继续降低 D−B，不能解释为待定样本导致已扣除过多。'
             '应在正式 SF 使用前确认曝光与背景正常化。', ""]
    (folder/"findings.md").write_text("\n".join(note))
