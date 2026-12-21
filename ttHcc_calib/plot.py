"""Plot ttHcc control probes with the official μ-tag and PocketCoffea tools."""
import argparse
from copy import deepcopy
from importlib.resources import files
from pathlib import Path

import mplhep as hep
import numpy as np
from coffea.util import load
from omegaconf import OmegaConf
from pocket_coffea.utils.plot_utils import PlotManager

from mutag_calib.utils.signal_proxy import classify_samples
from ttHcc_calib.configs.reweighting import cfg
from ttHcc_calib.processors.probe_table import FLAVORS

FLAVOR_STAGES = ("templates", "first_pass", "map_shapes", "validation", "tagger")
FIVE_FLAVOR_COLORS = {"l": "#bd1f01", "c": "#E69F00", "cc": "#F0D451", "b": "#0072B2", "bb": "#56B4E9"}
PROCESSES = {"QCD_MuEnriched": "QCD (muon-enriched)", "VJets": "V+jets", "SingleTop": "Single top",
             "TTto4Q": r"$t\bar{t}$ (hadronic)", "TTbar": r"$t\bar{t}$ (leptonic decays)"}


def draw_flavor_stack(ax, ratio_ax, edges, components, data, *, data_label="Data", markersize=6):
    """Plot signed flavor yields and their statistical band for ttHcc diagnostics."""
    labels, colors, values = zip(*components)
    stack, variances = zip(*values)
    total = np.sum(stack, axis=0, dtype=float)
    error = np.sqrt(np.sum(variances, axis=0, dtype=float))
    hep.histplot(list(stack), bins=edges, stack=True, histtype="fill", color=list(colors), label=list(labels), ax=ax)
    band_style = dict(fill=True, facecolor="none", edgecolor="gray", hatch="////", lw=0)
    ax.stairs(total + error, edges, baseline=total - error, label="MC stat.", **band_style)
    counts, data_variance = data
    data_error = np.sqrt(data_variance)
    points = dict(bins=edges, histtype="errorbar", color="k", markersize=markersize)
    hep.histplot(counts, yerr=data_error, label=data_label, ax=ax, **points)
    valid = total > 0
    ratio = np.divide(counts, total, out=np.full_like(total, np.nan), where=valid)
    ratio_error = np.divide(data_error, total, out=np.zeros_like(total), where=valid)
    band = np.divide(error, total, out=np.full_like(total, np.nan), where=valid)
    hep.histplot(ratio, yerr=ratio_error, ax=ratio_ax, **points)
    ratio_ax.stairs(1 + band, edges, baseline=1 - band, **band_style)
    return total


def stack_groups(mc):
    """Use the same process and truth partitions for both passes."""
    processes = {p: [key for key in mc if key.startswith(p + "__")] for p in PROCESSES}
    official = classify_samples(mc)
    three = {f: official[f] for f in ("light", "c", "b")}
    five = {f: [key for key in mc if key.endswith("__" + f)] for f in FIVE_FLAVOR_COLORS}
    unknown = [key for key in mc if key.endswith("__unknown")]
    if unknown:
        three["unknown"] = five["unknown"] = unknown
    return processes, three, five


