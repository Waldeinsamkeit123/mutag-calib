"""Plot inclusive QCD closure and process/flavour stacks for each alternative map."""
import argparse
import csv
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import awkward as ak
import hist
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyarrow.parquet as pq
from coffea.util import load, save
from correctionlib import CorrectionSet

from mutag_calib.configs.fatjet_base.custom.functions import flavor_mask

from ttHcc_calib.make_maps import CATALOG, check_annual_input, inclusive_groups
from ttHcc_calib.processors.reweighting import d0_score
from ttHcc_calib.processors.probe_table import TRUTH
from ttHcc_calib.stack_plots import FLAVORS, plot_stacks

FIELDS = ("pt", "eta", "tau21", "mreg_X2p", "msoftdrop", "msoftdrop_raw", "phi", "mass",
          "D0", "Dtqq", "BBvsCC", "globalParT3_Xbb", "globalParT3_Xcc",
          "globalParT3_QCD", "globalParT3_TopbWqq")
MAPS = {"2D": "pt_eta", "3D": "pt_eta_tau21", "3D fine": "pt_eta_tau21_bintau05"}
COLORS = {"Before": "0.35", "2D": "#2865a8", "3D": "#d05b23", "3D fine": "#337b58"}


def load_maps(folder):
    maps = {}
    for label, suffix in MAPS.items():
        name = "FatJetGood_" + suffix
        path = folder / f"{name}_2024_reweighting.json"
        maps[label] = CorrectionSet.from_file(str(path))[f"{name}_corr_2024"]
    return maps


def references(output, catalog):
    refs = {}
    for field in FIELDS:
        grouped = inclusive_groups(output, "FatJetGood_" + field, catalog)
        refs[field] = {}
        for group, datasets in grouped.items():
            h = sum(datasets.values())[{"cat": "inclusive"}]
            refs[field][group] = h[{"variation": "nominal"}] if "variation" in h.axes.name else h
    return refs


def fill_qcd(path, norm, maps, qcd):
    rows = 0
    columns = ["weight_before_sumgen", "pos", *TRUTH, *(k for k in FIELDS if k != "D0")]
    for batch in pq.ParquetFile(path).iter_batches(columns=columns, batch_size=131072):
        col = {k: batch.column(k).to_numpy() for k in columns}
        # The old table rounded D0 to float32; reproduce the original bin edges from the saved scores.
        scores = ak.Array({k: v for k, v in col.items() if k.startswith("globalParT3_")})
        col["D0"] = ak.to_numpy(d0_score(scores))
        weights = {"Before": col["weight_before_sumgen"] / norm}
        for label, corr in maps.items():
            coordinates = [col[i.name.removeprefix("FatJetGood_")] for i in corr.inputs[3:]]
            factor = corr.evaluate("inclusive", "nominal", "nominal", *coordinates)
            weights[label] = weights["Before"] * factor
        truth = ak.Array({"FatJetGood": {k: col[k] for k in TRUTH}})
        flavor = np.full(len(batch), -1, dtype=np.int64)
        for i, name in enumerate(FLAVORS):
            flavor[ak.to_numpy(flavor_mask(truth, {"flavor": name}))] = i
        if (flavor < 0).any():
            raise ValueError(f"{path}: unclassified QCD probe")
        squared = {label: w * w for label, w in weights.items()}
        for field in FIELDS:
            # Bin each probe once for all maps, including the same two flow bins as the source.
            axis = qcd[field]["Before"].axes[1]
            stride = axis.extent
            bins = flavor * stride + axis.index(col[field].astype(np.float64, copy=False)) + int(axis.traits.underflow)
            for label, w in weights.items():
                view = qcd[field][label].view(flow=True)
                view.value += np.bincount(bins, weights=w, minlength=view.size).reshape(view.shape)
                view.variance += np.bincount(bins, weights=squared[label], minlength=view.size).reshape(view.shape)
        rows += len(batch)
    return rows


def draw(field, data, total, folder):
    axis = data.axes[0]
    edges, x = axis.edges, axis.centers
    y, error = data.values(), np.sqrt(data.variances())
    fig, (ax, ratio) = plt.subplots(2, 1, figsize=(8, 6.3), sharex=True, layout="constrained",
                                    gridspec_kw={"height_ratios": [2, 1]})
    ax.errorbar(x, y, yerr=error, fmt=".", color="black", label="BTagMu data")
    for label, h in total.items():
        color, ls = COLORS[label], "--" if label == "Before" else "-"
        ax.stairs(h.values(), edges, color=color, linestyle=ls, label=label)
        values = np.divide(y, h.values(), out=np.full(len(y), np.nan), where=h.values() > 0)
        ratio.stairs(values, edges, baseline=None, color=color, linestyle=ls)
    ratio.axhline(1, color="0.55", lw=0.8)
    ax.set(ylabel="Probes / bin", title="2024 inclusive μ-tag probes")
    ax.legend(ncol=2, fontsize=9)
    ratio.set(xlabel=axis.label, ylabel="Data / total MC", xlim=(edges[0], edges[-1]))
    fig.savefig(folder / (field + ".png"), dpi=140)
    plt.close(fig)


