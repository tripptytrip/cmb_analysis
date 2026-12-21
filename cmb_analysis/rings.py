"""Penrose's rings: the statistics of the two ring claims of conformal cyclic cosmology (docs/plan-rings.md; D44, D45).

**The circles** (Gurzadyan & Penrose 2013, p. 1-2 and appendix B, as DeAbreu, Contreras & Scott 2015 rebuilt them on
Planck): about each centre, the temperature spread σ = √(mean T² - (mean T)²) over the kept pixels of each of 28 rings
[R, R + 0.5°), R = 2.5° to 16°; a ring is low if its σ is at least 15 µK below the mean of the centre's σ over its
rings; a run of adjacent low rings counts once; a centre is special if it has at least three (and, separately, four)
separate low rings. The centres are the Nside 32 grid's with |b| >= 20°.

**The ring-type structures** (An, Meissner & Nurowski 2018, arXiv:1510.06537 v2, p. 2-3): about each centre, for
γ = 0.10 to 0.34 rad in steps of 0.04 and ε = 0.08, I = the mean temperature over the kept pixels of the inner annulus
[γ - ε, γ) less that of the outer [γ, γ + ε); Î = I/σ_γ, σ_γ the spread of the map's I over its centres; with F_γ the
distribution of reference skies' Î, A+ = -(a/N) Σ log(1 - F^a) and A- = -(a/N) Σ log(1 - (1 - F)^a), a = 10,000. The
centres are the Nside 64 points whose 0.42 rad disc overlaps the masks by less than 1%. Every annulus edge lies on the
grid 0.02, 0.06, ..., 0.42 rad, so ten bands give every annulus.

Both rest on one routine, `band_sums`: exact sums over the pixels whose centres lie in bands of angular distance about
each centre, for many skies at once (sparse, in chunks, as `hawking.ring_sums`).

**The twist** (Gurzadyan & Penrose 2013, as its table 1 fixes the formula it misprints): each ring of constant Galactic
colatitude Θ (degrees) is turned by SΘ/90 degrees in longitude, done on each HEALPix ring by the Fourier shift.
"""
from typing import NamedTuple, Optional

import healpy as hp
import numpy as np
from scipy import sparse

from . import hawking

# the circles
CIRCLE_NSIDE = 512
CIRCLE_CENTRE_NSIDE = 32
CIRCLE_LEAST_B = 20.0                                   # degrees: centres at |b| >= this
CIRCLE_EDGES_DEG = 2.5 + 0.5 * np.arange(29)           # 2.5, 3.0, ..., 16.5: 28 rings
CIRCLE_EDGES = np.radians(CIRCLE_EDGES_DEG)
CIRCLE_DEPTH = 15.0                                     # µK
CIRCLE_LEAST = (3, 4)                                   # separate low rings that make a centre special

# the ring-type structures
AMN_NSIDE = 1024
AMN_LMAX = 1500
AMN_CENTRE_NSIDE = 64
AMN_DISC = 0.42                                         # rad
AMN_MOST_MASKED = 0.01                                  # a centre's disc must be masked by less than this share
AMN_STEP = 0.04
AMN_EDGES = 0.02 + AMN_STEP * np.arange(11)            # 0.02, 0.06, ..., 0.42: ten bands
GAMMAS = (0.10, 0.14, 0.18, 0.22, 0.26, 0.30, 0.34)
EPSILON = 0.08
EXPONENT = 10_000                                       # a


class Bands(NamedTuple):
    """For each centre (first axis) and band (second): the number of pixels whose centres lie in it, kept or not; the
    number kept; and, for each sky (last axis), the sums of T and (if asked) of T² over the kept."""
    count_all: np.ndarray                               # (C, B)
    count: np.ndarray                                   # (C, B)
    sum_t: np.ndarray                                   # (C, B, K)
    sum_tt: Optional[np.ndarray]                        # (C, B, K) or None


def centre_vectors(nside, pix):
    return np.array(hp.pix2vec(nside, np.asarray(pix)))


def latitude(nside):
    """Galactic latitude b in degrees of every pixel centre (RING order)."""
    theta, _ = hp.pix2ang(nside, np.arange(hp.nside2npix(nside)))
    return 90.0 - np.degrees(theta)


def _band_geometry(nside, keep, v, edges):
    pix = hp.query_disc(nside, v, edges[-1])
    chord = np.array(hp.pix2vec(nside, pix)) - v[:, None]
    x = 2.0 * np.arcsin(0.5 * np.sqrt(np.einsum("ij,ij->j", chord, chord)))
    band = np.searchsorted(edges, x, side="right") - 1
    inside = (band >= 0) & (band < edges.size - 1)
    pix, band = pix[inside], band[inside]
    count_all = np.bincount(band, minlength=edges.size - 1)
    kept = keep[pix]
    pix, band = pix[kept], band[kept]
    order = np.argsort(band, kind="stable")
    return pix[order], band[order], count_all


