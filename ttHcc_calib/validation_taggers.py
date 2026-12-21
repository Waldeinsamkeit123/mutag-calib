"""Conditional Data/MC score shapes from the same annual probes, before and after QCD reweighting."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from coffea.util import save

from ttHcc_calib.plot import FIVE_FLAVOR_COLORS, FLAVORS, draw_flavor_stack
from ttHcc_calib.tagger_diagnostics import REFERENCE_WPS

SCORES = ("Dtqq", "BBvsCC", "Xbb_vs_QCDTopW")
EDGES = np.arange(51) / 50
# 50 visible bins and one invalid-score bin. Physical 1 belongs in the final visible bin.
NBIN = len(EDGES)
DIMS = {"common": 2, "condition": 3, "pt": 6, "mreg_X2p": 3, "msoftdrop": 4, "tau21": 4, "position": 2}


class TaggerStudy:
    def __init__(self, wp, dest):
        self.wp, self.dest = wp, Path(dest)
        # Samples: data; 5 nonQCD flavours; 5 QCD before; 5 QCD after. Moments: sumw, sumw2.
        self.hists = {
            (score, field): np.zeros((16, 2, 2, levels, NBIN))
            for score in SCORES for field, levels in DIMS.items()
            if score != "Xbb_vs_QCDTopW" or field == "common"
        }

    def fill(self, col, sample, flavor, weights, regions, pos):
        scores = {s: col[s].astype("f8", copy=False) for s in SCORES}
        valid = {s: (x >= 0) & (x <= 1) for s, x in scores.items()}
        common = valid[SCORES[0]] & valid[SCORES[1]] & valid[SCORES[2]]
        tau = col["tau21"]
        selected_tau = (tau < self.wp["tau21_wp"]).astype(np.int64)
        labels = {
            "common": common.astype(int),
            "pt": np.searchsorted([350, 400, 425, 600, 900], col["pt"], side="right"),
            "mreg_X2p": np.searchsorted([90, 130], col["mreg_X2p"], side="right"),
            "msoftdrop": np.searchsorted([60, 100, 150], col["msoftdrop"], side="right"),
            "tau21": np.searchsorted([.20, self.wp["tau21_wp"], .5], tau, side="right"),
            "position": pos,
        }
        if sample == "DATA_BTagMu":
            first, n_flavors = 0, 1
            group = np.zeros(len(pos), dtype=np.int64)
        else:
            first, n_flavors = (6 if sample == "QCD_MuEnriched" else 1), len(FLAVORS)
            group = flavor.astype(np.int64, copy=False)
        slots = [(first, weights["Before"])]
        if sample == "QCD_MuEnriched":
            slots.append((11, weights["3D"]))
        slots = [(i, np.asarray(w, dtype="f8"), np.square(w, dtype="f8")) for i, w in slots]
        for score, values in scores.items():
            bins = np.full(len(values), NBIN - 1)
            bins[valid[score]] = np.searchsorted(EDGES[1:-1], values[valid[score]], side="right")
            if score == "Dtqq":
                labels["condition"] = np.where(valid["BBvsCC"], 1 + (scores["BBvsCC"] > self.wp["bb_vs_cc_wp"]), 0)
            else:
                labels["condition"] = np.where(regions < 0, 0, 1 + (regions > 0))
            for field in (("common",) if score == SCORES[2] else DIMS):
                levels = DIMS[field]
                index = ((group * 2 + selected_tau) * levels + labels[field]) * NBIN + bins
                shape = (n_flavors, 2, levels, NBIN)
                n = n_flavors * 2 * levels * NBIN
                h = self.hists[score, field]
                for offset, w, w2 in slots:
                    for moment, values_w in enumerate((w, w2)):
                        h[offset:offset+n_flavors, moment] += np.bincount(index, values_w, minlength=n).reshape(shape)

    def finish(self):
        folder = self.dest / "tagger_study"
        folder.mkdir(parents=True, exist_ok=True)
        save({"wp": self.wp, "edges": EDGES, "flavors": FLAVORS, "hists": self.hists},
             str(folder / "score_histograms.coffea"))
        self.render()

    def projections(self, plots_only=False):
        for tau_only in (False, True):
            for score in SCORES:
                for field, key, indices, draw in self.views(score):
                    if plots_only and not draw:
                        continue
                    h = self.hists[score, field]
                    h = h[:, :, 1] if tau_only else h.sum(axis=2)
                    h = np.take(h, indices, axis=2).sum(axis=2)[:, :, :-1]
                    yield tau_only, score, key, h, draw

    def render(self):
        study = self.dest / "tagger_study"
        reference = self.dest / "reference_comparison"
        reference.mkdir(parents=True, exist_ok=True)
        rows, plots = [], []
        for tau_only, score, key, h, draw in self.projections():
            selection = "tau030" if tau_only else "inclusive"
            base = (reference if key == "common_valid" else study) / f"{score}_{key}_{selection}"
            if draw:
                plots.append((score, key, tau_only, h, base))
            for label, start in (("Before", 6), ("3D", 11)):
                rows.extend(metrics(score, selection, key, label, h[0], h[1:6], h[start:start+5]))
        with (study / "score_metrics.csv").open("w", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
        write_findings(rows, study / "findings.md")
        for request in plots:
            self.draw(*request)

    def views(self, score):
        yield "common", "common_valid", [1], True
        if score == "Xbb_vs_QCDTopW":
            return
        yield "common", "all", [0, 1], True
        names = ("BB_low", "BB_high") if score == "Dtqq" else ("Dtqq_fail", "Dtqq_pass")
        for index, name in enumerate(names, start=1):
            yield "condition", name, [index], True
        for name, indices in (("300_350", [0]), ("350_425", [1, 2]), ("425_600", [3]),
                              ("600_900", [4]), ("900_inf", [5]), ("300_400", [0, 1])):
            yield "pt", f"pt_{name}", indices, name != "300_400"
        for field, names in (
            ("mreg_X2p", ["50_90", "90_130", "130_200"]),
            ("msoftdrop", ["30_60", "60_100", "100_150", "150_inf"]),
            ("tau21", ["0_020", "020_030", "030_050", "050_inf"]),
            ("position", ["leading", "subleading"]),
        ):
            for i, name in enumerate(names):
                yield field, f"{field}_{name}", [i], False

    def description(self, score, key, tau_only):
        dt, bb, tau = (self.wp[k] for k in ("dtqq_wp", "bb_vs_cc_wp", "tau21_wp"))
        conditions = {
            "common_valid": "All three scores valid",
            "all": "Inclusive in tagger WP",
            "BB_low": rf"BBvsCC $\leq {bb:g}$", "BB_high": rf"BBvsCC $>{bb:g}$",
            "Dtqq_pass": rf"$D_{{tqq}}\geq {dt:g}$", "Dtqq_fail": rf"$D_{{tqq}}<{dt:g}$",
        }
        if key.startswith("pt_"):
            _, lo, hi = key.split("_")
            cut = rf"$p_T\geq {lo}$ GeV" if hi == "inf" else rf"$ {lo}\leq p_T<{hi}$ GeV"
        else:
            cut = conditions[key]
        cut += rf", $\tau_{{21}}<{tau:g}$" if tau_only else ", inclusive in " + r"$\tau_{21}$"
        marks = {"Dtqq": [dt], "BBvsCC": [bb], "Xbb_vs_QCDTopW": REFERENCE_WPS}[score]
        xlabel = {"Dtqq": r"$D_{tqq}$", "BBvsCC": "BBvsCC",
                  "Xbb_vs_QCDTopW": r"GloParT3 $X_{bb}$ vs QCD+top+$W$"}[score]
        return cut, marks, xlabel

    def draw(self, score, key, tau_only, h, base):
        cut, marks, xlabel = self.description(score, key, tau_only)
        fig, panels = plt.subplots(2, 2, figsize=(12, 6.5), sharex=True, sharey="row", layout="constrained",
                                   gridspec_kw={"height_ratios": [3.4, 1]})
        positives = []
        for (ax, ratio), label, start in zip(panels.T, ("Before QCD reweighting", "Standard 3D"), (6, 11)):
            combined = h[1:6] + h[start:start+5]
            stack = [(f, FIVE_FLAVOR_COLORS[f], combined[FLAVORS.index(f)]) for f in FIVE_FLAVOR_COLORS]
            total = draw_flavor_stack(ax, ratio, EDGES, stack, h[0], data_label="BTagMu data", markersize=2.5)
            positives.extend([h[0, 0][h[0, 0] > 0], total[total > 0]])
            ax.set_title(label, fontsize=13)
            ax.text(.97, .98, cut, transform=ax.transAxes, ha="right", va="top", fontsize=9)
            ax.legend(loc="upper right", ncol=3, bbox_to_anchor=(1, .92), fontsize=9, frameon=False)
            for wp in marks:
                for panel in (ax, ratio):
                    panel.axvline(wp, ls="--", lw=1, color="#734697")
                ax.text(wp-.005, .035, f"{wp:g}", rotation=90, transform=ax.get_xaxis_transform(),
                        ha="right", va="bottom", fontsize=8, color="#643b83",
                        bbox=dict(fc="white", ec="none", alpha=.85, pad=1))
            ratio.axhline(1, color="0.35", lw=.8)
            ratio.set(xlim=(0, 1), xlabel=xlabel)
        panels[0, 0].set_ylabel("Probes / bin")
        panels[1, 0].set_ylabel("Data / MC")
        fig.suptitle("CMS Work in progress                         2024 · 13.6 TeV", fontsize=15)
        high = max((x.max() for x in positives if len(x)), default=1.)
        panels[0, 0].set_ylim(top=high * 1.40)
        fig.savefig(base.with_suffix(".png"), dpi=125)
        low = min((x.min() for x in positives if len(x)), default=1.)
        panels[0, 0].set_yscale("log")
        panels[0, 0].set_ylim(max(low*.5, .01), high * 4)
        fig.savefig(base.with_name(base.name + "_log.png"), dpi=125)
        plt.close(fig)


def metrics(score, selection, key, scheme, data, fixed, qcd):
    combined = fixed + qcd
    mc = combined.sum(axis=0)
    for band, bins in (("all", slice(None)), ("0_020", slice(0, 10)), ("020_080", slice(10, 40)),
                       ("080_100", slice(40, 50)), ("first_bin", slice(0, 1)), ("last_bin", slice(49, 50))):
        d, vd = data[:, bins]
        m, vm = mc[:, bins]
        dy, my = d.sum(), m.sum()
        row = {"tagger": score, "selection": selection, "condition": key, "scheme": scheme, "score_band": band,
               "data": dy, "mc": my, "data_sumw2": vd.sum(), "mc_sumw2": vm.sum(),
               "qcd": qcd[:, 0, bins].sum(), "nonqcd": fixed[:, 0, bins].sum(),
               "data_over_mc": dy/my if my > 0 else "",
               "data_over_mc_stat": np.sqrt(vd.sum() + (dy/my)**2 * vm.sum())/my if my > 0 else "",
               "absolute_residual_over_data": np.abs(d-m).sum()/dy if dy > 0 else "",
               "shape_only_L1": np.abs(d/dy-m/my).sum() if dy > 0 and my > 0 else ""}
        row.update({f"mc_{f}": combined[i, 0, bins].sum() for i, f in enumerate(FLAVORS)})
        yield row



def write_findings(rows, path):
    lookup = {(r["tagger"], r["selection"], r["condition"], r["scheme"], r["score_band"]): r for r in rows}
    def get(score, selection="inclusive", condition="all", scheme="3D", band="all"):
        return lookup[score, selection, condition, scheme, band]
    def fmt(x, digits=3):
        return f"{x:.{digits}f}" if x != "" else "—"
    def table(headers, body):
        return "\n".join(["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers),
                          *["| " + " | ".join(cells) + " |" for cells in body]])
    report = ["# Tagger 条件分布与 BTV 分数对照", "",
              "使用全年原始 probe、冻结工作点和同一份 standard 3D correction。每个分数用 50 个相同宽度的可见格，等于 1 的值进入最后一格。条件选择直接作用在逐 probe 分数上。线性与对数图中的五色堆叠共用同一份有符号产额。每张图的左、右两栏分别对应重加权前后。", "",
              "这里的 L1 是逐格 |Data−MC| 之和除以数据总数。形状 L1 对数据和 MC 分别做单位面积归一化，可以区分总归一化变化和可见形状变化。固定 map 时误差带只传播 MC 的 Σw²。map 从同一批数据推导，诊断差异不能当作独立显著性。", "",
              "## 三个 tagger 在相同 probe 上的比较", ""]
    body = []
    for sel in ("inclusive", "tau030"):
        for score in SCORES:
            b = get(score, sel, "common_valid", "Before")
            a = get(score, sel, "common_valid")
            body.append([sel, score, f"{a['data']:,.0f}", fmt(b["data_over_mc"]), fmt(a["data_over_mc"]),
                         f"{fmt(b['absolute_residual_over_data'])} → {fmt(a['absolute_residual_over_data'])}",
                         f"{fmt(b['shape_only_L1'])} → {fmt(a['shape_only_L1'])}",
                         fmt(get(score,sel,"common_valid",band="first_bin")["data_over_mc"]),
                         fmt(get(score,sel,"common_valid",band="last_bin")["data_over_mc"])])
    report += [table(["选择","分数","数据 probes","前 D/MC","后 D/MC","前 → 后 L1","前 → 后形状 L1","后首格 D/MC","后末格 D/MC"],body),"",
               "三行都要求三个分数同时有效。排序受分箱与分数形状影响，分数之间的 L1 差异量化了相同 2024 选择、相同权重下更换判别量的效果。参考报告使用的样本、分母和不确定度须另行对齐。", "",
               "## Dtqq 切分能否解释 BBvsCC 中段", "",
               "中段固定为 0.20 ≤ BBvsCC < 0.80，包含 30 个可见格。下表的 Δ 是该段数据减模拟的有符号差，和逐格绝对残差 L1 的含义不同。", ""]
    body = []
    for sel in ("inclusive", "tau030"):
        for key in ("all","Dtqq_fail","Dtqq_pass"):
            b = get("BBvsCC", sel, key, "Before", "020_080")
            a = get("BBvsCC", sel, key, "3D", "020_080")
            residual = a["data"] - a["mc"]
            body.append([sel,key,f"{a['data']:,.0f}",fmt(b["data_over_mc"]),fmt(a["data_over_mc"]),
                         f"{residual:+,.0f}",fmt(a["nonqcd"]/a["mc"] if a["mc"] else ""),
                         fmt(a["absolute_residual_over_data"])])
    report += [table(["选择","Dtqq","中段数据","前 D/MC","后 D/MC","后 Δ","后非 QCD 比例","后中段 L1"],body),""]
    for sel in ("inclusive","tau030"):
        fail, high = (get("BBvsCC", sel, key, band="020_080") for key in ("Dtqq_fail", "Dtqq_pass"))
        df, dh = fail["data"] - fail["mc"], high["data"] - high["mc"]
        frac = df/(df+dh) if df+dh else float("nan")
        report.append(f"- {sel} 中，Dtqq 未通过部分占这两个有效分区中段总有符号差的 {frac:.1%}，通过部分的 Data/MC 为 {fmt(high['data_over_mc'])}。")
    report += ["", "## pT、质量、子结构及候选位置", "",
               "300–400 GeV 一行是专门的重叠检查，其余五个 pT 区间互斥。表中均使用 standard 3D。", ""]
    for sel in ("inclusive","tau030"):
        body = []
        for key in ("pt_300_350","pt_350_425","pt_425_600","pt_600_900","pt_900_inf","pt_300_400",
                    "mreg_X2p_50_90","mreg_X2p_90_130","mreg_X2p_130_200","msoftdrop_30_60",
                    "msoftdrop_60_100","msoftdrop_100_150","msoftdrop_150_inf","tau21_0_020",
                    "tau21_020_030","tau21_030_050","tau21_050_inf","position_leading","position_subleading"):
            a = get("BBvsCC",sel,key,band="020_080")
            d = get("Dtqq",sel,key,band="0_020")
            if not a["data"] and not d["data"]:
                continue
            body.append([key,fmt(d["data_over_mc"]),fmt(a["data_over_mc"]),fmt(a["data_over_mc_stat"]),
                         f"{a['data']-a['mc']:+,.0f}",fmt(get("BBvsCC",sel,key)["shape_only_L1"])])
        report += [f"**{sel}**", "", table(["范围","低 Dtqq [0,0.20) D/MC","中段 BBvsCC D/MC","中段比值统计误差","中段 Δ","BBvsCC 形状 L1"],body),""]
    report += ["## MC 组成与可分辨的原因", "",
               "表中是 standard 3D 下分数区间内五类 MC 的有符号产额占比。“所需非 QCD 倍率”以 QCD map 固定为前提，将中段或端点的产额差全部归给非 QCD 所需的倍率。它说明差额的量级，不是归一化拟合。", ""]
    body = []
    for sel in ("inclusive", "tau030"):
        for score, bands in (("BBvsCC",("first_bin","020_080","last_bin")),("Dtqq",("0_020","080_100"))):
            for band in bands:
                a = get(score,sel,band=band)
                f = [fmt(a[f"mc_{k}"]/a["mc"]) for k in ("l","c","cc","b","bb")]
                scale = 1+(a["data"]-a["mc"])/a["nonqcd"] if a["nonqcd"] else ""
                body.append([sel,score,band,*f,fmt(a["nonqcd"]/a["mc"]),fmt(scale)])
    report += [table(["选择","分数","区间","l","c","cc","b","bb","非 QCD 比例","所需非 QCD 倍率"],body),"",
               "对每个 MC flavor 分别归一化后，BBvsCC 落入中段的概率如下。", ""]
    body = []
    for sel in ("inclusive", "tau030"):
        for f in ("l","c","cc","b","bb"):
            post = []
            for scheme in ("Before","3D"):
                mid = get("BBvsCC",sel,scheme=scheme,band="020_080")["mc_"+f]
                tot = get("BBvsCC",sel,scheme=scheme)["mc_"+f]
                post.append(fmt(mid/tot if tot else ""))
            body.append([sel,f,*post])
    report += [table(["选择","MC flavor","重加权前","重加权后"],body),"",
               "分数区间中的真实数据没有 flavor 标签。上述条件分布可以定位预测偏差，单独拟合这些图不能把差额唯一归因于轻/重味比例、固定 flavor 的 tagger 响应、质量建模或触发建模。按 pT、位置、质量与 τ21 的切片共享许多 probes，不能将它们作为独立重复测量叠加。","",
               "两个 BBvsCC 区间里的 Dtqq 以及全部五种 flavor 分解、非 QCD 成分、两种方案的分数指标见同目录的 score_metrics.csv。实际工作点的逐位置效率见上一级 binning_comparison/。"]
    report += ["", "## 这些图给出的线索", ""]
    for sel in ("inclusive", "tau030"):
        low = get("BBvsCC", sel, "pt_300_400", band="020_080")
        high = get("BBvsCC", sel, "pt_900_inf", band="020_080")
        all_mid = get("BBvsCC", sel, band="020_080")
        delta = all_mid["data"]-all_mid["mc"]
        frac = f"{(high['data']-high['mc'])/delta:.1%}" if delta else "未定义"
        report.append(f"- {sel} 的 300–400 GeV 样本中，中段 BBvsCC 的 Data/MC 为 {fmt(low['data_over_mc'])}。"
                      f"900 GeV 以上贡献全部中段有符号差额的 {frac}。")
    low_mass = get("BBvsCC", "tau030", "msoftdrop_30_60", band="020_080")
    high_mass = get("BBvsCC", "tau030", "msoftdrop_150_inf", band="020_080")
    report += [f"- 在 τ21 < 0.30 中，中段 BBvsCC 的 Data/MC 随 soft-drop 质量从 30–60 GeV 的 "
               f"{fmt(low_mass['data_over_mc'])} 变为 150 GeV 以上的 {fmt(high_mass['data_over_mc'])}。"
               "这两个质量区间可用于后续分模板检查。"]
    for sel in ("inclusive", "tau030"):
        rank = sorted(SCORES, key=lambda k: get(k, sel, "common_valid")["shape_only_L1"])
        order = " < ".join(f"{k} ({get(k, sel, 'common_valid')['shape_only_L1']:.3f})" for k in rank)
        report.append(f"- {sel} 的重加权后形状 L1 排序为 {order}。更换判别量会改变图上的一致性，"
                      "年度、触发与质量选择的影响需要通过共同分母上的独立对照检验。")
    path.write_text("\n".join(report) + "\n")

