"""Step one for the D_tqq channel: annotate probes used in the reweighting histograms."""
import awkward as ak
import numpy as np
from coffea.processor import column_accumulator

from mutag_calib.configs.fatjet_base.custom.functions import tau21_mask

from .base import MuTagProbeProcessor
from .probe_table import probe_rows


# Preserve the float32 addition order of the upstream fatjetBaseProcessor.
XBB_QCDTOPW_COMPONENTS = ("Xbb", "QCD", "TopbWq", "TopbWqq", "TopbWtauhv", "TopbWev", "TopbWmv", "Xqq", "Xcs")


def glopart_xbb_vs_qcdtopw(jets):
    """Reconstruct the HHbbττ reference discriminator from the saved GloParT columns."""
    xbb = jets["globalParT3_Xbb"]
    denominator = xbb
    for name in XBB_QCDTOPW_COMPONENTS[1:]:
        denominator = denominator + jets["globalParT3_" + name]
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(denominator > 0, xbb / denominator, -999.0)


def d0_score(jets):
    higgs = jets.globalParT3_Xbb + jets.globalParT3_Xcc
    total = higgs + jets.globalParT3_QCD
    return ak.where(total > 0, higgs / ak.where(total > 0, total, 1.0), -1.0)


def dtqq_regions(jets, score_wp, bb_wp):
    """Pepper V6 score and WP. Region codes are -1 invalid, 0 RF, 1 Rcc and 2 Rbb."""
    xbb, xcc, qcd, top = [
        ak.values_astype(jets["globalParT3_" + name], np.float32)
        for name in ("Xbb", "Xcc", "QCD", "TopbWqq")
    ]
    higgs = xbb + xcc
    total = higgs + qcd + top
    valid = total > 0
    for probability in (xbb, xcc, qcd, top):
        valid = valid & (probability >= 0) & (probability <= 1)
    valid = ak.fill_none(valid, False)
    score = ak.where(valid, higgs / ak.where(valid, total, np.float32(1)), np.float32(-1))
    bb_vs_cc = ak.where(higgs > 0, xbb / ak.where(higgs > 0, higgs, np.float32(1)), -1.0)
    # Pepper compares its float32 prediction against a float64 D_tqq threshold.
    high = ak.values_astype(score, np.float64) >= score_wp
    region = ak.where(valid, ak.where(high, ak.where(bb_vs_cc > bb_wp, 2, 1), 0), -1)
    return score, bb_vs_cc, region


class DtqqReweightProcessor(MuTagProbeProcessor):
    region_codes = {"RF": 0, "Rcc": 1, "Rbb": 2, "invalid": -1}
    jet_steps = (*MuTagProbeProcessor.jet_steps, *region_codes, "tau21_subset")

    def process_extra_before_skim(self):
        super().process_extra_before_skim()
        if self.workflow_options.get("probe_table"):
            self.events["source_entry"] = self.events.metadata["entrystart"] + ak.local_index(self.events.event)
            self.events["FatJet", "jet_index"] = ak.local_index(self.events.FatJet.pt, axis=1)

    def define_common_variables_after_presel(self, variation):
        super().define_common_variables_after_presel(variation)
        probes = self.events.FatJetGood
        wp = self.params.ttHcc
        score, bb, region = dtqq_regions(probes, wp.dtqq_wp, wp.bb_vs_cc_wp)
        probes = ak.with_field(probes, d0_score(probes), "D0")
        probes = ak.with_field(probes, score, "Dtqq")
        probes = ak.with_field(probes, bb, "BBvsCC")
        self.events["FatJetGood"] = ak.with_field(probes, region, "region")
        if variation != "nominal":
            return
        for label, code in self.region_codes.items():
            self._count_jets(label, probes.pt[region == code], variation)
        tau030 = tau21_mask(self.events, {"tau21": wp.tau21_wp})
        self._count_jets("tau21_subset", probes.pt[tau030], variation)

    def fill_column_accumulators_extra(self, variation):
        if self.workflow_options.get("probe_table") and variation == "nominal":
            weight = self.weights_manager.get_weight("inclusive") if self._isMC else np.ones(len(self.events))
            self.output["probe_rows"] = column_accumulator(probe_rows(self.events, weight, self._isMC))
