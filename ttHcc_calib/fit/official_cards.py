"""Adapt the frozen Dtqq axes to the upstream mu-tag single-WP card writer."""
import argparse
import json
from pathlib import Path

import hist
import numpy as np
from coffea.util import load, save
from mutag_calib.scripts import create_datacards as up

from ttHcc_calib.template_plots import DATA, TAGGED, SV, nominal_keys, shape_templates
from ttHcc_calib.processors.templates import SHAPE_LABELS, SV_TEMPLATE

PTS = (300, 350, 425)
WEIGHTS = ("pileup", "sf_partonshower_isr", "sf_partonshower_fsr")
JET_SOURCES = tuple(v.removesuffix("Up") for v in SHAPE_LABELS if v.endswith("Up"))
YEARS = ["2024"]
GROUPS = ("light", "c", "b")
PAIR = ("dt-pass", "dt-fail")


def tagged_cells(h):
    """Merge the two probe positions, keeping Rcc, Rbb and RF in card order."""
    return h[{"pos": sum}].view()[[h.axes["cat"].index(r) for r in TAGGED]]


def project(source, shapes=None):
    """Keep the visible mass/tau grid. The two extra categories are a separate pass/fail check."""
    out = load(str(source))
    raw = out["variables"][SV_TEMPLATE]
    shifted = None
    if shapes is not None:
        shifted = shape_templates(out, load(str(shapes)))
        def mc_keys(source):
            return {(k, ds) for k in nominal_keys(source) if k != DATA for ds in source[k]}
        if mc_keys(raw) != mc_keys(shifted):
            raise ValueError("JES/JER and nominal SV templates have different MC dataset/flavor coverage")
    samples = up.categorize_samples(out["cutflow"])
    print(samples, flush=True)
    years = out["datasets_metadata"]["by_datataking_period"]["2024"]
    print(list(years)[:5], flush=True)
    projected = {pt: {} for pt in PTS}
    ps = set()
    for key in nominal_keys(raw):
        for ds, h in raw[key].items():
            tau = h.axes["tau21"].edges
            assert all(cut in tau for cut in up.TAU21_VALUES)
            cat = hist.axis.StrCategory([*TAGGED, *PAIR], name="cat")
            axes = [cat]
            data = key == DATA
            if not data:
                labels = ["nominal"] + [name + shift for name in WEIGHTS for shift in ("Up", "Down")]
                variations = labels + (list(SHAPE_LABELS) if shifted is not None else [])
                axes.append(hist.axis.StrCategory(variations, name="variation"))
                if "sf_partonshower_isrUp" in h.axes["variation"]:
                    ps.add(ds)
                else:
                    labels = [v if v.startswith("pileup") else "nominal" for v in labels]
            axes.extend([h.axes[SV], hist.axis.Variable(tau, name="FatJetGood.tau21")])
            # Sum both probe positions. For samples without PS weights keep nominal in each PS variation.
            cells = tagged_cells(h)
            if not data:
                cells = cells[:, [h.axes["variation"].index(v) for v in labels]]
                if shifted is not None:
                    alt = shifted[key][ds]
                    if h.axes[2:] != alt.axes[2:]:
                        raise ValueError(f"JES/JER binning differs for {key} {ds}")
                    # Only take the four shifted spectra. Keep the original central value and PU/PS.
                    shifts = tagged_cells(alt)[:, [alt.axes["variation"].index(v) for v in SHAPE_LABELS]]
                    cells = np.concatenate((cells, shifts), axis=1)
            for i, pt in enumerate(PTS):
                dst = hist.Hist(*axes, storage=hist.storage.Weight())
                v = dst.view()
                v[:3] = cells[..., i, :, :]
                v[3] = v[0]
                v[4] = v[1] + v[2]
                projected[pt].setdefault(key, {})[ds] = dst
    print("PS", sorted(ps))
    return projected, samples, out["datasets_metadata"], out["cutflow"]


class ThreeRegionCard(up.DatacardMutag):
    """Two exclusive tagged yields per group. RF receives the compensating change."""
    def rate_parameters_section(self, passfail_ratio=None):
        lines = []
        for f in GROUPS:
            proc = f + "_2024"
            if self.category == "RF":
                a, b = passfail_ratio[proc]
                formula = f"(1+(1-@0)*{a:.14g}+(1-@1)*{b:.14g})"
                lines.append(f"rp_{f}_RF rateParam * {proc} {formula} SF_{f}_Rcc,SF_{f}_Rbb")
            else:
                lines.append(f"SF_{f}_{self.category} rateParam * {proc} 1 [0,5]")
        return "\n".join(lines)+"\n"


def card_inputs(h2, samples, reweight):
    points = {t: up.get_1d_histogram(h2, t) for t in up.TAU21_VALUES}
    if reweight:
        # Use the identical inclusive numerator and denominator as the pass/fail reference.
        _, w = up.get_1d_histogram_reweighed(h2, up.TAU21_NOMINAL, samples, YEARS, "dt", return_weights=True)
        for h1 in points.values():
            for key, datasets in h1.items():
                if key == DATA:
                    continue
                for h in datasets.values():
                    h.view().value[:] *= w
                    h.view().variance[:] *= w**2
    return points


