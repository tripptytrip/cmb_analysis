"""R0: checks of the two ring statistics (docs/plan-rings.md; D45). Reads nothing of the real sky; only masks.

    python -W error::RuntimeWarning -m experiments.rings0 theory       Gaussian skies against the theory of a ring's
                                                                        variance and of I
    python -W error::RuntimeWarning -m experiments.rings0 dcs          DeAbreu et al.'s count of special directions over
                                                                        Gaussian skies made their way
    python -W error::RuntimeWarning -m experiments.rings0 amncentres   An et al.'s centre rule on the 2015 70 GHz masks
    python -W error::RuntimeWarning -m experiments.rings0 amnspread    the spread of I on skies made An et al.'s way
    python -W error::RuntimeWarning -m experiments.rings0 amnvariants  the centre rule on the apodized Galactic masks

Building seeds (1 to 9,999): theory 7,801 to 7,818, dcs 7,821 to 7,920, amnspread 7,921 to 7,940. Each result is
written to docs/data/rings/r0/.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import inputs, manifest, rings, rng

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "data" / "rings" / "r0"
DERIVED = ROOT / "data" / "derived" / "rings"
PS_MASK = "LFI_Mask_PointSrc_2048_R2.00.fits"            # hdu 3: LFI_070_PsMask
GAL_MASK = "HFI_Mask_GalPlane-apo0_2048_R2.00.fits"      # fields GAL020 ... GAL099
GAL_MASK_APO = "HFI_Mask_GalPlane-{apo}_2048_R2.00.fits"   # the same, apodized by 2 or 5 degrees
GAL_FIELDS = ("GAL020", "GAL040", "GAL060", "GAL070", "GAL080", "GAL090", "GAL097", "GAL099")
AMN_COUNT = 14_924                                       # An et al. 2018, p. 2


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def write(name, result, started):
    OUT.mkdir(parents=True, exist_ok=True)
    result.update({"state": manifest.tree_state(), "seconds": round(time.time() - started, 1)})
    (OUT / f"{name}.json").write_text(json.dumps(result, indent=1) + "\n")
    say("written:", OUT / f"{name}.json")


def gaussian_alm(seed, cl, lmax):
    """A Gaussian sky's waves with spectrum cl (µK²), multipoles to lmax, from the stream "gaussian check sky"."""
    gen = rng.stream(seed, "gaussian check sky")
    ell, m = hp.Alm.getlm(lmax)
    re, im = gen.standard_normal(ell.size), gen.standard_normal(ell.size)
    z = (re + 1j * im) / np.sqrt(2.0)
    z[m == 0] = re[m == 0]
    return z * np.sqrt(cl[: lmax + 1])[ell]


def every(nside, step):
    """Every step-th pixel of a grid: a spread of centres with no randomness."""
    return np.arange(0, hp.nside2npix(nside), step)


