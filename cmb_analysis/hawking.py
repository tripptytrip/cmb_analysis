"""Penrose's Hawking points: the statistic of the claim and of the reply (docs/plan-hawking.md; D27, D28).

The claim (An, Meissner, Nurowski & Penrose 2020, §5) and the reply (Jow & Scott 2020, eqs 1 to 4) measure, around
each direction on the sky, the least-squares slope of temperature against angular distance over an annulus:

    a = [N Σ x_i T_i - Σ x_i Σ T_i] / [N Σ x_i² - (Σ x_i)²],

the sums over the kept (unmasked) pixels whose centres lie at a distance x from the direction with r1 <= x < r1 + ε,
N their number. A strongly negative slope is a hot centre. The reply tries 52 annuli: r1 from 0 to 0.04 rad in steps
of 0.005, ε from 0.01 to 0.08 in steps of 0.01, with r1 + ε <= 0.08. Every edge is a multiple of 0.005 rad, so the
sums are made once per direction over sixteen rings 0.005 rad wide, out to 0.08 rad, and every annulus is a run of
consecutive rings: exactly the sums over its pixels, with no approximation.

The tail statistic (the reply's eqs 2 and 3, after the claim's use of Meissner 2012): with F the distribution of the
slopes of simulated skies at that annulus, over all their directions,

    A+ = -(b/N_dir) Σ log(1 - F(a)^b),    A- = -(b/N_dir) Σ log(1 - (1 - F(a))^b),    b = 10,000,

sensitive to an excess of large positive and of large negative slopes. If F is the true distribution, each is π²/6 on
average. Marginalised over annuli (eq. 4), each sky's statistic is the largest over the 52.

Neither paper says how F is estimated from a finite sample, where F(a) could be 0 or 1. Here F(a) and 1 - F(a) are
(the number of reference slopes below a, or above it, + 1/2) / (their number + 1), which are never 0 or 1. The
normalisation a/σ (σ the spread of the simulated slopes at that annulus) changes neither A+ nor A-; it only says how
many σ a point is.
"""
from typing import NamedTuple

import healpy as hp
import numpy as np
from scipy import sparse

STEP = 0.005                       # rad: every annulus edge is a multiple of this
RINGS = 16                         # rings of width STEP, out to REACH
REACH = RINGS * STEP               # 0.08 rad
EXPONENT = 10_000                  # b in eqs 2 and 3
DIRECTION_NSIDE = 64               # the directions: this grid's pixel centres
DISC = 0.42                        # rad: a direction is dropped when this disc about it is ...
MOST_MASKED = 0.99                 # ... more than this share masked (the reply's rule, read as written; D28)
SHARE_NSIDE = 256                  # the grid on which a disc's masked share is measured


def _scales():
    out = []
    for first in range(9):                         # r1 = 0, 0.005, ..., 0.04
        for width in range(2, RINGS + 1, 2):       # ε = 0.01, 0.02, ..., 0.08
            if first + width <= RINGS:             # r1 + ε <= 0.08
                out.append((first, width))
    return tuple(out)


SCALES = _scales()                 # (first ring, number of rings) for each of the 52 annuli
assert len(SCALES) == 52


def scale_radians(scales=SCALES):
    """(r1, ε) in radians for each annulus."""
    return [(round(first * STEP, 4), round(width * STEP, 4)) for first, width in scales]


def scale_index(r1, eps, scales=SCALES):
    """The index of the annulus (r1, ε), in radians."""
    return scales.index((int(round(r1 / STEP)), int(round(eps / STEP))))


def disc_masked_share(keep, nside=DIRECTION_NSIDE, disc=DISC):
    """For every pixel centre of the direction grid (RING order): the masked share of the disc of radius `disc` about
    it. `keep` is the mask (True where kept) on any grid, RING order. The share is measured on a grid of nside 256:
    each of its pixels counts with the kept share of the pixels within it, and the disc holds the pixels whose centres
    lie within it."""
    share = hp.ud_grade(np.asarray(keep, dtype=np.float64), SHARE_NSIDE)
    vec = np.array(hp.pix2vec(nside, np.arange(hp.nside2npix(nside))))
    out = np.empty(vec.shape[1])
    for p in range(vec.shape[1]):
        out[p] = 1.0 - share[hp.query_disc(SHARE_NSIDE, vec[:, p], disc)].mean()
    return out


def directions(keep, nside=DIRECTION_NSIDE, disc=DISC, most_masked=MOST_MASKED):
    """The directions a sky is read at: the pixel numbers (RING order) of the direction grid's pixels whose disc is at
    most `most_masked` masked."""
    return np.flatnonzero(disc_masked_share(keep, nside, disc) <= most_masked)


