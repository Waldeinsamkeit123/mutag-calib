#!/usr/bin/env python
"""Shape comparison of the HH->4b signal and of the b+bb MC proxy, in all the categories.

Input: the output of configs/signal_proxy/fit_templates_HHbbbb_2024_signal_proxy.py.

The plots are produced with the `Shape` class of pocket_coffea.utils.plot_utils (`plot_comparison`):
the two shapes are normalised to unit area and the proxy / signal ratio is shown in the lower panel.
On top of the categories stored in the output, the pass+fail region of each (msd, pt) bin ("<bin>-passfail"),
which does not depend on the WP, is plotted.

Example:
    python plot_signal_proxy_shape_comparison.py fit_templates_signal_proxy/output_all.coffea -o plots_shape_comparison --year 2024
"""
import os
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import hist
import mplhep as hep
hep.style.use("CMS")
from omegaconf import OmegaConf
from coffea.util import load

from pocket_coffea.parameters.defaults import get_default_parameters
from pocket_coffea.utils.plot_utils import Shape

from mutag_calib.utils.signal_proxy import classify_samples

COM = 13.6  # TeV, Run 3
SIGNAL, PROXY = "signal", "proxy"
STYLE = {
    "labels_mc": {SIGNAL: r"HH$\rightarrow$4b signal", PROXY: "Proxy: b+bb MC"},
    "colors_mc": {SIGNAL: "#e42536", PROXY: "#5790fc"},  # CMS red and blue
    "order_mc": [SIGNAL, PROXY],
    "compare": {"ref": SIGNAL},
    "opts_mc": {"linewidth": 2},
}