def cmd_theory():
    started = time.time()
    # the circles: Nside 512, a 20′ blur, no mask; about 400 centres of the Nside 32 grid
    lmax = 3 * rings.CIRCLE_NSIDE - 1
    cl = inputs.model_strength(lmax) * hp.gauss_beam(np.radians(20 / 60), lmax=lmax) ** 2
    maps = np.stack([hp.alm2map(gaussian_alm(s, cl, lmax), rings.CIRCLE_NSIDE, lmax=lmax) for s in range(7_801, 7_811)], axis=1)
    keep = np.ones(maps.shape[0], bool)
    centres = rings.centre_vectors(rings.CIRCLE_CENTRE_NSIDE, every(rings.CIRCLE_CENTRE_NSIDE, 31))
    b = rings.band_sums(maps, keep, centres, rings.CIRCLE_EDGES, squares=True)
    n = b.count[..., None]
    var = b.sum_tt / n - (b.sum_t / n) ** 2                       # (C, 28, K), 1/n
    per_sky = var.mean(axis=0)                                    # (28, K)
    got, se = per_sky.mean(axis=1), per_sky.std(axis=1, ddof=1) / np.sqrt(per_sky.shape[1])
    want = np.array([rings.expected_ring_variance(cl, rings.CIRCLE_EDGES[r], rings.CIRCLE_EDGES[r + 1]) for r in range(28)])
    circles = {"ring inner edge, degrees": rings.CIRCLE_EDGES_DEG[:28].tolist(), "theory, µK²": want.round(2).tolist(),
               "measured, µK²": got.round(2).tolist(), "standard error": se.round(2).tolist(),
               "measured less theory, in standard errors": ((got - want) / se).round(2).tolist(),
               "skies": int(maps.shape[1]), "centres": int(centres.shape[1])}
    say("circles: measured/theory", np.round(got / want, 4).tolist())
    del maps
    # the ring-type structures: Nside 1024, multipoles to 1500, a 5′ blur, no mask; about 300 centres
    lmax = rings.AMN_LMAX
    cl = inputs.model_strength(lmax) * hp.gauss_beam(np.radians(5 / 60), lmax=lmax) ** 2
    maps = np.stack([hp.alm2map(gaussian_alm(s, cl, lmax), rings.AMN_NSIDE, lmax=lmax) for s in range(7_811, 7_819)], axis=1)
    keep = np.ones(maps.shape[0], bool)
    centres = rings.centre_vectors(rings.AMN_CENTRE_NSIDE, every(rings.AMN_CENTRE_NSIDE, 163))
    i = rings.ring_differences(rings.band_sums(maps, keep, centres, rings.AMN_EDGES))   # (C, 7, K)
    per_sky = (i * i).mean(axis=0)                                # (7, K): E[I²]; E[I] = 0
    got, se = per_sky.mean(axis=1), per_sky.std(axis=1, ddof=1) / np.sqrt(per_sky.shape[1])
    want = np.array([rings.expected_difference_variance(cl, g) for g in rings.GAMMAS])
    ringtype = {"gamma": list(rings.GAMMAS), "theory, µK²": want.round(3).tolist(), "measured, µK²": got.round(3).tolist(),
                "standard error": se.round(3).tolist(), "measured less theory, in standard errors": ((got - want) / se).round(2).tolist(),
                "skies": int(maps.shape[1]), "centres": int(centres.shape[1])}
    say("ring-type: measured/theory", np.round(got / want, 4).tolist())
    write("theory", {"what": "R0 (D45): Gaussian skies against the theory of a full ring's variance (Moss, Scott & Zibin eq. 2) "
                             "and of the variance of I; no mask; the theory in the limit of many pixels",
                     "circles": circles, "ring-type": ringtype}, started)


def cmd_dcs():
    """DeAbreu et al. 2015's simulated skies: Planck's best-fit spectrum (2018's here, theirs 2015's), made at 2048,
    brought to Nside 512 (here: the Nside 512 pixel window) and smoothed with a 20′ Gaussian; no noise; |b| < 20° cut."""
    started = time.time()
    lmax = 3 * rings.CIRCLE_NSIDE - 1
    win = hp.gauss_beam(np.radians(20 / 60), lmax=lmax) * hp.pixwin(rings.CIRCLE_NSIDE)[: lmax + 1]
    cl = inputs.model_strength(lmax) * win ** 2
    keep = np.abs(rings.latitude(rings.CIRCLE_NSIDE)) >= rings.CIRCLE_LEAST_B
    centres = rings.centre_vectors(rings.CIRCLE_CENTRE_NSIDE, rings.circle_centres())
    seeds = list(range(7_821, 7_921))
    n3, n4 = [], []
    for start in range(0, len(seeds), 20):
        batch = seeds[start:start + 20]
        maps = np.stack([hp.alm2map(gaussian_alm(s, cl, lmax), rings.CIRCLE_NSIDE, lmax=lmax) for s in batch], axis=1)
        sigma = rings.ring_spreads(rings.band_sums(maps, keep, centres, rings.CIRCLE_EDGES, squares=True))
        counts, _ = rings.special_counts(sigma)
        n3 += counts[3].tolist()
        n4 += counts[4].tolist()
        say(f"skies {batch[0]} to {batch[-1]}: special (>= 3) {counts[3].tolist()}")
    q = (0.0, 0.05, 0.5, 0.95, 1.0)
    write("dcs", {"what": "R0 (D45): DeAbreu, Contreras & Scott's count of special directions (>= 3 low rings) over Gaussian skies made "
                          "their way, against their figure 2 (about 105 to 385, peaking near 200, read off)",
                  "seeds": [seeds[0], seeds[-1]], "centres": int(centres.shape[1]),
                  "special (>= 3): min, 5%, median, 95%, max": np.quantile(n3, q).tolist(),
                  "special (>= 4): min, 5%, median, 95%, max": np.quantile(n4, q).tolist(),
                  "special (>= 3) per sky": n3, "special (>= 4) per sky": n4}, started)


def point_sources():
    return hp.read_map(RAW / PS_MASK, hdu=3, dtype=np.float64)


def galactic(name):
    return hp.read_map(RAW / GAL_MASK, field=GAL_FIELDS.index(name), dtype=np.float64)


