import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import hist
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from ttHcc_calib.plot_qcd_reweighting import FIELDS, FLAVORS, fill_qcd


class ReweightedStackTest(unittest.TestCase):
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
