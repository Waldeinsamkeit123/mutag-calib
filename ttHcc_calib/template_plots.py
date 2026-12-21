"""Render second-pass control plots and report signed template statistics."""
import csv
from collections import defaultdict
from itertools import product
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mplhep as hep
import numpy as np
from coffea.util import load
from pocket_coffea.parameters.histograms import fatjet_hists

from mutag_calib.utils.signal_proxy import sum_histograms
from ttHcc_calib.plot import FIVE_FLAVOR_COLORS, PROCESSES, draw_flavor_stack, stack_groups
from ttHcc_calib.configs.reweighting import MAP_FIELDS
from ttHcc_calib.processors.templates import QCD, SHAPE_LABELS, check_shape_histograms

REGIONS = ("inclusive", "Rcc", "Rbb", "RF")
TAGGED = REGIONS[1:]
SELECTIONS = ("all_tau", "tau030")
PREFIX, DATA = "FatJetGood_", "DATA_BTagMu"
PROCESS_COLORS = dict(zip(PROCESSES, ("#5975A4", "#E17C05", "#549E8C", "#C85200", "#8064A2")))
THREE_COLORS = {"light": "#bd1f01", "c": "#ffa90e", "b": "#3f90da"}
VIEW_TITLES = {"process": "MC process", "flavor5": "Five truth flavors", "flavor3": "Three truth groups"}
VIEW_DIRS = {"process": "by_process", "flavor5": "by_five_flavor", "flavor3": "by_flavor"}
FLAVOR_VIEWS = ("flavor5", "flavor3")
SCORES = ("Dtqq", "BBvsCC", "D0", "globalParT3_XbbVsQCDTopW")
RATIO_RANGE = (.5, 1.5)
SV = "logsumcorrSVmass"
TEMPLATE = SV + "_tau21"
CLOSURE = MAP_FIELDS
STATUS = ("no_SV", "visible", "underflow", "overflow", "invalid")
REQUIRED = (
    "pt", "eta", "phi", "mass", "msoftdrop", "msoftdrop_raw", "tau21", "ptrel_leadmuon",
    SV, TEMPLATE, *SCORES, "mreg_X2p", "globalParT3_mass", "nSVMatchedToFatJetGood",
    "nMuonGoodMatchedToFatJetGood", "muon_pt", "muon_eta", *CLOSURE,
)


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        for i, row in enumerate(rows):
            if i == 0:
                writer = csv.DictWriter(stream, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)


def nominal_keys(source):
    """Select each exclusive flavor of nominal MC once and include BTagMu data."""
    return [key for key in source if key == DATA or ("__" in key and key.split("__", 1)[0] in PROCESSES)]


def shape_templates(output, shape_output):
    """Require the same MC coverage and all four variations for plotting and fitting."""
    nominal_metadata = output["datasets_metadata"]["by_dataset"]
    nominal_events = {ds: count for ds, count in output["cutflow"]["initial"].items()
                      if nominal_metadata[ds]["isMC"] in (True, "True")}
    shape_events = shape_output["cutflow"]["initial"]
    if nominal_events != shape_events:
        raise ValueError("The JES/JER templates must cover the same nominal MC datasets and event counts")
    shape_source = shape_output["variables"][PREFIX + TEMPLATE]
    check_shape_histograms(shape_source)
    return shape_source


def flavor_of(key):
    return "data" if key == DATA else key.rsplit("_", 1)[-1]


def project(h, category, variation, keep):
    cuts = {"cat": category}
    if "variation" in h.axes.name:
        cuts["variation"] = variation if variation in SHAPE_LABELS or variation in h.axes["variation"] else "nominal"
    if "era" in h.axes.name:
        cuts["era"] = sum
    result = h[cuts]
    return result if keep is None else result.project(*keep)


