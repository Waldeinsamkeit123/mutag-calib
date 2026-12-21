"""Second-pass map coverage, histogram projections and signed probe statistics."""
import csv
from pathlib import Path
import tempfile
import unittest

from hist import Hist
import numpy as np

from ttHcc_calib.processors.templates import SHAPE_LABELS, check_shape_histograms, group_ids, map_cell
from ttHcc_calib.template_plots import grouped, summarize


class TemplateTest(unittest.TestCase):
    def test_control_ratio_scale_is_fixed_for_sparse_and_populated_bins(self):
        from unittest.mock import patch
        from ttHcc_calib.template_plots import DATA, SV, TemplatePlots

        data = Hist.new.Reg(2, -2.4, -2, name=SV).Weight()
        mc = data.copy()
        data.fill([-2.3, -2.1])
        mc.fill([-2.3, -2.1], weight=[4., .01])
        plotter = TemplatePlots(Path("."), "test", {"dtqq_wp": .7874, "bb_vs_cc_wp": .8})
        with patch.object(plotter, "save") as save:
            for region, h in (("Rcc", mc), ("RF", data)):
                plotter.controls({DATA: data, "QCD_MuEnriched__bb": h}, SV, region, "all_tau", Path(SV))
                self.assertEqual(save.call_count, 6)
                self.assertEqual(len({call.args[1] for call in save.call_args_list}), 6)
                for call in save.call_args_list:
                    self.assertEqual(len(call.args[0].axes), 2)
                    self.assertEqual(len(call.args[5]), 1)
                    ax = call.args[0].axes[1]
                    self.assertEqual(ax.get_ylim(), (.5, 1.5))
                    np.testing.assert_allclose(ax.get_yticks(), [.5, 1., 1.5])
                    markers = {line.get_marker() for line in ax.lines} & {"v", "^"}
                    self.assertEqual(markers, {"v", "^"} if region == "Rcc" else set())
                save.reset_mock()
            grid = Hist.new.Reg(2, -2.4, -2, name=SV).Reg(1, 0, 1, name="tau21").Weight()
            grid.fill([-2.3], [.2])
            plotter.heatmap({DATA: grid, "MC": grid}, SV, "Rcc", "all_tau", Path(SV))
            ratio = save.call_args.args[0].axes[2].collections[0]
            self.assertEqual(ratio.get_clim(), (.5, 1.5))
            self.assertEqual(ratio.norm(1.), .5)
        np.testing.assert_allclose(mc.values(), [4., .01])

    def test_shard_merge_replays_float32_worker_and_rejects_a_wrong_denominator(self):
        from unittest.mock import patch
        from coffea.util import save
        from ttHcc_calib.batch.template_ops import merge

        weights = np.array([1.e8, 1., 1.], dtype=np.float32)
        records = {str(i): dict(dataset="mc", entrystart=0, entrystop=1, sum_genweights=w)
                   for i, w in enumerate(weights)}
        part = dict(file_ledger=records, cutflow={"initial": {"mc": 3}}, sum_genweights={"mc": weights[0]})
        with tempfile.TemporaryDirectory() as tmp, patch("ttHcc_calib.configs.templates.make_config") as cfg:
            cfg.return_value.processor_instance.postprocess.side_effect = lambda raw: raw
            manifest = dict(output=tmp, mode="map_shapes", probe_tables=False,
                            catalog={"mc": dict(isMC="True", nevents=3)},
                            jobs={"j0": dict(dataset="mc", files=3, events=3)})
            dest = Path(tmp) / "parts/j0.coffea"
            dest.parent.mkdir()
            part["sum_genweights"]["mc"] = weights[0] + np.float32(8.)
            save(part, str(dest))
            with self.assertRaisesRegex(ValueError, "normalization ledger"):
                merge(manifest)
            part["sum_genweights"]["mc"] = np.cumsum(weights)[-1]
            save(part, str(dest))
            merge(manifest)
            self.assertTrue((Path(tmp) / "output_all.coffea").exists())

    def test_map_projections_clamp_flows_and_scale_variance(self):
        from types import SimpleNamespace
        from ttHcc_calib.make_shape_maps import weighted_qcd

        h = (Hist.new.Int(0, 2, name="pos").Var([300, 400, 2500], name="pt")
             .Reg(1, -2.4, 2.4, name="eta").Reg(1, 0, 1, name="tau21").Weight())
        h.fill([0, 1], [350., 2600.], [0., 0.], [0.1, 1.], weight=[2., -1.])
        corr = SimpleNamespace(evaluate=lambda cat, shape, var, pos, pt, eta, tau: 1 + pos + (pt > 400))
        result = weighted_qcd(h, corr, SHAPE_LABELS[0])
        self.assertEqual(result.sum(flow=True).value, -1.)
        self.assertEqual(result.sum(flow=True).variance, 13.)
        self.assertEqual(h.sum(flow=True).value, 1.)

    def test_frozen_groups_have_the_same_clamped_cells_as_correctionlib(self):
        edges = ((250, 300, 400), (-2, 0, 2), (0, .3, 1))
        coords = ([0, 1, 1], [275, 300, 2500], [.2, 0., 2.4], [.1, .3, 1.2])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "groups.csv"
            path.write_text("group_id,position,pt_lo,eta_lo,tau21_lo\n7,subleading,300,0,0.3\n")
            labels = group_ids(path, edges)[map_cell(coords, edges)]
        np.testing.assert_array_equal(labels, [-1, 7, 7])

    def test_shape_coverage_and_mixed_weight_variations(self):
        def make(labels):
            h = Hist.new.StrCat(["RF"], name="cat").StrCat(labels, name="variation").Reg(1, 0, 1, name="x").Weight()
            for i, label in enumerate(labels):
                h.fill(cat="RF", variation=label, x=.2, weight=i + 1.)
            return h

        key = "VJets__cc"
        source = {key: {"dy_2024": make(["nominal", "ISRUp"]), "w_2024": make(["nominal"])}}
        self.assertEqual(grouped(source, "RF")[key].sum().value, 2)
        self.assertEqual(grouped(source, "RF", "ISRUp")[key].sum().value, 3)
        shifted = {key: {"dy_2024": make(["nominal", *SHAPE_LABELS])}}
        check_shape_histograms(shifted)
        shifted[key]["w_2024"] = make(["nominal", *SHAPE_LABELS[:-1]])
        with self.assertRaisesRegex(ValueError, SHAPE_LABELS[-1]):
            check_shape_histograms(shifted)

    def test_card_jet_variations_use_shifted_mc_only(self):
        from unittest.mock import patch
        from ttHcc_calib.fit import official_cards as cards
        from ttHcc_calib.processors.templates import SV_TEMPLATE

        key = "VJets__cc"

        def sample(weights):
            h = (Hist.new.StrCat(["RF", "Rbb", "Rcc"], name="cat")
                 .StrCat(list(weights), name="variation").Int(0, 2, name="pos")
                 .Var([300, 350, 425, 2500], name="template_pt").Reg(1, -1, 1, name=cards.SV)
                 .Var(sorted({0., *cards.up.TAU21_VALUES, 1.}), name="tau21").Weight())
            for variation, weight in weights.items():
                h.fill("Rcc", variation, [0, 1], 380., 0., .1, weight=[weight, 2.])
            return dict(variables={SV_TEMPLATE: {key: {"dy": h}}}, cutflow={"initial": {"dy": 42}},
                        datasets_metadata={"by_dataset": {"dy": {"isMC": True}},
                                           "by_datataking_period": {"2024": {}}})

        nominal = sample({"nominal": 3., "pileupUp": 4., "pileupDown": 2.})
        shifts = dict(zip(reversed(SHAPE_LABELS), [7., 6., 5., 4.]))
        shifted = sample({"nominal": 99., **shifts})
        with patch.object(cards, "load", side_effect=[nominal, shifted]), patch.object(cards.up, "categorize_samples"):
            projected, *_ = cards.project("nominal", "shifted")
        h = projected[350][key]["dy"]
        for name, weight in {"nominal": 3., "sf_partonshower_isrUp": 3., "pileupUp": 4., **shifts}.items():
            for region in ("Rcc", "dt-pass"):
                result = h[{"cat": region, "variation": name}].sum()
                self.assertEqual(result.value, weight + 2.)
                self.assertEqual(result.variance, weight**2 + 4.)
        self.assertEqual(h[{"cat": "dt-fail"}].sum().value, 0.)

    def test_signed_efficiency_ignores_invalid_and_inclusive(self):
        cats = ["inclusive", "Rcc", "Rbb", "RF", "invalid"]
        h = (Hist.new.StrCat(cats + [c + "_tau030" for c in cats], name="cat")
             .StrCat(["nominal"], name="variation").Int(0, 2, name="pos")
             .Var([300, 350], name="template_pt").Var([30, 60], name="msoftdrop_slice")
             .Int(0, 5, name="sv_status").Int(0, 2, name="pt_tail").Weight())
        raw = h.copy()
        for category, w in zip(cats, (99., 2., -1., 3., 100.)):
            for dest, weight in ((h, w), (raw, 1.)):
                dest.fill(cat=category, variation="nominal", pos=0, template_pt=315., msoftdrop_slice=45.,
                          sv_status=0, pt_tail=0, weight=weight)
        variables = {"FatJetGood_probe_" + name: {"TTbar__c": {"top_2024": hist}}
                     for name, hist in (("stats", h), ("count", raw))}
        with tempfile.TemporaryDirectory() as tmp:
            summarize(variables, Path(tmp))
            with (Path(tmp) / "region_efficiencies.csv").open() as stream:
                rows = {r["region"]: r for r in csv.DictReader(stream)
                        if r["dataset"] == "top_2024" and r["position"] == "both" and r["pt"] == "integrated"}
        self.assertEqual(float(rows["Rcc"]["efficiency"]), .5)
        self.assertEqual(float(rows["cc_fail"]["efficiency"]), .5)
        self.assertEqual(float(rows["cc_fail"]["sumw2"]), 10.)
        self.assertAlmostEqual(float(rows["cc_fail"]["raw_efficiency"]), 2/3)
        self.assertEqual(rows["invalid"]["efficiency"], "")
