"""Build mutually exclusive ttHcc templates with probe-level QCD corrections."""
import csv
from functools import lru_cache

import awkward as ak
import numpy as np
from coffea.processor import column_accumulator
from correctionlib import CorrectionSet

from mutag_calib.workflows.mutag_processor import mutagAnalysisProcessor
from ttHcc_calib.processors.probe_table import FLAVORS
from ttHcc_calib.processors.reweighting import DtqqReweightProcessor

QCD = "QCD_MuEnriched"
SHAPE_LABELS = tuple(f"AK8PFPuppi_{key}{shift}" for key in ("JES_Total", "JER") for shift in ("Up", "Down"))
MAP_DIAGNOSTICS = ("qcd_original", "qcd_fine", "qcd_statUp", "qcd_statDown")
COUNTS = "FatJetGood_probe_count"
SV_TEMPLATE = "FatJetGood_logsumcorrSVmass_tau21"
ROW_TYPE = np.dtype([
    ("run", "u4"), ("luminosityBlock", "u4"), ("event", "u8"), ("source_entry", "i8"),
    ("jet_index", "i4"), ("pos", "i1"), ("region", "i1"), ("flavor", "i1"),
    ("sv_status", "i1"), ("nSV", "u2"), ("map_cell", "i2"), ("map_group", "i2"),
    ("pt", "f8"), ("eta", "f8"), ("tau21", "f8"), ("mreg_X2p", "f4"), ("msoftdrop", "f4"),
    ("sumcorrSVmass", "f4"), ("logsumcorrSVmass", "f4"), ("weight_before_sumgen", "f8"), ("map_factor", "f8"),
])


def check_shape_histograms(source):
    """Every MC histogram in the separate shape pass must have all four shifts."""
    for sample, datasets in source.items():
        for ds, h in datasets.items():
            labels = h.axes["variation"] if "variation" in h.axes.name else ()
            missing = set(SHAPE_LABELS).difference(labels)
            if missing:
                raise ValueError(f"{ds} {sample} missing JES/JER variations: {sorted(missing)}")


@lru_cache
def correction(path, key):
    return CorrectionSet.from_file(path)[key]


def map_cell(coords, edges):
    """Return the regular cell seen by correctionlib's clamp, in C axis order."""
    pos, *values = coords
    indices = tuple(np.clip(np.searchsorted(axis, value, side="right") - 1, 0, len(axis) - 2)
                    for axis, value in zip(edges, values))
    return np.ravel_multi_index((pos, *indices), (2, *(len(axis) - 1 for axis in edges)))


def frozen_groups(path, edges):
    """Decode the same adjacent cells for the probe table and the shifted maps."""
    groups = {}
    indices = [{value: i for i, value in enumerate(axis)} for axis in edges]
    with open(path, newline="") as stream:
        for row in csv.DictReader(stream):
            pos = ("leading", "subleading").index(row["position"])
            idx = tuple(table[float(row[field + "_lo"])] for table, field in zip(indices, ("pt", "eta", "tau21")))
            groups.setdefault(int(row["group_id"]), []).append((pos, *idx))
    return groups


@lru_cache
def group_ids(path, edges):
    lookup = np.full((2, *(len(axis) - 1 for axis in edges)), -1, dtype=np.int16)
    for group, cells in frozen_groups(path, edges).items():
        lookup[tuple(zip(*cells))] = group
    return lookup.ravel()


def sv_status(nsv, logmass, lo, hi):
    """0=no SV, 1=visible, 2=finite underflow, 3=finite overflow, 4=invalid."""
    return ak.where(nsv == 0, 0, ak.where(~np.isfinite(logmass), 4,
                    ak.where(logmass < lo, 2, ak.where(logmass >= hi, 3, 1))))


