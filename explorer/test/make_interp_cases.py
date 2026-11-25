"""Reference answers from healpy for smooth sampling between pixel centres."""
import json, sys
import numpy as np
import healpy as hp

rng = np.random.default_rng(11)
out = {}
for nside in (1, 2, 8, 64):
    npix = hp.nside2npix(nside)
    m = rng.uniform(0, 200, npix)
    n = 6000
    z = np.concatenate([rng.uniform(-1, 1, n), rng.uniform(0.97, 1, 800), -rng.uniform(0.97, 1, 800), [1.0, -1.0, 0.0, 2 / 3, -2 / 3]])
    phi = np.concatenate([rng.uniform(0, 2 * np.pi, n + 1600), [0.0, 1.0, 0.0, 3.0, 6.2]])
    theta = np.arccos(z)
    out[nside] = {"map": m.tolist(), "z": np.cos(theta).tolist(), "phi": phi.tolist(),
                  "val": hp.get_interp_val(m, theta, phi, nest=True).tolist()}
json.dump(out, open(sys.argv[1], "w"))
print("interpolation cases written")
