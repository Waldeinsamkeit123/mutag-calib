#!/usr/bin/env python
"""Data/MC plots before and after the signal-proxy reweighting, in all the categories.

Input: the output of configs/signal_proxy/fit_templates_HHbbbb_2024_signal_proxy.py.

Three stages are compared side by side, with the nominal tau21 cut applied:
  1) nominal       : nominal MC and data (inputs of the nominal fit);
  2) sigrw         : b+bb MC reweighted to the signal shape in (mSV, tagger score), nominal data
                     (inputs of the alternative fit "sigrw");
  3) sigrw_datarw  : as 2), with data reweighted in mSV to the reweighted MC in the pass+fail region
                     (inputs of the alternative fit "sigrw_datarw").

Plots:
  - mSV (fit variable) in every pass and fail category and in their sum (pass+fail), 3 stages;
  - tagger score (WP bins) in the pass+fail region of each pt bin, 3 stages;
  - the other "_sigrw" 1D variables (no tau21 cut) in every category, stages 1) and 2).

Example:
    python plot_signal_proxy_datamc.py fit_templates_signal_proxy/output_all.coffea -o plots_signal_proxy --year 2024
"""
import os
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mplhep as hep
hep.style.use("CMS")

COM = 13.6  # TeV, Run 3
from coffea.util import load

from mutag_calib.configs.fatjet_base.custom.signal_proxy import SIGRW_SUFFIX, msv_score_histname
from mutag_calib.utils.signal_proxy import classify_samples, sum_histograms, msv_score_arrays, find_axis, TAU21_AXIS_KEY, MSV_AXIS_KEY

FLAVORS = ["light", "c", "b"]
COLORS = {"light": "#e42536", "c": "#f89c20", "b": "#5790fc"}  # CMS red, orange, blue as in plotting_style.yaml
LABELS = {"light": "l", "c": "c", "b": "b"}
STAGE_TITLES = {
    "nominal": "nominal",
    "sigrw": "b+bb MC reweighted to signal",
    "sigrw_datarw": "b+bb MC reweighted to signal,\ndata reweighted to MC (pass+fail)",
}


def add(a, b):
    """Sum of (values, variances) pairs, None-safe."""
    if a is None:
        return b
    if b is None:
        return a
    return a[0] + b[0], a[1] + b[1]


def msv_tau21cut(hvar, samples, year, cats, tau21_cut):
    """1D mSV (in-range bins) with tau21 < tau21_cut, summed over the categories `cats`.
    Returns ((values, variances), edges)."""
    total, edges = None, None
    for cat in cats:
        h = sum_histograms(hvar, samples, year, cat)
        if h is None:
            continue
        i_msv, i_tau = find_axis(h, MSV_AXIS_KEY), find_axis(h, TAU21_AXIS_KEY)
        tau_edges = h.axes[i_tau].edges
        n_tau = int(np.sum(tau_edges[1:] <= tau21_cut + 1e-9))
        val = np.moveaxis(h.values(), (i_msv, i_tau), (0, 1))[:, :n_tau].sum(axis=1)
        var = np.moveaxis(h.variances(), (i_msv, i_tau), (0, 1))[:, :n_tau].sum(axis=1)
        total, edges = add(total, (val, var)), np.asarray(h.axes[i_msv].edges)
    return total, edges


def msv_score(hvar, samples, year, cats, tagger):
    """(mSV + flow, score) arrays with the nominal tau21 cut, summed over `cats`. Returns ((values, variances), score_edges)."""
    total, score_edges = None, None
    for cat in cats:
        h = sum_histograms(hvar, samples, year, cat)
        if h is None:
            continue
        val, var, _, score_edges = msv_score_arrays(h, tagger, tau21_cut=True)
        total = add(total, (val, var))
    return total, score_edges


def hist_1d(hvar, samples, year, cats):
    total, edges = None, None
    for cat in cats:
        h = sum_histograms(hvar, samples, year, cat)
        if h is None:
            continue
        total, edges = add(total, (h.values(), h.variances())), np.asarray(h.axes[0].edges)
    return total, edges