def band_sums(maps, keep, centres, edges, squares=False, chunk=64):
    """The `Bands` of K skies at once. `maps` is (npix, K), RING order, in µK; `keep` the mask on the same grid (True
    where kept), masked pixels never read; `centres` unit vectors (3, C); `edges` the band edges in radians (a pixel
    is in band i if edges[i] <= its distance < edges[i + 1])."""
    maps = np.asarray(maps, dtype=np.float64)
    if maps.ndim == 1:
        maps = maps[:, None]
    npix, skies = maps.shape
    nside = hp.npix2nside(npix)
    keep = np.asarray(keep, dtype=bool)
    edges = np.asarray(edges, dtype=np.float64)
    nb, nc = edges.size - 1, centres.shape[1]
    count_all, count = np.zeros((nc, nb), np.int64), np.zeros((nc, nb), np.int64)
    sum_t = np.zeros((nc, nb, skies))
    sum_tt = np.zeros((nc, nb, skies)) if squares else None
    sq = maps * maps if squares else None
    for start in range(0, nc, chunk):
        stop = min(start + chunk, nc)
        cols, counts = [], []
        for c in range(start, stop):
            pix, band, ca = _band_geometry(nside, keep, centres[:, c], edges)
            n = np.bincount(band, minlength=nb)
            count_all[c], count[c] = ca, n
            cols.append(pix)
            counts.append(n)
        indptr = np.concatenate([[0], np.cumsum(np.concatenate(counts))])
        cols = np.concatenate(cols).astype(np.int32 if npix < 2**31 else np.int64)
        m = sparse.csr_matrix((np.ones(cols.size), cols, indptr), shape=((stop - start) * nb, npix))
        sum_t[start:stop] = (m @ maps).reshape(stop - start, nb, skies)
        if squares:
            sum_tt[start:stop] = (m @ sq).reshape(stop - start, nb, skies)
    return Bands(count_all, count, sum_t, sum_tt)


# --- the circles ---------------------------------------------------------------------------------------------------

def circle_centres(nside=CIRCLE_CENTRE_NSIDE, least_b=CIRCLE_LEAST_B):
    """Pixel numbers (RING) of the centre grid's pixels with |b| >= least_b."""
    return np.flatnonzero(np.abs(latitude(nside)) >= least_b)


def ring_spreads(bands, least_kept=0.0):
    """σ (µK) of each centre's rings for each sky, (C, 28, K): √(mean T² - (mean T)²) over the kept pixels. NaN where
    a ring keeps fewer than two pixels or less than `least_kept` of its pixels."""
    n = bands.count[..., None].astype(np.float64)
    ok = (bands.count >= 2) & (bands.count >= least_kept * bands.count_all)
    safe = np.where(n > 0, n, 1.0)
    mean = bands.sum_t / safe
    var = np.clip(bands.sum_tt / safe - mean * mean, 0.0, None)
    sigma = np.sqrt(var)
    sigma[~np.broadcast_to(ok[..., None], sigma.shape)] = np.nan
    return sigma


def low_rings(sigma, depth=CIRCLE_DEPTH):
    """True where a ring's σ is at least `depth` below the mean of its centre's σ over the rings measured (the ring
    itself included). An unmeasured (NaN) ring is never low."""
    good = np.isfinite(sigma)
    n = good.sum(axis=1, keepdims=True)
    mean = np.where(good, sigma, 0.0).sum(axis=1, keepdims=True) / np.maximum(n, 1)
    return good & (np.where(good, sigma, np.inf) <= mean - depth)


def separate_low(low):
    """The number of runs of adjacent low rings for each centre and sky, (C, K): a run counts once; an unmeasured ring
    between two low rings separates them."""
    before = np.concatenate([np.zeros_like(low[:, :1]), low[:, :-1]], axis=1)
    return (low & ~before).sum(axis=1)


def special_counts(sigma, depth=CIRCLE_DEPTH, least=CIRCLE_LEAST):
    """{k: the number of centres with at least k separate low rings, for each sky (K,)} and the runs (C, K)."""
    runs = separate_low(low_rings(sigma, depth))
    return {k: (runs >= k).sum(axis=0) for k in least}, runs


# --- the ring-type structures --------------------------------------------------------------------------------------

def amn_centres(keep, nside=AMN_CENTRE_NSIDE, disc=AMN_DISC, most_masked=AMN_MOST_MASKED):
    """Pixel numbers (RING) of the Nside 64 points whose disc of 0.42 rad is masked by less than 1% (the masked
    share measured on a grid of Nside 256, as `hawking.disc_masked_share`)."""
    return np.flatnonzero(hawking.disc_masked_share(keep, nside, disc) < most_masked)


def _band(edge):
    return int(round((edge - AMN_EDGES[0]) / AMN_STEP))


def annulus_bands(gamma, eps=EPSILON):
    """(first, middle, end) band numbers: the inner annulus is bands first..middle-1, the outer middle..end-1."""
    return _band(gamma - eps), _band(gamma), _band(gamma + eps)


