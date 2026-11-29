"""Reading a round filter's output at any point of the sky, straight from a map's waves.

A round filter multiplies each multipole of a map by one number k_l. Its output at a point p is

    sum over l of k_l * c_l(p),      c_l(p) = sum over m of a_lm * Y_lm(p)

so once c_l(p) is known for a map and a point, every round filter's output there is one short sum. This gives the
output exactly at p, where a map would give it only at pixel centres.

The Y_lm are worked out here by the usual recurrence upward in l, which is stable to any multipole. (Up to stage 3
they came from `scipy.special.sph_harm_y`. That returns nothing finite from l of about 646 on, and wrong values just
below it. The two agree to rounding up to multipole 512, the highest read before stage 4.)
"""
import numpy as np
import healpy as hp

CHUNK = 16                    # points worked at a time, to keep the memory small


def scaled_legendre(lmax, theta):
    """lambda_lm(theta), with Y_lm(theta, phi) = lambda_lm(theta) * exp(i m phi), for every l up to lmax and m from
    0 to l, at each angle from the pole (radians): an array (points, (lmax + 1)(lmax + 2) / 2), sorted by l and
    then by m. With the usual sign, (-1)^m.

    lambda_mm is made from its logarithm, and each m is then carried upward in l by the three-term recurrence. Where
    lambda_mm is too small to hold (sin(theta)^m under 1e-308), the whole of that m reads zero: for the multipoles
    in use here those values are smaller than anything a sum would notice."""
    theta = np.atleast_1d(np.asarray(theta, dtype=np.float64))
    x, s = np.cos(theta)[:, None], np.sin(theta)[:, None]
    m = np.arange(lmax + 1)
    steps = np.concatenate([[0.0], np.cumsum(np.log((2.0 * m[1:] - 1.0) / (2.0 * m[1:])))])
    with np.errstate(divide="ignore", invalid="ignore", under="ignore"):
        log_seed = 0.5 * (np.log(2.0 * m + 1.0) - np.log(4.0 * np.pi) + steps)[None, :] + np.where(m[None, :] > 0, m[None, :] * np.log(s), 0.0)
        seed = np.where(m % 2 == 0, 1.0, -1.0)[None, :] * np.exp(log_seed)                  # lambda_mm
    starts = (np.arange(lmax + 1) * (np.arange(lmax + 1) + 1)) // 2
    out = np.empty((theta.size, (lmax + 1) * (lmax + 2) // 2))
    out[:, 0] = seed[:, 0]
    before, now = np.zeros_like(seed), seed.copy()            # lambda_{l-2,m} and lambda_{l-1,m}; lambda_mm waits at m = l
    with np.errstate(under="ignore"):
        for ell in range(1, lmax + 1):
            below = m[:ell]
            a = np.sqrt((4.0 * ell * ell - 1.0) / (ell * ell - below * below))
            new = a * x * now[:, :ell]
            if ell > 1:
                b = np.sqrt(((ell - 1.0) ** 2 - below * below) / (4.0 * (ell - 1.0) ** 2 - 1.0))
                new -= (a * b) * before[:, :ell]
            before[:, :ell] = now[:, :ell]
            now[:, :ell] = new
            out[:, starts[ell]: starts[ell] + ell] = new
            out[:, starts[ell] + ell] = seed[:, ell]
    return out


class Rings:
    """c_l(p) for a fixed set of points, for multipoles 0 to lmax."""

    def __init__(self, lmax, vectors):
        vectors = np.atleast_2d(np.asarray(vectors, dtype=np.float64))
        theta, phi = hp.vec2ang(vectors)
        ell, m = hp.Alm.getlm(lmax)
        self.lmax = lmax
        self.order = np.lexsort((m, ell))                         # the waves sorted by l, then m
        m = m[self.order]
        self.starts = (np.arange(lmax + 1) * (np.arange(lmax + 1) + 1)) // 2
        weight = np.where(m > 0, 2.0, 1.0)                        # a wave with m > 0 stands for itself and its mirror
        self.re, self.im = np.empty((len(theta), m.size)), np.empty((len(theta), m.size))
        for i in range(0, len(theta), CHUNK):
            lam = scaled_legendre(lmax, theta[i: i + CHUNK]) * weight
            angle = phi[i: i + CHUNK, None] * m[None, :]
            self.re[i: i + CHUNK] = lam * np.cos(angle)
            self.im[i: i + CHUNK] = lam * np.sin(angle)
        if not (np.isfinite(self.re).all() and np.isfinite(self.im).all()):
            raise FloatingPointError(f"the waves' values at the points are not all finite, up to multipole {lmax}")

    def spectra(self, alm, rows=None):
        """c_l(p) for each point (or the chosen rows): an array (points, lmax + 1). `alm` is in healpy's order for
        this lmax."""
        a = np.asarray(alm)[self.order]
        re, im = (self.re, self.im) if rows is None else (self.re[rows], self.im[rows])
        return np.add.reduceat(re * a.real - im * a.imag, self.starts, axis=-1)
