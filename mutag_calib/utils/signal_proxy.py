"""Helpers for the signal-proxy reweighting in (mSV, tagger score).

Used by scripts/compute_signal_proxy_reweighting.py, scripts/signal_proxy_correlation.py
and scripts/plot_signal_proxy_datamc.py.

Conventions for the arrays built from the (mSV, score, tau21 cut) histograms:
- mSV axis   : under/overflow are kept as real bins (the underflow holds the jets without SV),
               so an array has n_msv + 2 entries along mSV;
- score axis : under/overflow are folded in the first/last bin (n_score entries);
- tau21 axis : either the first bin (tau21 < nominal cut) or the sum of all bins, flow included (no cut).
"""
import re
import numpy as np

MSV_AXIS_KEY = "logsumcorrSVmass"
TAU21_AXIS_KEY = "tau21"
PT_INF = 1.0e5


# ----------------------------------------------------------------------------------------------
# Samples
# ----------------------------------------------------------------------------------------------
def classify_samples(sample_names, include_madgraph=False):
    """Group the (sub)sample names of a pocket-coffea output as done in create_datacards.py.
    QCD_Madgraph is only used for systematics, so it is excluded by default."""
    groups = {"light": [], "c": [], "b": [], "data": [], "signal": []}
    for s in sample_names:
        if s.startswith("QCD_Madgraph") and not include_madgraph:
            continue
        if s.startswith("DATA_"):
            groups["data"].append(s)
        elif "HH" in s:
            groups["signal"].append(s)
        elif s.endswith("_l"):
            groups["light"].append(s)
        elif s.endswith(("_c", "_cc")):
            groups["c"].append(s)
        elif s.endswith(("_b", "_bb")):
            groups["b"].append(s)
    return {k: sorted(v) for k, v in groups.items()}


def parse_pt_bin(category):
    """Return (pt_low, pt_high) parsed from a category name containing 'Pt-<low>to<high>', else None."""
    m = re.search(r"Pt-(\d+(?:\.\d+)?)to(\d+(?:\.\d+)?|Inf)", category)
    if not m:
        return None
    return float(m.group(1)), (PT_INF if m.group(2) == "Inf" else float(m.group(2)))


# ----------------------------------------------------------------------------------------------
# Histogram access
# ----------------------------------------------------------------------------------------------
def sum_histograms(hvar, samples, years, cat, variation="nominal"):
    """Sum the histograms of `samples` over the datasets matching any of `years`, in category `cat`.
    Returns a Hist with only the dense axes (None if nothing is found)."""
    if isinstance(years, str):
        years = [years]
    total = None
    for s in samples:
        for ds, h in hvar.get(s, {}).items():
            if not any(y in ds for y in years):
                continue
            slicing = {"cat": cat}
            if "variation" in h.axes.name:
                slicing["variation"] = variation
            if "era" in h.axes.name:
                slicing["era"] = sum
            hh = h[slicing]
            total = hh if total is None else total + hh
    return total


def find_axis(h, key, exclude=()):
    """Index of the axis whose name contains `key`."""
    matches = [i for i, ax in enumerate(h.axes) if key in ax.name and not any(e in ax.name for e in exclude)]
    if len(matches) != 1:
        raise RuntimeError(f"Expected exactly one axis containing '{key}', found {[h.axes[i].name for i in matches]}")
    return matches[0]