class Rings(NamedTuple):
    """For each direction (first axis) and each ring of width STEP out to REACH (second axis): the number of pixels
    whose centres lie in it, kept or not; the number kept; the sums of x and x² over the kept; and, for each sky (last
    axis), the sums of T and of x T over the kept."""
    count_all: np.ndarray            # (D, RINGS)
    count: np.ndarray                # (D, RINGS)
    sum_x: np.ndarray                # (D, RINGS)
    sum_xx: np.ndarray               # (D, RINGS)
    sum_t: np.ndarray                # (D, RINGS, K)
    sum_xt: np.ndarray               # (D, RINGS, K)


def _ring_geometry(nside, keep, v):
    """One direction's kept pixels within REACH, sorted by ring: their numbers, distances and rings, and the number of
    all pixels in each ring."""
    pix = hp.query_disc(nside, v, REACH)
    chord = np.array(hp.pix2vec(nside, pix)) - v[:, None]
    x = 2.0 * np.arcsin(0.5 * np.sqrt(np.einsum("ij,ij->j", chord, chord)))
    inside = x < REACH
    pix, x = pix[inside], x[inside]
    ring = np.minimum((x / STEP).astype(np.uint8), RINGS - 1)
    count_all = np.bincount(ring, minlength=RINGS)
    kept = keep[pix]
    pix, x, ring = pix[kept], x[kept], ring[kept]
    order = np.argsort(ring, kind="stable")
    return pix[order], x[order], ring[order], count_all


def ring_sums(maps, keep, dirs, dir_nside=DIRECTION_NSIDE, chunk=512):
    """The ring sums (`Rings`) of K skies at once. `maps` is (npix, K), RING order, in µK; `keep` the mask on the same
    grid (True where kept); masked pixels' values are never read. `dirs` are pixel numbers of the direction grid.

    The sums of T over each ring are a sparse matrix (rows: direction and ring; columns: pixels) times the maps, made
    for `chunk` directions at a time; the sums of x T the same with x in place of 1."""
    maps = np.asarray(maps, dtype=np.float64)
    if maps.ndim == 1:
        maps = maps[:, None]
    npix, skies = maps.shape
    nside = hp.npix2nside(npix)
    keep = np.asarray(keep, dtype=bool)
    dirs = np.asarray(dirs)
    vec = np.array(hp.pix2vec(dir_nside, dirs))
    D = dirs.size
    out = Rings(np.zeros((D, RINGS), np.int64), np.zeros((D, RINGS), np.int64), np.zeros((D, RINGS)),
                np.zeros((D, RINGS)), np.zeros((D, RINGS, skies)), np.zeros((D, RINGS, skies)))
    for start in range(0, D, chunk):
        stop = min(start + chunk, D)
        cols, xs, counts = [], [], []
        for d in range(start, stop):
            pix, x, ring, count_all = _ring_geometry(nside, keep, vec[:, d])
            count = np.bincount(ring, minlength=RINGS)
            out.count_all[d], out.count[d] = count_all, count
            out.sum_x[d] = np.bincount(ring, weights=x, minlength=RINGS)
            out.sum_xx[d] = np.bincount(ring, weights=x * x, minlength=RINGS)
            cols.append(pix)
            xs.append(x)
            counts.append(count)
        indptr = np.concatenate([[0], np.cumsum(np.concatenate(counts))])
        cols, xs = np.concatenate(cols).astype(np.int32 if npix < 2**31 else np.int64), np.concatenate(xs)
        shape = ((stop - start) * RINGS, npix)
        ones = sparse.csr_matrix((np.ones_like(xs), cols, indptr), shape=shape)
        by_x = sparse.csr_matrix((xs, cols, indptr), shape=shape)
        out.sum_t[start:stop] = (ones @ maps).reshape(stop - start, RINGS, skies)
        out.sum_xt[start:stop] = (by_x @ maps).reshape(stop - start, RINGS, skies)
    return out


def _runs(values, scales):
    """Sums over each annulus's run of rings, from sums over rings (ring axis 1)."""
    zero = np.zeros_like(values[:, :1])
    c = np.concatenate([zero, np.cumsum(values, axis=1)], axis=1)
    return np.stack([c[:, first + width] - c[:, first] for first, width in scales], axis=1)


