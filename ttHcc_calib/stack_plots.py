"""PocketCoffea inclusive stacks with the three ttHcc sample groupings."""
import argparse
from copy import deepcopy
from pathlib import Path

from coffea.util import load

from pocket_coffea.utils.plot_utils import PlotManager

from ttHcc_calib.configs.reweighting import cfg

FLAVORS = ("l", "c", "b", "cc", "bb")
PROCESSES = {"QCD_MuEnriched": "QCD (muon-enriched)", "VJets": "V+jets", "SingleTop": "Single top",
             "TTto4Q": r"$t\bar{t}$ (hadronic)", "TTbar": r"$t\bar{t}$ (leptonic decays)"}


def plot_stacks(variables, metadata, folder):
    by_process = {p: [f"{p}__{f}" for f in FLAVORS] for p in PROCESSES}
    views = {
        "by_flavor": ({"l": ["l"], "c": ["c", "cc"], "b": ["b", "bb"]},
                      {"l": "Light flavour", "c": "Charm (c + cc)", "b": "Bottom (b + bb)"},
                      {"l": "CMS_red", "c": "CMS_orange", "b": "CMS_blue"}),
        "by_five_flavor": ({f: [f] for f in ("l", "c", "cc", "b", "bb")},
                           {"l": "Light flavour", "c": "Charm (c)", "cc": "Double charm (cc)",
                            "b": "Bottom (b)", "bb": "Double bottom (bb)"},
                           {"l": "CMS_red", "c": "#E69F00", "cc": "#F0D451", "b": "#0072B2", "bb": "#56B4E9"}),
    }
    groups = {"": (by_process, PROCESSES, None)}
    for name, (flavors, labels, colors) in views.items():
        members = {group: [f"{p}__{f}" for p in PROCESSES for f in items] for group, items in flavors.items()}
        groups[name] = members, labels, colors

    for name, (members, labels, colors) in groups.items():
        style = deepcopy(cfg.parameters.plotting_style)
        style.cms_label = "Work in progress"
        style.samples_groups = members
        style.labels_mc = labels
        if colors:
            style.colors_mc = colors
        dest = folder / name
        dest.mkdir(parents=True, exist_ok=True)
        plotter = PlotManager(variables=list(variables), hist_objs=variables, datasets_metadata=metadata,
                              plot_dir=str(dest), style_cfg=style, only_cat=["inclusive"], workers=1)
        plotter.plot_datamc_all(ratio=True, syst=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Redraw the three inclusive stacks for a saved QCD map.")
    parser.add_argument("input", type=Path, help="Reweighted output_inclusive.coffea")
    path = parser.parse_args().input
    output = load(str(path))
    plot_stacks(output["variables"], output["datasets_metadata"], path.parent / "plots")