def ring_differences(bands, gammas=GAMMAS, eps=EPSILON):
    """I (µK) for each centre, γ and sky, (C, len(gammas), K): the inner annulus's mean less the outer's."""
    out = np.empty((bands.sum_t.shape[0], len(gammas), bands.sum_t.shape[2]))

    def mean(lo, hi):
        n = bands.count[:, lo:hi].sum(axis=1)[:, None].astype(np.float64)
        s = bands.sum_t[:, lo:hi].sum(axis=1)
        return np.divide(s, n, out=np.full_like(s, np.nan), where=n > 0)

    for g, gamma in enumerate(gammas):
        a, b, c = annulus_bands(gamma, eps)
        out[:, g] = mean(a, b) - mean(b, c)
    return out


def normalised(i):
    """Î = I/σ_γ, σ_γ the spread of each sky's I over its centres at that γ."""
    return i / i.std(axis=0, keepdims=True)


def ring_type_statistics(ihat, reference, leave_out=False, exponent=EXPONENT):
    """A+ and A- for each sky and γ, (K, G) each. `ihat` (C, G, K) are the skies' Î; `reference` (C, G, M) the
    reference skies' Î, pooled over centres and skies into F_γ. With `leave_out`, `ihat` are the reference skies
    themselves, each judged by F from the others."""
    skies, gs = ihat.shape[2], ihat.shape[1]
    plus, minus = np.empty((skies, gs)), np.empty((skies, gs))
    for g in range(gs):
        ref = hawking.Reference([reference[:, g, :].ravel()])
        for k in range(skies):
            tails = ref.tails_leaving_out(0, ihat[:, g, k]) if leave_out else ref.tails(0, ihat[:, g, k])
            plus[k, g], minus[k, g] = hawking.tail_statistics(*tails, b=exponent)
    return plus, minus


# --- the twist -----------------------------------------------------------------------------------------------------

def twist(m, s_deg):
    """Gurzadyan & Penrose's sky-twist: what lay at longitude φ on the ring of colatitude Θ (degrees) is moved to
    φ + s·Θ/90 degrees. Done on each HEALPix ring (RING order) by the Fourier shift; each ring's Nyquist term, which
    a real sequence cannot carry shifted, is kept by its cosine."""
    m = np.asarray(m, dtype=np.float64)
    nside = hp.npix2nside(m.size)
    start, ringpix, costh, _, _ = hp.ringinfo(nside, np.arange(1, 4 * nside))
    out = np.empty_like(m)
    for s0, n, c in zip(start, ringpix, costh):
        dphi = np.radians(s_deg * np.degrees(np.arccos(c)) / 90.0)
        f = np.fft.rfft(m[s0:s0 + n])
        k = np.arange(f.size)
        phase = np.exp(-1j * k * dphi)
        if n % 2 == 0:
            phase[-1] = np.cos(k[-1] * dphi)
        out[s0:s0 + n] = np.fft.irfft(f * phase, n)
    return out


# --- theory for Gaussian skies -------------------------------------------------------------------------------------

def legendre_table(x, lmax):
    """P_0(x) ... P_lmax(x) by the three-term recurrence."""
    p = np.empty(lmax + 1)
    p[0] = 1.0
    if lmax >= 1:
        p[1] = x
    for n in range(1, lmax):
        p[n + 1] = ((2 * n + 1) * x * p[n] - n * p[n - 1]) / (n + 1)
    return p


def legendre_average(a, b, lmax):
    """w_ℓ, ℓ = 0..lmax: the mean of P_ℓ(cos θ) over the annulus a <= θ < b (by area)."""
    x1, x2 = np.cos(b), np.cos(a)
    p1, p2 = legendre_table(x1, lmax + 1), legendre_table(x2, lmax + 1)
    ints = np.empty(lmax + 1)
    ints[0] = x2 - x1
    ell = np.arange(1, lmax + 1)
    ints[1:] = ((p2[2:] - p2[:-2]) - (p1[2:] - p1[:-2])) / (2 * ell + 1)
    return ints / (x2 - x1)


def expected_ring_variance(cl, a, b):
    """The mean over skies of a full ring's variance (1/n), for a Gaussian sky of spectrum `cl` (beam and pixel window
    included): Moss, Scott & Zibin's eq. 2 in the limit of many pixels, Σ (2ℓ + 1)/(4π) C_ℓ (1 - w_ℓ²)."""
    ell = np.arange(cl.size)
    w = legendre_average(a, b, cl.size - 1)
    return float(np.sum((2 * ell + 1) / (4 * np.pi) * cl * (1.0 - w * w)))


def expected_difference_variance(cl, gamma, eps=EPSILON):
    """The variance of I for a Gaussian sky of spectrum `cl`, full rings: Σ (2ℓ + 1)/(4π) C_ℓ (w_in - w_out)²."""
    ell = np.arange(cl.size)
    w_in = legendre_average(gamma - eps, gamma, cl.size - 1)
    w_out = legendre_average(gamma, gamma + eps, cl.size - 1)
    return float(np.sum((2 * ell + 1) / (4 * np.pi) * cl * (w_in - w_out) ** 2))