def grouped(source, category, variation="nominal", keep=None):
    result = {}
    for key in nominal_keys(source):
        if not source[key]:
            continue
        if variation == "nominal":
            h = sum_histograms(source, [key], "2024", category)
            result[key] = h if keep is None else h.project(*keep)
        else:
            # PS variations only exist on the datasets that carry those weights.
            result[key] = sum(project(h, category, variation, keep) for h in source[key].values())
    return result


def as_arrays(h):
    return h.values(), h.variances()


def stack_views(hists):
    by_process, official, flavors = stack_groups([key for key in hists if key != DATA])
    grouping = {
        "process": (by_process, PROCESSES, PROCESS_COLORS),
        "flavor5": (flavors, {}, {**FIVE_FLAVOR_COLORS, "unknown": "#999999"}),
        "flavor3": (official,
                    {"c": "c + cc", "b": "b + bb"}, {**THREE_COLORS, "unknown": "#999999"}),
    }
    return {
        name: [(labels.get(f, f), colors[f], as_arrays(sum(hists[key] for key in keys)))
               for f, keys in groups.items() if keys]
        for name, (groups, labels, colors) in grouping.items()
    }


def make_title(region, selection, detail=""):
    text = region if selection == "all_tau" else region + r" · $\tau_{21}<0.30$"
    return text if not detail else text + " · " + detail


def single_panel(label, title, view):
    fig, (ax, ratio) = plt.subplots(2, 1, figsize=(6.2, 6.2), sharex=True,
                                    gridspec_kw={"height_ratios": [3.2, 1]})
    fig.subplots_adjust(left=.18, right=.965, bottom=.135, top=.845, hspace=.08)
    fig.suptitle(f"CMS Work in progress · 2024 (13.6 TeV) · {label}\n{title}", fontsize=10.5)
    ax.set_title(VIEW_TITLES[view], fontsize=12)
    return fig, ax, ratio


def ratio_limits(ratio, centers, counts, total):
    low, high = RATIO_RANGE
    ratio.axhline(1, color=".55", lw=.8)
    ratio.set(ylabel="Data / MC", ylim=RATIO_RANGE, yticks=(low, 1, high))
    for edge, outside, marker in ((low, counts < low * total, "v"), (high, counts > high * total, "^")):
        mask = (total > 0) & outside
        if mask.any():
            ratio.plot(centers[mask], np.full(mask.sum(), edge), marker, color="black", ms=4, clip_on=False)