def draw_datamc(ax, rax, edges, mc, data, title, xlabel, xticklabels=None, log=True, year=None):
    """Stack of the MC flavors with data and the data/MC ratio (mplhep CMS style)."""
    centers = 0.5 * (edges[1:] + edges[:-1])
    bottom = np.zeros(len(centers))
    mc_var = np.zeros(len(centers))
    stack, colors, labels = [], [], []
    for flavor in FLAVORS:
        if mc.get(flavor) is None:
            continue
        val = np.clip(mc[flavor][0], 0, None)
        stack.append(val)
        colors.append(COLORS[flavor])
        labels.append(LABELS[flavor])
        bottom = bottom + val
        mc_var = mc_var + mc[flavor][1]
    if stack:
        hep.histplot(stack, bins=edges, stack=True, histtype="fill", color=colors, label=labels, ax=ax)
    mc_err = np.sqrt(mc_var)
    ax.stairs(bottom + mc_err, edges, baseline=bottom - mc_err, fill=True, facecolor="none", edgecolor="gray", hatch="////", lw=0, label="MC stat.")
    if data is not None:
        hep.histplot(data[0], bins=edges, yerr=np.sqrt(data[1]), histtype="errorbar", color="k", markersize=6, label="Data", ax=ax)
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = np.where(bottom > 0, data[0] / bottom, np.nan)
            ratio_err = np.where(bottom > 0, np.sqrt(data[1]) / bottom, np.nan)
            band = np.where(bottom > 0, mc_err / bottom, 0.0)
        hep.histplot(ratio, bins=edges, yerr=np.nan_to_num(ratio_err), histtype="errorbar", color="k", markersize=6, ax=rax)
        rax.stairs(1 + band, edges, baseline=1 - band, fill=True, facecolor="none", edgecolor="gray", hatch="////", lw=0)
        ntot_mc, ntot_data = bottom.sum(), data[0].sum()
        if ntot_mc > 0:
            title += f"\ndata/MC = {ntot_data / ntot_mc:.3f}"
    rax.axhline(1, color="k", lw=1, ls="--")
    rax.set_ylim(0.5, 1.5)
    rax.set_xlim(edges[0], edges[-1])
    rax.set_ylabel("Data / MC")
    rax.set_xlabel(xlabel)
    if xticklabels is not None:
        rax.set_xticks(edges)
        rax.set_xticklabels(xticklabels)
    ax.set_xlabel("")
    ax.set_ylabel("Jets")
    if log:
        ax.set_yscale("log")
        positive = bottom[bottom > 0]
        if positive.size:
            # headroom for the legend
            ax.set_ylim(max(positive.min() * 0.3, 1e-2), bottom.max() * 500)
    hep.cms.label("Preliminary", data=True, year=year, com=COM, ax=ax, fontsize=20)
    ax.legend(title=title, fontsize=17, title_fontsize=17, ncol=2, loc="upper right")


