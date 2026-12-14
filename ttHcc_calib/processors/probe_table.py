"""One aligned row per inclusive probe, before any flavour tagger working point."""
import awkward as ak
import numpy as np


# Native 2024 NanoAODv15 FatJet_globalParT3 branches, including the four
# supplied discriminators and two regression factors as well as the class scores.
GPART_FIELDS = tuple("globalParT3_" + name for name in (
    "Xbb", "Xcc", "Xqq", "Xcs", "QCD", "TopbWq", "TopbWqq", "TopbWev", "TopbWmv",
    "TopbWtauhv", "XWW3q", "XWW4q", "XWWqqev", "XWWqqmv", "Xtauhtaue",
    "Xtauhtauh", "Xtauhtaum", "WvsQCD", "withMassTopvsQCD", "withMassWvsQCD",
    "withMassZvsQCD", "massCorrGeneric", "massCorrX2p",
))
KINEMATICS = ("pt", "eta", "phi", "mass", "mass_raw", "msoftdrop", "msoftdrop_raw", "mreg_X2p", "tau21")
FLAVORS = ("l", "c", "b", "cc", "bb")  # Numeric codes in the template probe table.
TRUTH = ("hadronFlavour", "nBHadrons", "nCHadrons")
SCORES = ("D0", "Dtqq", "BBvsCC")
ROW_TYPE = np.dtype([
    ("run", "u4"), ("luminosityBlock", "u4"), ("event", "u8"), ("source_entry", "i8"),
    ("jet_index", "i4"), ("pos", "i1"), ("weight_before_sumgen", "f8"), ("ptrel_leadmuon", "f4"),
    *[(name, "i2") for name in TRUTH], *[(name, "f8") for name in KINEMATICS],
    *[(name, "f4") for name in (*SCORES, *GPART_FIELDS)],
])


def probe_rows(events, weight, is_mc):
    jets = events.FatJetGood
    counts = ak.to_numpy(ak.num(jets))
    rows = np.empty(counts.sum(), dtype=ROW_TYPE)
    for name in ("run", "luminosityBlock", "event", "source_entry"):
        rows[name] = np.repeat(ak.to_numpy(events[name]), counts)
    rows["weight_before_sumgen"] = np.repeat(weight, counts)
    for name in ("jet_index", "pos", "ptrel_leadmuon", *KINEMATICS, *SCORES, *GPART_FIELDS):
        rows[name] = ak.to_numpy(ak.flatten(jets[name]), allow_missing=False)
    for name in TRUTH:
        rows[name] = ak.to_numpy(ak.flatten(jets[name]), allow_missing=False) if is_mc else -1
    return rows