class TemplatePlots:
    def __init__(self, folder, label, wp):
        self.folder = folder
        self.label = label
        self.wp = wp
        self.index = []

    def record(self, paths, field, region, selection, modes, scale="", status="written"):
        self.index.extend(dict(variable=field, region=region, tau_selection=selection, grouping=mode,
                               scale=scale, png=paths[0], pdf=paths[1], status=status) for mode in modes)

    def save(self, fig, stem, field, region, selection, modes, scale="linear"):
        path = self.folder / stem
        path.parent.mkdir(parents=True, exist_ok=True)
        paths = [path.with_suffix("." + fmt) for fmt in ("png", "pdf")]
        for target in paths:
            fig.savefig(target, dpi=125 if len(fig.axes) == 2 else 105)
        self.record([str(p.relative_to(self.folder)) for p in paths], field, region, selection, modes, scale)

    def title(self, fig, title):
        fig.suptitle(f"CMS Work in progress · 2024 (13.6 TeV) · {self.label}\n{title}", fontsize=14)

    def controls(self, hists, field, region, selection, stem, title=None, views=tuple(VIEW_TITLES),
                 scales=None, marks=None, xlim=None):
        stacks = stack_views(hists)
        if DATA not in hists or not stacks["flavor5"]:
            self.record(("", ""), field, region, selection, views, status="missing data or MC histogram")
            return
        h = hists[DATA]
        axis = h.axes[0]
        data = as_arrays(h)
        if not (data[1].any() or any(np.any(var) for _, _, (_, var) in stacks["flavor5"])):
            self.record(("", ""), field, region, selection, views, status="zero entries in visible bins")
            return
        if marks is None:
            marks = {"Dtqq": (self.wp["dtqq_wp"],), "BBvsCC": (self.wp["bb_vs_cc_wp"],),
                     "globalParT3_XbbVsQCDTopW": (.369, .9, .99)}.get(field, ())
        if scales is None:
            scales = ("linear", "log") if field in SCORES or field == SV else ("linear",)
        expected = np.sum([pair for _, _, pair in stacks["flavor5"]], axis=0, dtype=float)
        for view in views:
            components = stacks[view]
            # A change in grouping must preserve both the yield and its statistical variance.
            np.testing.assert_allclose(np.sum([pair for _, _, pair in components], axis=0, dtype=float),
                                       expected, rtol=1e-8, atol=1e-8, err_msg=str(stem))
            fig, ax, ratio = single_panel(self.label, title or make_title(region, selection), view)
            total = draw_flavor_stack(ax, ratio, axis.edges, components, data, markersize=3)
            ax.set_ylabel("Probes / bin")
            ax.legend(ncol=2, fontsize=8, loc="upper right", frameon=False)
            ax.set_ylim(top=ax.get_ylim()[1] * 1.18)
            ratio.set(xlabel=axis.label, xlim=xlim or (axis.edges[0], axis.edges[-1]))
            ratio_limits(ratio, axis.centers, data[0], total)
            for x in marks:
                ax.axvline(x, lw=.9, ls=":", color="#754693")
                ratio.axvline(x, lw=.9, ls=":", color="#754693")
            dest = Path(VIEW_DIRS[view]) / stem
            if "linear" in scales:
                self.save(fig, dest, field, region, selection, (view,))
            positive = np.r_[data[0][data[0] > 0], total[total > 0]]
            if "log" in scales and positive.size:
                ax.set(yscale="log", ylim=(positive.min() / 2, positive.max() * 8))
                log_stem = dest.with_name(dest.name + "_log") if "linear" in scales else dest
                self.save(fig, log_stem, field, region, selection, (view,), "log")
            plt.close(fig)

    def heatmap(self, hists, field, region, selection, stem, *, ratio_range=RATIO_RANGE):
        if DATA not in hists or len(hists) < 2:
            self.record(("", ""), field, region, selection, ("heatmap",), status="missing data or MC histogram")
            return
        data = hists[DATA]
        mc = sum(h for key, h in hists.items() if key != DATA)
        d, m = data.values(), mc.values()
        if not (np.any(data.variances()) or np.any(mc.variances())):
            self.record(("", ""), field, region, selection, ("heatmap",), status="zero entries in visible bins")
            return
        ratio = np.divide(d, m, out=np.full_like(m, np.nan), where=m > 0)
        fig, panels = plt.subplots(1, 3, figsize=(13.6, 4.7), sharex=True, sharey=True)
        fig.subplots_adjust(left=.08, right=.97, bottom=.18, top=.82, wspace=.28)
        limits = {"vmin": ratio_range[0], "vmax": ratio_range[1]}
        for ax, title, values, colors, opts in zip(panels, ("Data", "MC", "Data / MC"), (d, m, ratio),
                                                  ("viridis", "viridis", "RdBu_r"),
                                                  ({}, {}, limits)):
            x, y = data.axes
            heat = ax.pcolormesh(x.edges, y.edges, values.T, shading="flat", cmap=colors, rasterized=True, **opts)
            ticks = np.linspace(*RATIO_RANGE, 5) if opts and ratio_range == RATIO_RANGE else None
            fig.colorbar(heat, ax=ax, ticks=ticks)
            ax.set(title=title, xlabel=x.label)
        panels[0].set_ylabel(data.axes[1].label)
        self.title(fig, make_title(region, selection))
        self.save(fig, stem, field, region, selection, ("heatmap",))
        plt.close(fig)

    def systematics(self, source, region, category, selection, variations, sv_axis, map_sources):
        spectra = {v: grouped(source, category, v, (sv_axis,)) for v in ("nominal", *variations)}
        totals = {name: sum(h for k, h in m.items() if k != DATA) for name, m in spectra.items()}
        nominal = totals.pop("nominal")
        fixed = sum(h for k, h in spectra["nominal"].items() if k != DATA and not k.startswith(QCD + "__"))
        for name, alt in map_sources.items():
            qcd = grouped(alt, category, keep=(sv_axis,))
            qcd_hist = sum(h for k, h in qcd.items() if k.startswith(QCD + "__"))
            if qcd_hist:
                totals[name] = qcd_hist + fixed
        if not np.any(nominal.variances()):
            self.record(("", ""), SV, region, selection, ("systematics",), status="zero nominal visible MC entries")
            return []
        families = defaultdict(list)
        for name in totals:
            families[name.removesuffix("Up").removesuffix("Down")].append(name)
        rows = []
        for family, labels in families.items():
            fig, panels = plt.subplots(2, 2, figsize=(10.3, 6.4), sharex=True,
                                       gridspec_kw={"height_ratios": [3.2, 1]})
            fig.subplots_adjust(left=.10, right=.98, bottom=.12, top=.82, hspace=.08, wspace=.30)
            edges = nominal.axes[0].edges
            y, variance = as_arrays(nominal)
            for j, unit in enumerate((False, True)):
                ax, ratio = panels[:, j]
                norm = y.sum() if unit else 1.
                if norm <= 0:
                    ax.text(.5, .5, "Nonpositive nominal yield", ha="center", transform=ax.transAxes)
                    continue
                denom = y / norm
                ax.stairs(denom, edges, color="black", label="Nominal")
                err = np.sqrt(variance) / norm
                ax.stairs(denom + err, edges, baseline=denom - err, color=".7", alpha=.4, fill=True,
                          label="Nominal MC stat.")
                for name, color in zip(sorted(labels), ("#bc3c29", "#3973ac")):
                    yvar, vv = as_arrays(totals[name])
                    if not unit:
                        rows.append(dict(region=region, tau_selection=selection, variation=name,
                                         nominal_visible_sumw=y.sum(), variation_visible_sumw=yvar.sum(),
                                         nominal_visible_sumw2=variance.sum(), variation_visible_sumw2=vv.sum()))
                    norm_var = yvar.sum() if unit else 1.
                    if norm_var <= 0:
                        continue
                    shape = yvar / norm_var
                    ax.stairs(shape, edges, color=color, label=name)
                    quot = np.divide(shape, denom, out=np.full_like(denom, np.nan), where=denom > 0)
                    ratio.stairs(quot, edges, color=color)
                ax.set(title="Unit-area shape" if unit else "Absolute yield", ylabel="Probes / bin")
                ax.legend(fontsize=8)
                ratio.axhline(1, color=".55", lw=.8)
                ratio.set(xlabel=nominal.axes[0].label, ylabel="Variation / nominal")
            detail = "QCD map stat (coherent diagnostic)" if family == "qcd_stat" else family
            self.title(fig, make_title(region, selection, detail))
            stem = Path(region, selection, "systematics", family)
            self.save(fig, stem, SV, region, selection, ("systematics",))
            plt.close(fig)
        return rows


