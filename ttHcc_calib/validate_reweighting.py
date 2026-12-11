"""Validate the Run-3 QCD maps on the frozen ttHcc probes in one pass."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import tarfile

import awkward as ak
from coffea.util import load
from correctionlib import CorrectionSet
import numpy as np
import pyarrow.parquet as pq

from ttHcc_calib.configs.reweighting import PT_PLOT_EDGES
from ttHcc_calib.qcd_reweighting import load_maps, MAPS, probe_factors, truth_flavors
from ttHcc_calib.processors.probe_table import TRUTH
from ttHcc_calib.processors.reweighting import XBB_QCDTOPW_COMPONENTS, d0_score, glopart_xbb_vs_qcdtopw
from ttHcc_calib.validation_taggers import TaggerStudy
from ttHcc_calib.validation_yields import FIELDS, YieldStudy


def scan(manifest_path, map_dir, candidate, dest):
    manifest = json.loads(manifest_path.read_text())
    with tarfile.open(manifest_path.parent / "analysis.tar.gz") as archive:
        wp = json.load(archive.extractfile("ttHcc_calib/configs/2024.json"))["ttHcc"]
    base = Path(manifest["output"])
    output = load(str(base / "output_all.coffea"))
    axes = {f: next(iter(output["variables"]["FatJetGood_" + f]["DATA_BTagMu"].values())).axes[-1].edges
            for f in FIELDS}
    axes["pt"] = np.asarray(PT_PLOT_EDGES)
    datasets = output["datasets_metadata"]["by_dataset"]
    normalization = output["sum_genweights"]
    cutflow = output["selection_cutflow"]
    del output
    maps = load_maps(map_dir)
    if candidate:
        maps["Merged"] = CorrectionSet.from_file(str(candidate))[maps["3D"].name]
    yields = YieldStudy(wp, dest, axes)
    taggers = TaggerStudy(wp, dest)
    columns = ["pt", "eta", "tau21", "pos", "msoftdrop", "mreg_X2p", "Dtqq", "BBvsCC", "weight_before_sumgen",
               *("globalParT3_" + c for c in (*XBB_QCDTOPW_COMPONENTS, "Xcc"))]
    counts = defaultdict(Counter)
    for i, (key, job) in enumerate(manifest["jobs"].items(), 1):
        ds = job["dataset"]
        sample = datasets[ds]["sample"]
        data = sample == "DATA_BTagMu"
        qcd = sample == "QCD_MuEnriched"
        norm = 1. if data else normalization.get(ds)
        pf = pq.ParquetFile(base / "probes" / (key + ".parquet"))
        for batch in pf.iter_batches(columns=columns if data else [*columns, *TRUTH], batch_size=131072):
            if not len(batch):
                continue
            col = {k: batch.column(k).to_numpy() for k in batch.schema.names}
            col["D0"] = ak.to_numpy(d0_score(ak.Array({k: col[k] for k in
                                        ("globalParT3_Xbb", "globalParT3_Xcc", "globalParT3_QCD")})))
            col["Xbb_vs_QCDTopW"] = glopart_xbb_vs_qcdtopw(col)
            dt = col["Dtqq"].astype("f8")
            high = dt >= wp["dtqq_wp"]
            valid = (dt >= 0) & (dt <= 1)
            bb = col["BBvsCC"].astype("f8") > wp["bb_vs_cc_wp"]
            regions = np.where(valid, np.where(high, 1 + bb, 0), -1)
            flavor = np.full(len(batch), -1, dtype=int) if data else truth_flavors(col)
            base_weight = col["weight_before_sumgen"] / norm
            col["map_factors"] = probe_factors(col, maps) if qcd else {}
            weights = {"Before": base_weight}
            for label in maps:
                weights[label] = base_weight * col["map_factors"][label] if qcd else base_weight
            for study in (yields, taggers):
                study.fill(col, sample, flavor, weights, regions, col["pos"])
            invalid, rf, rcc, rbb = np.bincount(regions + 1, minlength=4)
            counts[ds].update(x2p_window=len(batch), invalid=int(invalid), RF=int(rf), Rcc=int(rcc), Rbb=int(rbb),
                              tau21_subset=int((col["tau21"] < wp["tau21_wp"]).sum()))
        if i % 10 == 0:
            print(f"{i}/{len(manifest['jobs'])} probe shards", flush=True)
    for ds, cuts in cutflow.items():
        for cut in ("x2p_window", "invalid", "RF", "Rcc", "Rbb", "tau21_subset"):
            actual = counts[ds][cut]
            if actual != cuts[cut]["jets"]:
                raise ValueError(f"{ds} {cut}: probes {actual}, production {cuts[cut]['jets']}")
    files = [manifest_path, *(map_dir / f"FatJetGood_{v}_2024_reweighting.json" for v in MAPS.values())]
    if candidate:
        files.append(candidate)
    audit = {"campaign": manifest["campaign"], "shards": len(manifest["jobs"]), "wp": wp,
             "probe_count": sum(c["x2p_window"] for c in counts.values()), "dataset_cutflow": counts,
             "sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in files}}
    (dest / "scan.json").write_text(json.dumps(audit, indent=2) + "\n")
    return yields, taggers


def run(manifest_path, map_dir):
    from ttHcc_calib.validation_maps import prepare_maps
    dest = map_dir / "validation"
    dest.mkdir(exist_ok=True)
    candidate = prepare_maps(manifest_path, map_dir, dest)
    yields, taggers = scan(manifest_path, map_dir, candidate, dest)
    yields.finish()
    taggers.finish()
    write_report(dest)
    print(dest, flush=True)


def write_report(dest):
    """Summarize the validated campaign alongside its machine-readable tables."""
    import pandas as pd

    def read(name):
        return pd.read_csv(dest / name)

    audit = json.loads((dest / "scan.json").read_text())
    wp = audit["wp"]
    neg = read("negative_weights/probe_impact.csv").query(
        "map == '3D' and position == 'both' and flavor == 'all'").set_index(["selection", "region"])
    shifts = read("binning_comparison/wp_map_differences.csv").query(
        "sample == 'total_MC' and position == 'both' and flavor == 'all' and pt == 'ge300'").set_index(
            ["alternative", "selection", "region"])
    scores = read("tagger_study/score_metrics.csv").query(
        "scheme == '3D'").set_index(["tagger", "selection", "condition", "score_band"])
    stats = read("binning_comparison/map_statistics.csv").set_index("map")
    neff = read("binning_comparison/wp_yields.csv").query(
        "sample == 'QCD_MuEnriched' and selection == 'inclusive' and region == 'all' and position == 'both' "
        "and flavor == 'all' and pt == 'ge300'").set_index("map").Neff
    flow = read("overflow/probes.csv").query(
        "sample == 'QCD_MuEnriched' and map == '3D' and position == 'both' and flavor == 'all' "
        "and region == 'all' and selection == 'inclusive'").set_index("boundary")
    tail = read("overflow/high_pt.csv").query("map == '3D' and selection == 'inclusive'").set_index("pt_low")
    orig = "FatJetGood_pt_eta_tau21_2024_reweighting.json"
    candidate = "FatJetGood_pt_eta_tau21_2024_adjacent_reweighting.json"
    text = [
        "# 2024 ttHcc μ-tag · 第二遍生产前的 QCD 重加权验证",
        f"批次 `{audit['campaign']}`。逐一读取 {audit['shards']} 个分片，共 {audit['probe_count']:,} 个 probes。"
        f"冻结选择为 Dtqq ≥ {wp['dtqq_wp']} 后按 BBvsCC ≤ {wp['bb_vs_cc_wp']:.2f} 进入 Rcc，另一侧为 Rbb，"
        f"有效 Dtqq 未达阈值为 RF。cc fail = Rbb ∪ RF。报告同时给出 inclusive 和 τ₂₁ < {wp['tau21_wp']:.2f}。",
        "## 1. Nominal 的维度与实际工作点",
        f"支持 standard 3D。中心因子的每格相对统计误差中位数为 {100*stats.loc['3D','relative_sigma_p50']:.2f}%，"
        f"fine 为 {100*stats.loc['3D fine','relative_sigma_p50']:.2f}%。两者每格 QCD 有效统计量中位数分别为 "
        f"{stats.loc['3D','qcd_neff_p50']:.0f} 和 {stats.loc['3D fine','qcd_neff_p50']:.0f}。"
        f"所有 QCD probes 合并后的 Neff 则为 {neff['3D']:,.0f}（standard）和 {neff['3D fine']:,.0f}（fine）。"
        "fine 在原推导样本上的 τ₂₁ 闭合属于训练变量闭合。未参与推导的质量和分数没有给出一致的细分箱收益。",
        "下表的产额变化是相对于原始标准 3D 的全部 MC 变化，效率的分母是对应选择中有定义的三个区域之和。",
        "| 选择 | 替代方案 | cc pass 产额变化 | cc fail 产额变化 | cc pass 效率变化（百分点） |\n|---|---|---:|---:|---:|",
    ]
    for sel in ("inclusive","tau030"):
        for alt in ("3D fine", "Merged"):
            p, f = (shifts.loc[alt, sel, key] for key in ("Rcc","cc_fail"))
            text[-1] += f"\n| {sel} | {alt} | {p.relative_yield_shift:+.6%} | {f.relative_yield_shift:+.6%} | {p.efficiency_shift_pp:+.7f} |"
    text += [
        "八个变量的比较、完整 sumw² 和 Neff、五种 truth flavor 与 leading/subleading 的诊断 pT 区间均可追溯。"
        "[分箱与工作点详细结果](binning_comparison/findings.md) · [每格效率](binning_comparison/wp_yields.csv)",
        "## 2–3. 负因子的来源、实际影响与候选 map",
        f"标准 3D 有 {int(stats.loc['3D','negative_factors'])} 个负格，其中 15 格没有数据，最负一格由一条高权重的低质量 DY→μμ 贡献主导。"
        "支持局部扣除统计波动。以下是原始标准 map 对落入负格的 QCD probes 的实际贡献。",
        "| 选择及区域 | 负格 probes | 重加权前 Σw | 重加权后 Σw | 占该区 QCD 原始计数 | 占该区重加权后 QCD 产额 |\n|---|---:|---:|---:|---:|---:|",
    ]
    for sel, region in (("inclusive","all"), ("tau030","all"), ("tau030","Rcc"), ("tau030","cc_fail")):
        row = neg.loc[sel,region]
        text[-1] += (f"\n| {sel} / {region} | {int(row['count']):,} | {row.sumw_before:.4f} | {row.sumw_after:.4f} |"
                     f" {row.raw_fraction:.6%} | {row.signed_after_fraction:.6%} |")
    text += [
        "用同位置、同 τ₂₁ 区间的相邻格重新计算 Σ(Data−nonQCD)/ΣQCD。15 组覆盖 44 格，同组格共享校正和误差。"
        "原始 genWeight 完整保留。表中的变化是固定 map 下的选中产额和效率，实际 SF 偏移还取决于 SV 模板与拟合。"
        "[逐格过程及统计误差](negative_weights/negative_cells.csv) · [负格解读、截面和曝光核对](negative_weights/findings.md) · [相关性](negative_weights/merged_groups.csv)",
        "## 4. Clamp 与高 pT",
    ]
    row = flow.loc["pt_above"]
    text.append(f"pT ≥ 2500 GeV 有 {int(row['count']):,} 个 QCD probes，标准 3D 后 Σw = {row.sumw_after:.4f}，"
                f"占 QCD 总产额 {row.after_fraction:.6%}。继承负因子的 probes 有 {int(row.count_negative_factor)} 个。")
    text += [
        "其余坐标没有实际越界。900–2500 GeV 的 bin 内分段后，" + "，".join(
            f"{int(p)}–{int(tail.loc[p,'pt_high'])} GeV 的 Data/MC 为 {tail.loc[p,'data_over_MC']:.3f} ± {tail.loc[p,'ratio_stat']:.3f}"
            for p in (900,1400,2000)) + "。误差按固定图计算。保留 clamp，并单列高 pT 尾部用于下一阶段核对。"
        "[所有 pT 段与两种 τ₂₁ 选择](overflow/high_pt.csv) · [越界位置、flavor 和区域](overflow/probes.csv)",
        "## 5. V6 两个分数的残差",
    ]
    for sel in ("inclusive", "tau030"):
        f, p = (scores.loc["BBvsCC",sel,k,"020_080"] for k in ("Dtqq_fail","Dtqq_pass"))
        df, dp = f.data-f.mc, p.data-p.mc
        text.append(f"{sel} 的 BBvsCC 中段 [0.20, 0.80) 内，Dtqq fail 的 Data/MC = {f.data_over_mc:.3f}，"
                    f"pass = {p.data_over_mc:.3f}。净超额中的 {df/(df+dp):.1%} 来自 fail。")
    low_pt = scores.loc["BBvsCC","tau030","pt_300_400","020_080"]
    low_msd, high_msd = (scores.loc["BBvsCC","tau030",k,"020_080"] for k in ("msoftdrop_30_60","msoftdrop_150_inf"))
    text.append(f"300–400 GeV 内 τ₂₁ < 0.30 的中段比值仍为 {low_pt.data_over_mc:.3f} ± {low_pt.data_over_mc_stat:.3f}。"
                f"在同一 τ₂₁ 选择、全 pT 下，按 soft-drop mass 分段，该比值从 [30,60) GeV 的 "
                f"{low_msd.data_over_mc:.3f} 升至 ≥150 GeV 的 {high_msd.data_over_mc:.3f}。高 pT 宽格不足以解释低 pT 的残差。")
    text += [
        "应分别看净超额的事件数和相对建模偏差。条件图和低 pT 切片可以定位偏差。数据没有 truth flavor，"
        "当前结果不能唯一分离组分变化和固定 flavor 内的分数建模。"
        "[分数、pT、质量、子结构和位置的逐项结果](tagger_study/findings.md) · [五种 flavor 分解](tagger_study/score_metrics.csv)",
        "## 6. BTV 判别量的同样本对照",
        "三个分数在这张表使用同一组分数有效的 2024 probes、同一 map 和 50 个等宽分数区间。数值为 Σ|Data−MC|/ΣData。",
        "| 选择 | Xbb vs QCD+Top+W | Dtqq | BBvsCC |\n|---|---:|---:|---:|",
    ]
    for sel in ("inclusive","tau030"):
        values = [scores.loc[k,sel,"common_valid","all"].absolute_residual_over_data for k in ("Xbb_vs_QCDTopW","Dtqq","BBvsCC")]
        text[-1] += f"\n| {sel} | " + " | ".join(f"{value:.2%}" for value in values) + " |"
    text += ["同样本比较隔离了更换判别量的影响。报告所示 Run 2 与本次 Run 3 的数据时期、质量定义及分母另有差异。"
             "[BTV 来源与上游配置核对](reference_comparison/source_notes.md) · [同分母 Xbb 对照图](reference_comparison/Xbb_vs_QCDTopW_common_valid_inclusive_log.png)",
             "## 7. 第二次 PocketCoffea 的选择",
             f"就 QCD 重加权而言可进入第二遍准备。推荐用[标准 3D 相邻合并版](negative_weights/{candidate})做下一轮 QCD nominal，"
             f"correction key 为 `FatJetGood_pt_eta_tau21_corr_2024`。与[上游公式的原始标准 3D](../{orig})成对保留可追溯性。"
             "只给 QCD 乘一次因子，传入冻结候选初始 pos。过滤 μ 或质量窗后重新编号会把部分 subleading 错用 leading 权重。",
             "给定源报告链接在本次 CERN SSO 会话返回登录页。公式与对应配置、用户提供的 WP 截图已核对。三张参考幻灯片的实际选择及页码仍待原 PDF 确认。",
             "当前验证没有提取 SF。正式解释绝对产额还要核实认证数据的逐 LS 曝光和背景归一化。"
             "辅助 μ pTrel 补算尚缺 j0197，本报告未用该量。[输入哈希、冻结工作点及分 dataset cutflow](scan.json)"]
    (dest / "report.md").write_text("\n\n".join(text) + "\n")
