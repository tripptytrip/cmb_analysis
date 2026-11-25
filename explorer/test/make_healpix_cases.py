"""Write reference HEALPix answers from healpy for the JavaScript port to be checked against."""
import json, sys
import numpy as np
import healpy as hp

rng = np.random.default_rng(7)
n = 20000
z = np.concatenate([rng.uniform(-1, 1, n), [1.0, -1.0, 0.0, 2 / 3, -2 / 3, 0.6666, 0.99999, -0.99999], rng.uniform(0.9, 1, 500), -rng.uniform(0.9, 1, 500)])
phi = np.concatenate([rng.uniform(0, 2 * np.pi, n), [0, 0, 0, 1.0, 2.0, 3.0, 4.0, 5.0], rng.uniform(0, 2 * np.pi, 1000)])
theta = np.arccos(z)
z = np.cos(theta)   # the value healpy itself works from, so points exactly on a pixel edge agree
cases = {"z": z.tolist(), "phi": phi.tolist(), "nest": {}, "ring": {}, "centres": {}}
for nside in (1, 2, 8, 128, 256, 2048):
    cases["nest"][nside] = hp.ang2pix(nside, theta, phi, nest=True).tolist()
    cases["ring"][nside] = hp.ang2pix(nside, theta, phi, nest=False).tolist()
for nside in (1, 4, 128):
    t, p = hp.pix2ang(nside, np.arange(hp.nside2npix(nside)), nest=True)
    cases["centres"][nside] = {"z": np.cos(t).tolist(), "phi": p.tolist()}
json.dump(cases, open(sys.argv[1], "w"))
print("cases written", len(z))