def formatted_bin(edges, i):
    low, high = edges[i:i + 2]
    return f"{low:g}_{high:g}"


def moment_rows(variables):
    """Stream occupied cells, including raw counts for object variations."""
    stats, counts = (variables[PREFIX + n] for n in ("probe_stats", "probe_count"))
    axes = ("pos", "template_pt", "msoftdrop_slice", "sv_status", "pt_tail")
    variations = sorted({v for key in nominal_keys(stats) for h in stats[key].values()
                         if "variation" in h.axes.name for v in h.axes["variation"]})
    for key in nominal_keys(stats):
        sample = key.split("__", 1)[0]
        for ds, h in stats[key].items():
            raw = counts[key][ds]
            pt_bins, msd_bins = ([formatted_bin(h.axes[name].edges, i) for i in range(h.axes[name].size)]
                                 for name in ("template_pt", "msoftdrop_slice"))
            for region, sel in product((*REGIONS, "invalid"), SELECTIONS):
                category = region if sel == "all_tau" else region + "_tau030"
                nominal_count = project(raw, category, "nominal", axes).values()
                for variation in (("nominal",) if key == DATA else variations):
                    v, v2 = as_arrays(project(h, category, variation, axes))
                    shape = variation in SHAPE_LABELS
                    has_count = not shape or ("variation" in raw.axes.name and variation in raw.axes["variation"])
                    n = nominal_count
                    if shape:
                        n = project(raw, category, variation, axes).values() if has_count else np.zeros(v.shape)
                    affected = variation != "nominal" and variation in h.axes["variation"]
                    for pos, pt, msd, status, tail in np.argwhere((v2 > 0) | (n > 0)):
                        i = (pos, pt, msd, status, tail)
                        yield dict(sample=sample, dataset=ds, flavor=flavor_of(key), region=region,
                                   tau_selection=sel, variation=variation, variation_stored=affected, position=pos,
                                   pt=pt_bins[pt], msoftdrop=msd_bins[msd], sv_status=STATUS[status], pt_ge_2500=tail,
                                   count=int(n[i]) if has_count else "", sumw=v[i], sumw2=v2[i],
                                   Neff=v[i]**2 / v2[i] if v2[i] > 0 else 0.)


