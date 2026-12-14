"""Derive additional AK8 shape maps from complete MC inputs and frozen first-pass data."""
import argparse
import contextlib
import csv
import json
from pathlib import Path

import numpy as np
from coffea.util import load
from correctionlib import CorrectionSet

from mutag_calib.scripts.compute_3d_reweighting import pt_reweighting
from ttHcc_calib.make_maps import CATALOG, check_annual_input, inclusive_groups
from ttHcc_calib.processors.templates import SHAPE_LABELS, check_shape_histograms, frozen_groups
from ttHcc_calib.validation_maps import adjacent_groups, bounds, contents, store_contents, update_group, variation_parts

VARIABLE = "FatJetGood_pt_eta_tau21"
KEY = VARIABLE + "_corr_2024"
RAW = VARIABLE + "_2024_reweighting.json"
ADJACENT = VARIABLE + "_2024_adjacent_reweighting.json"
WITH_SHAPES = VARIABLE + "_2024_adjacent_with_shapes.json"


def shapes(payload):
    return payload["corrections"][0]["data"]["content"][0]["value"]["content"]


def pool_shape(shape, data, qcd_hist, background, csv_path):
    parts = variation_parts(shape)
    arrays = {key: contents(nodes) for key, nodes in parts.items()}
    edges = parts["nominal"][0]["edges"]
    sub = data.values() - background.values()
    vsub = data.variances() + background.variances()
    qcd, vqcd = qcd_hist.values(), qcd_hist.variances()
    base = frozen_groups(csv_path, edges)

    def moments(cells):
        ix = tuple(zip(*cells))
        return ix, sub[ix].sum(), vsub[ix].sum(), qcd[ix].sum(), vqcd[ix].sum()

    groups, unsupported = {}, []
    for group_id, cells in base.items():
        _, num, vn, den, vd = moments(cells)
        if den > 0 and den**2 >= 10 * vd and num > 2 * np.sqrt(vn):
            groups[group_id] = cells
        else:
            unsupported.append(group_id)
    negative = arrays["nominal"] < 0
    reserved = [cell for cells in groups.values() for cell in cells]
    for cell in reserved:
        negative[cell] = False
    new_groups = adjacent_groups(negative, sub, vsub, qcd, vqcd, reserved)
    groups.update(enumerate(new_groups, max(base, default=0) + 1))
    rows = []
    for group_id, cells in groups.items():
        ix, num, vn, den, vd = moments(cells)
        weight = num / den
        sigma = np.sqrt(vn + weight**2 * vd) / den
        update_group(arrays, ix, weight, sigma)
        rows.extend(dict(shape=shape["key"], group_id=group_id, **bounds(cell, edges),
                         weight=weight, sigma=sigma, within_group_covariance=sigma**2) for cell in cells)
    store_contents(parts, arrays)
    summary = dict(groups=len(groups), unsupported_frozen_groups=unsupported, additional_groups=len(new_groups),
                   negative_remaining=int(np.count_nonzero(arrays["nominal"] < 0)))
    return rows, summary


def map_inputs(firstpass, shifted_path):
    first = load(str(firstpass / "output_all.coffea"))
    shifted = load(str(shifted_path))
    catalog = json.loads(CATALOG.read_text())
    is_data = lambda ds: catalog[ds]["metadata"]["sample"] == "DATA_BTagMu"
    check_annual_input(first, catalog)
    expected = {ds: n for ds, n in first["cutflow"]["initial"].items() if not is_data(ds)}
    if shifted["cutflow"]["initial"] != expected:
        raise ValueError("JES/JER map input must contain precisely the first-pass MC event coverage.")
    for ds in expected:
        np.testing.assert_allclose(first["sum_genweights"][ds], shifted["sum_genweights"][ds], rtol=1e-8, atol=1e-10)
    check_shape_histograms(shifted["variables"][VARIABLE])
    mixed = {
        "cutflow": {"presel": {**first["cutflow"]["presel"], **shifted["cutflow"]["presel"]}},
        "datasets_metadata": first["datasets_metadata"],
        "variables": {VARIABLE: {**{k: v for k, v in first["variables"][VARIABLE].items() if k.startswith("DATA")},
                                 **shifted["variables"][VARIABLE]}},
    }
    grouped = inclusive_groups(mixed, VARIABLE, catalog)
    dc, qcd, bg = [sum(grouped[name].values()) for name in ("DATA_BTagMu", "QCD_MuEnriched", "VJets_top")]
    data = dc[{"cat": "inclusive", **({"era": sum} if "era" in dc.axes.name else {})}]
    return {**mixed, "variables": {VARIABLE: grouped}}, data, qcd, bg