def slopes(rings, scales=SCALES, least_kept=0.0):
    """The slope a (µK per radian) of every sky about every direction over every annulus, (D, S, K), and the kept
    share of each annulus's pixels, (D, S). A slope is NaN where it is undefined (fewer than two kept pixels, or all at
    one distance) or where the annulus keeps less than `least_kept` of its pixels."""
    n_all = _runs(rings.count_all, scales).astype(np.float64)
    n = _runs(rings.count, scales).astype(np.float64)
    sx, sxx = _runs(rings.sum_x, scales), _runs(rings.sum_xx, scales)
    st, sxt = _runs(rings.sum_t, scales), _runs(rings.sum_xt, scales)
    kept = np.divide(n, n_all, out=np.zeros_like(n), where=n_all > 0)
    den = n * sxx - sx * sx
    ok = (n >= 2) & (den > 1e-12 * n * sxx) & (kept >= least_kept)
    num = n[..., None] * sxt - sx[..., None] * st
    a = np.full(num.shape, np.nan)
    np.divide(num, den[..., None], out=a, where=np.broadcast_to(ok[..., None], num.shape))
    return a, kept


class Reference:
    """The slopes of reference (simulated) skies at each annulus, pooled over skies and directions: the distribution F
    the tail statistic reads. `values` is one array per annulus (NaN, where a slope is undefined, left out)."""

    def __init__(self, values):
        self.sorted = [np.sort(np.asarray(v, dtype=np.float64)[np.isfinite(v)]) for v in values]

    def size(self, s):
        return self.sorted[s].size

    def tails(self, s, a):
        """The lower and upper tail shares of slopes `a` at annulus s: F(a) and 1 - F(a), as (the number of reference
        slopes below a, or above it, + 1/2) / (their number + 1). NaN stays NaN."""
        r = self.sorted[s]
        a = np.asarray(a, dtype=np.float64)
        good = np.isfinite(a)
        below = np.searchsorted(r, np.where(good, a, 0.0), side="left")
        above = r.size - np.searchsorted(r, np.where(good, a, 0.0), side="right")
        lower = np.where(good, (below + 0.5) / (r.size + 1.0), np.nan)
        upper = np.where(good, (above + 0.5) / (r.size + 1.0), np.nan)
        return lower, upper

    def tails_leaving_out(self, s, a):
        """The tail shares of the slopes `a` of a sky that is itself among the reference skies, with F made from the
        others: its own slopes taken out of the counts and of their number, exactly."""
        r = self.sorted[s]
        a = np.asarray(a, dtype=np.float64)
        good = np.isfinite(a)
        own = np.sort(a[good])
        v = np.where(good, a, 0.0)
        below = np.searchsorted(r, v, side="left") - np.searchsorted(own, v, side="left")
        above = (r.size - np.searchsorted(r, v, side="right")) - (own.size - np.searchsorted(own, v, side="right"))
        size = r.size - own.size
        lower = np.where(good, (below + 0.5) / (size + 1.0), np.nan)
        upper = np.where(good, (above + 0.5) / (size + 1.0), np.nan)
        return lower, upper

    def spread(self, s):
        """σ at annulus s: the standard deviation of the reference slopes."""
        return float(np.std(self.sorted[s]))


def tail_terms(t, b=EXPONENT):
    """-log(1 - (1 - t)^b) for tail shares t in (0, 1), computed without loss for t near 0 or 1."""
    t = np.asarray(t, dtype=np.float64)
    return -np.log(-np.expm1(b * np.log1p(-t)))


def tail_statistics(lower, upper, b=EXPONENT):
    """A+ and A- of one sky at one annulus, from its slopes' tail shares over the directions (NaN: not counted).
    A+ = -(b/N) Σ log(1 - F^b) with F = 1 - upper; A- = -(b/N) Σ log(1 - (1 - F)^b) with 1 - F = 1 - lower."""
    ok = np.isfinite(lower) & np.isfinite(upper)
    n = int(ok.sum())
    return b / n * float(tail_terms(upper[ok], b).sum()), b / n * float(tail_terms(lower[ok], b).sum())


def sky_statistics(a, reference, b=EXPONENT):
    """A+ and A- of one sky at every annulus, (S,) each, from its slopes (D, S)."""
    plus, minus = np.empty(a.shape[1]), np.empty(a.shape[1])
    for s in range(a.shape[1]):
        lower, upper = reference.tails(s, a[:, s])
        plus[s], minus[s] = tail_statistics(lower, upper, b)
    return plus, minus


def marginalised(per_scale):
    """The reply's eq. 4: a sky's statistic over all annuli is its largest."""
    return np.max(per_scale, axis=-1)
