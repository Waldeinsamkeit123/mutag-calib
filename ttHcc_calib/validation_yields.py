"""Fixed-map yields, working-point efficiencies and map boundary diagnostics for 2024 probes."""
import csv
from itertools import product

import numpy as np

from ttHcc_calib.configs.reweighting import cfg
from ttHcc_calib.plot import FLAVORS

FIELDS = ("pt", "eta", "tau21", "msoftdrop", "mreg_X2p", "Dtqq", "BBvsCC", "D0")
TAIL = np.array([900, 1000, 1100, 1200, 1400, 1700, 2000, 2500, np.inf])
QCD = "QCD_MuEnriched"
DATA = "DATA_BTagMu"
# Exclusive axes: tau cut (fails, passes), position, flavor (last bin is data),
# region (invalid, RF, Rcc, Rbb), and diagnostic pT.
SHAPE = (2, 2, 6, 4, 3)
TSEL = {"inclusive": slice(None), "tau030": 1}
POSITIONS = {"both": slice(None), "leading": 0, "subleading": 1}
PT = {"ge300": slice(None), "300_350": 0, "350_425": 1, "ge425": 2}
REGIONS = {"all": slice(None), "valid": slice(1, 4), "RF": 1, "Rcc": 2, "Rbb": 3, "invalid": 0}
MOMENTS = ("count", "sumw", "sumw2")
NEGATIVE = ("count", "sumw_before", "sumw_after", "sumw2_after", "count_negative_base_weight",
            "sumw_after_from_positive_base", "sumw_after_from_negative_base")
FLOW = ("count", "sumw_before", "sumw_after", "sumw2_after", "count_negative_factor", "sumw_after_negative_factor")


def fraction(numerator, denominator):
    return numerator / denominator if denominator else np.nan