def cmd_amncentres():
    started = time.time()
    ps = point_sources()
    counts = {}
    DERIVED.mkdir(parents=True, exist_ok=True)
    for name in GAL_FIELDS:
        keep = (galactic(name) > 0.5) & (ps > 0.5)
        c = rings.amn_centres(keep)
        counts[name] = int(c.size)
        np.save(DERIVED / f"amn_centres_{name}.npy", c)
        say(f"{name} with the 70 GHz point sources: {c.size} centres")
    c = rings.amn_centres(ps > 0.5)
    counts["point sources alone"] = int(c.size)
    best = min(GAL_FIELDS, key=lambda n: abs(counts[n] - AMN_COUNT))
    write("amncentres", {"what": "R0 (D45): An et al.'s centre rule (Nside 64 points whose 0.42 rad disc is masked by less than 1%) on Planck "
                                 "2015's 70 GHz point-source mask with each 2015 Galactic-plane mask; theirs gave 14,924",
                         "theirs": AMN_COUNT, "centres by Galactic mask": counts, "nearest": best,
                         "nearest less theirs": counts[best] - AMN_COUNT}, started)


def cmd_amnspread():
    """Skies made An et al.'s way: the theoretical spectrum (2018's here, theirs 2015's), a 13′ beam, multipoles to
    1500, made at Nside 2048 and brought to 1024; no noise. I about the centres of the nearest-matching mask."""
    started = time.time()
    found = json.loads((OUT / "amncentres.json").read_text())
    best = found["nearest"]
    centres_pix = np.load(DERIVED / f"amn_centres_{best}.npy")
    keep = hp.ud_grade(((galactic(best) > 0.5) & (point_sources() > 0.5)).astype(np.float64), rings.AMN_NSIDE) > 0.5
    lmax = rings.AMN_LMAX
    cl = inputs.model_strength(lmax) * hp.gauss_beam(np.radians(13 / 60), lmax=lmax) ** 2
    seeds = list(range(7_921, 7_941))
    maps = np.empty((hp.nside2npix(rings.AMN_NSIDE), len(seeds)))
    for k, s in enumerate(seeds):
        maps[:, k] = hp.ud_grade(hp.alm2map(gaussian_alm(s, cl, lmax), 2048, lmax=lmax), rings.AMN_NSIDE)
    centres = rings.centre_vectors(rings.AMN_CENTRE_NSIDE, centres_pix)
    i = rings.ring_differences(rings.band_sums(maps, keep, centres, rings.AMN_EDGES))   # (C, 7, K)
    g = rings.GAMMAS.index(0.14)
    q = (0.0, 0.001, 0.01, 0.5, 0.99, 0.999, 1.0)
    write("amnspread", {"what": "R0 (D45): I at (0.14, 0.08) on skies made An et al.'s way, pooled over centres and skies, against their "
                                "figure 3 (about -85 to +58 µK, read off)",
                        "mask": best, "centres": int(centres_pix.size), "seeds": [seeds[0], seeds[-1]],
                        "I at 0.14: quantiles 0, 0.1%, 1%, 50%, 99%, 99.9%, 100%": np.quantile(i[:, g], q).round(2).tolist(),
                        "sigma_gamma per sky at 0.14 (µK)": i[:, g].std(axis=0).round(2).tolist(),
                        "sigma_gamma, mean over skies, every gamma (µK)": i.std(axis=0).mean(axis=1).round(2).tolist()}, started)


def cmd_amnvariants():
    """No unapodized mask gave 14,924 (amncentres): the apodized ones, with the edge cut at three levels."""
    started = time.time()
    ps = point_sources() > 0.5
    counts = {}
    for apo in ("apo2", "apo5"):
        for name in ("GAL060", "GAL070"):
            g = hp.read_map(RAW / GAL_MASK_APO.format(apo=apo), field=GAL_FIELDS.index(name), dtype=np.float64)
            for rule, kept in (("weight > 0.5", g > 0.5), ("weight > 0.999", g > 0.999), ("weight > 0", g > 0.0)):
                counts[f"{apo} {name} {rule}"] = int(rings.amn_centres(kept & ps).size)
                say(apo, name, rule, counts[f"{apo} {name} {rule}"])
    write("amnvariants", {"what": "R0 (D45): An et al.'s centre rule on the 2°- and 5°-apodized 2015 Galactic-plane masks, the apodized edge cut "
                                  "at three levels, with the 70 GHz point sources; theirs gave 14,924",
                          "theirs": AMN_COUNT, "centres": counts}, started)


if __name__ == "__main__":
    {"theory": cmd_theory, "dcs": cmd_dcs, "amncentres": cmd_amncentres, "amnspread": cmd_amnspread,
     "amnvariants": cmd_amnvariants}[sys.argv[1]]()
