"""Plot inclusive QCD closure and process/flavour stacks for each alternative map."""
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

from ttHcc_calib.batch.ptrel_hist import FIELD as PTREL, aligned_batches
from ttHcc_calib.configs.reweighting import PT_PLOT_EDGES
from ttHcc_calib.make_maps import CATALOG, check_annual_input, inclusive_groups
from ttHcc_calib.processors.reweighting import d0_score
from ttHcc_calib.processors.probe_table import FLAVORS, TRUTH
from ttHcc_calib.plot import plot_stacks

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


def inclusive_fields(output, base):
    """New probes include pTrel directly. The 2024 gpart production has a separate supplement."""
    name = "FatJetGood_" + PTREL
    supplement = base / "ptrel/output_ptrel.coffea"
    if name not in output["variables"] and supplement.is_file():
        output["variables"][name] = load(str(supplement))["variables"][name]
    return (*FIELDS, PTREL) if name in output["variables"] else FIELDS


def references(output, catalog, fields):
    refs = {}
    for field in fields:
        grouped = inclusive_groups(output, "FatJetGood_" + field, catalog)
        refs[field] = {}
        for group, datasets in grouped.items():
            h = sum(datasets.values())[{"cat": "inclusive"}]
            refs[field][group] = h[{"variation": "nominal"}] if "variation" in h.axes.name else h
    return refs


def truth_flavors(col):
    truth = ak.Array({"FatJetGood": {k: col[k] for k in TRUTH}})
    flavor = np.full(len(truth), -1, dtype=np.int64)
    for i, name in enumerate(FLAVORS):
        flavor[ak.to_numpy(flavor_mask(truth, {"flavor": name}))] = i
    if (flavor < 0).any():
        raise ValueError("Unclassified MC probe")
    return flavor


def inclusive_plot_pt(output, manifest):
    """Restore the 10 GeV inclusive pT distribution for productions with coarse map bins."""
    name = "FatJetGood_pt"
    source = output["variables"][name]
    if np.array_equal(next(iter(source["DATA_BTagMu"].values())).axes[-1].edges, PT_PLOT_EDGES):
        return source
    axis = hist.axis.Variable(PT_PLOT_EDGES, name=name, label=r"FatJet $p_T$ [GeV]")
    category = hist.axis.StrCategory(["inclusive"], name="cat")
    rebuilt = {sample: {ds: hist.Hist(category, *old.axes[1:-1], axis, storage=hist.storage.Weight())
                        for ds, old in datasets.items()} for sample, datasets in source.items()}
    for job, entry in manifest["jobs"].items():
        ds = entry["dataset"]
        sample = output["datasets_metadata"]["by_dataset"][ds]["sample"]
        data = sample == "DATA_BTagMu"
        columns = ["pt", "weight_before_sumgen"] + ([] if data else list(TRUTH))
        path = Path(manifest["output"]) / "probes" / (job + ".parquet")
        for batch in pq.ParquetFile(path).iter_batches(columns=columns, batch_size=131072):
            if not len(batch):
                continue
            col = {k: batch.column(k).to_numpy() for k in columns}
            w = col["weight_before_sumgen"]
            if data:
                rebuilt[sample][ds].fill("inclusive", col["pt"], weight=w)
            else:
                w = w / output["sum_genweights"][ds]
                flavor = truth_flavors(col)
                for i, f in enumerate(FLAVORS):
                    mask = flavor == i
                    rebuilt[f"{sample}__{f}"][ds].fill("inclusive", "nominal", col["pt"][mask], weight=w[mask])
        if int(job[1:]) % 25 == 0:
            print("Refilling inclusive pT:", job, flush=True)
    for sample, datasets in rebuilt.items():
        for ds, h in datasets.items():
            old = source[sample][ds][{"cat": "inclusive"}].sum(flow=True)
            new = h.sum(flow=True)
            np.testing.assert_allclose([new.value, new.variance], [old.value, old.variance],
                                       rtol=1e-7, atol=1e-8, err_msg=f"pT: {sample}/{ds}")
    return rebuilt


def save_coffea(output, path):
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
    try:
        save(output, str(tmp))
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def parent_pt_input(manifest_path, manifest, original=None):
    base = Path(manifest["output"])
    merged = base / "output_all.coffea"
    cache = base / "output_pt_before.coffea"
    if cache.is_file() and cache.stat().st_mtime_ns >= max(merged.stat().st_mtime_ns, manifest_path.stat().st_mtime_ns):
        return load(str(cache))
    if original is None:
        original = load(str(merged))
    before = {"variables": {"FatJetGood_pt": inclusive_plot_pt(original, manifest)},
              "datasets_metadata": original["datasets_metadata"]}
    save_coffea(before, cache)
    return before