def with_passfail(h, parents):
    """Copy of the nominal histogram `h` with the additional categories '<bin>-passfail' (pass + fail).
    parents: {bin: parent category, to which '-pass' and '-fail' are appended}"""
    names = [ax.name for ax in h.axes]
    if "variation" in names:
        h = h[{"variation": "nominal"}]
    assert h.axes[0].name == "cat", f"Unexpected axes: {names}"
    cats = list(h.axes["cat"])
    new_cats = cats + [f"{p}-passfail" for p in parents]
    # The MC histograms need a "variation" axis in plot_utils
    hnew = hist.Hist(
        hist.axis.StrCategory(new_cats, name="cat", label="Category"),
        hist.axis.StrCategory(["nominal"], name="variation", label="Variation"),
        *h.axes[1:], storage=hist.storage.Weight(),
    )
    old, new = h.view(flow=True), hnew.view(flow=True)
    for field in ("value", "variance"):
        for i, cat in enumerate(new_cats):
            if cat in cats:
                new[field][i, 0] = old[field][cats.index(cat)]
            else:
                parent = parents[cat[: -len("-passfail")]]
                new[field][i, 0] = old[field][cats.index(f"{parent}-pass")] + old[field][cats.index(f"{parent}-fail")]
    return hnew


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input_file", help="Coffea output of configs/signal_proxy/fit_templates_HHbbbb_2024_signal_proxy.py")
    parser.add_argument("-o", "--output-dir", required=True)
    parser.add_argument("--year", default="2024")
    parser.add_argument("--variables", nargs="+", default=["FatJetGood_ptrel_leadmuon"], help="1D variables to plot")
    parser.add_argument("--proxy-samples", nargs="*", default=None,
                        help="(Sub)samples summed in the proxy (default: all the b and bb MC subsamples, as in the datacards)")
    parser.add_argument("--tagger", default="globalParT3_XbbVsQCD")
    parser.add_argument("--category-prefix", default="msd")
    parser.add_argument("-f", "--filter-category", default="", help="Substring that must be contained in the category name")
    parser.add_argument("--ratio-ylim", nargs=2, type=float, default=[0.0, 2.0])
    parser.add_argument("--index-file", default=None, help="index.php to copy in the output folders")
    args = parser.parse_args()

    output = load(args.input_file)
    metadata = output["datasets_metadata"]["by_dataset"]
    style_cfg = OmegaConf.merge(get_default_parameters()["plotting_style"], OmegaConf.create(STYLE))

    for variable in args.variables:
        hvar = output["variables"][variable]
        groups = classify_samples(hvar.keys())
        proxy_samples = args.proxy_samples if args.proxy_samples else groups["b"]
        print(f"[{variable}] signal: {groups['signal']}\n[{variable}] proxy: {proxy_samples}")
        style_cfg["samples_groups"] = {SIGNAL: list(groups["signal"]), PROXY: list(proxy_samples)}

        example = next(iter(hvar[groups["signal"][0]].values()))
        cats = list(example.axes["cat"])
        # The pass+fail region does not depend on the WP: one parent category per (msd, pt) bin
        parents = {}
        for c in sorted(cats):
            if c.startswith(args.category_prefix) and c.endswith("-pass") and c.replace("-pass", "-fail") in cats:
                parents.setdefault(c.split(f"_{args.tagger}")[0], c[: -len("-pass")])

        outdir = os.path.join(args.output_dir, args.year, variable)
        os.makedirs(outdir, exist_ok=True)
        for log_y in (False, True):
            # A new dictionary for each Shape object, since the samples are grouped in place
            h_dict = {
                s: {d: with_passfail(h, parents) for d, h in hvar[s].items() if metadata[d]["year"] == args.year}
                for s in groups["signal"] + list(proxy_samples)
            }
            shape = Shape(h_dict, metadata, f"{variable}_{args.year}", outdir, style_cfg,
                          density=True, log_y=log_y, toplabel=f"{args.year} ({COM} TeV)", year=args.year, verbose=0)
            edges = np.array(shape.style.opts_axes["xedges"])
            for cat in shape.categories:
                if args.filter_category not in cat or shape._is_empty(cat):
                    continue
                shape.define_figure(ratio=True)
                shape.plot_comparison(cat, ratio=True)
                # Unit-area shapes (same normalisation as in the ratio panel) for the y range and the summary
                dens = {}
                for h in shape._get_stacks(cat)["mc_nominal"]:
                    val = shape._merge_flow_bins(h.values(flow=shape.style.flow))
                    dens[h.name] = val / (val.sum() * np.diff(edges))
                if log_y:
                    positive = np.concatenate([d[d > 0] for d in dens.values()])
                    shape.ax.set_ylim(positive.min() * 0.5, positive.max() * 50)
                else:
                    shape.ax.set_ylim(0, 1.5 * max(d.max() for d in dens.values()))
                shape.ax.set_ylabel("Normalized to unit area", fontsize=shape.style.fontsize)
                shape.rax.set_ylabel("Proxy / Signal", fontsize=shape.style.fontsize)
                shape.rax.yaxis.set_label_coords(-0.075, 0.5)
                shape.rax.set_ylim(*args.ratio_ylim)
                for t in list(shape.rax.texts):
                    t.remove()  # "Ref = ..." label, redundant with the y label
                centers = 0.5 * (edges[1:] + edges[:-1])
                means = {k: np.sum(d * np.diff(edges) * centers) for k, d in dens.items()}
                shape.ax.text(0.04, 0.80, cat.replace("_globalParT3", "\nglobalParT3"), fontsize=0.7 * shape.style.fontsize,
                              transform=shape.ax.transAxes, va="top")
                shape.ax.text(0.96, 0.78, "\n".join(f"mean ({shape.style.labels_mc[k].split(':')[0].split()[0]}) = {m:.2f} GeV" for k, m in means.items()),
                              fontsize=0.7 * shape.style.fontsize, transform=shape.ax.transAxes, va="top", ha="right")
                prefix = "logy_" if log_y else ""
                for ext in ("png", "pdf"):
                    shape.fig.savefig(os.path.join(outdir, f"{prefix}{variable}_{cat}.{ext}"), dpi=150, bbox_inches="tight")
                plt.close(shape.fig)
                if not log_y:
                    print(f"[{cat}] yields: " + ", ".join(f"{k} = {shape.nevents[k]:.1f}" for k in dens)
                          + "; mean: " + ", ".join(f"{k} = {m:.2f}" for k, m in means.items()))
        print(f"{variable} plots saved in {outdir}")

    if args.index_file:
        for root, _, _ in os.walk(args.output_dir):
            os.system(f"cp {args.index_file} {root}")


if __name__ == "__main__":
    main()