def save_table(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def fill_cells(table, key, shape, indices, columns):
    """Add independent sums on a common set of exclusive histogram cells."""
    if key not in table:
        table[key] = np.zeros((*shape, len(columns)))
    dest = table[key]
    size = int(np.prod(shape))
    for i, column in enumerate(columns):
        dest[..., i] += np.bincount(indices, weights=column, minlength=size).reshape(shape)


def selected(array, tau, position, flavor, region, pt):
    # cc fail has two disjoint pieces, RF and Rbb.
    if region == "cc_fail":
        return selected(array, tau, position, flavor, "RF", pt) + selected(array, tau, position, flavor, "Rbb", pt)
    cells = array[TSEL[tau], POSITIONS[position], flavor, REGIONS[region], PT[pt]]
    return cells.reshape(-1, array.shape[-1]).sum(axis=0)


def flavors(sample):
    return {"all": slice(None)} if sample == DATA else {"all": slice(None), **{f: i for i, f in enumerate(FLAVORS)}}


class YieldStudy:
    def __init__(self, wp, dest, axes):
        self.tau_wp = wp["tau21_wp"]
        self.dest = dest
        self.axes = axes
        self.spectra = {}
        self.regional = {}
        self.negative = {}
        self.flow = {}
        self.tail = {}
        self.maps = ()

    def fill(self, col, sample, flavor, weights, regions, pos):
        self.maps = tuple(weights)
        data = sample == DATA
        qcd = sample == QCD
        kind = DATA if data else QCD if qcd else "OtherMC"
        # Only QCD is affected by the maps. Fill all fixed backgrounds once.
        variants = weights if qcd else {"Before": weights["Before"]}
        base = weights["Before"]
        tau = np.asarray(col["tau21"] < self.tau_wp, dtype=np.int64)
        pt = col["pt"]
        ibin = np.searchsorted([350., 425.], pt, side="right")
        if data:
            flavor = np.full(len(pt), 5)
        indices = np.ravel_multi_index((tau, pos, flavor, regions + 1, ibin), SHAPE)
        for label, w in variants.items():
            fill_cells(self.regional, (kind, label), SHAPE, indices, (None, w, w*w))
        for field in FIELDS:
            edges = self.axes[field]
            nb = len(edges) + 1
            # Slot zero and the last slot are flows. Keep the exact production
            # convention, including overflow for tagger score exactly one.
            b = np.searchsorted(edges, col[field].astype("f8", copy=False), side="right")
            for label, w in variants.items():
                fill_cells(self.spectra, (kind, label, field), (2, nb), tau * nb + b, (w, w*w))

        tail = pt >= TAIL[0]
        tb = np.searchsorted(TAIL, pt[tail], side="right") - 1
        for label, w in variants.items():
            fill_cells(self.tail, (kind, label), (2, len(TAIL)-1), tau[tail]*(len(TAIL)-1) + tb,
                       (None, w[tail], w[tail]**2))

        masks = {}
        for name in ("pt", "eta", "tau21"):
            x, edges = col[name], cfg.parameters.ttHcc.binning[name]
            masks[name + "_below"] = x < edges[0]
            masks[name + "_above"] = x >= edges[-1]
            if not np.isfinite(x).all():
                masks[name + "_nonfinite"] = ~np.isfinite(x)
        outside2 = masks["pt_below"] | masks["pt_above"] | masks["eta_below"] | masks["eta_above"]
        outside3 = outside2 | masks["tau21_below"] | masks["tau21_above"] | ~np.isfinite(col["tau21"])
        masks.update(any_2D=outside2, any_3D=outside3)
        for label, w in variants.items():
            factor = col["map_factors"][label] if qcd and label != "Before" else None
            neg = factor < 0 if factor is not None else np.zeros(len(pt), dtype=bool)
            if qcd and factor is not None:
                b, a = base[neg], w[neg]
                fill_cells(self.negative, label, SHAPE, indices[neg],
                           (None, b, a, a*a, b < 0, np.where(b > 0, a, 0), np.where(b < 0, a, 0)))
            for name, mask in masks.items():
                if mask.any():
                    a, n = w[mask], neg[mask]
                    fill_cells(self.flow, (name, kind, label), SHAPE, indices[mask],
                               (None, base[mask], a, a*a, n, np.where(n, a, 0)))

    def combine(self, table, kind, label, *keys):
        if kind == "total_MC":
            return table[(QCD, label, *keys)] + table[("OtherMC", "Before", *keys)]
        return table[(kind, label if kind == QCD else "Before", *keys)]

    def finish(self):
        dest = self.dest
        for sub in ("binning_comparison", "negative_weights", "overflow"):
            (dest / sub).mkdir(exist_ok=True, parents=True)
        agreement = []
        original = dest.parent / "closure_inclusive" / "comparison.csv"
        with original.open() as stream:
            reference = {(r["variable"], r["QCD_map"]): r for r in csv.DictReader(stream)}
        for sel, label, field in product(TSEL, self.maps, FIELDS):
            def spectrum(group):
                t = self.combine(self.spectra, group, label, field)
                return (t.sum(axis=0) if sel == "inclusive" else t[1])[1:-1]
            d, m, q = (spectrum(k) for k in (DATA, "total_MC", QCD))
            nd, nm, nq = (h[:, 0].sum() for h in (d, m, q))
            l1 = fraction(abs(d[:, 0] - m[:, 0]).sum(), nd)
            old = reference.get((field, label)) if sel == "inclusive" else None
            agreement.append(dict(selection=sel, map=label, variable=field, visible_data=nd,
                 visible_total_MC=nm, data_over_MC=fraction(nd, nm), sum_abs_data_minus_MC_over_sum_data=l1,
                 qcd=nq, qcd_sumw2=q[:, 1].sum(), qcd_Neff=fraction(nq*nq, q[:, 1].sum()),
                 original_comparison_L1=float(old["sum_abs_data_minus_MC_over_sum_data"]) if old else ""))
            if old:
                np.testing.assert_allclose([nd, nm, l1], [float(old["visible_data"]), float(old["visible_total_MC"]),
                    float(old["sum_abs_data_minus_MC_over_sum_data"])], rtol=1.e-7, atol=1.e-8,
                    err_msg=f"Annual closure regression: {label} {field}")
        save_table(dest / "binning_comparison/agreement.csv", agreement)

        rows = []
        for sample, label, sel, pos, pt in product((DATA, QCD, "total_MC"), self.maps, TSEL, POSITIONS, PT):
            if sample == DATA and label != "Before":
                continue
            hist = self.combine(self.regional, sample, label)
            for flavor, fi in flavors(sample).items():
                den = selected(hist, sel, pos, fi, "valid", pt)
                for region in (*REGIONS, "cc_fail"):
                    n, w, v = selected(hist, sel, pos, fi, region, pt)
                    efficiency = fraction(w, den[1]) if region not in ("all","invalid") else np.nan
                    # The pass and complement are exclusive; denominator includes both.
                    err2 = ((1-efficiency)**2*v + efficiency**2*max(0, den[2]-v)) if np.isfinite(efficiency) else np.nan
                    rows.append(dict(sample=sample, map=label, selection=sel, position=pos, flavor=flavor, pt=pt,
                                     region=region, count=int(n), sumw=w, sumw2=v, Neff=fraction(w*w,v),
                                     eff_valid=efficiency, eff_stat=fraction(np.sqrt(err2), abs(den[1]))))
        save_table(dest / "binning_comparison/wp_yields.csv", rows)
        by_map = {(r["sample"], r["selection"], r["position"], r["flavor"], r["pt"], r["region"]): r
                  for r in rows if r["map"] == "3D"}
        shifts = []
        for row in rows:
            if row["map"] not in ("3D fine", "Merged"):
                continue
            key = tuple(row[k] for k in ("sample", "selection", "position", "flavor", "pt", "region"))
            std = by_map[key]
            shifts.append(dict(zip(("sample", "selection", "position", "flavor", "pt", "region"), key),
                               alternative=row["map"], std_sumw=std["sumw"], alternative_sumw=row["sumw"],
                               relative_yield_shift=fraction(row["sumw"]-std["sumw"], std["sumw"]),
                               std_Neff=std["Neff"], alternative_Neff=row["Neff"],
                               efficiency_shift_pp=100*(row["eff_valid"]-std["eff_valid"])))
        if shifts:
            save_table(dest / "binning_comparison/wp_map_differences.csv", shifts)

        rows = []
        for label, sel, pos, (flavor, fi), region in product(self.negative, TSEL, POSITIONS, flavors(QCD).items(), (*REGIONS,"cc_fail")):
            vals = selected(self.negative[label], sel, pos, fi, region, "ge300")
            den = selected(self.regional[(QCD,"Before")], sel, pos, fi, region, "ge300")
            after = selected(self.regional[(QCD,label)], sel, pos, fi, region, "ge300")
            rows.append(dict(map=label, selection=sel, position=pos, flavor=flavor, region=region,
                             **dict(zip(NEGATIVE, vals)), all_count=int(den[0]), all_before=den[1], all_after=after[1],
                             raw_fraction=fraction(vals[0],den[0]), before_fraction=fraction(vals[1],den[1]),
                             signed_after_fraction=fraction(vals[2],after[1])))
        save_table(dest / "negative_weights/probe_impact.csv", rows)

        rows = []
        for (boundary, sample, label), arr in self.flow.items():
            denominator = self.regional[sample,label]
            for sel, pos, (flavor, fi), region in product(TSEL, POSITIONS, flavors(sample).items(), (*REGIONS,"cc_fail")):
                vals = selected(arr, sel, pos, fi, region, "ge300")
                den = selected(denominator, sel, pos, fi, region, "ge300")
                if vals[0]:
                    rows.append(dict(boundary=boundary, sample=sample, map=label, selection=sel, position=pos,
                                     flavor=flavor, region=region, **dict(zip(FLOW, vals)),
                                     count_fraction=fraction(vals[0],den[0]), after_fraction=fraction(vals[2],den[1])))
        save_table(dest / "overflow/probes.csv", rows)
        rows = []
        for sel, label in product(TSEL, self.maps):
            def tail(kind):
                v = self.combine(self.tail, kind, label)
                return v.sum(axis=0) if sel == "inclusive" else v[1]
            ds, ms, qs = (tail(k) for k in (DATA, "total_MC", QCD))
            for low, high, d, m, q in zip(TAIL[:-1], TAIL[1:], ds, ms, qs):
                ratio = fraction(d[1], m[1])
                rows.append(dict(selection=sel, map=label, pt_low=low, pt_high=high, data=d[1], qcd=q[1],
                                 total_MC=m[1], total_MC_sumw2=m[2], data_over_MC=ratio,
                                 ratio_stat=fraction(np.sqrt(d[2]+ratio**2*m[2]), abs(m[1]))))
        save_table(dest / "overflow/high_pt.csv", rows)
        write_findings(dest)


def write_findings(dest):
    """Rebuild the numerical report from the CSV tables, without opening probe files."""
    import pandas as pd

    def load(path):
        return pd.read_csv(dest / path)

    def table(frame, columns):
        frame = frame.loc[:, list(columns)].rename(columns=columns)
        rows = [frame.columns, ["---"] * len(columns), *frame.itertuples(index=False, name=None)]
        return "\n".join("| " + " | ".join(f"{v:.7g}" if isinstance(v, float) else str(v) for v in row) + " |"
                         for row in rows)

    agreement = load("binning_comparison/agreement.csv")
    wp = load("binning_comparison/wp_yields.csv")
    shifts = load("binning_comparison/wp_map_differences.csv")
    negative = load("negative_weights/probe_impact.csv")
    flow = load("overflow/probes.csv")
    tail = load("overflow/high_pt.csv")
    integrated = 'position == "both" and flavor == "all" and pt == "ge300"'
    regions = ["Rcc", "Rbb", "RF", "cc_fail"]
    labels = ["Before", "2D", "3D", "3D fine"]

    paragraphs = ["# 全年分箱、工作点、负因子和外推验证",
        "全部统计单位为 probe。单个事件可贡献两支 AK8。Σw²、Neff 和误差按固定 map 的逐 probe 统计计算。"
        "Neff = (Σw)²/Σw²。误差未包含同一事件内两支 AK8 的相关、推导 map 与验证使用同一数据的相关以及系统学。",
        "## 三种分箱的闭合",
        "下表给出各变量可见区间的 Σ|Data−MC|/ΣData（%）。τ₂₁ 是 map 推导变量，"
        "同一数据的精确闭合缺少独立验证能力。pT 采用官方 250–1000 GeV 的一维分箱。"
        "inclusive 的 32 行与原 comparison.csv 逐项核对。"]
    agreement["L1"] = 100 * agreement["sum_abs_data_minus_MC_over_sum_data"]
    wide = agreement.pivot(index=["selection", "variable"], columns="map", values="L1").reset_index()
    paragraphs.append(table(wide, {"selection": "选择", "variable": "变量", **{k:k for k in labels}}))
    totals = wp.query(integrated + ' and region == "all"').pivot(index=["selection","map"],
                                                 columns="sample", values=["sumw", "Neff"])
    totals.columns = [f"{sample}_{metric}" for metric, sample in totals.columns]
    totals = totals.reset_index()
    totals["data_over_MC"] = totals.groupby("selection")[DATA+"_sumw"].transform("max") / totals["total_MC_sumw"]
    paragraphs.extend(["下表含物理量 overflow 与 invalid 的完整共同分母。agreement.csv 另列各变量可见区间的比值与 QCD Neff。",
        table(totals, {"selection":"选择","map":"map","total_MC_sumw":"全部 MC","data_over_MC":"Data/MC",
                       QCD+"_sumw":"QCD Σw", QCD+"_Neff":"QCD Neff"}), "## 冻结工作点",
        "效率分母为 Rcc + Rbb + RF，cc pass 为 Rcc，cc fail 为 Rbb + RF。wp_yields.csv 列出位置、五种 truth flavor、"
        "三个诊断 pT 区间和积分值，以及各区域的 Σw、Σw²、Neff 与效率。误差分别传播 pass 和其不相交补集的统计方差。"])
    differences = shifts.query(integrated + ' and region in @regions and sample == "total_MC"').copy()
    differences["percent"] = 100 * differences.relative_yield_shift
    paragraphs.append(table(differences, {"selection":"选择","alternative":"与标准比较的 map","region":"区域",
        "std_sumw":"标准 Σw","alternative_sumw":"比较方案 Σw","percent":"产额变化 (%)","efficiency_shift_pp":"效率差 (百分点)"}))
    local = shifts.query('sample == "total_MC" and alternative == "3D fine" and region == "Rcc" and '
                         'position != "both" and flavor != "all" and pt != "ge300" and std_Neff >= 25')
    for selection, group in local.groupby("selection"):
        magnitude = 100 * group.relative_yield_shift.abs()
        worst = group.loc[magnitude.idxmax()]
        paragraphs.append(f"{selection} 的 Rcc 位置×flavor×pT 子格中，有 {len(group)} 格的标准 Neff ≥ 25。"
            f"这些格细分方案产额相对变化的绝对值中位数为 {magnitude.median():.3f}%，最大为 {magnitude.max():.3f}%"
            f"（{worst.position}、{worst.flavor}、{worst.pt}，Neff {worst.std_Neff:.1f}）。CSV 保留全部子格。")

    paragraphs.extend(["## 负 correction 对 cc pass/fail 的影响",
        "以 QCD 的 correction factor < 0 选择 probes，包含原权重为零的候选。三个百分比的分母分别是同一行对应的全部 QCD 原始数目、带符号 Σw 和重加权后 Σw。"])
    impact = negative.query('map in ["3D", "3D fine"] and position == "both" and flavor == "all"').copy()
    impact = impact[impact.region.isin(["all", *regions])]
    for key in ("raw_fraction","before_fraction","signed_after_fraction"):
        impact[key] *= 100
    paragraphs.append(table(impact, {"map":"map","selection":"选择","region":"区域","count":"进入负格的数目",
        "raw_fraction":"原数占比 (%)","sumw_before":"前 Σw","before_fraction":"前占比 (%)",
        "sumw_after":"后 Σw","signed_after_fraction":"后占比 (%)"}))
    comp = negative.query('map == "3D" and region == "all" and '
                          '((position == "both" and flavor != "all") or (position != "both" and flavor == "all"))')
    paragraphs.append(table(comp, {"selection":"选择","position":"位置","flavor":"flavor","count":"数目","sumw_after":"后 Σw"}))
    row = impact.query('map == "3D" and selection == "inclusive" and region == "all"').iloc[0]
    paragraphs.append(f"标准负因子 subset 中 {int(row.count_negative_base_weight)} 个 QCD probe 的原始事件权重为负。"
        f"原正权重的 probes 重加权后贡献 {row.sumw_after_from_positive_base:.4f}，原负权重的贡献 {row.sumw_after_from_negative_base:.4f}。"
        "表中使用已保存事件总权重的符号，不修改 genWeight。候选 map 的区域产额和效率差异在上一表。后续 SF 的变化仍取决于模板形状与拟合。")
    paragraphs.extend(["## 边界和宽 pT 格",
        "overflow/probes.csv 按每个实际越界方向、位置、truth、区域和选择给出前后 Σw、Σw² 和落入负因子的数目。any_3D 是并集，方向之间可能有重叠。"
        "标准 map 全范围的汇总如下。没有记录的方向和样本组合观测到零个越界 probe。"])
    bounds = flow.query('selection == "inclusive" and region == "all" and position == "both" and flavor == "all" '
                        'and boundary != "any_2D" and ((sample == @QCD and map == "3D") or sample != @QCD)').copy()
    bounds["percent"] = 100 * bounds.after_fraction
    paragraphs.append(table(bounds, {"boundary":"边界","sample":"样本","count":"数目","sumw_before":"前 Σw",
        "sumw_after":"后 Σw","percent":"对应样本后占比 (%)","count_negative_factor":"继承负因子数"}))
    paragraphs.append("pT ≥ 2500 GeV 继承对应位置、η、τ₂₁ 的最后一个 pT 格。以下直接细分 900–2500 GeV 的内部，"
                      "原始和重加权后的比值使用相同 probes。只列固定 map 下数据和 MC 的统计误差。")
    wide_tail = tail.pivot(index=["selection","pt_low","pt_high"], columns="map", values="data_over_MC").reset_index()
    wide_tail = wide_tail.merge(tail.query('map == "3D"')[["selection","pt_low","pt_high","data","total_MC","ratio_stat"]],
                                on=["selection","pt_low","pt_high"])
    paragraphs.append(table(wide_tail, {"selection":"选择", "pt_low":"pT 下限","pt_high":"上限","data":"数据",
        "total_MC":"标准 MC","Before":"前 Data/MC","3D":"后 Data/MC","ratio_stat":"后比值统计误差"}))
    negative_overflow = flow.query('sample == @QCD and map == "3D" and boundary == "pt_above" and '
                                   'position != "both" and flavor != "all" and region in ["Rcc","Rbb","RF"] '
                                   'and count_negative_factor > 0')
    if not negative_overflow.empty:
        paragraphs.append(table(negative_overflow, {"selection":"选择", "position":"位置", "flavor":"flavor",
            "region":"区域","count_negative_factor":"pT 越界且标准因子为负的数目",
            "sumw_after_negative_factor":"这些 probes 后 Σw"}))
    internal = tail.query('map == "3D" and selection == "inclusive" and pt_high <= 2500')
    if internal.ratio_stat.gt(0).any():
        worst = internal.loc[((internal.data_over_MC - 1).abs() / internal.ratio_stat).idxmax()]
        paragraphs.append(f"900–2500 GeV 的 inclusive 内部子格中，按固定 map 的统计误差衡量，"
            f"偏离 1 最远的是 {worst.pt_low:g}–{worst.pt_high:g} GeV，Data/MC = "
            f"{worst.data_over_MC:.3f} ± {worst.ratio_stat:.3f}。"
            "该比值比较量化宽格内部的建模，尾部有限统计和推导样本重叠限制了物理解释。")
    (dest / "binning_comparison/findings.md").write_text("\n\n".join(paragraphs) + "\n")
