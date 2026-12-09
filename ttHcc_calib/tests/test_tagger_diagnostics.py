import tempfile
import unittest
from pathlib import Path

import hist
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from ttHcc_calib.plot_tagger_diagnostics import PASS, FAIL, PROBS, XBB, book, fill, xbb_score


class TaggerDiagnosticTest(unittest.TestCase):
    def test_split_invalids_and_closed_score_endpoint(self):
        wp = {"dtqq_wp": .7874, "bb_vs_cc_wp": .8, "tau21_wp": .3}
        high = np.float32(.7874)
        low = np.nextafter(high, np.float32(0))
        self.assertLess(float(low), .7874)
        col = {f"globalParT3_{key}": np.zeros(6, dtype="f4") for key in PROBS}
        col["globalParT3_Xbb"][:] = [1, 1, 0, 1, 1, 1]
        for key in PROBS[1:]:
            col["globalParT3_" + key][1] = .125
        np.testing.assert_array_equal(xbb_score(col), [1, .5, -999, 1, 1, 1])
        col.update(
            Dtqq=np.array([high, low, -1, high, high, low], dtype="f4"),
            BBvsCC=np.array([.8, 1, -1, .2, 1, -1], dtype="f4"),
            tau21=np.array([.2, .2, .2, .3, .1, .1]),
            weight_before_sumgen=np.ones(6),
        )
        col["mreg_X2p"] = np.array([50, 200, 120, 110, 125, 190], dtype=np.float64)
        col["globalParT3_Xcc"] = np.zeros(6, dtype="f4")
        axes = {"mreg_X2p": hist.axis.Variable([50, 100, 150, 200]), "D0": hist.axis.Regular(10, 0, 1)}
        out = {"Before": book(axes)}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "probes.parquet"
            pq.write_table(pa.table(col), path)
            flow = fill(path, "DATA_BTagMu", 1, wp, {}, out, axes)
        keys = ("tau_pass", "tau_fail", "tau_invalid", "tau_fail_undefined_bb", "Rbb")
        self.assertEqual([flow[k] for k in keys], [2, 2, 1, 1, 2])
        self.assertEqual(out["Before"][PASS].sum().value, 2)
        self.assertEqual(out["Before"][FAIL].sum().value, 1)
        self.assertEqual(out["Before"][XBB].sum().value, 5)
        self.assertEqual(out["Before"][XBB + "_tau030"].sum().value, 4)
        mass_pass = out["Before"]["mreg_X2p_Dtqq_pass_tau030"][0, :]
        mass_fail = out["Before"]["mreg_X2p_Dtqq_fail_tau030"][0, :]
        np.testing.assert_array_equal(mass_pass.values(flow=True), [0, 1, 1, 0, 0])
        np.testing.assert_array_equal(mass_fail.values(flow=True), [0, 0, 0, 1, 1])
        np.testing.assert_array_equal(mass_fail.variances(flow=True), mass_fail.values(flow=True))
        self.assertEqual(out["Before"]["D0_Dtqq_pass_tau030"][0, -1].value, 2)