def msv_score_arrays(h, tagger, tau21_cut=True):
    """Convert a (mSV, score, tau21) histogram into (values, variances, msv_edges, score_edges).

    values/variances have shape (n_msv + 2, n_score): see the module docstring for the conventions.
    If tau21_cut is True only the first tau21 bin (tau21 < nominal cut) is used, otherwise all the
    tau21 bins, flow included, are summed (no tau21 cut).
    """
    i_msv = find_axis(h, MSV_AXIS_KEY)
    i_tau = find_axis(h, TAU21_AXIS_KEY)
    i_score = find_axis(h, tagger)
    val = np.moveaxis(h.values(flow=True), (i_msv, i_score, i_tau), (0, 1, 2))
    var = np.moveaxis(h.variances(flow=True), (i_msv, i_score, i_tau), (0, 1, 2))
    if tau21_cut:
        # index 0 is the underflow (tau21 < 0, empty), index 1 the first bin
        val, var = val[:, :, 0:2].sum(axis=2), var[:, :, 0:2].sum(axis=2)
    else:
        val, var = val.sum(axis=2), var.sum(axis=2)
    # Fold the score under/overflow in the first/last bin
    def _fold(a):
        out = a[:, 1:-1].copy()
        out[:, 0] += a[:, 0]
        out[:, -1] += a[:, -1]
        return out
    return _fold(val), _fold(var), np.asarray(h.axes[i_msv].edges, dtype=float), np.asarray(h.axes[i_score].edges, dtype=float)


