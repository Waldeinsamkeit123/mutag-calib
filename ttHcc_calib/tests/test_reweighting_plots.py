import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from coffea.util import load, save
import hist
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from ttHcc_calib.qcd_reweighting import FIELDS, FLAVORS, fill_qcd, plot_parent


class ReweightedStackTest(unittest.TestCase):
    def test_legacy_pt_refilled_at_10_gev_and_keeps_overflow(self):
        pt = np.array([931., 942., 999., 1000., 1800.])
        name = "FatJetGood_pt"
        h = hist.Hist(hist.axis.StrCategory(["inclusive"], name="cat"),
                      hist.axis.Variable([250., 900., 2500.], name=name), storage=hist.storage.Weight())
        h.fill("inclusive", pt)
        sample, ds = "DATA_BTagMu", "dataC_2024"
        output = {"variables": {name: {sample: {ds: h}}},
                  "datasets_metadata": {"by_dataset": {ds: {"sample": sample}}}}
        with tempfile.TemporaryDirectory() as tmp:
            probes = Path(tmp) / "probes"
            probes.mkdir()
            pq.write_table(pa.table({"pt": pt, "weight_before_sumgen": np.ones(len(pt))}), probes / "j0000.parquet")
            manifest = Path(tmp) / "manifest.json"
            manifest.write_text(json.dumps({"output": tmp, "jobs": {"j0000": {"dataset": ds}}}))
            save(output, str(Path(tmp) / "output_all.coffea"))
            with patch("ttHcc_calib.qcd_reweighting.plot_stacks") as render:
                plot_parent(manifest, pt_only=True)
                self.assertEqual(render.call_args.args[2], Path(tmp) / "plots")
                with patch("ttHcc_calib.qcd_reweighting.inclusive_plot_pt") as refill:
                    plot_parent(manifest, pt_only=True)
                    refill.assert_not_called()
            rebuilt = load(str(Path(tmp) / "output_pt_before.coffea"))["variables"][name]
        result = rebuilt[sample][ds][{"cat": "inclusive"}]
        np.testing.assert_array_equal(result.axes[0].edges, np.arange(250, 1010, 10))
        self.assertEqual(result[hist.loc(931.)].value, 1)
        self.assertEqual(result[hist.loc(942.)].value, 1)
        self.assertEqual(result[-1].value, 1)
        self.assertEqual(result.values(flow=True)[-1], 2)
        self.assertEqual(result.sum(flow=True).variance, len(pt))

    def test_ptrel_uses_only_matching_probe_rows(self):
        from ttHcc_calib.qcd_reweighting import PTREL

        keys = {"source_lfn": ["a", "a"], "source_entry": [7, 7], "jet_index": [1, 0]}
        probes = pa.table(dict(keys, weight_before_sumgen=[4., -2.], hadronFlavour=[4, 4],
                               nBHadrons=[0, 0], nCHadrons=[1, 1]))
        extra = pa.table({**keys, PTREL: [0.5, 1.5]})
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "probes" / "j0001.parquet"
            side = Path(tmp) / "ptrel/parts" / parent.name
            parent.parent.mkdir()
            side.parent.mkdir(parents=True)
            pq.write_table(probes, parent)
            pq.write_table(extra, side)
            h = hist.Hist.new.Int(0, 5, underflow=False, overflow=False).Reg(2, 0, 2).Weight()
            out = {PTREL: {"Before": h}}
            self.assertEqual(fill_qcd(parent, 2., {}, out), 2)
            np.testing.assert_array_equal(h[FLAVORS.index("c"), :].values(), [2., -1.])
            pq.write_table(extra.take([1, 0]), side)
            with self.assertRaisesRegex(ValueError, "probe keys"):
                fill_qcd(parent, 2., {}, out)
            pq.write_table(probes.append_column(PTREL, extra[PTREL]), parent)
            h.reset()
            self.assertEqual(fill_qcd(parent, 2., {}, out), 2)
            np.testing.assert_array_equal(h[FLAVORS.index("c"), :].variances(), [4., 1.])

    def test_signed_weights_flow_bins_and_exclusive_flavors(self):
        pt = np.array([-1., 0.5, 1., 3., 0.5, 0.5])
        position = np.array([0, 1, 1, 0, 1, 0])
        gen = np.array([2., 4., -2., 2., 6., -2.])
        columns = {f: np.full(len(pt), 0.2) for f in FIELDS if f != "D0"}
        columns.update(pt=pt, pos=position, weight_before_sumgen=gen,
                       hadronFlavour=[0, 4, 4, 5, 5, 5], nBHadrons=[0, 0, 0, 1, 2, 2],
                       nCHadrons=[0, 1, 2, 1, 3, 0])
        correction = SimpleNamespace(inputs=[None] * 3 + [SimpleNamespace(name="FatJetGood_pos")],
                                     evaluate=lambda cat, shape, var, pos: np.where(pos == 0, -2., 0.5))
        axis = hist.axis.Variable([0., 1., 2.], name="x")
        flavor_axis = hist.axis.Integer(0, 5, underflow=False, overflow=False)
        out = {f: {m: hist.Hist(flavor_axis, axis, storage=hist.storage.Weight())
                   for m in ("Before", "map")} for f in FIELDS}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "probes.parquet"
            pq.write_table(pa.table(columns), path)
            self.assertEqual(fill_qcd(path, 2., {"map": correction}, out), len(pt))
        expected = np.array(["l", "c", "cc", "b", "bb", "bb"])
        for i, flavor in enumerate(FLAVORS):
            mask = expected == flavor
            for label, w in (("Before", gen / 2.), ("map", gen / 2. * np.where(position == 0, -2., 0.5))):
                h = hist.Hist(axis, storage=hist.storage.Weight())
                h.fill(pt[mask], weight=w[mask])
                actual = out["pt"][label][i, :]
                np.testing.assert_array_equal(actual.values(flow=True), h.values(flow=True))
                np.testing.assert_array_equal(actual.variances(flow=True), h.variances(flow=True))
