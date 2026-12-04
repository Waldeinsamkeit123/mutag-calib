#!/usr/bin/env python
"""Correlation between mSV and tagger score, and test of a 1D (mSV-only) signal-proxy reweighting.

Inputs: the outputs of configs/signal_proxy/proxy_2d_HHbbbb_2024.py and signal_target_HHbbbb_2024.py.

For each pt bin the script produces:
  - the Pearson correlation coefficient between mSV and tagger score for the signal, the proxy b+bb MC,
    the total MC and data (computed on the jets with at least one SV, i.e. excluding the mSV underflow);
  - the profiles <score> vs mSV and <mSV> vs score;
  - the test of the 1D reweighting: the proxy b+bb is reweighted to the signal with a 1D map in mSV, a 1D map
    in the score and the 2D map; the resulting tagger score distribution and the efficiencies of the
    working points are compared to the signal ones. If mSV and score were independent in the proxy, the
    1D mSV reweighting would leave the score distribution (and the efficiencies) unchanged.

Example:
    python signal_proxy_correlation.py --proxy proxy_2d/output_all.coffea --signal signal_target/output_all.coffea -o correlation
"""
import os
import json
import argparse
import numpy as np
import yaml
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mplhep as hep
hep.style.use("CMS")

COM = 13.6  # TeV, Run 3
from pathlib import Path
from coffea.util import load

from mutag_calib.configs.fatjet_base.custom.signal_proxy import msv_score_histname, wp_score_edges
from mutag_calib.utils.signal_proxy import (
    classify_samples, parse_pt_bin, sum_histograms, msv_score_arrays, rebin_score,
    shape_ratio, normalise_weights, signal_proxy_weights, weighted_correlation, profile,
)

DEFAULT_WP_CONFIG = Path(__file__).resolve().parent.parent / "configs" / "params" / "mutag_calibration_HHbbbb_2024.yaml"


def weights_1d(sig, sig_var, proxy, proxy_var, axis, max_weight, max_relerr):
    """1D shape weights in the variable along the axis that is NOT summed, broadcast to 2D.
    axis = 1: weights in mSV (score integrated); axis = 0: weights in the score (mSV integrated)."""
    w, unreliable = shape_ratio(sig.sum(axis=axis), sig_var.sum(axis=axis), proxy.sum(axis=axis), proxy_var.sum(axis=axis),
                                max_relerr=max_relerr)
    w = np.where(unreliable, 1.0, w)
    w2d = np.broadcast_to(w[:, None] if axis == 1 else w[None, :], proxy.shape)
    return normalise_weights(w2d, proxy, max_weight=max_weight)


