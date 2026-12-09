"""Nominal AK8 kinematics for the ttHcc measurement."""
from functools import lru_cache

import awkward as ak
import numpy as np
from pocket_coffea.lib.calibrators.calibrator import Calibrator
from pocket_coffea.lib.jets import get_jer_correction_set, get_jersmear_SFunc, jet_correction_corrlib

from mutag_calib.lib.calibrators import JET_SORTIDX_FIELD


@lru_cache
def _jer_payload(path, resolution, scale_factor):
    return get_jer_correction_set(path, (resolution, scale_factor))


def _jer_factor(events, config, matching):
    """Pepper uses the incoming NanoAOD pT for both the gen match and the hybrid factor."""
    jets = events.FatJet
    counts = ak.num(jets)
    event_id, rho, _ = ak.broadcast_arrays(events.event, events.Rho.fixedGridRhoFastjetAll, jets.pt)
    gen = ak.flatten(jets.matched_gen)
    jets = ak.flatten(jets)
    resolution_name = f"{config.jer}_PtResolution_AK8PFPuppi"
    sf_name = f"{config.jer}_ScaleFactor_AK8PFPuppi"
    payload = _jer_payload(config.json_path, resolution_name, sf_name)
    pt = jets.pt
    rho = ak.flatten(rho)
    resolution = payload[resolution_name].evaluate(jets.eta, pt, rho)
    matched = ((jets.delta_r(gen) < matching.jer_match_dr)
               & (abs(pt - gen.pt) < matching.jer_match_nsigma * pt * resolution))
    inputs = {
        "JetPt": pt, "JetEta": jets.eta, "Rho": rho, "JER": resolution,
        "GenPt": ak.fill_none(ak.mask(gen.pt, matched), -1.0),
        "EventID": ak.values_astype(ak.flatten(event_id), np.int64),
    }
    # PocketCoffea's deterministic Gaussian for unmatched jets is stable across chunk splits.
    factor = get_jersmear_SFunc(inputs, payload, sf_name)
    return ak.unflatten(ak.where(pt * factor < 0.01, 0.01, factor), counts)


class PepperAK8Calibrator(Calibrator):
    """Use central PocketCoffea JEC with Pepper's nominal JER matching prescription."""
    name = "tthcc_ak8_nominal"
    calibrated_collections = ["FatJet"]

    def initialize(self, events):
        config = self.params.jets_calibration.jet_types.AK8PFPuppi[self.year]
        jets = jet_correction_corrlib(
            config, [], events, "AK8PFPuppi", "FatJet", self.metadata,
            self.metadata["nano_version"], apply_jer=False, jec_syst=False,
        )
        if self.isMC:
            factor = _jer_factor(events, config, self.params.ttHcc_ak8)
            jets = ak.with_field(jets, jets.pt * factor, "pt")
            jets = ak.with_field(jets, jets.mass * factor, "mass")
        jets = ak.with_field(jets, 1 - jets.pt_raw / jets.pt, "rawFactor")
        order = ak.argsort(jets.pt, ascending=False, stable=True)
        # Upstream FixedJetsSoftdropMassCalibrator uses this permutation for its subjet masses.
        self.fatjets = ak.with_field(jets[order], order, JET_SORTIDX_FIELD)

    def calibrate(self, events, orig_colls, variation, already_applied_calibrators=None):
        return {"FatJet": self.fatjets}
