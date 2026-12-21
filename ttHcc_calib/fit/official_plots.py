"""Plot the saved official-style FitDiagnostics results without refitting."""
import json
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt
from matplotlib.patches import Patch

from mutag_calib.scripts.make_combine_plots import draw_total_band, nice_axes, ratio_band, stairs_fill
from ..template_plots import TAGGED, THREE_COLORS, single_panel, ratio_limits, plot_style, write_csv

PT = {300: "300–350", 350: "350–425", 425: "≥425"}


def stack(ax, ratio, edges, data, mc, total, sigma, prefit):
    """Stack light, charm and bottom in card order. Use the fitted total for the postfit band."""
    x = (edges[:-1] + edges[1:]) / 2
    base = np.zeros_like(total)
    handles = []
    for (flavor, label), values in zip((("light", "l"), ("c", "c + cc"), ("b", "b + bb")), mc):
        color = THREE_COLORS[flavor]
        stairs_fill(ax, values, edges, color, baseline=base)
        handles.append(Patch(color=color, label=label))
        base += values
    if not prefit:
        handles.append(ax.stairs(total, edges, color=".15", lw=1, label="Fit total", zorder=3))
    draw_total_band(ax, total, edges, sigma)
    ratio_band(ratio, total, edges, sigma)
    err = np.sqrt(data)
    points = ax.errorbar(x, data, yerr=err, fmt="k.", ms=5, lw=1, zorder=4, label="Data")
    ax.legend(handles=[points] + handles, ncol=3, frameon=False, fontsize=9)
    ax.set_ylabel("Probes / bin")
    ax.set_ylim(top=1.32 * ax.get_ylim()[1])
    ax.tick_params(labelbottom=False)
    ratio.axhline(1., lw=.8, color=".35")
    denom = np.where(total > 0, total, np.nan)
    ratio.errorbar(x, data / denom, yerr=err / denom, fmt="k.", ms=5, lw=1)
    missing = (total <= 0) & (data > 0)
    if missing.any():
        ratio.plot(x[missing], np.ones(missing.sum()), "rx", label="MC ≤ 0 with data")
        ratio.legend(loc="upper right", fontsize=8)
    ratio.set(xlabel="ln(mSV / GeV)", xlim=edges[[0, -1]])
    for panel in ax, ratio:
        nice_axes(panel)
    ratio_limits(ratio, x, data, total)


def jet_variations(rows, source, title):
    """Compare the exact prefit templates, including rate changes, on the card binning."""
    fig, axes = plt.subplots(3, 3, sharex=True, sharey=True, figsize=(12, 8), layout="constrained")
    peak = 2.
    for col, pt in enumerate(PT):
        for row, region in enumerate(TAGGED):
            ax = axes[row, col]
            channel = rows[pt]["channels"][region]
            center = np.sum(channel["prefit"], axis=0)
            ax.axhline(0, color=".3", lw=.8)
            for shift, color in (("Down", "#bc3c29"), ("Up", "#3973ac")):
                alt = channel["jet_shapes"][source + shift]
                delta = 100 * (alt / np.where(center > 0, center, np.nan) - 1)
                peak = max(peak, np.nanmax(np.abs(delta)))
                ax.stairs(delta, channel["edges"], baseline=None, color=color, label=shift, lw=1.5)
            ax.grid(axis="y", alpha=.2)
            if row == 0:
                ax.set_title(PT[pt] + " GeV", fontsize=13)
            if col == 0:
                ax.set_ylabel(region + "  ·  change [%]")
    axis = axes[0, 0]
    axis.set_yscale("symlog", linthresh=2)
    ticks = [v for v in (-40, -10, -2, 0, 2, 10, 40) if abs(v) <= 1.25 * peak]
    axis.set_yticks(ticks, labels=ticks)
    axis.set_ylim(-1.25 * peak, 1.25 * peak)
    axis.legend(loc="upper left", ncol=2, frameon=False, fontsize=10)
    name = source.removeprefix("AK8PFPuppi_").replace("_", " ")
    fig.suptitle(f"2024 μ-tag  ·  {title}  ·  {name}  ·  " + r"$\tau_{21}<0.30$", fontsize=15)
    fig.supxlabel("ln(mSV / GeV)     ·     100 × (shifted MC / central MC − 1), linear within ±2%, log beyond", fontsize=11)
    return fig


