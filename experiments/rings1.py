"""R1: a look at the two ring statistics on the generator's skies (docs/plan-rings.md; D46). Building seeds only; it
reads nothing of the real sky and claims nothing.

    python -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings1 make [--smoke]
    python -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings1 circles [--smoke]
    python -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings1 ringtype [--smoke]
    python -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings1 look [--smoke]

`make`: the generator's skies (seeds 8,001 to 8,100: lensed, this project's cosmology, uneven noise, SMICA's blur),
each with the monopole and dipole of the common mask's kept sky taken away everywhere; their waves to ℓ = 1,535 are
kept on disk2, as made from the whole map and from the map with the masked sky set to zero.
`circles`: the circles' counts: as the claim's settings have them (20′ more, Nside 512, |b| < 20° cut) at nine twists,
for these skies and for DeAbreu et al.'s kind (R0's seeds 7,821 to 7,870); and under the common mask.
`ringtype`: I at the seven γ about R0's 15,897 centres (GAL070 with the 70 GHz point sources), for these skies and for
100 skies made An et al.'s way for SMICA (seeds 8,101 to 8,200).
`look`: what they show, written to docs/data/rings/r1/look.json.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import subprocess
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import inputs, lensed, manifest, rings
from experiments import hawking2 as h2
from experiments import rings0

ROOT = Path(__file__).resolve().parent.parent
TWISTS = (0.0, 2.0, -2.0, 5.0, -5.0, 10.0, -10.0, 20.0, -20.0)
LMAX_W = 3 * rings.CIRCLE_NSIDE - 1                      # 1,535: the waves kept
GP13 = {3: {0: 352, 2: 116, -2: 107, 5: 90, -5: 82, 10: 70, -10: 62, 20: 35, -20: 30},     # the 2013 paper's labels,
        4: {0: 56, 2: 20, -2: 11, 5: 14, -5: 9, 10: 5, -10: 6, 20: 2, -20: 0}}             # its figures 3b and 4b


def settings(smoke):
    if smoke:
        return {"G": (8_001, 8_002), "A": (8_101, 8_102), "D": (7_821, 7_822), "twists": (0.0, 2.0), "every": 25,
                "out": ROOT / "data" / "derived" / "rings" / "r1-smoke", "doc": ROOT / "data" / "derived" / "rings" / "r1-smoke" / "look.json"}
    return {"G": (8_001, 8_100), "A": (8_101, 8_200), "D": (7_821, 7_870), "twists": TWISTS, "every": 1,
            "out": ROOT / "data" / "derived" / "rings" / "r1", "doc": ROOT / "docs" / "data" / "rings" / "r1" / "look.json"}


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def stage_state():
    """The tree's state as a command begins: the commit, and whether anything differs from it besides the ring
    stages' own results (D45's lesson)."""
    st = manifest.tree_state()
    lines = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout.splitlines()
    st["dirty besides the ring stages' results"] = any(not ln[3:].startswith("docs/data/rings/") for ln in lines)
    return st


def seeds(pair):
    return list(range(pair[0], pair[1] + 1))


def minus_dipole_everywhere(m, keep):
    """The map less the monopole and dipole fitted on its kept pixels, taken away everywhere."""
    nside = hp.npix2nside(m.size)
    _, mono, dip = hp.remove_dipole(np.where(keep, m, hp.UNSEEN), bad=hp.UNSEEN, fitval=True, copy=True)
    out = m - mono
    for start in range(0, m.size, 1 << 22):
        stop = min(start + (1 << 22), m.size)
        x, y, z = hp.pix2vec(nside, np.arange(start, stop))
        out[start:stop] -= dip[0] * x + dip[1] * y + dip[2] * z
    return out


def save(path, a):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + ".tmp.npy")
    np.save(tmp, a)
    tmp.rename(path)


def cmd_make(smoke):
    cfg = settings(smoke)
    state = stage_state()
    keep = h2.common_mask()
    times = []
    for s in seeds(cfg["G"]):
        if (cfg["out"] / "G" / f"{s}.npy").exists() and (cfg["out"] / "GZ" / f"{s}.npy").exists():
            continue
        t0 = time.time()
        m = minus_dipole_everywhere(lensed.lensed_sky(s, "project", 1.0, noise="uneven"), keep)
        save(cfg["out"] / "G" / f"{s}.npy", hp.map2alm(m, lmax=LMAX_W, iter=1))
        save(cfg["out"] / "GZ" / f"{s}.npy", hp.map2alm(np.where(keep, m, 0.0), lmax=LMAX_W, iter=1))
        times.append(time.time() - t0)
        say(f"sky {s}: {times[-1]:.0f} s")
    (cfg["out"] / "make-state.json").write_text(json.dumps({"state": state, "seconds per sky": times}) + "\n")
    say("make: done")


def circle_window():
    return hp.gauss_beam(np.radians(20 / 60), lmax=LMAX_W) * hp.pixwin(rings.CIRCLE_NSIDE)[: LMAX_W + 1]


def circle_maps(alm, twists, windowed=True):
    base = hp.alm2map(hp.almxfl(alm, circle_window()) if windowed else alm, rings.CIRCLE_NSIDE, lmax=LMAX_W)
    return [base if s == 0 else rings.twist(base, s) for s in twists]


def counts_of(maps, keep, centres, least_kept=0.0):
    sigma = rings.ring_spreads(rings.band_sums(np.stack(maps, axis=1), keep, centres, rings.CIRCLE_EDGES, squares=True), least_kept)
    c, _ = rings.special_counts(sigma)
    return c[3].tolist(), c[4].tolist()


def cmd_circles(smoke):
    cfg = settings(smoke)
    state, started = stage_state(), time.time()
    twists = cfg["twists"]
    b = rings.latitude(rings.CIRCLE_NSIDE)
    keep_a = np.abs(b) >= rings.CIRCLE_LEAST_B
    keep_b = (hp.ud_grade(h2.common_mask().astype(np.float64), rings.CIRCLE_NSIDE) > 0.9999) & keep_a
    centres = rings.centre_vectors(rings.CIRCLE_CENTRE_NSIDE, rings.circle_centres()[:: cfg["every"]])
    out = {"twists": list(twists), "G": {}, "D": {}, "G common mask": {}}
    per = 5
    # the claim's settings, at every twist: the generator's skies and DeAbreu et al.'s kind
    dcl = inputs.model_strength(LMAX_W) * circle_window() ** 2
    for kind, ss in (("G", seeds(cfg["G"])), ("D", seeds(cfg["D"]))):
        for i in range(0, len(ss), per):
            batch, t0 = ss[i:i + per], time.time()
            maps = []
            for s in batch:
                if kind == "G":
                    maps += circle_maps(np.load(cfg["out"] / "G" / f"{s}.npy"), twists)
                else:
                    maps += circle_maps(rings0.gaussian_alm(s, dcl, LMAX_W), twists, windowed=False)
            n3, n4 = counts_of(maps, keep_a, centres)
            for j, s in enumerate(batch):
                out[kind][str(s)] = {"3": n3[j * len(twists):(j + 1) * len(twists)], "4": n4[j * len(twists):(j + 1) * len(twists)]}
            say(f"{kind} {batch[0]} to {batch[-1]}: >= 3 at S = 0: {[out[kind][str(s)]['3'][0] for s in batch]} ({time.time() - t0:.0f} s)")
    # the common mask, untwisted: from the whole map and from the map zeroed outside the kept sky
    ss = seeds(cfg["G"])
    for i in range(0, len(ss), 25):
        batch = ss[i:i + 25]
        for src in ("G", "GZ"):
            maps = [circle_maps(np.load(cfg["out"] / src / f"{s}.npy"), (0.0,))[0] for s in batch]
            bands = rings.band_sums(np.stack(maps, axis=1), keep_b, centres, rings.CIRCLE_EDGES, squares=True)
            for least in (0.0, 0.5):
                c, _ = rings.special_counts(rings.ring_spreads(bands, least))
                for j, s in enumerate(batch):
                    out["G common mask"].setdefault(str(s), {})[f"{src} least {least}"] = [int(c[3][j]), int(c[4][j])]
        say(f"common mask {batch[0]} to {batch[-1]}: done")
    out.update({"state": state, "seconds": round(time.time() - started, 1), "centres": int(centres.shape[1])})
    (cfg["out"] / "circles.json").write_text(json.dumps(out, indent=1) + "\n")
    say("circles: done")


def ringtype_map(alm):
    a = hp.resize_alm(alm, LMAX_W, LMAX_W, rings.AMN_LMAX, rings.AMN_LMAX) if hp.Alm.getlmax(alm.size) > rings.AMN_LMAX else alm
    return hp.ud_grade(hp.alm2map(a, 2048, lmax=rings.AMN_LMAX), rings.AMN_NSIDE)


def cmd_ringtype(smoke):
    cfg = settings(smoke)
    state, started = stage_state(), time.time()
    keep = hp.ud_grade(((rings0.galactic("GAL070") > 0.5) & (rings0.point_sources() > 0.5)).astype(np.float64), rings.AMN_NSIDE) > 0.5
    pix = np.load(rings0.DERIVED / "amn_centres_GAL070.npy")[:: cfg["every"]]
    centres = rings.centre_vectors(rings.AMN_CENTRE_NSIDE, pix)
    acl = inputs.model_strength(rings.AMN_LMAX) * hp.gauss_beam(np.radians(5 / 60), lmax=rings.AMN_LMAX) ** 2
    per, times = 25, {}
    for kind, ss in (("G", seeds(cfg["G"])), ("A", seeds(cfg["A"]))):
        parts = []
        for i in range(0, len(ss), per):
            batch, t0 = ss[i:i + per], time.time()
            maps = np.empty((hp.nside2npix(rings.AMN_NSIDE), len(batch)))
            for j, s in enumerate(batch):
                alm = np.load(cfg["out"] / "G" / f"{s}.npy") if kind == "G" else rings0.gaussian_alm(s, acl, rings.AMN_LMAX)
                maps[:, j] = ringtype_map(alm)
            parts.append(rings.ring_differences(rings.band_sums(maps, keep, centres, rings.AMN_EDGES)).astype(np.float32))
            times.setdefault(kind, []).append((time.time() - t0) / len(batch))
            say(f"{kind} {batch[0]} to {batch[-1]}: {time.time() - t0:.0f} s")
        save(cfg["out"] / f"ringtype_{kind}.npy", np.concatenate(parts, axis=2))
    common = int(rings.amn_centres(h2.common_mask()).size)
    (cfg["out"] / "ringtype.json").write_text(json.dumps({"state": state, "seconds": round(time.time() - started, 1),
                                                          "centres": int(pix.size), "seconds per sky": times,
                                                          "centres under the common mask by the 1% rule": common}) + "\n")
    say(f"ringtype: done; the common mask leaves {common} centres")


def quant(x, q=(0.05, 0.25, 0.5, 0.75, 0.95)):
    x = np.asarray(x, dtype=np.float64)
    return np.quantile(x, q).round(3).tolist() if x.size else None


def cmd_look(smoke):
    cfg = settings(smoke)
    state, started = stage_state(), time.time()
    c = json.loads((cfg["out"] / "circles.json").read_text())
    twists = c["twists"]
    res = {"what": "R1 (D46): a look at both ring statistics on the generator's skies; building seeds; claims nothing", "smoke": smoke}
    circ = {}
    for kind in ("G", "D"):
        n = {k: np.array([c[kind][s][k] for s in c[kind]], dtype=np.float64) for k in ("3", "4")}     # (skies, twists)
        circ[kind] = {"special at S = 0, at least 3: quantiles 5, 25, 50, 75, 95%": quant(n["3"][:, 0]),
                      "special at S = 0, at least 4: quantiles": quant(n["4"][:, 0])}
        for k in ("3", "4"):
            ratios = {}
            for t, s in enumerate(twists):
                if s == 0:
                    continue
                good = n[k][:, 0] > 0
                ratios[str(s)] = quant(n[k][good, t] / n[k][good, 0])
            circ[kind][f"at least {k}: count at S over count at S = 0, quantiles"] = ratios
    circ["the 2013 paper's real WMAP sky: count at S over count at S = 0"] = {
        k: {str(s): round(GP13[int(k)][int(s)] / GP13[int(k)][0], 3) for s in twists if s != 0 and int(s) in GP13[int(k)]} for k in ("3", "4")}
    cm = c["G common mask"]
    circ["G under the common mask: at least 3 and at least 4, quantiles"] = {
        variant: [quant([cm[s][variant][0] for s in cm]), quant([cm[s][variant][1] for s in cm])]
        for variant in next(iter(cm.values()))}
    res["circles"] = circ
    # the ring-type structures
    ig, ia = np.load(cfg["out"] / "ringtype_G.npy").astype(np.float64), np.load(cfg["out"] / "ringtype_A.npy").astype(np.float64)
    hg, ha = rings.normalised(ig), rings.normalised(ia)
    gp, gm = rings.ring_type_statistics(hg, hg, leave_out=True)
    agp, agm = rings.ring_type_statistics(ha, hg)
    ap, am = rings.ring_type_statistics(ha, ha, leave_out=True)
    gap, gam = rings.ring_type_statistics(hg, ha)
    g14 = rings.GAMMAS.index(0.14)
    rank = np.array([np.mean(am[:, g14] < gam[k, g14]) for k in range(gam.shape[0])])    # An et al.'s percentage
    res["ring-type"] = {
        "gamma": list(rings.GAMMAS), "pi^2/6": float(np.pi ** 2 / 6),
        "mean A+ and A-: G by G's F (leaving itself out)": [gp.mean(axis=0).round(3).tolist(), gm.mean(axis=0).round(3).tolist()],
        "mean A+ and A-: An et al.'s kind by G's F": [agp.mean(axis=0).round(3).tolist(), agm.mean(axis=0).round(3).tolist()],
        "mean A+ and A-: An et al.'s kind by its own F (leaving itself out)": [ap.mean(axis=0).round(3).tolist(), am.mean(axis=0).round(3).tolist()],
        "mean A+ and A-: G by An et al.'s kind's F": [gap.mean(axis=0).round(3).tolist(), gam.mean(axis=0).round(3).tolist()],
        "spread of I, mean over skies (µK): G": ig.std(axis=0).mean(axis=1).round(2).tolist(),
        "spread of I, mean over skies (µK): An et al.'s kind": ia.std(axis=0).mean(axis=1).round(2).tolist(),
        "at 0.14: each G sky's A- ranked among An et al.'s kind (their percentage)": {
            "quantiles 5, 25, 50, 75, 95%": quant(rank),
            "share of G skies above all of An et al.'s kind": float(np.mean(rank == 1.0)),
            "share of G skies at or above 99%": float(np.mean(rank >= 0.99)),
            "An et al.'s kind's own skies": int(am.shape[0])},
    }
    rt = json.loads((cfg["out"] / "ringtype.json").read_text())
    mk = json.loads((cfg["out"] / "make-state.json").read_text())
    res["timing"] = {"make, seconds per sky": quant(mk["seconds per sky"]) if mk["seconds per sky"] else None,
                     "ring-type, seconds per sky": {k: quant(v) for k, v in rt["seconds per sky"].items()},
                     "circles, seconds for the whole command": c["seconds"]}
    res["centres under the common mask by the 1% rule"] = rt["centres under the common mask by the 1% rule"]
    res.update({"states": {"make": mk["state"], "circles": c["state"], "ringtype": rt["state"], "look": state},
                "seconds": round(time.time() - started, 1)})
    cfg["doc"].parent.mkdir(parents=True, exist_ok=True)
    cfg["doc"].write_text(json.dumps(res, indent=1) + "\n")
    say("written:", cfg["doc"])


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    {"make": cmd_make, "circles": cmd_circles, "ringtype": cmd_ringtype, "look": cmd_look}[sys.argv[1]](smoke)
