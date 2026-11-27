"""Reading a round filter's output at any point of the sky, straight from a map's waves.

A round filter multiplies each multipole of a map by one number k_l. Its output at a point p is

    sum over l of k_l * c_l(p),      c_l(p) = sum over m of a_lm * Y_lm(p)

so once c_l(p) is known for a map and a point, every round filter's output there is one short sum. This gives the
output exactly at p, where a map would give it only at pixel centres.
"""
import numpy as np
import healpy as hp
from scipy.special import sph_harm_y


class Rings:
    """c_l(p) for a fixed set of points, for multipoles 0 to lmax."""

    def __init__(self, lmax, vectors):
        vectors = np.atleast_2d(np.asarray(vectors, dtype=np.float64))
        theta, phi = hp.vec2ang(vectors)
        ell, m = hp.Alm.getlm(lmax)
        self.lmax = lmax
        self.order = np.lexsort((m, ell))                         # the waves sorted by l, then m
        ell, m = ell[self.order], m[self.order]
        self.starts = (np.arange(lmax + 1) * (np.arange(lmax + 1) + 1)) // 2
        y = sph_harm_y(ell[None, :], m[None, :], theta[:, None], phi[:, None])
        y[:, m > 0] *= 2.0                                        # a wave with m > 0 stands for itself and its mirror
        self.re, self.im = np.ascontiguousarray(y.real), np.ascontiguousarray(y.imag)

    def spectra(self, alm, rows=None):
        """c_l(p) for each point (or the chosen rows): an array (points, lmax + 1). `alm` is in healpy's order for
        this lmax."""
        a = np.asarray(alm)[self.order]
        re, im = (self.re, self.im) if rows is None else (self.re[rows], self.im[rows])
        return np.add.reduceat(re * a.real - im * a.imag, self.starts, axis=-1)