def inclusive_variables(output, qcd_by_dataset, label):
    variables = {}
    inclusive = {"cat": slice(hist.loc("inclusive"), hist.loc("inclusive") + 1)}
    for field in FIELDS:
        name = "FatJetGood_" + field
        variables[name] = {}
        for sample, datasets in output["variables"][name].items():
            reduced = variables[name][sample] = {}
            for ds, original in datasets.items():
                h = original[inclusive]
                if sample.startswith("QCD_MuEnriched__"):
                    flavor = FLAVORS.index(sample.split("__")[1])
                    corrected = qcd_by_dataset[ds][field][label][flavor, :]
                    # Axes are (inclusive, nominal, observable); replace sumw and sumw2 together.
                    if list(h.axes[1]) != ["nominal"] or h.axes.name[:2] != ("cat", "variation"):
                        raise ValueError(f"Unexpected QCD axes for {name}")
                    h.view(flow=True)[0, 0] = corrected.view(flow=True)
                reduced[ds] = h
    return variables


def run(manifest_path, map_dir):
    manifest = json.loads(manifest_path.read_text())
    base = Path(manifest["output"])
    output = load(str(base / "output_all.coffea"))
    catalog = json.loads(CATALOG.read_text())
    check_annual_input(output, catalog)
    maps = load_maps(map_dir)
    refs = references(output, catalog)
    flavor_axis = hist.axis.Integer(0, len(FLAVORS), name="truth_flavor", underflow=False, overflow=False)
    qcd_by_dataset = {}
    counts = {}
    for key, job in manifest["jobs"].items():
        ds = job["dataset"]
        if output["datasets_metadata"]["by_dataset"][ds]["sample"] != "QCD_MuEnriched":
            continue
        print(f"Reading {key} ({ds})", flush=True)
        if ds not in qcd_by_dataset:
            qcd_by_dataset[ds] = {field: {label: hist.Hist(flavor_axis, ref["QCD_MuEnriched"].axes[0],
                                                          storage=hist.storage.Weight()) for label in COLORS}
                                  for field, ref in refs.items()}
        n = fill_qcd(base / "probes" / (key + ".parquet"), output["sum_genweights"][ds], maps, qcd_by_dataset[ds])
        counts[ds] = counts.get(ds, 0) + n
    for ds, meta in output["datasets_metadata"]["by_dataset"].items():
        if meta["sample"] == "QCD_MuEnriched":
            assert counts[ds] == output["selection_cutflow"][ds]["x2p_window"]["jets"], ds
    for field in FIELDS:
        source = output["variables"]["FatJetGood_" + field]
        for i, flavor in enumerate(FLAVORS):
            for ds, h in source["QCD_MuEnriched__" + flavor].items():
                old = h[{"cat": "inclusive", "variation": "nominal"}]
                new = qcd_by_dataset[ds][field]["Before"][i, :]
                for getter in ("values", "variances"):
                    np.testing.assert_allclose(getattr(new, getter)(flow=True), getattr(old, getter)(flow=True),
                                               rtol=1e-7, atol=1e-8, err_msg=f"{ds}/{flavor}/{field}: {getter}")
    qcd = {field: {label: sum(ds[field][label][sum, :] for ds in qcd_by_dataset.values()) for label in COLORS}
           for field in FIELDS}
    for field, ref in refs.items():
        original, rebuilt = ref["QCD_MuEnriched"], qcd[field]["Before"]
        for getter in ("values", "variances"):
            np.testing.assert_allclose(getattr(rebuilt, getter)(flow=True), getattr(original, getter)(flow=True),
                                       rtol=1e-7, atol=1e-8, err_msg=f"{field}: unweighted-map baseline {getter}")

    folder = map_dir / "closure_inclusive"
    folder.mkdir(exist_ok=True)
    with (folder / "comparison.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("variable", "QCD_map", "visible_data", "visible_total_MC",
                         "sum_abs_data_minus_MC_over_sum_data"))
        for field, ref in refs.items():
            data = ref["DATA_BTagMu"]
            total = {label: ref["VJets_top"] + h for label, h in qcd[field].items()}
            draw(field, data, total, folder)
            for label, h in total.items():
                y = data.values()
                writer.writerow((field, label, y.sum(), h.values().sum(), abs(y - h.values()).sum() / y.sum()))
    print(f"{len(FIELDS)} plots and comparison.csv in {folder}", flush=True)
    for label, suffix in MAPS.items():
        dest = map_dir / "stacks" / suffix
        dest.mkdir(parents=True, exist_ok=True)
        variables = inclusive_variables(output, qcd_by_dataset, label)
        metadata = output["datasets_metadata"]
        with NamedTemporaryFile(dir=dest, delete=False) as stream:
            tmp = Path(stream.name)
        try:
            save({"variables": variables, "datasets_metadata": metadata}, str(tmp))
            tmp.replace(dest / "output_inclusive.coffea")
        finally:
            tmp.unlink(missing_ok=True)
        plot_stacks(variables, metadata, dest / "plots")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Original completed GParT campaign manifest")
    parser.add_argument("map_dir", type=Path, help="Directory containing the three QCD correction JSON files")
    args = parser.parse_args()
    run(args.manifest, args.map_dir)