def wp_efficiencies(val, score_edges, wp_dict):
    """Fraction of jets in each WP score window."""
    val = np.clip(val, 0, None)
    score = val.sum(axis=0)
    total = score.sum()
    eff = {}
    for wp, value in wp_dict.items():
        lo, hi = (map(float, value.split("-")) if isinstance(value, str) and "-" in value else (float(value), 1.0))
        i_lo = int(np.flatnonzero(np.isclose(score_edges, lo))[0])
        i_hi = int(np.flatnonzero(np.isclose(score_edges, hi))[0])
        eff[wp] = float(score[i_lo:i_hi].sum() / total) if total > 0 else float("nan")
    return eff


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--proxy", required=True, help="Coffea output of configs/signal_proxy/proxy_2d_HHbbbb_2024.py")
    parser.add_argument("--signal", required=True, help="Coffea output of configs/signal_proxy/signal_target_HHbbbb_2024.py")
    parser.add_argument("-o", "--output", required=True, help="Output directory")
    parser.add_argument("--year", default="2024")
    parser.add_argument("--tagger", default="globalParT3_XbbVsQCD")
    parser.add_argument("--binning", default="fine", help="Binning version of the saved histograms (default: fine)")
    parser.add_argument("--category-prefix", default="msd")
    parser.add_argument("--signal-sample", default=None, help="Substring selecting the signal sample")
    parser.add_argument("--signal-tau21-cut", action="store_true", help="Apply the nominal tau21 cut also to the signal")
    parser.add_argument("--wp-config", default=str(DEFAULT_WP_CONFIG), help="YAML with the tagger working points")
    parser.add_argument("--max-weight", type=float, default=10.0)
    parser.add_argument("--max-relerr", type=float, default=0.5)
    args = parser.parse_args()

    os.makedirs(args.output, exist_ok=True)
    with open(args.wp_config) as f:
        wp_dict = yaml.safe_load(f)["mutag_calibration"]["wp"][args.year][args.tagger]
    wp_edges = wp_score_edges(wp_dict)

    histname = msv_score_histname(args.tagger, args.binning)
    h_proxy = load(args.proxy)["variables"][histname]
    h_signal = load(args.signal)["variables"][histname]

    groups = classify_samples(h_proxy.keys())
    signal_samples = classify_samples(h_signal.keys())["signal"]
    if args.signal_sample:
        signal_samples = [s for s in signal_samples if args.signal_sample in s]
    example = h_proxy[groups["b"][0]]
    categories = [c for c in list(next(iter(example.values())).axes["cat"]) if c.startswith(args.category_prefix) and parse_pt_bin(c)]
    categories = sorted(categories, key=lambda c: parse_pt_bin(c)[0])

    summary = {}
    for cat in categories:
        def arrays(hvar, samples, tau21_cut):
            h = sum_histograms(hvar, samples, args.year, cat)
            return None if h is None else msv_score_arrays(h, args.tagger, tau21_cut=tau21_cut)

        distributions = {
            "signal": arrays(h_signal, signal_samples, args.signal_tau21_cut),
            "proxy b+bb": arrays(h_proxy, groups["b"], True),
            "proxy b+bb (no tau21 cut)": arrays(h_proxy, groups["b"], False),
            "MC c": arrays(h_proxy, groups["c"], True),
            "MC light": arrays(h_proxy, groups["light"], True),
            "total MC": arrays(h_proxy, groups["b"] + groups["c"] + groups["light"], True),
            "data": arrays(h_proxy, groups["data"], True),
        }
        distributions = {k: v for k, v in distributions.items() if v is not None}
        _, _, msv_edges, score_edges = distributions["signal"]
        msv_centers = 0.5 * (msv_edges[1:] + msv_edges[:-1])
        score_centers = 0.5 * (score_edges[1:] + score_edges[:-1])

        summary[cat] = {"correlation": {}, "fraction_without_SV": {}}
        fig, axes = plt.subplots(1, 2, figsize=(22, 10))
        for name, (val, var, _, _) in distributions.items():
            val = np.clip(val, 0, None)
            core = val[1:-1]  # jets with SV, in range
            rho = weighted_correlation(core, msv_centers, score_centers)
            summary[cat]["correlation"][name] = rho
            summary[cat]["fraction_without_SV"][name] = float(val[0].sum() / val.sum()) if val.sum() > 0 else float("nan")
            axes[0].plot(msv_centers, profile(core, score_centers, axis=1), marker="o", ms=5, lw=2, label=f"{name} ($\\rho$ = {rho:.3f})")
            axes[1].plot(score_centers, profile(core, msv_centers, axis=0), marker="o", ms=3, lw=2, label=name)
        axes[0].set_xlabel(r"log($\sum m^{corr}_{SV}$)")
        axes[0].set_ylabel(r"$\langle$ score $\rangle$")
        axes[1].set_xlabel(f"{args.tagger}")
        axes[1].set_ylabel(r"$\langle$ log($\sum m^{corr}_{SV}$) $\rangle$")
        axes[0].legend(fontsize=16)
        for ax in axes:
            hep.cms.label("Preliminary", data=True, year=args.year, com=COM, ax=ax, fontsize=20)
        fig.suptitle(f"Profiles - {cat} (jets with at least one SV)", fontsize=20, y=0.995)
        fig.tight_layout(rect=[0, 0, 1, 0.97])
        fig.savefig(os.path.join(args.output, f"profiles_{cat}.png"))
        plt.close(fig)

        # --- Test of the 1D reweighting, with the score rebinned to the WP edges
        sig, sig_var, _, _ = distributions["signal"]
        proxy, proxy_var, _, _ = distributions["proxy b+bb"]
        sig_wp, _ = rebin_score(sig, score_edges, wp_edges)
        sig_var_wp, _ = rebin_score(sig_var, score_edges, wp_edges)
        proxy_wp, _ = rebin_score(proxy, score_edges, wp_edges)
        proxy_var_wp, wp_edges_arr = rebin_score(proxy_var, score_edges, wp_edges)

        w_msv = weights_1d(sig_wp, sig_var_wp, proxy_wp, proxy_var_wp, 1, args.max_weight, args.max_relerr)
        w_score = weights_1d(sig_wp, sig_var_wp, proxy_wp, proxy_var_wp, 0, args.max_weight, args.max_relerr)
        w_2d, _ = signal_proxy_weights(sig_wp, sig_var_wp, proxy_wp, proxy_var_wp, args.max_weight, args.max_relerr)
        proxy_c = np.clip(proxy_wp, 0, None)
        reweighted = {
            "signal": np.clip(sig_wp, 0, None),
            "proxy b+bb": proxy_c,
            "proxy b+bb, 1D mSV rew.": proxy_c * w_msv,
            "proxy b+bb, 1D score rew.": proxy_c * w_score,
            "proxy b+bb, 2D rew.": proxy_c * w_2d,
        }
        summary[cat]["wp_efficiency"] = {name: wp_efficiencies(val, wp_edges_arr, wp_dict) for name, val in reweighted.items()}

        # mSV shape after each reweighting: the 1D score reweighting does not fix mSV if the variables are correlated
        fig, axes = plt.subplots(1, 2, figsize=(22, 10))
        width = msv_edges[1] - msv_edges[0]
        x_msv = np.concatenate([[msv_edges[0] - width], msv_edges, [msv_edges[-1] + width]])
        x_score = np.arange(len(wp_edges_arr))
        styles = {"signal": ("k", "-"), "proxy b+bb": ("tab:blue", "-"), "proxy b+bb, 1D mSV rew.": ("tab:orange", "--"),
                  "proxy b+bb, 1D score rew.": ("tab:green", "--"), "proxy b+bb, 2D rew.": ("tab:red", ":")}
        for name, val in reweighted.items():
            color, ls = styles[name]
            hep.histplot(val.sum(axis=1) / val.sum(), bins=x_msv, histtype="step", label=name, color=color, ls=ls, lw=2, ax=axes[0])
            hep.histplot(val.sum(axis=0) / val.sum(), bins=x_score, histtype="step", label=name, color=color, ls=ls, lw=2, ax=axes[1])
        axes[0].set_xlabel(r"log($\sum m^{corr}_{SV}$)  [first/last bin: under/overflow]")
        axes[1].set_xlabel(f"{args.tagger} (WP bins)")
        axes[1].set_xticks(x_score)
        axes[1].set_xticklabels([f"{e:g}" for e in wp_edges_arr])
        for ax in axes:
            ax.set_ylabel("Normalized")
            ax.set_yscale("log")
            hep.cms.label("Preliminary", data=False, year=args.year, com=COM, ax=ax, fontsize=20)
        axes[1].minorticks_off()
        axes[1].tick_params(axis="y", which="minor", left=True, right=True)
        axes[0].legend(fontsize=16, loc="lower center")
        fig.suptitle(f"1D vs 2D reweighting - {cat}", fontsize=20, y=0.995)
        fig.tight_layout(rect=[0, 0, 1, 0.97])
        fig.savefig(os.path.join(args.output, f"reweighting_1d_vs_2d_{cat}.png"))
        plt.close(fig)

        # Printout
        print(f"\n[{cat}]")
        print("  Pearson correlation (mSV, score), jets with SV:")
        for name, rho in summary[cat]["correlation"].items():
            print(f"    {name:28s}: {rho:+.4f}   (fraction without SV: {summary[cat]['fraction_without_SV'][name]:.4f})")
        print("  Fraction of jets in each WP window:")
        wps = list(wp_dict.keys())
        print("    " + " " * 28 + "".join(f"{wp.split('_')[-1]:>10s}" for wp in wps))
        for name, eff in summary[cat]["wp_efficiency"].items():
            print(f"    {name:28s}" + "".join(f"{eff[wp]:10.4f}" for wp in wps))

    outfile = os.path.join(args.output, "correlation_summary.json")
    with open(outfile, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nSaved {outfile}")


if __name__ == "__main__":
    main()
