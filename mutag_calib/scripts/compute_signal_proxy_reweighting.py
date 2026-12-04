#!/usr/bin/env python
"""Derive the signal-proxy reweighting map in (mSV, tagger score).

For each pt bin (category) the map is

    w(mSV, score) = [ S(mSV, score) / sum(S) ] / [ P(mSV, score) / sum(P) ]

where
  S = signal jets (output of configs/signal_proxy/signal_target_HHbbbb_2024.py), by default without tau21 cut;
  P = b+bb jets of all the MC samples, mu-tagged, after the 3D (pt, eta, tau21) reweighting and with
      tau21 < nominal cut (output of configs/signal_proxy/proxy_2d_HHbbbb_2024.py).

Both distributions are normalized, hence the map only corrects the shape: the total number of b+bb jets
in the pass+fail region is conserved. The jets without SV (mSV underflow) are a bin of the map.

The output is a correctionlib file with inputs (pt, mSV, score), to be referenced in
configs/params/signal_proxy_reweighting_HHbbbb.yaml.

Example:
    python compute_signal_proxy_reweighting.py --proxy proxy_2d/output_all.coffea --signal signal_target/output_all.coffea \
        -o signal_proxy_reweighting --binning binA --year 2024
"""
import os
import json
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mplhep as hep
hep.style.use("CMS")

COM = 13.6  # TeV, Run 3


def cms_label(ax, year=None):
    hep.cms.label("Preliminary", data=False, year=year, com=COM, ax=ax, fontsize=20)
import correctionlib
import correctionlib.schemav2 as cs
from coffea.util import load

from mutag_calib.configs.fatjet_base.custom.signal_proxy import SIGNAL_PROXY_MSV_SENTINEL, MSV_FIELD, msv_score_histname
from mutag_calib.utils.signal_proxy import (
    classify_samples, parse_pt_bin, sum_histograms, msv_score_arrays, rebin_msv, rebin_score,
    signal_proxy_weights,
)


def load_arrays(hvar, samples, year, cat, tagger, tau21_cut, rebin_msv_factor, score_edges):
    h = sum_histograms(hvar, samples, year, cat)
    if h is None:
        raise RuntimeError(f"No histogram found for samples {samples} in category {cat} ({year})")
    val, var, msv_edges, sc_edges = msv_score_arrays(h, tagger, tau21_cut=tau21_cut)
    val, _ = rebin_msv(val, msv_edges, rebin_msv_factor)
    var, msv_edges = rebin_msv(var, msv_edges, rebin_msv_factor)
    val, _ = rebin_score(val, sc_edges, score_edges)
    var, sc_edges = rebin_score(var, sc_edges, score_edges)
    return val, var, msv_edges, sc_edges