def plot_stacks(variables, metadata, folder):
    by_process, official, five = stack_groups([f"{p}__{f}" for p in PROCESSES for f in FLAVORS])
    colors = OmegaConf.load(files("mutag_calib.configs") / "params" / "plotting_style.yaml").plotting_style.colors_mc
    views = {
        "": (by_process, PROCESSES, None),
        "by_flavor": ({"l": official["light"], "c": official["c"], "b": official["b"]},
                      {"l": "Light flavour", "c": "Charm (c + cc)", "b": "Bottom (b + bb)"}, colors),
        "by_five_flavor": (five, {"l": "Light flavour", "c": "Charm (c)", "cc": "Double charm (cc)",
                                  "b": "Bottom (b)", "bb": "Double bottom (bb)"},
                           {**FIVE_FLAVOR_COLORS, "l": colors.l}),
    }
    for name, (members, labels, colors) in views.items():
        style = deepcopy(cfg.parameters.plotting_style)
        style.cms_label = "Work in progress"
        style.samples_groups = members
        style.labels_mc = labels
        if colors:
            style.colors_mc = colors
        dest = folder / name
        dest.mkdir(parents=True, exist_ok=True)
        for pt_only in (False, True):
            names = [key for key in variables if (key == "FatJetGood_pt") == pt_only]
            if not names:
                continue
            if pt_only:
                # Keep the 990–1000 GeV bin comparable to the closure and pass/fail plots.
                style.opts_mc.flow = "none"
            plotter = PlotManager(variables=names, hist_objs={k: variables[k] for k in names},
                                  datasets_metadata=metadata, plot_dir=str(dest), style_cfg=style,
                                  only_cat=["inclusive"], workers=1)
            plotter.plot_datamc_all(ratio=True, syst=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="plot", required=True)
    parent = commands.add_parser("parent", help="Draw the pre-QCD inclusive stacks in the parent campaign")
    parent.add_argument("manifest", type=Path)
    parent.add_argument("--pt-only", action="store_true", help="Draw just the three official-binned pT plots")
    stacks = commands.add_parser("stacks", help="Redraw the three stack views from saved inclusive histograms")
    stacks.add_argument("input", type=Path)
    for name, help_text in (("reweighting", "Compare the three QCD maps and draw inclusive stacks"),
                            ("tagger", "Draw the frozen Dtqq pass/fail and GloParT diagnostics"),
                            ("validate", "Validate QCD maps, working points and taggers on saved annual probes")):
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("manifest", type=Path)
        cmd.add_argument("map_dir", type=Path)
    shapes = commands.add_parser("map-shapes", help="Check first-pass JES/JER QCD maps against BTagMu data")
    shapes.add_argument("firstpass", type=Path)
    shapes.add_argument("campaign", type=Path)
    templates = commands.add_parser("templates", help="Draw the second-pass Rcc, Rbb and RF templates")
    templates.add_argument("input", type=Path)
    templates.add_argument("--output", type=Path)
    templates.add_argument("--label", default="Templates")
    templates.add_argument("--flavors-only", action="store_true", help="Only export separate three- and five-flavor control plots")
    templates.add_argument("--shapes", type=Path, help="Optional merged MC-only JES/JER templates")
    flavors = commands.add_parser("flavors", help="Standalone 3/5-flavor PNG and PDF for saved Dtqq 2024 plots")
    flavors.add_argument("base", type=Path, help="Dtqq_2024 campaign root")
    flavors.add_argument("--output", type=Path, help="Defaults to BASE/flavor_plots")
    flavors.add_argument("--only", choices=FLAVOR_STAGES, nargs="+", default=FLAVOR_STAGES)
    official = commands.add_parser("official3", help="Draw the official-style three-region fit")
    official.add_argument("input", type=Path)
    args = parser.parse_args(argv)
    if args.plot == "stacks":
        output = load(str(args.input))
        plot_stacks(output["variables"], output["datasets_metadata"], args.input.parent / "plots")
    elif args.plot == "parent":
        from ttHcc_calib.qcd_reweighting import plot_parent
        plot_parent(args.manifest, pt_only=args.pt_only)
    elif args.plot == "reweighting":
        from ttHcc_calib.qcd_reweighting import run
        run(args.manifest, args.map_dir)
    elif args.plot == "tagger":
        from ttHcc_calib.tagger_diagnostics import run
        run(args.manifest, args.map_dir)
    elif args.plot == "map-shapes":
        from ttHcc_calib.make_shape_maps import plot
        plot(args.firstpass, args.campaign)
    elif args.plot == "flavors":
        from ttHcc_calib.flavor_plots import run
        run(args.base, args.output or args.base/"flavor_plots", args.only)
    elif args.plot == "official3":
        from ttHcc_calib.fit.official_plots import run
        run(args.input)
    elif args.plot == "validate":
        from ttHcc_calib.validate_reweighting import run
        run(args.manifest, args.map_dir)
    else:
        from ttHcc_calib.template_plots import run
        run(args.input, args.output or args.input.parent / "plots", args.label, args.shapes,
            flavors_only=args.flavors_only)


if __name__ == "__main__":
    main()
