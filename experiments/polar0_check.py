"""Polarisation P0, a check made after its first result (D26): the pattern on a wavenumber grid three times denser.

    python -W ignore -m experiments.polar0_check
"""
import sys, numpy as np, camb

import cmb_analysis
from experiments import polar0 as P
from cmb_analysis import shapes
out = {}
for boost in (1.0, 3.0):
    pars = P.cosmology()
    pars.Accuracy.IntkAccuracyBoost = boost
    L, q, dT, dE, D = P.transfers(pars)
    print("boost", boost, "q points", q.size, "spacing near 0.05:", np.diff(q)[np.searchsorted(q, 0.05)], flush=True)
    for radius in (2, 10, 60):
        zc = D * np.cos(np.radians(radius)); Rk = P.disturbance(q, zc, D)
        ramp = np.sqrt((2 * L + 1) / (4 * np.pi)) * shapes.transform("ramp", radius, P.LMAX)[L]
        fit = (L >= 2) & (L <= 20)
        t = P.multipoles(L, q, dT, Rk, +1); e = P.multipoles(L, q, dE, Rk, +1)
        s = np.sum(t[fit] * ramp[fit]) / np.sum(t[fit] ** 2)
        out[(boost, radius)] = (s * t, s * e, ramp)
        sel = (L > 20) & (L <= 400)
        print(f"  {radius} deg: T/ramp power at 21-400: {np.sum((s*t)[sel]**2)/np.sum(ramp[sel]**2):.3f}; |E| sum {np.sum(np.abs(s*e)):.3e}", flush=True)
for radius in (2, 10, 60):
    t1, e1, _ = out[(1.0, radius)]; t3, e3, _ = out[(3.0, radius)]
    print(radius, "T change rms/rms", np.sqrt(np.sum((t3 - t1) ** 2) / np.sum(t3 ** 2)), "E change", np.sqrt(np.sum((e3 - e1) ** 2) / np.sum(e3 ** 2)))
