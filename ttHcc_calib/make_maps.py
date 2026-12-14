"""Build 2024 kinematic weights from the inclusive, postprocessed control-sample histograms."""
import argparse
import json
from pathlib import Path

from coffea.util import load
from hist import loc
from mutag_calib.scripts.compute_3d_reweighting import pt_eta_2d_maps, pt_eta_tau21_3d_maps, pt_reweighting

CATALOG = Path(__file__).parent / "datasets/2024.json"
GROUP = {"DATA_BTagMu": "DATA_BTagMu", "QCD_MuEnriched": "QCD_MuEnriched",
         "VJets": "VJets_top", "TTto4Q": "VJets_top", "TTbar": "VJets_top", "SingleTop": "VJets_top"}


def check_annual_input(output, catalog):
    counts = output["cutflow"]["initial"]
    incomplete = [ds for ds, entry in catalog.items() if counts.get(ds) != int(entry["metadata"]["nevents"])]
    if incomplete:
        raise ValueError("Incomplete 2024 control input (processed event counts): " + ", ".join(incomplete))


def inclusive_groups(output, name, catalog):
    """Sum exclusive flavors once per dataset. PocketCoffea already normalized each dataset."""
    year_samples = output["datasets_metadata"]["by_datataking_period"]["2024"]
    source = output["variables"][name]
    groups = {group: {} for group in GROUP.values()}
    inclusive = {"cat": slice(loc("inclusive"), loc("inclusive") + 1)}
    for ds in catalog:
        sample = output["datasets_metadata"]["by_dataset"][ds]["sample"]
        # A sample can enter the denominator only after an AK8 shift.
        if not any(output["cutflow"]["presel"].get(ds, {}).values()):
            continue
        if ds in source.get(sample, {}):
            parts = [sample]
        else:
            parts = [key for key, members in year_samples.items() if ds in members and key != sample]
        if not parts:
            raise ValueError(f"{name}: missing sample histograms for {ds}")
        groups[GROUP[sample]][ds] = sum(source[key][ds][inclusive] for key in parts)
    missing = [group for group, datasets in groups.items() if not datasets]
    if missing:
        raise ValueError(f"{name}: missing control histograms for {', '.join(missing)}")
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-i", "--input", required=True, help="Merged PocketCoffea output for the complete 2024 catalog")
    parser.add_argument("-o", "--output", required=True, help="Directory for upstream correction JSON files")
    args = parser.parse_args()
    output = load(args.input)
    catalog = json.loads(CATALOG.read_text())
    check_annual_input(output, catalog)
    for name in pt_eta_2d_maps + pt_eta_tau21_3d_maps:
        variables = {name: inclusive_groups(output, name, catalog)}
        pt_reweighting({"datasets_metadata": output["datasets_metadata"], "variables": variables},
                       name, args.output, data_year="2024", mc_year="2024")


if __name__ == "__main__":
    main()