def efficiency_rows(efficiencies):
    for key in sorted({k[:-1] for k in efficiencies}, key=lambda k: (*k[:5], str(k[5]), k[6])):
        sample, flavor, tau, variation, ds, pos, pt = key
        n_den, den, _, missing = sum(efficiencies[(*key, r)] for r in TAGGED)
        for region in (*TAGGED, "cc_fail", "invalid"):
            n, w, v, unknown = (efficiencies[(*key, "Rbb")] + efficiencies[(*key, "RF")] if region == "cc_fail"
                       else efficiencies[(*key, region)])
            yield dict(sample=sample, dataset=ds, flavor=flavor, tau_selection=tau, variation=variation,
                       position=pos, pt=pt, region=region, count=int(n) if not unknown else "", sumw=w, sumw2=v, Neff=w*w/v if v > 0 else 0.,
                       raw_efficiency=n/n_den if n_den and region != "invalid" and not (missing or unknown) else "",
                       efficiency=w/den if den and region != "invalid" else "")


def summarize(variables, folder):
    moments = defaultdict(lambda: np.zeros(3))
    efficiencies = defaultdict(lambda: np.zeros(4))

    def collect():
        for r in moment_rows(variables):
            m = np.array([r["count"] or 0, r["sumw"], r["sumw2"], r["count"] == ""])
            key = (r["sample"], r["flavor"], r["tau_selection"], r["variation"])
            groups = (key,) if key[0] == DATA else (key, ("total_MC", *key[1:]), ("total_MC", "all", *key[2:]))
            for group in groups:
                moments[(*group, r["region"], r["sv_status"])] += m[:3]
            scopes = [(*group, "all") for group in groups] + [(*key, r["dataset"])]
            for group in scopes:
                for pos, pt in product((r["position"], "both"), (r["pt"], "integrated")):
                    efficiencies[(*group, pos, pt, r["region"])] += m
            yield r

    write_csv(folder / "probe_moments.csv", collect())
    write_csv(folder / "region_efficiencies.csv", efficiency_rows(efficiencies))
    sv_rows = []
    for keys, (n, w, v) in sorted(moments.items()):
        sample, flavor, tau, variation, region, status = keys
        sv_rows.append(dict(sample=sample, flavor=flavor, tau_selection=tau, variation=variation,
                            region=region, sv_status=status, count=int(n) if variation == "nominal" else "",
                            sumw=w, sumw2=v, Neff=w*w / v if v > 0 else 0.))
    write_csv(folder / "sv_status.csv", sv_rows)
    report = ["# 第二遍模板 · SV 与区域统计", "",
              "区域效率分母为 Rcc、Rbb、RF 的总和。积分区与互斥 pT 子区是同一数据的不同投影。",
              "数据点与 MC 误差带使用固定权重下保存的统计方差。SV 状态表列出 no-SV、有限值上下溢和非法值。图中只显示可见区间。",
              "", "| 样本 | 区域 | 选择 | Probe 数 | Σw | Σw² | 加权 no-SV 比例 |",
              "|---|---|---|---:|---:|---:|---:|"]
    for sample, sel, region in product((DATA, "total_MC"), SELECTIONS, (*REGIONS, "invalid")):
        flavor = "data" if sample == DATA else "all"
        n, w, v = sum(moments[(sample, flavor, sel, "nominal", region, sv)] for sv in STATUS)
        no_sv = moments[(sample, flavor, sel, "nominal", region, "no_SV")][1]
        fraction = f"{no_sv/w:.3%}" if w else "—"
        report.append(f"| {sample} | {region} | {sel} | {n:,.0f} | {w:.6g} | {v:.6g} | {fraction} |")
    report += ["", "- probe_moments.csv 按 dataset、truth、位置、pT、soft-drop 质量区间、高 pT 尾区和 SV 状态保存统计。",
               "- region_efficiencies.csv 保存五种 truth 和派生的 cc fail。",
               "- systematic_yields.csv 保存可用变化在 SV 可见区间的产额。单位面积只用于形状比较。",
               "- qcd_statUp/Down 同时移动所有 map 格，仅用于诊断。独立格和相邻合并组的相关性由冻结的 merged_groups.csv 提供。",
               "- plots_index.csv 列出图像文件和缺少可见区间统计的切片。"]
    (folder / "template_statistics.md").write_text("\n".join(report) + "\n")