def plot_map(arr, msv_edges, score_edges, title, outfile, zlabel, log=False, vmin=None, vmax=None, cmap="viridis", year=None):
    """2D plot with one equal-width cell per score bin. The first/last mSV columns are the under/overflow."""
    width = msv_edges[1] - msv_edges[0]
    x_edges = np.concatenate([[msv_edges[0] - width], msv_edges, [msv_edges[-1] + width]])
    y_edges = np.arange(len(score_edges))
    fig, ax = plt.subplots(figsize=(16, 10))
    data = np.ma.masked_invalid(arr.T)
    norm = None
    if log:
        positive = data[data > 0]
        if positive.count() > 0:
            norm = matplotlib.colors.LogNorm(vmin=vmin or positive.min(), vmax=vmax or positive.max())
            vmin = vmax = None
            data = np.ma.masked_less_equal(data, 0)
    mesh = ax.pcolormesh(x_edges, y_edges, data, norm=norm, vmin=vmin, vmax=vmax, cmap=cmap)
    fig.colorbar(mesh, ax=ax, label=zlabel)
    ax.set_yticks(y_edges)
    ax.set_yticklabels([f"{e:g}" for e in score_edges], fontsize=10 if len(score_edges) > 25 else 20)
    ax.minorticks_off()
    if len(score_edges) > 40:
        for i, label in enumerate(ax.get_yticklabels()):
            label.set_visible(i % 10 == 0)
    ax.axvline(msv_edges[0], color="k", ls="--", lw=0.8)
    ax.axvline(msv_edges[-1], color="k", ls="--", lw=0.8)
    ax.set_xlabel(r"log($\sum m^{corr}_{SV}$)   [first/last column: no SV / above range]")
    ax.set_ylabel("tagger score (bin edges)")
    cms_label(ax, year)
    fig.suptitle(title, fontsize=20, y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    fig.savefig(outfile)
    plt.close(fig)


def plot_closure(sig, proxy, w, msv_edges, score_edges, title, outfile, year=None):
    """Normalized 1D projections of signal, proxy and reweighted proxy."""
    sig, proxy = np.clip(sig, 0, None), np.clip(proxy, 0, None)
    rew = proxy * w
    fig, axes = plt.subplots(2, 2, figsize=(22, 11), sharex="col", gridspec_kw={"height_ratios": [3, 1], "hspace": 0.06})
    width = msv_edges[1] - msv_edges[0]
    x_msv = np.concatenate([[msv_edges[0] - width], msv_edges, [msv_edges[-1] + width]])
    x_score = np.arange(len(score_edges))
    for col, (axis, edges, xlabel) in enumerate([
        (1, x_msv, r"log($\sum m^{corr}_{SV}$)  [first/last bin: under/overflow]"),
        (0, x_score, "tagger score bin"),
    ]):
        ax, rax = axes[0, col], axes[1, col]
        projections = {
            "signal": (sig.sum(axis=axis) / sig.sum(), "k"),
            "proxy b+bb": (proxy.sum(axis=axis) / proxy.sum(), "tab:blue"),
            "proxy b+bb reweighted": (rew.sum(axis=axis) / rew.sum(), "tab:red"),
        }
        for label, (y, color) in projections.items():
            hep.histplot(y, bins=edges, histtype="step", label=label, color=color, lw=2, ls="--" if "reweighted" in label else "-", ax=ax)
        ax.set_ylabel("Normalized")
        ax.set_yscale("log")
        ax.set_xlabel("")
        ax.legend(fontsize=18)
        cms_label(ax, year)
        ref = projections["signal"][0]
        for label, (y, color) in projections.items():
            if label == "signal":
                continue
            with np.errstate(divide="ignore", invalid="ignore"):
                hep.histplot(np.where(ref > 0, y / ref, np.nan), bins=edges, histtype="step", color=color, lw=2, ax=rax)
        rax.axhline(1, color="k", lw=1, ls="--")
        rax.set_ylim(0, 2)
        rax.set_ylabel("/ signal")
        rax.set_xlabel(xlabel)
        if col == 1:
            rax.set_xticks(x_score)
            rax.set_xticklabels([f"{e:g}" for e in score_edges], rotation=90, fontsize=10 if len(score_edges) > 25 else 20)
            rax.minorticks_off()
            if len(score_edges) > 40:
                for i, tick in enumerate(rax.get_xticklabels()):
                    tick.set_visible(i % 10 == 0)
    fig.suptitle(title, fontsize=20, y=0.985)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.9, bottom=0.14, wspace=0.2)
    fig.savefig(outfile)
    plt.close(fig)


