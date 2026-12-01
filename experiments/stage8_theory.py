"""Stage 8: the limits in the theory's terms (docs/theory-limits.md, D22). It reads nothing of the real sky.

    python -W error::RuntimeWarning -m experiments.stage8_theory

The earlier searches parameterise a collision by its central amplitude z0 (the fractional temperature at the centre of
the disk; our ramp's strength is z0 times the sky's mean temperature) and its radius, with radii distributed as the
sine of the radius from 2 to 90 degrees, directions uniform, hot or cold equally (Feeney et al. 2013, eq. 32-33).

For a collision of amplitude z0 and radius R at a random place on the sky, the chance the frozen bank gives a candidate
for it is the share of stage 6a's 100 random places x 1,000 fresh skies whose strength-to-find is at most |z0| T, along the pattern's own sign
(places behind the mask count as not found). Averaged over radii with the sine weight, that is p(z0). The real sky gave
no candidate, so if collisions of amplitude z0 fall on the sky at random, N of them on average, then
exp(-N p(z0)) >= 0.05: N < 3.0 / p(z0), at 95%.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
C = ROOT / "data" / "derived" / "working" / "pod" / "s6a-run" / "C.npz"
RESULT = ROOT / "docs" / "data" / "stage6" / "run1" / "result.json"
OUT = ROOT / "docs" / "data" / "stage8" / "theory.json"
T_CMB_UK = 2.7255e6                                   # the sky's mean temperature, µK
Z0 = (2e-5, 3e-5, 4e-5, 5e-5, 6e-5, 7.5e-5, 1e-4, 1.25e-4, 1.5e-4, 2e-4, 3e-4)
SHAPES = ("ramp", "ramp1", "ramp2")


def sine_weights(radii):
    """Each searched radius stands for the radii nearest it; the weights are the sine law's share of each stretch,
    from 2 to 90 degrees."""
    r = np.array(radii, dtype=float)
    edges = np.concatenate([[r[0]], (r[1:] + r[:-1]) / 2, [r[-1]]])
    c = np.cos(np.radians(edges))
    w = c[:-1] - c[1:]
    return w / w.sum()


def main():
    result = json.loads(RESULT.read_text())
    kinds = [tuple(k) for k in result["kinds"]]
    entries = [*result["methods"], "bank of six", "oracle fine", "oracle low"]
    places = result["sizes"]["places"]
    with np.load(C) as z:
        need = z["need"][entries.index("bank of six")]            # (skies, places x kinds), µK
    skies = need.shape[0]
    need = need.reshape(skies, places, len(kinds))
    out = {"what": "stage 8: the frozen bank's chance of a candidate for a collision of central amplitude z0, averaged over "
                   "the sky (mask included) and over radii 2 to 90 degrees with the sine law, and the 95% bound on the "
                   "mean number of such collisions the real sky's lack of candidates gives", "z0": list(Z0), "shapes": {}}
    for shape in SHAPES:
        radii = [r for s, r in kinds if s == shape]
        w = sine_weights(radii)
        found = np.array([[np.mean(need[:, :, kinds.index((shape, r))] <= z0 * T_CMB_UK) for r in radii] for z0 in Z0])
        p = found @ w
        out["shapes"][shape] = {"radii": radii, "sine weights": w.tolist(), "found, by radius": found.tolist(),
                                "p(z0)": p.tolist(), "mean number below, at 95%": [3.0 / x if x > 0 else None for x in p]}
        print(shape, " ".join(f"z0={z0:.1e}: p={x:.3f} N<{(3.0 / x if x > 0 else float('inf')):.1f}" for z0, x in zip(Z0, p)))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print("written:", OUT)


if __name__ == "__main__":
    main()