class DtqqTemplateProcessor(DtqqReweightProcessor):
    """Fill the same denominator as step one, with official SVs and local probe weights."""

    def apply_object_preselection(self, variation):
        super().apply_object_preselection(variation)
        jets = self.events.FatJetGood
        matched = self.events.MuonGoodMatchedToFatJetGood[jets.pos]
        lead = ak.firsts(matched, axis=2)
        jets = ak.with_field(jets, ak.fill_none(lead.pt, -1.), "muon_pt")
        self.events["FatJetGood"] = ak.with_field(jets, ak.fill_none(lead.eta, -5.), "muon_eta")

    def process_extra_after_presel(self, variation):
        jets = self.events.FatJetGood
        tpl = self.params.ttHcc_templates
        _, lo, hi = tpl.sv_logmass
        jets = ak.with_field(jets, sv_status(jets.nSVMatchedToFatJetGood, jets.logsumcorrSVmass, lo, hi),
                             "sv_status")
        jets = ak.with_field(jets, ak.values_astype(jets.pt >= tpl.high_pt, np.int8), "pt_tail")
        self.events["FatJetGood"] = jets
        maps = self.workflow_options["maps"]
        self.custom_histogram_weights = {}
        self.map_factor = ak.ones_like(jets.pt)
        if self._sample != QCD:
            return

        counts = ak.num(jets)
        coords = [ak.to_numpy(ak.flatten(jets[name])) for name in ("pos", "pt", "eta", "tau21")]
        corr = correction(maps["nominal"] if variation == "nominal" else maps["shapes"], maps["key"])
        self.map_factor = ak.unflatten(corr.evaluate("inclusive", variation, "nominal", *coords), counts)
        self.custom_histogram_weights = dict.fromkeys(self.cfg.variables, self.map_factor)
        if variation == "nominal":
            for name in MAP_DIAGNOSTICS:
                src = name.removeprefix("qcd_")
                if src in ("original", "fine"):
                    key = maps["key"].replace("_corr_2024", "_bintau05_corr_2024") if src == "fine" else maps["key"]
                    value = correction(maps[src], key).evaluate("inclusive", "nominal", "nominal", *coords)
                else:
                    value = corr.evaluate("inclusive", "nominal", src, *coords)
                self.custom_histogram_weights[f"{SV_TEMPLATE}_{name}"] = ak.unflatten(value, counts)
            if self.workflow_options.get("probe_table"):
                edges = tuple(tuple(self.params.ttHcc.binning[x]) for x in ("pt", "eta", "tau21"))
                self.map_cell = map_cell(coords, edges)
                self.map_group = group_ids(maps["groups"], edges)[self.map_cell]

    def fill_histograms_extra(self, variation):
        if variation == "nominal":
            return
        # PocketCoffea no_weights always fills "nominal". Fill the varied raw count
        # using the same category/subsample masks and probe coordinates.
        jets = self.events.FatJetGood
        # Flatten once per collection, then slice the aligned arrays for each group.
        def flat_mask(mask):
            return ak.to_numpy(ak.flatten(ak.broadcast_arrays(mask, jets.pt)[0]))

        categories = {name: flat_mask(mask) for name, mask in self._categories.get_masks()}
        coords = {axis.name: ak.to_numpy(ak.flatten(jets[axis.field])) for axis in self.cfg.variables[COUNTS].axes}
        for sub, mask in self._subsamples[self._sample].get_masks():
            hist = self.hists_manager.get_histogram(sub, COUNTS)
            flavor = flat_mask(mask)
            for category, selected in categories.items():
                keep = selected & flavor
                if keep.any():
                    hist.hist_obj.fill(cat=category, variation=variation,
                                       **{key: values[keep] for key, values in coords.items()})

    def fill_histograms(self, variation):
        if variation != "nominal":
            for sub in self._subsamples[self._sample].keys():
                self.hists_manager.get_histogram(sub, COUNTS).autofill = False
        # Reuse upstream's per-histogram weight dispatch without its tagger selection.
        mutagAnalysisProcessor.fill_histograms(self, variation)

    def rescale_sumgenweights(self, output):
        # PocketCoffea rescales all histogram variables, including no_weights.
        counts = output["variables"].pop(COUNTS, None)
        super().rescale_sumgenweights(output)
        if counts is not None:
            output["variables"][COUNTS] = counts

    def fill_column_accumulators_extra(self, variation):
        if not self.workflow_options.get("probe_table") or variation != "nominal":
            return
        jets = self.events.FatJetGood
        counts = ak.to_numpy(ak.num(jets))
        rows = np.empty(counts.sum(), dtype=ROW_TYPE)
        for name in ("run", "luminosityBlock", "event", "source_entry"):
            rows[name] = np.repeat(ak.to_numpy(self.events[name]), counts)
        for name in ("jet_index", "pos", "region", "sv_status", "pt", "eta", "tau21", "mreg_X2p", "msoftdrop",
                     "sumcorrSVmass", "logsumcorrSVmass"):
            rows[name] = ak.to_numpy(ak.flatten(jets[name]))
        rows["nSV"] = ak.to_numpy(ak.flatten(jets.nSVMatchedToFatJetGood))
        rows["map_factor"] = ak.to_numpy(ak.flatten(self.map_factor))
        rows["map_cell"] = self.map_cell if self._sample == QCD else -1
        rows["map_group"] = self.map_group if self._sample == QCD else -1
        rows["flavor"] = -1
        weight = np.ones(len(self.events))
        if self._isMC:
            weight = self.weights_manager.get_weight("inclusive")
            for i, flavor in enumerate(FLAVORS):
                mask = self._subsamples[self._sample].get_mask(flavor)
                rows["flavor"][ak.to_numpy(ak.flatten(mask))] = i
        rows["weight_before_sumgen"] = np.repeat(weight, counts)
        self.output["probe_rows"] = column_accumulator(rows)
