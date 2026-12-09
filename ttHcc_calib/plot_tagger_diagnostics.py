"""Read the frozen control probes and plot the V6 split and Run-2 Xbb discriminator."""
import argparse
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

from ttHcc_calib.plot_qcd_reweighting import FIELDS, load_maps, MAPS
from ttHcc_calib.processors.reweighting import d0_score

TOPW = ("TopbWq", "TopbWqq", "TopbWtauhv", "TopbWev", "TopbWmv")
PROBS = ("Xbb", "QCD", *TOPW, "Xqq", "Xcs")
PASS, FAIL = "BBvsCC_Dtqq_pass_tau030", "BBvsCC_Dtqq_fail_tau030"
XBB = "GloParT3_Xbb_vs_QCDTopW"
NAMES = (PASS, FAIL, XBB, XBB + "_tau030")
REFERENCE_WPS = (0.369, 0.90, 0.99)


def xbb_score(col):
    # Same float32 addition order as globalParT3_XbbVsQCDTopW in upstream fatjet_base.
    xbb = col["globalParT3_Xbb"]
    denom = xbb.copy()
    for component in PROBS[1:]:
        denom += col["globalParT3_" + component]
    return np.divide(xbb, denom, out=np.full_like(xbb, -999.), where=denom > 0)


def book(split_axes=None):
    group = hist.axis.Integer(0, 4, name="group", underflow=False, overflow=False)
    result = {name: hist.Hist(group, hist.axis.Regular(50 if name in (PASS, FAIL) else 100,
                                                       0., 1., name="score"), storage=hist.storage.Weight())
              for name in NAMES}
    for field, axis in (split_axes or {}).items():
        for region in ("pass", "fail"):
            result[f"{field}_Dtqq_{region}_tau030"] = hist.Hist(group, axis, storage=hist.storage.Weight())
    return result


def fill(path, sample, norm, wp, maps, accumulators, split_fields=()):
    is_data = sample == "DATA_BTagMu"
    columns = ["Dtqq", "BBvsCC", "tau21", "weight_before_sumgen", *("globalParT3_" + c for c in PROBS)]
    columns.extend(field for field in split_fields if field != "D0")
    if "D0" in split_fields:
        columns.append("globalParT3_Xcc")
    if not is_data:
        columns.append("hadronFlavour")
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
        if not is_data:
            # The upstream three-way stack combines b+bb and c+cc.
            had = col["hadronFlavour"]
            group = np.select((had < 4, had == 5, had == 4), (1, 2, 3), default=-1)
            if (group < 0).any():
                raise ValueError(f"{path}: unclassified MC flavour")
        base = col["weight_before_sumgen"] / norm
        weights = {"Before": base}
        for key, corr in maps.items():
            coords = [col[i.name.removeprefix("FatJetGood_")] for i in corr.inputs[3:]]
            weights[key] = base * corr.evaluate("inclusive", "nominal", "nominal", *coords)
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


def draw(name, h, scheme, wp, path):
    data, light, bottom, charm = (h[i, :] for i in range(4))
    mc = light + bottom + charm
    edges, centers = data.axes[0].edges, data.axes[0].centers
    d, m = data.values(), mc.values()
    ed, em = np.sqrt(data.variances()), np.sqrt(mc.variances())
    field, _, region = name.partition("_Dtqq_")
    bb_wp = wp["bb_vs_cc_wp"]
    dt_wp = wp["dtqq_wp"]
    tau_label = rf"$\tau_{{21}}<{wp['tau21_wp']:.2f}$"
    if region:
        condition = r"\geq" if region == "pass_tau030" else "<"
        title = tau_label + rf", $D_{{tqq}}{condition} {dt_wp}$"
        xlabel = "BBvsCC" if field == "BBvsCC" else data.axes[0].label
    else:
        title = "Inclusive μ-tag probes" if name == XBB else tau_label + ", inclusive in tagger"
        xlabel = r"GloParT3 $X_{bb}$ vs QCD + top + $X_{qq}+X_{cs}$"
    fig, (ax, ratio) = plt.subplots(2, 1, figsize=(8.3, 7), sharex=True, layout="constrained",
                                    gridspec_kw={"height_ratios": [3.3, 1]})
    baseline = np.zeros_like(m)
    for curve, label, color in ((light, "Light", "#b92f15"), (bottom, "b + bb", "#3889c5"),
                                (charm, "c + cc", "#efa126")):
        top = baseline + curve.values()
        ax.stairs(top, edges, baseline=baseline, fill=True, color=color, label=label)
        baseline = top

    def band(axis, y, err):
        axis.fill_between(edges, np.r_[y - err,(y - err)[-1]], np.r_[y + err,(y + err)[-1]],
                          step="post", facecolor="none", edgecolor="0.45", hatch="////", linewidth=0,
                          label="MC stat.")

    band(ax, m, em)
    ax.errorbar(centers[d > 0], d[d > 0], yerr=ed[d > 0], color="black", fmt=".", ms=3, lw=.7, label="BTagMu data")
    good = m > 0
    rr = np.divide(d, m, out=np.full_like(m, np.nan), where=good)
    band(ratio, np.ones_like(m), np.divide(em, m, out=np.full_like(m, np.nan), where=good))
    ratio.errorbar(centers[good], rr[good], yerr=ed[good] / m[good], color="black", fmt=".", ms=3, lw=.7)
    ratio.axhline(1, color="0.35", lw=.8)
    marks = [(bb_wp, f"cc | bb  {bb_wp:.2f}")] if name == PASS else []
    if not region:
        marks = list(zip(REFERENCE_WPS, ("L 0.369", "M 0.90", "T 0.99")))
    for x, label in marks:
        for panel in (ax, ratio):
            panel.axvline(x, color="#7e55a0", lw=1.2, ls="--")
        ax.text(x - .005, .035, label, rotation=90, color="#643b83", ha="right", va="bottom",
                transform=ax.get_xaxis_transform(), fontsize=9,
                bbox=dict(facecolor="white", edgecolor="none", alpha=.88, pad=1))
    ax.set_yscale("log")
    positive = np.r_[d[d > 0], m[good]]
    ax.set_ylim(max(0.1, positive.min() * .45), positive.max() * 7)
    ax.set(ylabel="Probes / bin", title=title)
    ax.legend(loc="upper center", ncol=3, fontsize=9, frameon=False)
    ax.text(0, 1.065, "CMS Work in progress", transform=ax.transAxes, weight="bold")
    ax.text(1, 1.065, "2024 · 13.6 TeV · " + scheme, transform=ax.transAxes, ha="right")
    xmax = wp["tau21_wp"] if field == "tau21" else edges[-1]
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("map_dir", type=Path)
    args = parser.parse_args()
    run(args.manifest, args.map_dir)
