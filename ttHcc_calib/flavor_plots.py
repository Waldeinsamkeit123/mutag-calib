"""Standalone 2024 flavor stacks from the saved first-pass and tagger inputs."""
import csv
from html import escape
from pathlib import Path

import hist
import numpy as np
from coffea.util import load
from correctionlib import CorrectionSet

from .plot import FLAVOR_STAGES
from .qcd_reweighting import MAPS, inclusive_fields, load_maps
from .template_plots import (DATA, FLAVOR_VIEWS, PREFIX, QCD, SHAPE_LABELS, TemplatePlots,
                             grouped, plot_style, run as templates, write_csv)


def stack(plotter, hists, field, stem, detail, *, selection="all_tau", **kwargs):
    plotter.controls(hists, field, detail, selection, Path(stem), title=detail, views=FLAVOR_VIEWS, **kwargs)


def first_pass(parent, folder, wp, archived):
    qcd = parent/"qcd_reweighting_v1"
    plotter = TemplatePlots(folder, "First pass", wp)
    # Use the existing 10 GeV pT cache for the main production, not the wider map bins.
    raw = load(str(parent/"output_all.coffea"))
    fields = inclusive_fields(raw, parent)
    raw["variables"].update(load(str(parent/"output_pt_before.coffea"))["variables"])
    before = {PREFIX+f: raw["variables"][PREFIX+f] for f in fields}
    for scheme, suffix in {"Before": "before", **MAPS}.items():
        source = before if scheme == "Before" else load(str(qcd/"stacks"/suffix/"output_inclusive.coffea"))["variables"]
        for key, datasets in source.items():
            field = key.removeprefix(PREFIX)
            stack(plotter, grouped(datasets, "inclusive"), field, Path(suffix, field),
                  "Before QCD reweighting" if scheme == "Before" else f"QCD {scheme}", scales=("linear",))
    # The coarse pT closure has its own axis. Apply the 2D correction before projection.
    from .make_shape_maps import weighted_qcd
    corr = load_maps(qcd)["2D"]
    inputs = grouped(raw["variables"][PREFIX+"pt_eta"], "inclusive")
    for label in ("before", "pt_eta"):
        projected = {}
        for key, h in inputs.items():
            if label == "pt_eta" and key.startswith(QCD+"__"):
                h = weighted_qcd(h, corr, "nominal")
            projected[key] = h.project(h.axes.name[1])
        stack(plotter, projected, "pt", Path(label, "pt_map_bins"), f"Map bins · {label}")
    del before, raw
    if archived.is_file():
        for key, source in load(str(archived))["variables"].items():
            if key.startswith(PREFIX+"pt_eta"):
                continue
            field = key.removeprefix(PREFIX)
            stack(plotter, grouped(source, "inclusive"), field, Path("archive_20261202", field),
                  "Archive · 20261202 · before QCD", scales=("linear",))
    return plotter


def map_shapes(parent, shifted, folder, wp):
    from .make_shape_maps import KEY, VARIABLE, WITH_SHAPES, weighted_qcd
    plotter = TemplatePlots(folder, "First pass", wp)
    source = load(str(shifted/"output_all.coffea"))["variables"][VARIABLE]
    source[DATA] = load(str(parent/"output_all.coffea"))["variables"][VARIABLE][DATA]
    corr = CorrectionSet.from_file(str(shifted/"maps"/WITH_SHAPES))[KEY]
    for variation in ("nominal", *SHAPE_LABELS):
        raw = grouped(source, "inclusive", variation)
        for scheme in ("before", "adjacent_3D"):
            mc = {k: weighted_qcd(h, corr, variation) if scheme != "before" and k.startswith(QCD+"__") else h
                  for k, h in raw.items()}
            for axis in raw[DATA].axes.name[1:]:
                field = axis.removeprefix(PREFIX)
                title = variation.removeprefix("AK8PFPuppi_") + " · " + scheme.replace("_", " ")
                stack(plotter, {k: h.project(axis) for k, h in mc.items()}, field, Path(variation, scheme, field), title)
    return plotter


def from_arrays(edges, label, flavors, values, variances):
    """Name the source flavor axis explicitly."""
    output = {}
    for key, v, w in zip([DATA, *("MC__"+f for f in flavors)], values, variances, strict=True):
        h = hist.Hist(hist.axis.Variable(edges, name="x", label=label), storage=hist.storage.Weight())
        h.view().value[:] = v
        h.view().variance[:] = w
        output[key] = h
    return output


def validation(parent, folder):
    from .validation_taggers import TaggerStudy
    saved = load(str(parent/"qcd_reweighting_v1/validation/tagger_study/score_histograms.coffea"))
    study = TaggerStudy(saved["wp"], folder)
    study.hists = saved["hists"]
    plotter = TemplatePlots(folder, "Tagger validation", saved["wp"])
    for tau, score, key, h, _ in study.projections(plots_only=True):
        title, marks, label = study.description(score, key, tau)
        section = "reference_comparison" if key == "common_valid" else "tagger_study"
        for scheme, start in (("before", 6), ("pt_eta_tau21", 11)):
            raw = np.vstack((h[:1], h[1:6] + h[start:start+5]))
            hists = from_arrays(saved["edges"], label, saved["flavors"], raw[:, 0], raw[:, 1])
            stem = Path(section, scheme, f"{score}_{key}_{'tau030' if tau else 'inclusive'}")
            plotter.label = "Before QCD" if start == 6 else "Standard 3D"
            stack(plotter, hists, score, stem, title, selection="tau030" if tau else "all_tau",
                  scales=("linear", "log"), marks=marks)
    return plotter