def plot_style():
    plt.style.use(hep.style.CMS)
    plt.rcParams.update({"font.size": 11, "axes.labelsize": 12, "axes.titlesize": 12,
                         "xtick.labelsize": 10, "ytick.labelsize": 10})


def run(path, folder, label, shapes=None, *, flavors_only=False):
    from ttHcc_calib.configs.reweighting import cfg

    output = load(str(path))
    variables = output["variables"]
    folder.mkdir(parents=True, exist_ok=True)
    plotter = TemplatePlots(folder, label, cfg.parameters.ttHcc)
    plot_style()
    if not flavors_only:
        summarize(variables, folder)
    histograms = {name.removeprefix(PREFIX): source for name, source in variables.items() if name.startswith(PREFIX)}
    template = histograms[TEMPLATE]
    example = next(h for datasets in template.values() for h in datasets.values())
    sv_axis = next(name for name in example.axes.name if name.endswith(SV))
    tau_axis = next(name for name in example.axes.name if name.endswith("tau21"))
    sv_tau = (sv_axis, tau_axis)
    variations = sorted({v for key in nominal_keys(template) for h in template[key].values()
                         if "variation" in h.axes.name for v in h.axes["variation"] if v != "nominal"})
    upstream = {v.removeprefix(PREFIX) for v in fatjet_hists(coll="FatJetGood")}
    upstream.update(("msoftdrop", "msoftdrop_raw", "tau21", "ptrel_leadmuon", SV, TEMPLATE,
                     "globalParT3_XbbVsQCDTopW", "globalParT3_mass"))
    inventory = []
    for field in sorted(set(REQUIRED) | set(histograms) | upstream):
        source = histograms.get(field, {})
        h = next((h for samples in source.values() for h in samples.values()), None)
        axes = [] if h is None else [a.name for a in h.axes if a.name not in ("cat", "variation", "era")]
        inventory.append(dict(variable=field, official_second_pass=field in upstream,
                              present=h is not None, axes=" × ".join(axes),
                              status="available" if h is not None else "no booked histogram in the supplied coffea"))
    if not flavors_only:
        write_csv(folder / "observables.csv", inventory)
    map_sources = {field.removeprefix(TEMPLATE + "_"): source for field, source in histograms.items()
                   if field.startswith(TEMPLATE + "_qcd_")}

    if shapes and not flavors_only:
        shape_output = load(str(shapes))
        shape_source = shape_templates(output, shape_output)
        shape_variations = SHAPE_LABELS
        shape_statistics = folder / "shape_statistics"
        shape_statistics.mkdir(exist_ok=True)
        summarize(shape_output["variables"], shape_statistics)

    views = FLAVOR_VIEWS if flavors_only else tuple(VIEW_TITLES)
    syst_rows = []
    for region, sel in product(REGIONS, SELECTIONS):
        category = region if sel == "all_tau" else region + "_tau030"
        stem = Path(region, sel)
        for field, source in histograms.items():
            if field in (TEMPLATE, "probe_count", "probe_stats", *CLOSURE) or field.startswith(TEMPLATE + "_"):
                continue
            plotter.controls(grouped(source, category), field, region, sel, stem / field, views=views)
        # The nine pT/position slices below share this inclusive set of dataset sums.
        sv_hists = grouped(template, category)
        if not flavors_only:
            plotter.heatmap({k: h.project(*sv_tau) for k, h in sv_hists.items()}, TEMPLATE, region, sel, stem / TEMPLATE)
        if region not in TAGGED:
            continue
        if not flavors_only and (variations or map_sources):
            syst_rows.extend(plotter.systematics(template, region, category, sel, variations, sv_axis, map_sources))
        if shapes and not flavors_only:
            syst_rows.extend(plotter.systematics(shape_source, region, category, sel, shape_variations, sv_axis, {}))
        for i, pos in product(range(example.axes["template_pt"].size), ("both", 0, 1)):
            pt_name = formatted_bin(example.axes["template_pt"].edges, i)
            lo, hi = example.axes["template_pt"].edges[i:i + 2]
            pt_label = ("$p_T$ ≥ " + f"{lo:g}" if np.isinf(hi) else f"{lo:g}–{hi:g}") + " GeV"
            position = "both" if pos == "both" else ("leading", "subleading")[pos]
            cuts = {"template_pt": i, "pos": sum if pos == "both" else pos}
            sliced = {key: h[cuts].project(sv_axis) for key, h in sv_hists.items()}
            plotter.controls(sliced, SV, region, sel,
                             stem / "SV_by_pt_and_pos" / f"{pt_name}_{position}",
                             title=make_title(region, sel, pt_label + " · " + position), views=FLAVOR_VIEWS)
        print(f"Plots: {region} {sel}", flush=True)
    for field in (() if flavors_only else CLOSURE):
        raw = grouped(histograms[field], "inclusive")
        ref = next(iter(raw.values()))
        names = ("pt", "eta") if field == "pt_eta" else ("pt", "eta", "tau21")
        coords = tuple(next(a.name for a in ref.axes if a.name.endswith(f"_{n}") or a.name == n) for n in names)
        for dims in ((0, 1),) if len(coords) == 2 else ((0, 1), (0, 2), (1, 2)):
            keep = tuple(coords[i] for i in dims)
            stem = Path("inclusive", "all_tau", "map_closure", field + "_" + "_".join(map(str, dims)))
            plotter.heatmap({k: h.project(*keep) for k, h in raw.items()}, field, "inclusive", "all_tau", stem)
    if syst_rows:
        write_csv(folder / "systematic_yields.csv", syst_rows)
    write_csv(folder / ("flavor_index.csv" if flavors_only else "plots_index.csv"), plotter.index)
    print(folder, flush=True)