def rebin_msv(a, edges, factor):
    """Merge groups of `factor` consecutive in-range mSV bins. Flow bins are untouched."""
    if factor in (None, 1):
        return a, edges
    n = a.shape[0] - 2
    if n % factor != 0:
        raise ValueError(f"The number of mSV bins ({n}) is not a multiple of the rebin factor {factor}")
    core = a[1:-1].reshape(n // factor, factor, *a.shape[1:]).sum(axis=1)
    return np.concatenate([a[:1], core, a[-1:]], axis=0), edges[::factor]


def rebin_score(a, edges, new_edges):
    """Rebin the score axis to `new_edges`, which have to be a subset of `edges`."""
    if new_edges is None:
        return a, edges
    new_edges = np.asarray(new_edges, dtype=float)
    idx = []
    for e in new_edges:
        match = np.flatnonzero(np.isclose(edges, e, atol=1e-9))
        if len(match) != 1:
            raise ValueError(f"Score edge {e} is not an edge of the histogram: {edges.tolist()}")
        idx.append(int(match[0]))
    if idx[0] != 0 or idx[-1] != len(edges) - 1:
        raise ValueError("The new score edges have to cover the full range of the histogram")
    return np.add.reduceat(a, idx[:-1], axis=1), new_edges


# ----------------------------------------------------------------------------------------------
# Reweighting maps
# ----------------------------------------------------------------------------------------------
def effective_entries(val, var):
    """Effective number of entries (sum w)^2 / sum w^2."""
    sumw2 = np.sum(var)
    return float(np.sum(val) ** 2 / sumw2) if sumw2 > 0 else 0.0


def shape_ratio(sig, sig_var, proxy, proxy_var, max_weight=10.0, max_relerr=0.5):
    """Shape-only weights reshaping `proxy` to `sig`, for arrays of any (common) dimension.

    w = (sig / sum(sig)) / (proxy / sum(proxy)), so that sum(proxy * w) = sum(proxy):
    the weights only change the shape and conserve the total proxy yield.

    - negative bin contents (negative MC weights) are clipped to 0;
    - `unreliable` flags the bins where the weight cannot be estimated: empty proxy, or proxy with
      a relative stat. uncertainty above `max_relerr`. There the weight is set to NaN and has to
      be replaced by the caller (see signal_proxy_weights);
    - no clipping/normalisation is done here.
    """
    sig = np.clip(np.asarray(sig, dtype=float), 0.0, None)
    proxy = np.clip(np.asarray(proxy, dtype=float), 0.0, None)
    if sig.sum() <= 0 or proxy.sum() <= 0:
        raise RuntimeError("Empty signal or proxy distribution")
    with np.errstate(divide="ignore", invalid="ignore"):
        w = (sig / sig.sum()) / (proxy / proxy.sum())
        relerr = np.sqrt(np.asarray(proxy_var, dtype=float)) / proxy
    unreliable = (proxy <= 0) | ~np.isfinite(relerr) | (relerr > max_relerr)
    w = np.where(unreliable, np.nan, w)
    return w, unreliable


def normalise_weights(w, proxy, max_weight=None):
    """Clip the weights and rescale them so that sum(proxy * w) = sum(proxy)."""
    proxy = np.clip(np.asarray(proxy, dtype=float), 0.0, None)
    if max_weight is not None:
        w = np.clip(w, 0.0, max_weight)
    norm = np.sum(proxy * w)
    if norm <= 0:
        raise RuntimeError("The reweighted proxy has a null integral")
    return w * (proxy.sum() / norm)


def signal_proxy_weights(sig, sig_var, proxy, proxy_var, max_weight=10.0, max_relerr=0.5):
    """2D shape-only weights w(mSV, score) reshaping the proxy to the signal.

    In the (mSV, score) bins where the proxy statistics is not sufficient, the weight falls back to
    the 1D ratio in the tagger score (mSV-integrated), and to 1 if this is not available either.
    The weights are then clipped to `max_weight` and rescaled to conserve the total proxy yield.

    Returns (weights, info) where info contains the diagnostics of the map.
    """
    w2d, unreliable = shape_ratio(sig, sig_var, proxy, proxy_var, max_relerr=max_relerr)
    # 1D fallback in the tagger score
    w_score, unreliable_score = shape_ratio(sig.sum(axis=0), sig_var.sum(axis=0), proxy.sum(axis=0), proxy_var.sum(axis=0),
                                            max_relerr=max_relerr)
    w_score = np.where(unreliable_score, 1.0, w_score)
    w = np.where(unreliable, np.broadcast_to(w_score, w2d.shape), w2d)
    n_clipped = int(np.sum(w > max_weight))
    w = normalise_weights(w, proxy, max_weight=max_weight)

    sig_c, proxy_c = np.clip(sig, 0, None), np.clip(proxy, 0, None)
    info = {
        "n_bins": int(w.size),
        "n_bins_fallback": int(unreliable.sum()),
        "signal_fraction_in_fallback_bins": float(sig_c[unreliable].sum() / sig_c.sum()),
        "proxy_fraction_in_fallback_bins": float(proxy_c[unreliable].sum() / proxy_c.sum()),
        "n_bins_clipped": n_clipped,
        "max_weight": float(w.max()),
        "proxy_integral": float(proxy_c.sum()),
        "proxy_integral_reweighted": float((proxy_c * w).sum()),
        "proxy_neff": effective_entries(proxy_c, proxy_var),
        "proxy_neff_reweighted": effective_entries(proxy_c * w, proxy_var * w ** 2),
        "signal_neff": effective_entries(sig_c, sig_var),
    }
    return w, info


# ----------------------------------------------------------------------------------------------
# Correlation
# ----------------------------------------------------------------------------------------------
def weighted_correlation(val, x_centers, y_centers):
    """Pearson correlation coefficient of a 2D binned distribution val[x, y]."""
    val = np.clip(np.asarray(val, dtype=float), 0.0, None)
    total = val.sum()
    if total <= 0:
        return float("nan")
    px, py = val.sum(axis=1) / total, val.sum(axis=0) / total
    mx, my = np.sum(px * x_centers), np.sum(py * y_centers)
    sx = np.sqrt(np.sum(px * (x_centers - mx) ** 2))
    sy = np.sqrt(np.sum(py * (y_centers - my) ** 2))
    if sx <= 0 or sy <= 0:
        return float("nan")
    cov = np.sum(val / total * np.outer(x_centers - mx, y_centers - my))
    return float(cov / (sx * sy))


def profile(val, centers, axis):
    """Mean of the variable with bin `centers` along `axis`, in bins of the other variable."""
    val = np.clip(np.asarray(val, dtype=float), 0.0, None)
    shape = [1, 1]
    shape[axis] = -1
    norm = val.sum(axis=axis)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(norm > 0, (val * centers.reshape(shape)).sum(axis=axis) / norm, np.nan)