def make_figure(stages, edges, xlabel, suptitle, outfile, xticklabels=None, year=None):
    """stages: {stage: (mc_by_flavor, data)}"""
    n = len(stages)
    fig, axes = plt.subplots(2, n, figsize=(11 * n, 11), sharex="col", gridspec_kw={"height_ratios": [3, 1], "hspace": 0.06}, squeeze=False)
    for i, (stage, (mc, data)) in enumerate(stages.items()):
        draw_datamc(axes[0, i], axes[1, i], edges, mc, data, STAGE_TITLES[stage], xlabel, xticklabels=xticklabels, year=year)
    fig.suptitle(suptitle, fontsize=22, y=0.985)
    fig.subplots_adjust(left=0.07 * 2 / n, right=1 - 0.02 * 2 / n, top=0.9, bottom=0.11, wspace=0.22)
    for ext in ("png", "pdf"):
        fig.savefig(f"{outfile}.{ext}")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input_file", help="Coffea output of configs/signal_proxy/fit_templates_HHbbbb_2024_signal_proxy.py")
    parser.add_argument("-o", "--output-dir", required=True)
    parser.add_argument("--year", default="2024")
    parser.add_argument("--tagger", default="globalParT3_XbbVsQCD")
    parser.add_argument("--variable", default="FatJetGood_logsumcorrSVmass_tau21", help="Fit variable (mSV vs tau21)")
    parser.add_argument("--tau21-cut", type=float, default=0.30)
    parser.add_argument("--category-prefix", default="msd")
    parser.add_argument("-f", "--filter-category", default="", help="Substring that must be contained in the category name")
    parser.add_argument("--extra-variables", nargs="*", default=None,
                        help="1D variables with a '_sigrw' version to plot in stages 1) and 2) (default: all the available ones)")
    args = parser.parse_args()

    output = load(args.input_file)
    variables = output["variables"]
    var_nom, var_rw = args.variable, f"{args.variable}{SIGRW_SUFFIX}"
    if var_rw not in variables:
        raise SystemExit(f"Histogram '{var_rw}' not found: the input has to be produced with the signal-proxy fit templates config.")

    groups = classify_samples(variables[var_nom].keys())
    example = next(iter(variables[var_nom][groups["b"][0]].values()))
    all_cats = list(example.axes["cat"])
    cats = [c for c in all_cats if c.startswith(args.category_prefix) and c.endswith(("-pass", "-fail")) and args.filter_category in c]
    parents = sorted({"-".join(c.split("-")[:-1]) for c in cats})
    print(f"Categories: {len(cats)} pass/fail categories, {len(parents)} parent (pass+fail) categories")

    def mc_msv(variable, cat_list):
        out, edges = {}, None
        for flavor in FLAVORS:
            out[flavor], e = msv_tau21cut(variables[variable], groups[flavor], args.year, cat_list, args.tau21_cut)
            edges = e if e is not None else edges
        return out, edges

    def total_mc(mc):
        tot = None
        for flavor in FLAVORS:
            tot = add(tot, mc[flavor])
        return tot

    # ------------------------------------------------------------------ mSV, 3 stages
    outdir = os.path.join(args.output_dir, args.year, "mSV")
    os.makedirs(outdir, exist_ok=True)
    data_weights = {}
    for parent in parents:
        pass_fail = [f"{parent}-pass", f"{parent}-fail"]
        # Data weights of stage 3: reweighted MC / data in the pass+fail region
        mc_rw_incl, edges = mc_msv(var_rw, pass_fail)
        data_incl, _ = msv_tau21cut(variables[var_nom], groups["data"], args.year, pass_fail, args.tau21_cut)
        with np.errstate(divide="ignore", invalid="ignore"):
            w = np.where(data_incl[0] > 0, total_mc(mc_rw_incl)[0] / data_incl[0], 1.0)
        data_weights[parent] = np.nan_to_num(w, nan=1.0, posinf=1.0, neginf=1.0)

        for label, cat_list in [("pass", pass_fail[:1]), ("fail", pass_fail[1:]), ("passfail", pass_fail)]:
            mc_nom, edges = mc_msv(var_nom, cat_list)
            mc_rw, _ = mc_msv(var_rw, cat_list)
            data, _ = msv_tau21cut(variables[var_nom], groups["data"], args.year, cat_list, args.tau21_cut)
            data_rw = (data[0] * data_weights[parent], data[1] * data_weights[parent] ** 2)
            stages = {"nominal": (mc_nom, data), "sigrw": (mc_rw, data), "sigrw_datarw": (mc_rw, data_rw)}
            make_figure(stages, edges, r"log($\sum m^{corr}_{SV}$)",
                        f"{parent}  [{label}]  $\\tau_{{21}}$ < {args.tau21_cut:.2f}",
                        os.path.join(outdir, f"mSV_{parent}_{label}"), year=args.year)
            # Closure checks of the definitions
            if label == "passfail":
                b_nom, b_rw = mc_nom["b"][0].sum(), mc_rw["b"][0].sum()
                print(f"[{parent}] pass+fail (mSV in range): b nominal = {b_nom:.2f}, b reweighted = {b_rw:.2f} (ratio {b_rw / b_nom if b_nom > 0 else float('nan'):.4f}); "
                      f"data rew. / MC rew. = {data_rw[0].sum() / total_mc(mc_rw)[0].sum():.4f}")
    print(f"mSV plots saved in {outdir}")

    # ------------------------------------------------------------------ tagger score in the pass+fail region, 3 stages
    h3_nom = msv_score_histname(args.tagger, "binA")
    h3_rw = msv_score_histname(args.tagger, "binA", suffix=SIGRW_SUFFIX)
    if h3_nom in variables and h3_rw in variables:
        outdir = os.path.join(args.output_dir, args.year, "score")
        os.makedirs(outdir, exist_ok=True)
        done = set()
        for parent in parents:
            # The pass+fail region does not depend on the WP: one plot per (msd, pt) bin
            ptbin = parent.split(f"_{args.tagger}")[0]
            if ptbin in done:
                continue
            done.add(ptbin)
            pass_fail = [f"{parent}-pass", f"{parent}-fail"]
            # mSV weights for data: 1 in the mSV under/overflow bins, which are not in the fit
            w_full = np.concatenate([[1.0], data_weights[parent], [1.0]])
            stages = {}
            for stage, variable in [("nominal", h3_nom), ("sigrw", h3_rw), ("sigrw_datarw", h3_rw)]:
                mc, score_edges = {}, None
                for flavor in FLAVORS:
                    arr, e = msv_score(variables[variable], groups[flavor], args.year, pass_fail, args.tagger)
                    score_edges = e if e is not None else score_edges
                    mc[flavor] = None if arr is None else (arr[0].sum(axis=0), arr[1].sum(axis=0))
                data2d, _ = msv_score(variables[h3_nom], groups["data"], args.year, pass_fail, args.tagger)
                if stage == "sigrw_datarw":
                    data = ((data2d[0] * w_full[:, None]).sum(axis=0), (data2d[1] * w_full[:, None] ** 2).sum(axis=0))
                else:
                    data = (data2d[0].sum(axis=0), data2d[1].sum(axis=0))
                stages[stage] = (mc, data)
            x = np.arange(len(score_edges), dtype=float)
            make_figure(stages, x, f"{args.tagger} (WP bins)",
                        f"{ptbin}  [pass+fail]  $\\tau_{{21}}$ < {args.tau21_cut:.2f}",
                        os.path.join(outdir, f"score_{ptbin}_passfail"), xticklabels=[f"{e:g}" for e in score_edges], year=args.year)
        print(f"Score plots saved in {outdir}")
    else:
        print(f"[WARN] Histograms {h3_nom} / {h3_rw} not found: skipping the tagger score plots")

    # ------------------------------------------------------------------ other 1D variables, stages 1) and 2), no tau21 cut
    extra = args.extra_variables
    if extra is None:
        extra = [v[: -len(SIGRW_SUFFIX)] for v in variables if v.endswith(SIGRW_SUFFIX) and v[: -len(SIGRW_SUFFIX)] in variables]
    for variable in extra:
        example = next(iter(variables[variable][groups["b"][0]].values()))
        dense = [ax for ax in example.axes if ax.name not in ("cat", "variation")]
        if len(dense) != 1:
            continue  # only 1D variables
        outdir = os.path.join(args.output_dir, args.year, variable)
        os.makedirs(outdir, exist_ok=True)
        regions = []
        for parent in parents:
            pass_fail = [f"{parent}-pass", f"{parent}-fail"]
            regions += [(parent, "pass", pass_fail[:1]), (parent, "fail", pass_fail[1:]), (parent, "passfail", pass_fail)]
        # Common categories (e.g. inclusive), not split in pass/fail
        regions += [(c, "all", [c]) for c in all_cats if not c.startswith(args.category_prefix) and args.filter_category in c]
        for parent, label, cat_list in regions:
            if True:
                stages = {}
                for stage, v in [("nominal", variable), ("sigrw", f"{variable}{SIGRW_SUFFIX}")]:
                    mc, edges = {}, None
                    for flavor in FLAVORS:
                        mc[flavor], e = hist_1d(variables[v], groups[flavor], args.year, cat_list)
                        edges = e if e is not None else edges
                    data, _ = hist_1d(variables[variable], groups["data"], args.year, cat_list)
                    stages[stage] = (mc, data)
                make_figure(stages, edges, dense[0].label or variable,
                            f"{parent}  [{label}]  (no $\\tau_{{21}}$ cut)",
                            os.path.join(outdir, f"{variable}_{parent}_{label}"), year=args.year)
        print(f"{variable} plots saved in {outdir}")


if __name__ == "__main__":
    main()
