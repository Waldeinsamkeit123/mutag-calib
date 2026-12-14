import unittest
from importlib.resources import files
from unittest.mock import patch

import awkward as ak
import numpy as np
from coffea.nanoevents.methods import nanoaod
from coffea.processor import accumulate
from omegaconf import OmegaConf
from pocket_coffea.lib.cut_functions import get_nObj_min

from ttHcc_calib.configs.reweighting import cfg
from ttHcc_calib.processors.reweighting import DtqqReweightProcessor, d0_score, dtqq_regions


class ProbeSelectionTest(unittest.TestCase):
    def test_2024_upstream_parameters_and_tthcc_jet_id(self):
        params = cfg.parameters
        directory = files("mutag_calib") / "configs/params"
        for name, key in (("triggers_run3", "HLT_triggers"), ("triggers_prescales_run3", "HLT_triggers_prescales")):
            official = OmegaConf.load(directory / f"{name}.yaml")
            self.assertEqual(params[key]["2024"], official[key]["2024"])
        objects = OmegaConf.load(directory / "object_preselection.yaml").object_preselection
        self.assertEqual(params.object_preselection.Muon, objects.Muon)
        self.assertEqual(params.object_preselection.FatJet, OmegaConf.merge(objects.FatJet, {"jetId": 4}))

    def test_run3_map_and_display_binning(self):
        from mutag_calib.configs.pt_reweighting.ptreweighting_run3 import variables as official
        from pocket_coffea.lib.hist_manager import get_hist_axis_from_config
        from ttHcc_calib.configs.templates import make_config

        second = make_config()
        for suffix in ("phi", "mass", "pt", "pt_eta", "pt_eta_tau21", "pt_eta_tau21_bintau05",
                       "tau21", "msoftdrop_raw", "ptrel_leadmuon"):
            name = "FatJetGood_" + suffix
            self.assertIsNot(cfg.variables[name], official[name])
            self.assertIsNot(cfg.variables[name], second.variables[name])
            ours = cfg.variables[name].axes
            upstream = official[name].axes
            self.assertEqual([a.name for a in ours], [a.name for a in upstream])
            for current, reference in zip(ours, upstream):
                a, b = map(get_hist_axis_from_config, (current, reference))
                self.assertIs(type(a), type(b))
                np.testing.assert_array_equal(a.edges, b.edges)
                self.assertEqual(a.traits, b.traits)
                if suffix.startswith("pt_eta") and current.field != "pos":
                    field = "tau21_fine" if suffix.endswith("bintau05") and current.field == "tau21" else current.field
                    np.testing.assert_array_equal(a.edges, cfg.parameters.ttHcc.binning[field])
        self.assertNotEqual(cfg.variables["FatJetGood_pt_eta"].only_categories, ["inclusive"])
        self.assertEqual(second.variables["FatJetGood_pt_eta"].only_categories, ["inclusive"])

    def test_d0_does_not_depend_on_the_top_score(self):
        jets = ak.zip({"globalParT3_Xbb": [[0.25, 0.0]],
                       "globalParT3_Xcc": [[0.5, 0.0]],
                       "globalParT3_QCD": [[0.25, 0.0]]})
        self.assertEqual(ak.to_list(d0_score(jets)), [[0.75, -1.0]])

    def test_empty_skim_and_empty_preselection_keep_complete_cutflow(self):
        def skim(pts):
            proc = object.__new__(DtqqReweightProcessor)
            proc._year, proc._dataset, proc._sample, proc._isMC = "2024", "test", "QCD", True
            proc._skim = [get_nObj_min(1, 200, "FatJet", name="input_pt")]
            proc.params, proc.output = {}, {"cutflow": {"skim": {}, "presel": {}}}
            proc.events = ak.zip({"FatJet": ak.zip({"pt": pts})}, depth_limit=1)
            proc.skim_events()
            return proc

        empty = skim([[100.], []])
        self.assertFalse(empty.has_events)
        flow = empty.output["selection_cutflow"]["test"]
        self.assertEqual(flow["invalid"], {"events": 0, "jets": 0})

        no_probes = skim([[350.]])
        no_probes._record("ak8_pt_eta", 1, 1)
        no_probes.events["nProbe"] = ak.Array([0])
        no_probes._preselections = [get_nObj_min(1, coll="Probe")]
        no_probes.apply_preselections("nominal")
        self.assertFalse(no_probes.has_events)
        for chunks in ([empty.output, no_probes.output], [no_probes.output, empty.output]):
            merged = accumulate(chunks)["selection_cutflow"]["test"]
            self.assertEqual(merged["input"], {"events": 3, "jets": 2})
            self.assertEqual(merged["ak8_pt_eta"]["jets"], 1)
            self.assertEqual(merged["x2p_window"]["jets"], 0)
            self.assertEqual(list(merged), list(flow))

    def test_dtqq_working_point_and_invalid_inputs(self):
        threshold = np.float32(0.7874)
        below = np.nextafter(threshold, np.float32(0))
        above = np.nextafter(threshold, np.float32(1))
        xcc = np.array([below, threshold, above, .2, 0, 0, 0, .8, .8], dtype=np.float32)
        xbb = np.array([0, 0, 0, .8, 1, 0, 0, 0, 0], dtype=np.float32)
        qcd = np.array([1-below, 1-threshold, 1-above, 0, 0, 1, 0, np.nan, 0], dtype=np.float32)
        top = np.array([0]*8 + [1.01], dtype=np.float32)
        jets = ak.zip(dict(globalParT3_Xbb=xbb, globalParT3_Xcc=xcc,
                           globalParT3_QCD=qcd, globalParT3_TopbWqq=top))
        score, _, region = dtqq_regions(jets, 0.7874, .80)
        self.assertEqual(ak.to_numpy(score).dtype, np.float32)
        # Pepper's float32 ratio .8 / (.8+.2) is just above the float64 BB boundary.
        self.assertEqual(ak.to_list(region), [0, int(float(threshold) >= .7874), 1, 2, 2, 0, -1, -1, -1])

    def test_muon_and_sv_ownership_before_x2p(self):
        def vectors(eta, pt, name="PtEtaPhiMLorentzVector", **fields):
            zeros = ak.zeros_like(ak.Array(pt))
            return ak.zip(dict(pt=pt, eta=eta, phi=zeros, mass=zeros+1, **fields),
                          with_name=name, behavior=nanoaod.behavior)

        jets = vectors([[1., 0., .6], [0., .5]], [[600., 500., 400.], [500., 400.]],
                       msoftdrop=[[60.]*3, [60.]*2], tau1=[[1.]*3, [1.]*2],
                       tau2=[[.25]*3, [.25]*2], mass_raw=[[100.]*3, [40., 100.]],
                       globalParT3_massCorrX2p=[[1.]*3, [1.]*2])
        for score, value in (("Xbb", .1), ("Xcc", .8), ("QCD", .1), ("TopbWqq", 0.)):
            jets = ak.with_field(jets, ak.full_like(jets.pt, value), "globalParT3_" + score)
        muons = vectors([[.55], [.0, .55]], [[10.], [12., 8.]],
                        tightId=[[True], [True, True]], pfRelIso04_all=[[.5], [.5, .5]])
        sv = vectors([[.1], [.1]], [[5.], [5.]], name="SecondaryVertex",
                     pAngle=[[.2], [.2]], dxySig=[[4.], [4.]])
        proc = object.__new__(DtqqReweightProcessor)
        proc._year, proc._dataset, proc._isMC, proc.output = "2024", "test", False, {}
        proc.params = OmegaConf.create({"ttHcc": {"mass_window": [50, 200], "dtqq_wp": .7874,
                                                   "bb_vs_cc_wp": .8, "tau21_wp": .30},
                                        "object_preselection": {
                                            "FatJet": {"pt": 300, "eta": 2.4, "msd": 30, "nmu": 1},
                                            "Muon": {"pt": 5, "eta": 2.4, "iso": .15, "id": "tightId"}}})
        proc.events = ak.zip({"FatJet": jets, "Muon": muons, "SV": sv,
                              "Electron": ak.zip({"eta": [[], []], "deltaEtaSC": [[], []]})}, depth_limit=1)
        with patch("mutag_calib.workflows.fatjet_base.jet_selection",
                   return_value=(jets, ak.ones_like(jets.pt, dtype=bool))):
            proc.apply_object_preselection("nominal")
        # The first event's only muon belongs to jet three. The second has two tagged jets.
        self.assertEqual(ak.to_list(proc.events.FatJetGood.pos), [[], [0, 1]])
        self.assertEqual(ak.to_list(proc.events.nProbe), [0, 1])
        proc.events = proc.events[proc.events.nProbe > 0]
        # The SV is closer to the leading muon-tagged jet that fails the mass window.
        with np.errstate(divide="ignore"):
            proc.define_common_variables_after_presel("nominal")
        self.assertEqual(ak.to_list(proc.events.FatJetGood.pos), [[1]])
        self.assertEqual(ak.to_list(proc.events.FatJetGood.nSVMatchedToFatJetGood), [[0]])
        flow = proc.output["selection_cutflow"]["test"]
        self.assertEqual(flow["Rcc"], {"events": 1, "jets": 1})
        self.assertEqual(sum(flow[r]["jets"] for r in ("Rcc", "Rbb", "RF", "invalid")),
                         flow["x2p_window"]["jets"])


if __name__ == "__main__":
    unittest.main()