def derive(firstpass, shifted_path, dest):
    inputs, data, qcd, bg = map_inputs(firstpass, shifted_path)
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "derive.log").open("w") as log, contextlib.redirect_stdout(log):
        pt_reweighting(inputs, VARIABLE, str(dest), data_year="2024", mc_year="2024")
    raw = json.loads((dest / RAW).read_text())
    frozen = firstpass / "qcd_reweighting_v1/validation/negative_weights"
    nominal = json.loads((frozen / ADJACENT).read_text())
    rows, report = [], {}
    for shape in shapes(raw):
        key = shape["key"]
        if key == "nominal":
            continue
        sl = {"cat": "inclusive", "variation": key}
        additions, report[key] = pool_shape(shape, data, qcd[sl], bg[sl], frozen / "merged_groups.csv")
        shapes(nominal).append(shape)
        rows.extend(additions)
    if not report:
        raise ValueError("No JES/JER variation axis found in supplemental input.")
    path = dest / WITH_SHAPES
    path.write_text(json.dumps(nominal, separators=(",", ":"), allow_nan=False) + "\n")
    corr = CorrectionSet.from_file(str(path))[KEY]
    for key in ("nominal", *report):
        corr.evaluate("inclusive", key, "nominal", 0, 340., 0., 0.3)
    if rows:
        with (dest / "shape_groups.csv").open("w") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
    (dest / "shape_map_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(path, flush=True)


def weighted_qcd(h, corr, variation):
    """Evaluate one factor per map cell, clamping flow bins as in the second pass."""
    pos, pt, eta, tau = h.axes
    grid = np.meshgrid(np.arange(pos.size), pt.centers, eta.centers, tau.centers, indexing="ij")
    factors = corr.evaluate("inclusive", variation, "nominal", *(x.ravel() for x in grid))
    padding = [(int(a.traits.underflow), int(a.traits.overflow)) for a in h.axes]
    factors = np.pad(factors.reshape(h.shape), padding, mode="edge")
    result = h.copy()
    view = result.view(flow=True)
    view.value *= factors
    view.variance *= factors**2
    return result


def plot(firstpass, campaign):
    """Compare each shifted total MC prediction to the same BTagMu data."""
    from ttHcc_calib.qcd_reweighting import draw
    from ttHcc_calib.template_plots import TemplatePlots, write_csv

    _, data, qcd, background = map_inputs(firstpass, campaign / "output_all.coffea")
    corr = CorrectionSet.from_file(str(campaign / "maps" / WITH_SHAPES))[KEY]
    output = campaign / "plots"
    rows = []
    for key in ("nominal", *SHAPE_LABELS):
        folder = output / key
        folder.mkdir(parents=True, exist_ok=True)
        name = key.removeprefix("AK8PFPuppi_").replace("JES_Total", "JES ").replace("JER", "JER ")
        sel = {"cat": "inclusive", "variation": key}
        raw, bg = qcd[sel], background[sel]
        total = {"Before": raw + bg, "3D": weighted_qcd(raw, corr, key) + bg}
        title = f"2024 inclusive μ-tag · {name} · adjacent 3D"
        for axis in data.axes.name[1:]:
            field = axis.removeprefix("FatJetGood_")
            obs = data.project(axis)
            mc = {label: h.project(axis) for label, h in total.items()}
            draw(field, obs, mc, folder, title=title)
            y = obs.values()
            for label, pred in mc.items():
                z = pred.values()
                rows.append(dict(variation=key, variable=field, weight=label, visible_data=y.sum(),
                                 visible_mc=z.sum(), sumw2=pred.variances().sum(),
                                 abs_residual_over_data=abs(y - z).sum() / y.sum()))
        plotter = TemplatePlots(folder, f"{name} · adjacent 3D", None)
        for a, b in (("pt", "eta"), ("pt", "tau21"), ("eta", "tau21")):
            axes = (f"FatJetGood_{a}", f"FatJetGood_{b}")
            hists = {"DATA_BTagMu": data.project(*axes), "MC": total["3D"].project(*axes)}
            plotter.heatmap(hists, a + "_" + b, "inclusive", "all_tau", Path(a + "_" + b), ratio_range=(0., 2.))
    write_csv(output / "comparison.csv", rows)
    print(output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("firstpass", type=Path)
    cli.add_argument("shifted_coffea", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    derive(args.firstpass, args.shifted_coffea, args.output)