def plot_weight_spectrum(w, proxy, title, outfile, max_weight, year=None):
    proxy = np.clip(proxy, 0, None)
    fig, ax = plt.subplots(figsize=(10, 10))
    bins = np.linspace(0, max(max_weight, float(w.max())) * 1.05, 60)
    h_bins, _ = np.histogram(w.ravel(), bins=bins, density=True)
    h_yield, _ = np.histogram(w.ravel(), bins=bins, weights=proxy.ravel(), density=True)
    hep.histplot([h_bins, h_yield], bins=bins, histtype="step", lw=2, label=["bins of the map", "weighted by the proxy yield"], ax=ax)
    ax.set_xlabel("Weight")
    ax.set_ylabel("a.u.")
    ax.set_yscale("log")
    ax.legend(title=title, fontsize=18, title_fontsize=16)
    cms_label(ax, year)
    fig.tight_layout()
    fig.savefig(outfile)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--proxy", required=True, help="Coffea output of configs/signal_proxy/proxy_2d_HHbbbb_2024.py")
    parser.add_argument("--signal", required=True, help="Coffea output of configs/signal_proxy/signal_target_HHbbbb_2024.py")
    parser.add_argument("-o", "--output", required=True, help="Output directory")
    parser.add_argument("--year", default="2024", help="Data-taking year (default: 2024)")
    parser.add_argument("--tagger", default="globalParT3_XbbVsQCD")
    parser.add_argument("--binning", default="binA", help="Binning version of the saved histograms: fine, binA, binB, binC (default: binA)")
    parser.add_argument("--histname", default=None, help="Explicit histogram name (overrides --binning)")
    parser.add_argument("--rebin-msv", type=int, default=1, help="Merge N consecutive mSV bins of the chosen histogram")
    parser.add_argument("--score-edges", type=float, nargs="+", default=None,
                        help="Rebin the score axis to these edges (subset of the edges of the chosen histogram)")
    parser.add_argument("--category-prefix", default="msd", help="Prefix of the pt-bin categories (default: msd)")
    parser.add_argument("--signal-sample", default=None, help="Substring selecting the signal sample (default: all the HH samples)")
    parser.add_argument("--signal-tau21-cut", action="store_true",
                        help="Apply the nominal tau21 cut also to the signal target (default: no tau21 cut on the signal)")
    parser.add_argument("--max-weight", type=float, default=10.0, help="Maximum weight (default: 10)")
    parser.add_argument("--max-relerr", type=float, default=0.5,
                        help="Proxy bins with a larger relative stat. uncertainty use the 1D score weight (default: 0.5)")
    parser.add_argument("--label", default=None, help="Label of the output files (default: derived from the binning)")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite the output file")
    args = parser.parse_args()

    histname = args.histname or msv_score_histname(args.tagger, args.binning)
    label = args.label or (args.binning if args.histname is None else args.histname)
    if args.rebin_msv != 1:
        label += f"_msvx{args.rebin_msv}"
    if args.score_edges is not None:
        label += f"_score{len(args.score_edges) - 1}bins"

    os.makedirs(args.output, exist_ok=True)
    outfile = os.path.join(args.output, f"signal_proxy_GluGluHHto4B_{args.year}_{label}_reweighting.json")
    if os.path.exists(outfile) and not args.overwrite:
        raise SystemExit(f"Output file {outfile} already exists: run with --overwrite to replace it.")

    print(f"Loading proxy output {args.proxy}")
    h_proxy = load(args.proxy)["variables"][histname]
    print(f"Loading signal output {args.signal}")
    h_signal = load(args.signal)["variables"][histname]

    proxy_samples = classify_samples(h_proxy.keys())["b"]
    signal_samples = classify_samples(h_signal.keys())["signal"]
    if args.signal_sample:
        signal_samples = [s for s in signal_samples if args.signal_sample in s]
    if not proxy_samples or not signal_samples:
        raise SystemExit(f"No proxy b+bb samples ({proxy_samples}) or signal samples ({signal_samples}) found")
    print(f"Proxy (b+bb) samples: {proxy_samples}")
    print(f"Signal samples: {signal_samples}")

    # pt-bin categories, ordered in pt
    example = h_proxy[proxy_samples[0]]
    categories = [c for c in list(next(iter(example.values())).axes["cat"]) if c.startswith(args.category_prefix) and parse_pt_bin(c)]
    categories = sorted(categories, key=lambda c: parse_pt_bin(c)[0])
    msd_tags = {c.split("_Pt-")[0] for c in categories}
    if len(msd_tags) != 1:
        raise SystemExit(f"The map supports a single msoftdrop bin, found: {sorted(msd_tags)}")
    pt_bins = [parse_pt_bin(c) for c in categories]
    for (_, hi), (lo, _) in zip(pt_bins[:-1], pt_bins[1:]):
        if not np.isclose(hi, lo):
            raise SystemExit(f"The pt bins are not contiguous: {pt_bins}")
    pt_edges = [pt_bins[0][0]] + [hi for _, hi in pt_bins]
    print(f"Categories: {categories}\npt edges: {pt_edges}")

    weights, summary = [], {}
    for cat in categories:
        sig, sig_var, msv_edges, score_edges = load_arrays(h_signal, signal_samples, args.year, cat, args.tagger,
                                                           args.signal_tau21_cut, args.rebin_msv, args.score_edges)
        proxy, proxy_var, _, _ = load_arrays(h_proxy, proxy_samples, args.year, cat, args.tagger,
                                             True, args.rebin_msv, args.score_edges)
        w, info = signal_proxy_weights(sig, sig_var, proxy, proxy_var, max_weight=args.max_weight, max_relerr=args.max_relerr)
        weights.append(w)
        summary[cat] = info
        print(f"\n[{cat}]")
        for k, v in info.items():
            print(f"  {k:36s}: {v:.6g}")
        assert np.isclose(info["proxy_integral"], info["proxy_integral_reweighted"], rtol=1e-9), "Normalisation not conserved"

        # Diagnostic plots
        tag = f"{label}_{cat}"
        sig_c, proxy_c = np.clip(sig, 0, None), np.clip(proxy, 0, None)
        plot_map(sig_c / sig_c.sum(), msv_edges, score_edges, f"Signal (normalized) - {cat}",
                 os.path.join(args.output, f"signal_{tag}.png"), "fraction of jets", log=True, year=args.year)
        plot_map(proxy_c / proxy_c.sum(), msv_edges, score_edges, f"Proxy b+bb (normalized) - {cat}",
                 os.path.join(args.output, f"proxy_{tag}.png"), "fraction of jets", log=True, year=args.year)
        plot_map(w, msv_edges, score_edges, f"Signal / proxy weights - {cat}",
                 os.path.join(args.output, f"weights_{tag}.png"), "weight", log=True, cmap="coolwarm", year=args.year)
        with np.errstate(divide="ignore", invalid="ignore"):
            relerr = np.where(proxy_c > 0, np.sqrt(proxy_var) / proxy_c, np.nan)
        plot_map(relerr, msv_edges, score_edges, f"Proxy b+bb relative stat. uncertainty - {cat}",
                 os.path.join(args.output, f"proxy_relerr_{tag}.png"), "relative uncertainty", vmin=0, vmax=1, year=args.year)
        plot_closure(sig, proxy, w, msv_edges, score_edges, f"Closure - {cat}", os.path.join(args.output, f"closure_{tag}.png"), year=args.year)
        plot_weight_spectrum(w, proxy, f"Weights - {cat}", os.path.join(args.output, f"weight_spectrum_{tag}.png"), args.max_weight, year=args.year)

    # Build the correction: (pt, mSV, score) -> weight. The mSV under/overflow bins are delimited by the sentinel edges.
    msv_edges_full = [-SIGNAL_PROXY_MSV_SENTINEL] + [float(e) for e in msv_edges] + [SIGNAL_PROXY_MSV_SENTINEL]
    content = np.stack(weights)  # (pt, mSV + flow, score)
    corr = cs.Correction(
        name=f"signal_proxy_{args.tagger}_{args.year}",
        description=("Shape-only reweighting of the b+bb MC jets (after the 3D pt-eta-tau21 reweighting, tau21 < nominal cut) "
                     f"to the signal ({', '.join(signal_samples)}) in ({MSV_FIELD}, {args.tagger}). "
                     f"Histogram: {histname}. The first and last mSV bins are the under/overflow (jets without SV: mSV = -{SIGNAL_PROXY_MSV_SENTINEL:g})."),
        version=1,
        inputs=[
            cs.Variable(name="pt", type="real", description="FatJet pt"),
            cs.Variable(name="msv", type="real", description=f"FatJet {MSV_FIELD}, -inf/nan replaced by -/+{SIGNAL_PROXY_MSV_SENTINEL:g}"),
            cs.Variable(name="score", type="real", description=f"FatJet {args.tagger}"),
        ],
        output=cs.Variable(name="weight", type="real", description="Signal-proxy shape weight"),
        data=cs.MultiBinning(
            nodetype="multibinning",
            inputs=["pt", "msv", "score"],
            edges=[[float(e) for e in pt_edges], msv_edges_full, [float(e) for e in score_edges]],
            content=[float(x) for x in content.ravel()],
            flow="clamp",
        ),
    )
    cset = cs.CorrectionSet(schema_version=2, description="Signal-proxy reweighting in (mSV, tagger score)", corrections=[corr])
    with open(outfile, "w") as fout:
        fout.write(cset.model_dump_json(exclude_unset=True))
    print(f"\nSaved the reweighting map in {outfile}")

    summary_file = os.path.join(args.output, f"signal_proxy_GluGluHHto4B_{args.year}_{label}_summary.json")
    with open(summary_file, "w") as fout:
        json.dump({"histname": histname, "pt_edges": pt_edges, "msv_edges": msv_edges_full,
                   "score_edges": [float(e) for e in score_edges], "categories": summary}, fout, indent=2)
    print(f"Saved the summary in {summary_file}")

    # Closure of the saved file: evaluate it at the bin centers and compare with the weights
    ceval = correctionlib.CorrectionSet.from_file(outfile)[corr.name]
    msv_centers = np.concatenate([[-SIGNAL_PROXY_MSV_SENTINEL], 0.5 * (msv_edges[1:] + msv_edges[:-1]), [SIGNAL_PROXY_MSV_SENTINEL]])
    score_centers = 0.5 * (np.asarray(score_edges)[1:] + np.asarray(score_edges)[:-1])
    for i, (lo, hi) in enumerate(pt_bins):
        mm, ss = np.meshgrid(msv_centers, score_centers, indexing="ij")
        evaluated = ceval.evaluate(np.full(mm.size, 0.5 * (lo + min(hi, lo + 100))), mm.ravel(), ss.ravel()).reshape(mm.shape)
        assert np.allclose(evaluated, weights[i]), f"The saved correction does not reproduce the weights in pt bin {i}"
    print("Closure test of the correctionlib file passed.")


if __name__ == "__main__":
    main()
