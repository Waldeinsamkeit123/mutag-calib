import unittest

import numpy as np
from hist import Hist

from ttHcc_calib.make_maps import check_annual_input, inclusive_groups


def counts(value):
    h = Hist.new.StrCat(["inclusive", "Rcc"], name="cat").Reg(1, 0, 1, name="pt").Weight()
    h.fill(cat=["inclusive", "Rcc"], pt=[0.5, 0.5], weight=[value, 1000])
    return h


class InclusiveMapsTest(unittest.TestCase):
    def test_pool_keeps_position_tau_and_requires_supported_neighbors(self):
        from ttHcc_calib.validation_maps import adjacent_groups

        shape = (2, 2, 4, 2)
        sub = np.zeros(shape)
        sub[0, 1, 0, 0] = -1
        sub[1, 1, 0, 0] = 100
        sub[0, 1, 0, 1] = 100
        var = np.ones(shape)
        qcd = np.full(shape, 5.)
        self.assertEqual(adjacent_groups(sub < 0, sub, var, qcd, var), [])
        sub[0, 1, 1, 0] = 10
        self.assertEqual(adjacent_groups(sub < 0, sub, var, qcd, var), [((0, 1, 0, 0), (0, 1, 1, 0))])

    def test_dataset_normalization_and_ttbar_subtraction(self):
        data, qcd, top = "data_2024", "qcd_2024", "top_2024"
        samples = {data: "DATA_BTagMu", qcd: "QCD_MuEnriched", top: "TTbar"}
        catalog = {ds: {"metadata": {"nevents": 1}} for ds in samples}
        h = {"DATA_BTagMu": {data: counts(13)}, "QCD_MuEnriched__c": {qcd: counts(4)},
             "QCD_MuEnriched__cc": {qcd: counts(2)}, "TTbar": {top: counts(3)},
             "TTbar__b": {top: counts(3)}}
        out = {"datasets_metadata": {"by_dataset": {ds: {"sample": s} for ds, s in samples.items()},
                                     "by_datataking_period": {"2024": {s: set(val) for s, val in h.items()}}},
               "cutflow": {"initial": dict.fromkeys(samples, 1),
                           "presel": {ds: {"nominal": 1} for ds in samples}}, "variables": {"h": h}}
        check_annual_input(out, catalog)
        groups = inclusive_groups(out, "h", catalog)
        background = groups["VJets_top"][top]
        self.assertEqual(list(background.axes["cat"]), ["inclusive"])
        self.assertEqual(background.sum().value, 3)
        self.assertEqual(groups["QCD_MuEnriched"][qcd].sum().value, 6)
        self.assertEqual(groups["QCD_MuEnriched"][qcd].sum().variance, 20)
        self.assertEqual(groups["DATA_BTagMu"][data].sum().value, 13)
        # Keep a dataset with zero nominal probes and a shifted event.
        shift = "AK8PFPuppi_JERUp"
        out["cutflow"]["presel"][top] = {"nominal": 0, shift: 1}
        shifted = (Hist.new.StrCat(["inclusive"], name="cat").StrCat(["nominal", shift], name="variation")
                   .Reg(1, 0, 1, name="pt").Weight())
        shifted.fill(cat="inclusive", variation=shift, pt=.5, weight=3.)
        h["TTbar"][top] = shifted
        selected = inclusive_groups(out, "h", catalog)["VJets_top"][top]
        self.assertEqual(selected[{"variation": "nominal"}].sum().value, 0.)
        self.assertEqual(selected[{"variation": shift}].sum().value, 3.)
        del out["cutflow"]["initial"][top]
        with self.assertRaisesRegex(ValueError, top):
            check_annual_input(out, catalog)


if __name__ == "__main__":
    unittest.main()
