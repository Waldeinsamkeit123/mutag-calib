"""Nominal AK8 kinematics for the ttHcc measurement."""
from functools import lru_cache

import awkward as ak
from correctionlib import CorrectionSet
import numpy as np
from pocket_coffea.lib.calibrators.calibrator import Calibrator
from pocket_coffea.lib.jets import get_jer_correction_set, get_jersmear_SFunc, jet_correction_corrlib

from mutag_calib.lib.calibrators import JET_SORTIDX_FIELD


@lru_cache
def _jer_payload(path, resolution, scale_factor, uncertainty):
    return get_jer_correction_set(path, (resolution, scale_factor, uncertainty))


def _jer_factor(events, config, matching, variations=False):
    """Pepper uses the incoming NanoAOD pT for both the gen match and the hybrid factor."""
    jets = events.FatJet
    counts = ak.num(jets)
    event_id, rho, _ = ak.broadcast_arrays(events.event, events.Rho.fixedGridRhoFastjetAll, jets.pt)
    gen = ak.flatten(jets.matched_gen)
    jets = ak.flatten(jets)
    resolution_name = f"{config.jer}_PtResolution_AK8PFPuppi"
    sf_name = f"{config.jer}_ScaleFactor_AK8PFPuppi"
    uncertainty = sf_name.replace("ScaleFactor", "SFUncertainty") if variations else None
    payload = _jer_payload(config.json_path, resolution_name, sf_name, uncertainty)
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
    factors = get_jersmear_SFunc(inputs, payload, sf_name, syst_tag=uncertainty)
    if not variations:
        factors = (factors,)
    return [ak.unflatten(ak.where(pt * factor < 0.01, 0.01, factor), counts) for factor in factors]


@lru_cache
def _jes_payload(path, key):
    return CorrectionSet.from_file(path)[key]


def _scaled(jets, factor):
    jets = ak.with_field(jets, jets.pt * factor, "pt")
    return ak.with_field(jets, jets.mass * factor, "mass")


def _sort(jets):
    jets = ak.with_field(jets, 1 - jets.pt_raw / jets.pt, "rawFactor")
    order = ak.argsort(jets.pt, ascending=False, stable=True)
    # Official soft-drop calibrator uses this permutation for its central masses.
    return ak.with_field(jets[order], order, JET_SORTIDX_FIELD)



class PepperAK8Calibrator(Calibrator):
    """Use central PocketCoffea JEC with Pepper's nominal JER matching prescription."""
    name = "tthcc_ak8_nominal"
    calibrated_collections = ["FatJet"]
    has_variations = True

    def initialize(self, events):
        config = self.params.jets_calibration.jet_types.AK8PFPuppi[self.year]
        jets = jet_correction_corrlib(
            config, [], events, "AK8PFPuppi", "FatJet", self.metadata,
            self.metadata["nano_version"], apply_jer=False, jec_syst=False,
        )
        use_shapes = self.isMC and self.do_variations and self.params.get("ttHcc_ak8_shapes", False)
        if self.isMC:
            central, *jer = _jer_factor(events, config, self.params.ttHcc_ak8, use_shapes)
            nominal = _scaled(jets, central)
        else:
            nominal = jets

        self.fatjets = {"nominal": _sort(nominal)}
        if use_shapes:
            corr = _jes_payload(config.json_path, f"{config.jec_mc}_Total_AK8PFPuppi")
            delta = corr.evaluate(ak.to_numpy(ak.flatten(nominal.eta)), ak.to_numpy(ak.flatten(nominal.pt)))
            delta = ak.unflatten(delta, ak.num(nominal))
            for kind, shifted in zip(("Up", "Down"), jer):
                self.fatjets[f"AK8PFPuppi_JER{kind}"] = _sort(_scaled(jets, shifted))
            self.fatjets["AK8PFPuppi_JES_TotalUp"] = _sort(_scaled(nominal, 1 + delta))
            self.fatjets["AK8PFPuppi_JES_TotalDown"] = _sort(_scaled(nominal, 1 - delta))
        self._variations = [name for name in self.fatjets if name != "nominal"]

    def calibrate(self, events, orig_colls, variation, already_applied_calibrators=None):
        return {"FatJet": self.fatjets[variation]}
