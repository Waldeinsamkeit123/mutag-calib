"""Compare the configured calibrators with the Pepper prescription on two real NanoAODs."""
import argparse
import json
from pathlib import Path

import awkward as ak
from coffea.nanoevents import NanoAODSchema, NanoEventsFactory
import correctionlib
import numpy as np
from omegaconf import OmegaConf
from pocket_coffea.lib.calibrators.calibrators_manager import CalibratorsManager

from mutag_calib.lib.calibrators import FixedJetsSoftdropMassCalibrator, JET_SORTIDX_FIELD
from ttHcc_calib.calibration import PepperAK8Calibrator


def flat(values):
    return ak.to_numpy(ak.flatten(values))


def reference_pt(events, cfg, mc):
    """Evaluate each Pepper JEC level independently of PocketCoffea's compound correction."""
    jets = events.FatJet
    cset = correctionlib.CorrectionSet.from_file(cfg.json_path)
    tag = cfg.jec_mc if mc else cfg.jec_data
    sources = dict(JetPt=flat(jets.pt * (1 - jets.rawFactor)), JetA=flat(jets.area),
                   JetEta=flat(jets.eta), JetPhi=flat(jets.phi),
                   Rho=flat(ak.broadcast_arrays(events.Rho.fixedGridRhoFastjetAll, jets.pt)[0]),
                   run=flat(ak.broadcast_arrays(events.run, jets.pt)[0]).astype(float))

    def evaluate(name):
        correction = cset[name]
        return correction.evaluate(*[sources[item.name] for item in correction.inputs])

    l1 = evaluate(f"{tag}_L1FastJet_AK8PFPuppi")
    for level in (["L2Relative", "L3Absolute"] + ([] if mc else ["L2L3Residual"])):
        sources["JetPt"] = sources["JetPt"] * evaluate(f"{tag}_{level}_AK8PFPuppi")
    pt = sources["JetPt"] * l1
    matched = np.ones(len(pt), dtype=bool)
    if mc:
        nano_pt = sources["JetPt"] = flat(jets.pt)
        gen = jets.matched_gen
        gen_pt = flat(ak.fill_none(gen.pt, -1))
        resolution = evaluate(f"{cfg.jer}_PtResolution_AK8PFPuppi")
        sf = evaluate(f"{cfg.jer}_ScaleFactor_AK8PFPuppi")
        matched = ((flat(ak.fill_none(jets.delta_r(gen), np.inf)) < 0.4)
                   & (abs(nano_pt - gen_pt) < 3 * nano_pt * resolution))
        scale = 1 + (sf - 1) * (nano_pt - gen_pt) / nano_pt
        pt *= np.where(nano_pt * scale < 0.01, 0.01, scale)
    return ak.unflatten(pt, ak.num(jets)), ak.unflatten(matched, ak.num(jets))


def check(path, mc, entries, params):
    metadata = dict(year="2024", isMC=mc, nano_version=15, era=None, filename=path)
    events = NanoEventsFactory.from_root(path, metadata=metadata, entry_stop=entries).events()
    jets = events.FatJet
    if mc and not {"nBHadrons", "nCHadrons"}.issubset(jets.fields):
        events["FatJet"] = jets[jets.genJetAK8Idx >= 0]
    jets = events.FatJet
    expected, matched = reference_pt(events, params.jets_calibration.jet_types.AK8PFPuppi["2024"], mc)
    manager = CalibratorsManager([PepperAK8Calibrator, FixedJetsSoftdropMassCalibrator], events, params,
                                 metadata, requested_calibrator_variations=[])
    calibrated = manager.calibrator_sequence[0].fatjets
    split = len(events) // 2
    if mc:
        chunks = []
        for sample in (events[:split], events[split:]):
            calib = PepperAK8Calibrator(params, metadata)
            calib.initialize(sample)
            chunks.append(calib.fatjets.pt)
        np.testing.assert_array_equal(flat(ak.concatenate(chunks)), flat(calibrated.pt))

    # The official soft-drop calibrator initializes its masses in input order.
    msd = manager.calibrator_sequence[1].jets_calibrated["FatJet"].msoftdrop
    result = manager.calibrate(events, "nominal").FatJet
    order = result[JET_SORTIDX_FIELD]
    use = flat(matched[order])
    np.testing.assert_allclose(flat(result.pt)[use], flat(expected[order])[use], rtol=2e-6, atol=1e-6)
    np.testing.assert_allclose(flat(result.mass_raw), flat((jets.mass * (1 - jets.rawFactor))[order]))
    np.testing.assert_array_equal(flat(result.msoftdrop), flat(msd[order]))
    return dict(events=len(events), jets=len(use), matched_or_data=int(use.sum()),
                stochastic=int((~use).sum()), reordered_events=int(ak.sum(ak.any(order != ak.local_index(order), axis=1))),
                changed_softdrop=int(ak.sum(msd != jets.msoftdrop)),
                max_matched_pt_difference_GeV=float(np.max(abs(flat(result.pt)[use] - flat(expected[order])[use]))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", help="BTagMu NanoAOD path or PFN")
    parser.add_argument("mc", help="2024 MC NanoAOD path or PFN")
    parser.add_argument("--events", type=int, default=512)
    args = parser.parse_args()
    NanoAODSchema.warn_missing_crossrefs = False
    params = OmegaConf.load(Path(__file__).resolve().parents[1] / "configs/jme_2024.json")
    print(json.dumps({name: check(path, mc, args.events, params)
                      for name, path, mc in [("data", args.data, False), ("mc", args.mc, True)]}, indent=2))