def rebin(card, region, nominal_edges):
    h = card.histogram
    edges = h.axes[-1].edges
    mc = h.values()[:, 0].sum(0)
    if nominal_edges is None:
        starts = up.merge_low_stat_bins([mc], [h.variances()[:, 0].sum(0)], .30)
        # Signed MC may leave a negative component even when the sum passes the official test.
        # Merge with the neighbour with the larger yield for that component, never clip it.
        while True:
            values = np.add.reduceat(h.values(), starts, axis=-1)
            bad = np.argwhere(values < 0)
            if not len(bad):
                break
            f, s, i = bad[0]
            left = i and (i == len(starts)-1 or values[f,s,i-1] >= values[f,s,i+1])
            starts.pop(i if left else i+1)
    else:
        starts = np.searchsorted(edges, nominal_edges[:-1]).tolist()
    axis = hist.axis.Variable(edges[starts + [len(mc)]], name=SV)
    def merged(src):
        dst = hist.Hist(*src.axes[:-1], axis, storage=hist.storage.Weight())
        for name in ("value", "variance"):
            dst.view()[name][:] = np.add.reduceat(src.view()[name], starts, axis=-1)
            np.testing.assert_allclose(dst.view()[name].sum(-1), src.view()[name].sum(-1), atol=1e-9)
        return dst
    card.histogram = merged(h)
    card.data_obs = merged(card.data_obs)
    if (card.histogram.values() < 0).any():
        raise ValueError(f"{region}: negative template after rebinning")
    return dict(original_bins=len(mc), zero_mc=int((mc<=0).sum()), negative=int((h.values()<0).sum()),
                negative_nominal=int((h.values()[:,0]<0).sum()), starts=starts)


def build(pt, h2, samples, metadata, cutflow, folder, reference=None, pair=False, *, jets=False):
    regions = PAIR if pair else TAGGED
    mc, obs = up.define_processes(samples, YEARS)
    obs["data_obs"].samples = samples["data_obs"]
    points = card_inputs(h2, samples, reference is not None)
    central = points[up.TAU21_NOMINAL]
    keep = {"lumi", *WEIGHTS}
    if jets:
        keep.update(JET_SOURCES)
    records, cards = {}, {}
    for r in regions:
        suffix = r.split("-")[-1]
        tau = "tau21_var_" + suffix
        syst = up.define_systematics(YEARS, list(mc), tau21_var_region=suffix)
        syst = up.Systematics([v for k, v in syst.items() if k in keep or k == tau])
        h1 = {k: dict(ds) for k, ds in central.items()}
        up.add_tau21_variation_1d(h1, points[up.TAU21_VAR_DOWN], points[up.TAU21_VAR_UP],
                                  r, mc, YEARS, syst_name=tau)
        cls = up.DatacardMutag if pair else ThreeRegionCard
        card = cls(histograms=h1, datasets_metadata=metadata, cutflow=cutflow, years=YEARS,
                   mc_processes=mc, data_processes=obs, systematics=syst, category=r, verbose=False)
        audit = rebin(card, r, None if reference is None else reference["channels"][r]["edges"])
        h = card.histogram
        print("CHECK", pt, r, h.axes.name, list(h.axes[0]), "min", h.values().min(), "nneg",
              int((h.values()<0).sum()), "empty", int((h.values()[:,0].sum(0)==0).sum()), flush=True)
        y = card.data_obs.values()[0]
        v = h.values()[:, 0]
        assert list(h.axes[0]) == [f+"_2024" for f in GROUPS]
        assert (h.values().sum(-1)>0).all()
        np.testing.assert_allclose(h[:,tau+"Up",:].values().sum(1),v.sum(1))
        np.testing.assert_allclose(h[:,tau+"Down",:].values().sum(1),v.sum(1))
        records[r] = dict(rebin=audit, data=y.tolist(), prefit=v.tolist(), variance=h.variances()[:,0].tolist(),
                          edges=h.axes[-1].edges.tolist())
        if jets:
            records[r]["jet_shapes"] = {name: h[:, name, :].values().sum(0).tolist() for name in SHAPE_LABELS}
        cards[r] = card
    rates = np.array([np.sum(c["prefit"],axis=1) for c in records.values()])
    ratios = reference["ratios"] if reference is not None else {
        f+"_2024": (u[0]/u[1] if pair else (u[:-1]/u[-1]).tolist()) for f,u in zip(GROUPS,rates.T)}
    for r, card in cards.items():
        card.dump(folder/r, passfail_ratio=ratios if r==regions[-1] else None)
    spec = dict(pt=pt, channels=records, groups=GROUPS, ratios=ratios)
    (folder/"model.json").write_text(json.dumps(spec, indent=2)+"\n")
    return spec


def main():
    p = argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--shapes", type=Path, help="Merged second-pass MC JES/JER output_all.coffea")
    args = p.parse_args()
    sources = {str(f.resolve()): f.stat().st_mtime_ns for f in (args.source, args.shapes) if f}
    cached = load(str(args.cache)) if args.cache.is_file() else {}
    if not isinstance(cached, dict) or cached.get("sources") != sources:
        cached = dict(sources=sources, inputs=project(args.source, args.shapes))
        save(cached, str(args.cache))
    projected, samples, metadata, cutflow = cached["inputs"]
    jets = args.shapes is not None
    for pt in (350, 300, 425):
        inputs = pt, projected[pt], samples, metadata, cutflow
        folder = args.output/f"pt{pt}"
        ratios = build(*inputs, folder/"nominal", jets=jets)
        build(*inputs, folder/"reweight", reference=ratios, jets=jets)
        if pt == 350:
            build(*inputs, folder/"pair", pair=True, jets=jets)


if __name__ == "__main__":
    main()
