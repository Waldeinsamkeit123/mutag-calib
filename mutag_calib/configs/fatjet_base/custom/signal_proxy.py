"""Common definitions for the signal-proxy reweighting in (mSV, tagger score).

The same histogram definitions have to be used for the signal target and for the proxy MC,
therefore they are defined here and shared by the configs in configs/signal_proxy.
"""
import numpy as np
from pocket_coffea.lib.hist_manager import HistConf, Axis

# Sentinel edge delimiting the under/overflow bins of mSV in the reweighting map.
# Jets without SV have logsumcorrSVmass = -inf and populate the underflow bin of the histograms:
# in the map this is the real bin [-SENTINEL, first edge).
SIGNAL_PROXY_MSV_SENTINEL = 1000.0

MSV_FIELD = "logsumcorrSVmass"
MSV_LABEL = r"log($\sum({m^{corr}_{SV}})$)"
MSV_RANGE = (-2.4, 6.0)

# Suffix of the histograms filled with the signal-proxy reweighting applied
SIGRW_SUFFIX = "_sigrw"


def wp_score_edges(wp_dict):
    """Score edges defined by the tagger working points, e.g.
    {"VLP": "0.65-0.8", "LP": "0.8-0.95", "VHP": 0.99} -> [0, 0.65, 0.8, 0.95, 0.99, 1]"""
    edges = {0.0, 1.0}
    for value in wp_dict.values():
        if isinstance(value, str) and "-" in value:
            edges.update(float(v) for v in value.split("-"))
        else:
            edges.add(float(value))
    return sorted(edges)


def signal_proxy_binnings(wp_dict):
    """Binnings (n. of mSV bins, score edges) of the 2D histograms saved to derive the map.
    All the score binnings contain the WP edges, so that the map never mixes pass and fail jets.
    The "fine" version is the master histogram: any coarser binning whose edges are a subset
    of the fine ones can be obtained offline (see compute_signal_proxy_reweighting.py)."""
    wp_edges = wp_score_edges(wp_dict)
    medium = sorted(set([0.0, 0.2, 0.4, 0.9] + wp_edges))
    return {
        "fine": (42, np.round(np.linspace(0, 1, 201), 3).tolist()),
        "binA": (42, wp_edges),
        "binB": (21, medium),
        "binC": (14, wp_edges),
    }


TAU21_NOMINAL_CUT = 0.3


def msv_score_histname(tagger, binning, coll="FatJetGood", suffix=""):
    return f"{coll}_{MSV_FIELD}_{tagger}_{binning}{suffix}"


def msv_axis(nbins=42, coll="FatJetGood"):
    return Axis(coll=coll, field=MSV_FIELD, label=MSV_LABEL, bins=nbins, start=MSV_RANGE[0], stop=MSV_RANGE[1])


def score_axis(tagger, edges, coll="FatJetGood"):
    return Axis(coll=coll, field=tagger, label=f"FatJet {tagger} score", type="variable", bins=list(edges))


def tau21cut_axis(tau21_cut=TAU21_NOMINAL_CUT, coll="FatJetGood"):
    """Coarse tau21 axis: first bin = jets passing the nominal tau21 cut.
    Summing all the bins (flow included) gives the distribution without tau21 cut."""
    return Axis(coll=coll, field="tau21", label=r"$\tau_{21}$", type="variable", bins=[0, tau21_cut, 1])


def signal_proxy_hists(tagger, wp_dict, binnings=None, coll="FatJetGood", suffix=""):
    """Histograms of (mSV, tagger score, tau21 below/above the nominal cut) in the different binnings.
    `binnings` restricts the list of binnings to save (default: all)."""
    variables = {}
    for binning, (nbins_msv, score_edges) in signal_proxy_binnings(wp_dict).items():
        if binnings is not None and binning not in binnings:
            continue
        variables[msv_score_histname(tagger, binning, coll, suffix)] = HistConf(
            [msv_axis(nbins_msv, coll), score_axis(tagger, score_edges, coll), tau21cut_axis(coll=coll)]
        )
    return variables