def taggers(parent, folder, manifest):
    from .tagger_diagnostics import NAMES, five_flavor_histograms, description
    cache = folder/"five_flavor.coffea"
    if not cache.is_file():
        five_flavor_histograms(manifest, parent/"qcd_reweighting_v1", cache)
    saved = load(str(cache))
    wp = saved["wp"]
    plotter = TemplatePlots(folder, "", wp)
    for scheme, suffix in {"Before": "before", **MAPS}.items():
        plotter.label = "Before QCD" if scheme == "Before" else f"QCD {scheme}"
        for name, h in saved["tables"][scheme].items():
            if name not in NAMES and scheme != "3D":
                continue
            title, xlabel, marks, xmax = description(name, h.axes[1], wp)
            edges = h.axes[1].edges
            inputs = from_arrays(edges, xlabel, saved["flavors"], h.values(), h.variances())
            stack(plotter, inputs, name, Path(suffix, name), title, marks=[x for x, _ in marks],
                  selection="tau030" if name.endswith("_tau030") else "all_tau",
                  scales=("log",), xlim=(edges[0], xmax))
    return plotter


def write_index(dest):
    """Pair the two views from the stage manifests without walking the plot directories."""
    rows = {}
    for stage in FLAVOR_STAGES:
        index = dest/stage/"flavor_index.csv"
        if not index.is_file():
            continue
        with index.open() as stream:
            for item in csv.DictReader(stream):
                if item["status"] != "written":
                    continue
                name = item["png"].split("/", 1)[1].removesuffix(".png")
                row = rows.setdefault((stage, name), dict(stage=stage, plot=name))
                for fmt in ("png", "pdf"):
                    row[f'{item["grouping"]}_{fmt}'] = f"{stage}/{item[fmt]}"
    write_csv(dest/"plots_index.csv", rows.values())
    page = ["""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>2024 Dtqq · μ-tag flavor plots</title>
<style>
body{font:15px system-ui,sans-serif;max-width:1150px;margin:2em auto;color:#18324b;padding:0 1em}
table{width:100%;border-collapse:collapse}td,th{padding:.55em;text-align:left;border-bottom:1px solid #dde3ed}
th{position:sticky;top:0;background:#edf4fa}tr:hover{background:#f3f9fc}
a{color:#00599c}input{padding:.65em;width:21em;max-width:80%}code{overflow-wrap:anywhere}
</style>
<h1>2024 Dtqq · μ-tag 单图</h1>
<p>五类为 l、c、cc、b、bb。三组为 l、c+cc、b+bb。每个链接只打开一种分组。</p>
<p><input type="search" placeholder="搜索变量或路径，例如 Rcc tau030 muon_pt"
oninput="let q=this.value.toLowerCase().split(/ +/); for(let r of document.querySelectorAll('tbody tr')) r.hidden=!q.every(w=>r.textContent.toLowerCase().includes(w))">
 · <a href="plots_index.csv">下载索引</a></p>
<table><thead><tr><th>阶段</th><th>图名</th><th>5-flavor</th><th>3-flavor</th></tr></thead><tbody>"""]
    for (stage, name), row in rows.items():
        page.append(f"<tr><td>{stage}</td><td><code>{escape(name)}</code></td>")
        for view in FLAVOR_VIEWS:
            links = [f'<a href="{escape(row[key])}">{fmt.upper()}</a>'
                     for fmt in ("png", "pdf") if (key := f"{view}_{fmt}") in row]
            page.append("<td>" + " · ".join(links) + "</td>")
        page.append("</tr>")
    page.append("</tbody></table></html>")
    (dest/"index.html").write_text("\n".join(page), encoding="utf-8")


def run(base, dest, stages):
    """Produce independent views for the frozen Dtqq 2024 campaigns, leaving the originals intact."""
    from .configs.reweighting import cfg
    wp = cfg.parameters.ttHcc
    parent = base/"pocketcoffea/Dtqq_2024_20261204_gpart"
    shifted = base/"pocketcoffea/Dtqq_2024_map_shapes_20261211_v1"
    archived = base/"pocketcoffea/archive/Dtqq_2024_20261202_v1/output_all.coffea"
    manifest = Path.home()/".mutag-condor"/parent.name/"manifest.json"
    plot_style()
    for stage in stages:
        print("Drawing", stage, flush=True)
        folder = dest/stage
        folder.mkdir(parents=True, exist_ok=True)
        if stage == "templates":
            source = base/"templates/Dtqq_2024_templates_20261211_v1/output_all.coffea"
            templates(source, folder, "Templates", flavors_only=True)
            continue
        if stage == "first_pass":
            plotter = first_pass(parent, folder, wp, archived)
        elif stage == "map_shapes":
            plotter = map_shapes(parent, shifted, folder, wp)
        elif stage == "tagger":
            plotter = taggers(parent, folder, manifest)
        elif stage == "validation":
            plotter = validation(parent, folder)
        write_csv(folder/"flavor_index.csv", plotter.index)
        print(stage, len(plotter.index), "standalone PNG/PDF pairs", flush=True)
    write_index(dest)