def plot_parent(manifest_path, *, pt_only=False):
    manifest = json.loads(manifest_path.read_text())
    base = Path(manifest["output"])
    original = None if pt_only else load(str(base / "output_all.coffea"))
    before = parent_pt_input(manifest_path, manifest, original)
    variables = {} if pt_only else {"FatJetGood_" + field: original["variables"]["FatJetGood_" + field]
                                    for field in inclusive_fields(original, base) if field != "pt"}
    variables.update(before["variables"])
    plot_stacks(variables, before["datasets_metadata"], base / "plots")


def probe_factors(col, maps):
    factors = {}
    for label, corr in maps.items():
        coords = [col[i.name.removeprefix("FatJetGood_")] for i in corr.inputs[3:]]
        factors[label] = corr.evaluate("inclusive", "nominal", "nominal", *coords)
    return factors


def probe_weights(col, norm, maps):
    base = col["weight_before_sumgen"] / norm
    return {"Before": base, **{k: base * f for k, f in probe_factors(col, maps).items()}}


def fill_qcd(path, norm, maps, qcd):
    rows = 0
    columns = ["weight_before_sumgen", *TRUTH, *(k for k in qcd if k != "D0")]
    if "D0" in qcd:
        columns.extend(("globalParT3_Xbb", "globalParT3_Xcc", "globalParT3_QCD"))
    columns.extend(i.name.removeprefix("FatJetGood_") for corr in maps.values() for i in corr.inputs[3:])
    columns = list(dict.fromkeys(columns))
    probes = pq.ParquetFile(path)
    if PTREL in columns and PTREL not in probes.schema_arrow.names:
        extra = path.parent.parent / "ptrel/parts" / path.name
        batches = aligned_batches(probes, extra, [k for k in columns if k != PTREL])
    else:
        batches = probes.iter_batches(columns=columns, batch_size=131072)
    for batch in batches:
        col = {k: batch.column(k).to_numpy() for k in columns}
        if "D0" in qcd:
            # The old table rounded D0 to float32; reproduce the original bin edges from the saved scores.
            scores = ak.Array({k: v for k, v in col.items() if k.startswith("globalParT3_")})
            col["D0"] = ak.to_numpy(d0_score(scores))
        weights = probe_weights(col, norm, maps)
        flavor = truth_flavors(col)
        squared = {label: w * w for label, w in weights.items()}
        for field in qcd:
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


def draw(field, data, total, folder, *, title="2024 inclusive μ-tag probes"):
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
    ax.set(ylabel="Probes / bin", title=title)
    ax.legend(ncol=2, fontsize=9)
    ratio.set(xlabel=axis.label, ylabel="Data / total MC", xlim=(edges[0], edges[-1]))
    fig.savefig(folder / (field + ".png"), dpi=140)
    plt.close(fig)


def inclusive_variables(output, qcd_by_dataset, label):
    variables = {}
    inclusive = {"cat": slice(hist.loc("inclusive"), hist.loc("inclusive") + 1)}
    for field in next(iter(qcd_by_dataset.values())):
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
    before = parent_pt_input(manifest_path, manifest, output)
    output["variables"]["FatJetGood_pt"] = before["variables"]["FatJetGood_pt"]
    refs = references(output, catalog, inclusive_fields(output, base))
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
    for field in refs:
        source = output["variables"]["FatJetGood_" + field]
        for i, flavor in enumerate(FLAVORS):
            for ds, h in source["QCD_MuEnriched__" + flavor].items():
                old = h[{"cat": "inclusive", "variation": "nominal"}]
                new = qcd_by_dataset[ds][field]["Before"][i, :]
                for getter in ("values", "variances"):
                    np.testing.assert_allclose(getattr(new, getter)(flow=True), getattr(old, getter)(flow=True),
                                               rtol=1e-7, atol=1e-8, err_msg=f"{ds}/{flavor}/{field}: {getter}")
    qcd = {field: {label: sum(ds[field][label][sum, :] for ds in qcd_by_dataset.values()) for label in COLORS}
           for field in refs}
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
            if field == "pt":
                comparison = map_dir / "closure_map_inputs"
                comparison.mkdir(exist_ok=True)
                draw(field, data, {k: total[k] for k in ("Before", "2D")}, comparison)
            for label, h in total.items():
                y = data.values()
                writer.writerow((field, label, y.sum(), h.values().sum(), abs(y - h.values()).sum() / y.sum()))
    print(f"{len(refs)} plots and comparison.csv in {folder}", flush=True)
    for label, suffix in {"Before": "before", **MAPS}.items():
        dest = map_dir / "stacks" / suffix
        dest.mkdir(parents=True, exist_ok=True)
        selected = {ds: {"pt": v["pt"]} for ds, v in qcd_by_dataset.items()} if label == "Before" else qcd_by_dataset
        variables = inclusive_variables(output, selected, label)
        metadata = output["datasets_metadata"]
        save_coffea({"variables": variables, "datasets_metadata": metadata}, dest / "output_inclusive.coffea")
        plot_stacks(variables, metadata, dest / "plots")
