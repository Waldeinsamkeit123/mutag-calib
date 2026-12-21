"""Read the frozen control probes and plot the V6 split and Run-2 Xbb discriminator."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import tarfile

import awkward as ak
from coffea.util import load, save
import hist
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyarrow.parquet as pq

from ttHcc_calib.plot import draw_flavor_stack

from ttHcc_calib.qcd_reweighting import FIELDS, load_maps, MAPS, probe_weights, truth_flavors
from ttHcc_calib.processors.probe_table import FLAVORS, TRUTH
from ttHcc_calib.configs.reweighting import PT_PLOT_EDGES
from ttHcc_calib.processors.reweighting import XBB_QCDTOPW_COMPONENTS as PROBS, d0_score, glopart_xbb_vs_qcdtopw as xbb_score

PASS, FAIL = "BBvsCC_Dtqq_pass_tau030", "BBvsCC_Dtqq_fail_tau030"
XBB = "GloParT3_Xbb_vs_QCDTopW"
NAMES = (PASS, FAIL, XBB, XBB + "_tau030")
REFERENCE_WPS = (0.369, 0.90, 0.99)


def book(split_axes=None, *, five=False):
    group = hist.axis.Integer(0, 1+len(FLAVORS) if five else 4, name="group", underflow=False, overflow=False)
    result = {name: hist.Hist(group, hist.axis.Regular(50 if name in (PASS, FAIL) else 100,
                                                       0., 1., name="score"), storage=hist.storage.Weight())
              for name in NAMES}
    for field, axis in (split_axes or {}).items():
        for region in ("pass", "fail"):
            result[f"{field}_Dtqq_{region}_tau030"] = hist.Hist(group, axis, storage=hist.storage.Weight())
    return result


def fill(path, sample, norm, wp, maps, accumulators, split_fields=(), *, five=False):
    is_data = sample == "DATA_BTagMu"
    columns = ["Dtqq", "BBvsCC", "tau21", "weight_before_sumgen", *("globalParT3_" + c for c in PROBS)]
    columns.extend(field for field in split_fields if field != "D0")
    if "D0" in split_fields:
        columns.append("globalParT3_Xcc")
    if not is_data:
        columns.extend(TRUTH if five else ("hadronFlavour",))
    if maps:
        columns.extend(("pos", "pt", "eta"))
    columns = list(dict.fromkeys(columns))
    counts = Counter()
    for batch in pq.ParquetFile(path).iter_batches(batch_size=131072, columns=columns):
        col = {k: batch.column(k).to_numpy() for k in columns}
        dt, bb = col["Dtqq"].astype("f8"), col["BBvsCC"].astype("f8")
        tau = col["tau21"] < wp["tau21_wp"]
        valid = (dt >= 0) & (dt <= 1)
        high = valid & (dt >= wp["dtqq_wp"])
        low = valid & ~high
        has_bb = (bb >= 0) & (bb <= 1)
        xbb = xbb_score(col)
        has_xbb = (xbb >= 0) & (xbb <= 1)
        counts["x2p_window"] += len(batch)
        for key, mask in (("tau21_subset", tau), ("Rcc", high & (bb <= wp["bb_vs_cc_wp"])),
                          ("Rbb", high & (bb > wp["bb_vs_cc_wp"])), ("RF", low), ("invalid", ~valid),
                          ("tau_pass", tau & high), ("tau_fail", tau & low), ("tau_invalid", tau & ~valid),
                          ("tau_pass_undefined_bb", tau & high & ~has_bb),
                          ("tau_fail_undefined_bb", tau & low & ~has_bb),
                          ("invalid_xbb_score", ~has_xbb), ("tau_invalid_xbb_score", tau & ~has_xbb)):
            counts[key] += int(mask.sum())
        group = np.zeros(len(batch), dtype=int)
        if five and not is_data:
            group = 1 + truth_flavors(col)
        elif not is_data:
            # The upstream three-way stack combines b+bb and c+cc.
            had = col["hadronFlavour"]
            group = np.select((had < 4, had == 5, had == 4), (1, 2, 3), default=-1)
            if (group < 0).any():
                raise ValueError(f"{path}: unclassified MC flavour")
        weights = probe_weights(col, norm, maps)
        for name, score, mask in ((PASS, bb, tau & high & has_bb), (FAIL, bb, tau & low & has_bb),
                                  (XBB, xbb, has_xbb), (XBB + "_tau030", xbb, tau & has_xbb)):
            # The physical endpoint 1 belongs in the last visible bin.
            x = np.minimum(score[mask].astype("f8"), np.nextafter(1., 0.))
            g = group[mask]
            for key, w in weights.items():
                accumulators[key][name].fill(g, x, weight=w[mask])
        if "D0" in split_fields:
            # Use the production calculation: the legacy D0 column rounded values near bin edges.
            scores = ak.Array({k: col[k] for k in ("globalParT3_Xbb", "globalParT3_Xcc", "globalParT3_QCD")})
            col["D0"] = ak.to_numpy(d0_score(scores))
        for region, mask in (("pass", tau & high), ("fail", tau & low)):
            groups = group[mask]
            selected_weights = {key: w[mask] for key, w in weights.items()}
            for field in split_fields:
                name = f"{field}_Dtqq_{region}_tau030"
                values = col[field][mask].astype(np.float64, copy=False)
                if field in ("D0", "Dtqq") or field.startswith("globalParT3_"):
                    values = np.where(values == 1., np.nextafter(1., 0.), values)
                for key, selected in selected_weights.items():
                    accumulators[key][name].fill(groups, values, weight=selected)
    return counts


def five_flavor_histograms(manifest_path, folder, cache):
    """Recover the five MC components missing from the legacy three-group tagger cache."""
    manifest = json.loads(manifest_path.read_text())
    base = Path(manifest["output"])
    wp = json.loads((folder/"tagger_diagnostics/counts.json").read_text())
    original = load(str(folder/"tagger_diagnostics/histograms.coffea"))
    output = load(str(base/"output_all.coffea"))
    maps = load_maps(folder)
    axes = {field: original["3D"][f"{field}_Dtqq_pass_tau030"].axes[1] for field in FIELDS if field != "BBvsCC"}
    qcd = {key: book(axes, five=True) for key in ("Before", *maps)}
    fixed = {"Before": book(axes, five=True)}
    for job, info in manifest["jobs"].items():
        ds = info["dataset"]
        sample = output["datasets_metadata"]["by_dataset"][ds]["sample"]
        if sample == "DATA_BTagMu":
            continue
        is_qcd = sample == "QCD_MuEnriched"
        fill(base/"probes"/(job+".parquet"), sample, output["sum_genweights"][ds], wp,
             maps if is_qcd else {}, qcd if is_qcd else fixed, axes, five=True)
        if int(job[1:]) % 25 == 0:
            print(job, ds, flush=True)
    table = {}
    for scheme, hists in qcd.items():
        table[scheme] = {}
        for name, q in hists.items():
            h = q + fixed["Before"][name]
            old = original[scheme][name]
            h.view(flow=True)[0] = old.view(flow=True)[0]
            for i, names in enumerate((("l",), ("b", "bb"), ("c", "cc")), 1):
                merged = sum(h[1+FLAVORS.index(f), :] for f in names)
                for getter in ("values", "variances"):
                    np.testing.assert_allclose(getattr(merged, getter)(flow=True), getattr(old[i, :], getter)(flow=True),
                                               rtol=1e-7, atol=1e-8, err_msg=f"{scheme} {name} {names} {getter}")
            table[scheme][name] = h
    save({"flavors": FLAVORS, "wp": wp, "tables": table}, str(cache))
    print("Verified flavor sums and variances against the original tagger histograms", flush=True)


def description(name, axis, wp):
    field, _, region = name.partition("_Dtqq_")
    bb_wp = wp["bb_vs_cc_wp"]
    dt_wp = wp["dtqq_wp"]
    tau_label = rf"$\tau_{{21}}<{wp['tau21_wp']:.2f}$"
    if region:
        condition = r"\geq" if region == "pass_tau030" else "<"
        title = tau_label + rf", $D_{{tqq}}{condition} {dt_wp}$"
        xlabel = "BBvsCC" if field == "BBvsCC" else axis.label
    else:
        title = "Inclusive μ-tag probes" if name == XBB else tau_label + ", inclusive in tagger"
        xlabel = r"GloParT3 $X_{bb}$ vs QCD + top + $X_{qq}+X_{cs}$"
    marks = [(bb_wp, f"cc | bb  {bb_wp:.2f}")] if name == PASS else []
    if not region:
        marks = list(zip(REFERENCE_WPS, ("L 0.369", "M 0.90", "T 0.99")))
    xmax = wp["tau21_wp"] if field == "tau21" else axis.edges[-1]
    return title, xlabel, marks, xmax


def draw(name, h, scheme, wp, path):
    data, light, bottom, charm = (h[i, :] for i in range(4))
    edges, d = data.axes[0].edges, data.values()
    title, xlabel, marks, xmax = description(name, data.axes[0], wp)
    fig, (ax, ratio) = plt.subplots(2, 1, figsize=(8.3, 7), sharex=True, layout="constrained",
                                    gridspec_kw={"height_ratios": [3.3, 1]})
    components = [
        (label, color, (histo.values(), histo.variances()))
        for label, color, histo in (("Light", "#b92f15", light), ("b + bb", "#3889c5", bottom),
                                    ("c + cc", "#efa126", charm))
    ]
    m = draw_flavor_stack(ax, ratio, edges, components, (d, data.variances()), data_label="BTagMu data", markersize=3)
    ratio.axhline(1, color="0.35", lw=.8)
    for x, label in marks:
        for panel in (ax, ratio):
            panel.axvline(x, color="#7e55a0", lw=1.2, ls="--")
        ax.text(x - .005, .035, label, rotation=90, color="#643b83", ha="right", va="bottom",
                transform=ax.get_xaxis_transform(), fontsize=9,
                bbox=dict(facecolor="white", edgecolor="none", alpha=.88, pad=1))
    ax.set_yscale("log")
    positive = np.r_[d[d > 0], m[m > 0]]
    ax.set_ylim(max(0.1, positive.min() * .45), positive.max() * 7)
    ax.set(ylabel="Probes / bin", title=title)
    handles, labels = ax.get_legend_handles_labels()
    order = [label for label, _, _ in components] + ["MC stat.", "BTagMu data"]
    ax.legend([handles[labels.index(label)] for label in order], order,
              loc="upper center", ncol=3, fontsize=9, frameon=False)
    ax.text(0, 1.065, "CMS Work in progress", transform=ax.transAxes, weight="bold")
    ax.text(1, 1.065, "2024 · 13.6 TeV · " + scheme, transform=ax.transAxes, ha="right")
    ratio.set(xlim=(edges[0], xmax), xlabel=xlabel, ylabel="Data / MC")
    fig.savefig(path, dpi=160)
    plt.close(fig)


def run(manifest_path, folder):
    manifest = json.loads(manifest_path.read_text())
    with tarfile.open(manifest_path.parent / "analysis.tar.gz") as archive:
        wp = json.load(archive.extractfile("ttHcc_calib/configs/2024.json"))["ttHcc"]
    base = Path(manifest["output"])
    output = load(str(base / "output_all.coffea"))
    maps = load_maps(folder)
    split_axes = {field: next(iter(output["variables"]["FatJetGood_" + field]["DATA_BTagMu"].values())).axes[-1]
                  for field in FIELDS if field != "BBvsCC"}
    split_axes["pt"] = hist.axis.Variable(PT_PLOT_EDGES, name="FatJetGood_pt", label=r"FatJet $p_T$ [GeV]")
    qcd = {k: book(split_axes) for k in ("Before", *maps)}
    fixed = {"Before": book(split_axes)}
    checks = defaultdict(Counter)
    for key, job in manifest["jobs"].items():
        ds = job["dataset"]
        sample = output["datasets_metadata"]["by_dataset"][ds]["sample"]
        norm = 1.0 if sample == "DATA_BTagMu" else output["sum_genweights"][ds]
        is_qcd = sample == "QCD_MuEnriched"
        path = base / "probes" / f"{key}.parquet"
        checks[ds].update(fill(path, sample, norm, wp, maps if is_qcd else {}, qcd if is_qcd else fixed, split_axes))
        if int(key[1:]) % 10 == 0:
            print(key, ds, flush=True)
    for ds, counts in checks.items():
        for key in ("x2p_window", "tau21_subset", "Rcc", "Rbb", "RF", "invalid"):
            assert counts[key] == output["selection_cutflow"][ds][key]["jets"], (ds, key, counts[key])
        assert counts["tau21_subset"] == counts["tau_pass"] + counts["tau_fail"] + counts["tau_invalid"]
    dest = folder / "tagger_diagnostics"
    dest.mkdir(exist_ok=True)
    table = {}
    for k, hists in qcd.items():
        subdir = dest / MAPS.get(k, "before")
        subdir.mkdir(exist_ok=True)
        table[k] = {name: h + fixed["Before"][name] for name, h in hists.items()}
        scheme = "Before QCD reweighting" if k == "Before" else f"QCD {k}"
        for name, h in table[k].items():
            if name in NAMES or k == "3D":
                draw(name, h, scheme, wp, subdir / (name + ".png"))
    save(table, str(dest / "histograms.coffea"))
    summary = {"campaign": manifest["campaign"], "dtqq_wp": wp["dtqq_wp"], "bb_vs_cc_wp": wp["bb_vs_cc_wp"],
               "tau21_wp": wp["tau21_wp"], "reference_wps": REFERENCE_WPS, "counts_by_dataset": checks}
    (dest / "counts.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(dest, flush=True)