def run(folder):
    results = json.loads((folder/"results.json").read_text())
    plots = folder/"plots"
    index = []

    def save(fig, name):
        path = plots/name
        path.parent.mkdir(exist_ok=True, parents=True)
        for fmt in ("png","pdf"):
            fig.savefig(path.with_suffix("."+fmt), dpi=145)
        index.append(dict(png=str(name)+".png", pdf=str(name)+".pdf"))
        plt.close(fig)

    plot_style()
    studies = {"pair":"Two regions", "nominal":"Three regions", "reweight":"Common SV reweight"}
    jets = "jet_shapes" in next(iter(results[0]["channels"].values()))
    if jets:
        studies = {mode: label + " + JES/JER" for mode, label in studies.items()}
    for row in results:
        if row["stage"] != "observed":
            continue
        pt, mode = row["pt"], row["mode"]
        for region, ch in row["channels"].items():
            edges = np.array(ch["edges"])
            data = np.array(ch["data"])
            for stage in ("prefit","postfit"):
                title = f"{region} · {PT[pt]} GeV · "+r"$\tau_{21}<0.30$"+f" · {stage}"
                fig, ax, ratio = single_panel(studies[mode], title, "flavor3")
                pre = stage == "prefit"
                mc = np.array(ch[stage])
                total = mc.sum(0) if pre else np.asarray(ch["total_postfit"])
                band = np.sqrt(np.sum(ch["variance"],axis=0)) if pre else np.asarray(ch["total_error"])
                stack(ax, ratio, edges, data, mc, total, band, pre)
                ax.text(.025,.81,"Band: MC stat." if pre else "Band: fitted total",
                        transform=ax.transAxes,fontsize=9,backgroundcolor="white")
                save(fig,Path(mode,str(pt),region,stage))
    for mode in ("nominal", "reweight"):
        rows = {r["pt"]: r for r in results if r["mode"] == mode and r["stage"] == "observed"}
        if jets and rows:
            for source in ("AK8PFPuppi_JES_Total", "AK8PFPuppi_JER"):
                save(jet_variations(rows, source, studies[mode].removesuffix(" + JES/JER")), Path(mode, "systematics", source))
    fig, ax = plt.subplots(figsize=(8,5.1),layout="constrained")
    for label, color, marker, dx, mode, stage in [
        ("Three regions", "#0072B2","o",-.18,"nominal","observed"),
        ("Common SV reweight", "#D55E00","s",-.06,"reweight","observed"),
        ("Bottom to Rcc upper limit 10", "#00815B","^",.06,"nominal","bound"),
        ("Pass / fail", "#7E55A0","D",.18,"pair","observed")]:
        entries = [r for r in results if r["mode"]==mode and r["stage"]==stage]
        if not entries:
            continue
        key = "SF_c" if mode=="pair" else "SF_c_Rcc"
        x = np.array([list(PT).index(r["pt"]) for r in entries]) + dx
        y = [r["values"][key] for r in entries]
        errors = np.abs([r["errors"][key] for r in entries]).T
        ax.errorbar(x,y,yerr=errors,fmt=marker,color=color,capsize=3,label=label)
    ax.axhline(1,color=".5",ls="--",lw=1.)
    ax.set(xticks=range(3), xticklabels=PT.values(), xlim=(-.5,2.5), ylim=(.49,1.18),
           ylabel="Charm group SF to Rcc", xlabel="AK8 jet pT [GeV]")
    ax.legend(frameon=False,ncol=2,fontsize=10,loc="upper center")
    ax.set_title("2024 μ-tag control sample · visible SV · diagnostic only" + (" · JES/JER" if jets else ""), fontsize=13)
    at_limit = [PT[r["pt"]] for r in results if r["mode"] == "nominal" and r["stage"] == "observed"
                and "SF_b_Rcc" in r["boundary"]]
    if at_limit:
        ax.text(.5, .04, "Bottom to Rcc at nominal limit: " + ", ".join(at_limit) + " GeV",
                transform=ax.transAxes, ha="center", fontsize=9)
    save(fig,Path("charm"))
    write_csv(plots/"index.csv", index)
    print("Saved",len(index),"PNG/PDF pairs in",plots)
