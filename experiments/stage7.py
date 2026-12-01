"""Stage 7: the real sky, once (docs/freeze.md).

    python -W error::RuntimeWarning -m experiments.stage7 test    the whole of it on a stand-in: one of Planck's
                                                                 simulated skies already spent (realization 1), with a
                                                                 sharp disk of 10 degrees planted at its 95%-found
                                                                 strength; it claims nothing
    python -W error::RuntimeWarning -m experiments.stage7 run     the real sky: once, from a clean tree, with no code
                                                                 changed since the commit docs/freeze.md names

1. The sky brought down the long way to the finer map, as the real sky has always been (stage 4b).
2. Scored by the frozen bank: each member's output over its frozen spread (stage 6a), at every searched cell and radius.
3. A **hit** is a member, radius and cell whose score reaches the bank's frozen threshold there, of either sign. Hits
   are grouped into **candidates** by the plan's found rule: the hit furthest over its threshold first; every hit
   whose centre lies within half its radius (never more than 5 degrees) and whose radius is within a factor of 1.5
   joins it; then the next.
4. Each candidate's checks read off the frozen pass maps (stage 6b) at its member, radius and cell. Where a check reads
   only to multipole 256, a candidate of a member reading to 1024 is read there by the 1-degree edge's member, at the
   same radius and the cell holding its centre.
5. Each candidate's band strengths (D16): reported, deciding nothing.
6. The limits, for every kind: away from every candidate, no pattern of that shape and size, of either sign, at a place
   not hidden, as strong as the strength the frozen bank finds 95 times in 100 (D14), since such a pattern would have
   given a candidate 95 times in 100 and none is there.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import harness, manifest, methods, shapes
from experiments import stage0, stage4, stage6, stage6b
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "data" / "stage7"
LOCAL = ROOT / "data" / "derived" / "working" / "stage7"
FREEZE = ROOT / "docs" / "freeze.md"
SPREADS = ROOT / "data" / "derived" / "working" / "pod" / "s6a-run" / "A.npz"
PASSMAPS = ROOT / "data" / "derived" / "working" / "stage6" / "checks" / "passmaps.npz"
PASSMAPS_RECORD = ROOT / "docs" / "data" / "stage6" / "checks" / "passmaps.json"
FROZEN = ROOT / "docs" / "data" / "stage6" / "run1" / "result.json"
SOURCES = ROOT / "data" / "SOURCES.tsv"
BANK, BANK_OF, KINDS = base.BANK, base.BANK_OF, base.KINDS_ALL
NEAR_DEG, SIZE_FACTOR = 5.0, 1.5
BAND_SKIES = (6_801, 6_900)                          # building seeds: the bands' spreads at a candidate
TEST_REALIZATION, TEST_PLACE_SEED = 1, 6_304
say = base.say


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def recorded_sha(name):
    for line in SOURCES.read_text().splitlines()[1:]:
        cols = line.split("\t")
        if cols[0] == name:
            return cols[2]
    raise KeyError(name)


def frozen_commit():
    m = re.search(r"\*\*Frozen at commit\*\* `([0-9a-f]{7,40})`", FREEZE.read_text())
    if not m:
        sys.exit("docs/freeze.md names no frozen commit")
    return m.group(1)


def load_passmaps():
    record = json.loads(PASSMAPS_RECORD.read_text())
    with np.load(PASSMAPS) as z:
        keys = sorted(k for k in z.files if not k.startswith("shape|"))
        maps = {k: np.unpackbits(z[k], axis=-1, count=int(z[f"shape|{k}"][-1])).astype(bool) for k in keys}
    h = hashlib.sha256()
    for key in keys:
        h.update(key.encode())
        h.update(np.packbits(maps[key]).tobytes())
    if h.hexdigest() != record["sha256 of the verdicts"]:
        sys.exit("the pass maps are not the ones stage 6b froze (their SHA-256 differs)")
    return maps


def hits_of(alm, M, sigma, searched, levels):
    rows = []
    for m in BANK_OF:
        z = M[m].maps(alm[stage4.tag_of(m)]) / sigma[m]
        for i in range(len(shapes.RADII)):
            over = np.flatnonzero(searched[m][i] & (np.abs(z[i]) >= levels[m][i]))
            for cell in over:
                rows.append({"member": m, "size": i, "radius": shapes.RADII[i], "cell": int(cell), "score": float(z[i, cell]),
                             "reach": float(abs(z[i, cell]) / levels[m][i]), "nside": M[m].nside})
    return rows


def candidates_of(hits):
    left = sorted(hits, key=lambda h: -h["reach"])
    out = []
    while left:
        top = left[0]
        v0 = np.array(hp.pix2vec(top["nside"], top["cell"]))
        near = min(0.5 * top["radius"], NEAR_DEG)
        group, rest = [], []
        for h in left:
            v = np.array(hp.pix2vec(h["nside"], h["cell"]))
            angle = np.degrees(np.arccos(np.clip(v0 @ v, -1.0, 1.0)))
            ratio = h["radius"] / top["radius"]
            (group if angle <= near and 1 / SIZE_FACTOR <= ratio <= SIZE_FACTOR else rest).append(h)
        theta, phi = hp.pix2ang(top["nside"], top["cell"])
        out.append({**top, "sign": int(np.sign(top["score"])), "galactic l, b (degrees)": [float(np.degrees(phi)), float(90 - np.degrees(theta))],
                    "hits": len(group)})
        left = rest
    return out


def checks_of(c, maps):
    verdicts = {}
    for check in [*stage6b.CHECKS, "5 mask"]:
        member = c["member"]
        key = f"{check}|{member}"
        cell = c["cell"]
        if key not in maps:                                      # a check read only to 256, for a member reading to 1024
            member = stage6b.LOW_STANDIN
            key = f"{check}|{member}"
            cell = int(hp.vec2pix(128, *hp.pix2vec(c["nside"], c["cell"])))
        verdicts[check] = bool(maps[key][c["size"], cell])
    return verdicts


def band_strengths(c, sky_alm, S):
    shape = c["member"].split()[1]
    tag = stage4.tag_of(c["member"])
    bands = [methods.matched_band(shape, b, S[tag]) for b in range(3)]
    centre = np.array(hp.pix2vec(c["nside"], c["cell"]))
    unit = base.waves_of(harness.pattern_map(shape, c["radius"], centre, base.FINE, False))[tag]
    spreads = np.zeros(3)
    seeds = range(BAND_SKIES[0], BAND_SKIES[1] + 1)
    for seed in seeds:
        alm = base.waves_of(base.short_way(seed))[tag]
        spreads += np.array([band.one(alm, c["size"])[c["cell"]] ** 2 for band in bands])
    spreads = np.sqrt(spreads / len(seeds))
    out = []
    for b, band in enumerate(bands):
        response = band.one(unit, c["size"])[c["cell"]]
        out.append({"strength, uK": float(band.one(sky_alm[tag], c["size"])[c["cell"]] / response),
                    "its spread, uK": float(spreads[b] / abs(response))})
    return out


def look(sky, tag, extra):
    """Steps 2 to 6 on a sky already brought down."""
    started, state = time.time(), manifest.tree_state()
    M, names, searched, sigma = stage6b.setup(SPREADS)
    S = stage4.SET
    frozen = json.loads(FROZEN.read_text())
    levels = {m: np.array(frozen["frozen"]["thresholds"]["the bank"][m], dtype=np.float64) for m in BANK_OF}
    maps = load_passmaps()
    alm = base.waves_of(sky)
    hits = hits_of(alm, M, sigma, searched, levels)
    found = candidates_of(hits)
    for c in found:
        c["checks"] = checks_of(c, maps)
        c["passes every check"] = all(c["checks"].values())
        c["band strengths, deciding nothing"] = band_strengths(c, alm, S)
    limits = {"rule": "away from every candidate, no pattern of this kind at a place not hidden as strong as this (uK), "
                      "of either sign: it would have given a candidate 95 times in 100 (D14)",
              "95% found, uK": frozen["found95_uK"][BANK], "kinds": frozen["kinds"]}
    result = {"what": extra["what"], "registered": extra["registered"], "hits": len(hits), "candidates": found,
              "candidates passing every check": sum(c["passes every check"] for c in found), "limits": limits,
              "inputs": extra["inputs"], "state": state, "seconds": round(time.time() - started, 1)}
    for c in found:
        say(f"candidate: {c['member']}, {c['radius']} degrees, score {c['score']:+.2f} (reach {c['reach']:.3f}), at l, b "
            f"{c['galactic l, b (degrees)'][0]:.1f}, {c['galactic l, b (degrees)'][1]:.1f}; passes every check: {c['passes every check']}")
    say(f"{len(hits)} hits, {len(found)} candidates, {result['candidates passing every check']} passing every check")
    return result


def cmd_test():
    """The whole of stage 7 on a stand-in, claiming nothing."""
    keep_full = harness.full_mask(RAW / stage0.MASK)
    sky = base.planck_sky(TEST_REALIZATION)
    frozen = json.loads(FROZEN.read_text())
    kinds = [tuple(k) for k in frozen["kinds"]]
    strength = frozen["found95_uK"][BANK][kinds.index(("disk", 10))]
    clear = stage6b.clear_share(keep_full, 10)
    vec, sign = harness.places(TEST_PLACE_SEED, 50)
    j = next(j for j in range(50) if clear[hp.vec2pix(256, *vec[j])] >= 0.95)
    sky = sky + sign[j] * strength * harness.pattern_map("disk", 10, vec[j], base.FINE, False)
    theta, phi = hp.vec2ang(vec[j])
    planted = {"shape": "disk", "radius": 10, "strength, uK": float(sign[j] * strength),
               "galactic l, b (degrees)": [float(np.degrees(phi[0])), float(90 - np.degrees(theta[0]))]}
    say("planted:", planted)
    result = look(sky, "test", {"what": "stage 7's test on a stand-in (Planck's simulated sky 1, spent), with a pattern planted; it claims nothing",
                                "registered": False, "inputs": {"stand-in": f"Planck's simulated sky {TEST_REALIZATION}", "planted": planted}})
    LOCAL.mkdir(parents=True, exist_ok=True)
    (LOCAL / "test.json").write_text(json.dumps(base.for_json(result), indent=1) + "\n")
    say("written:", LOCAL / "test.json")


def cmd_run():
    """The real sky, once."""
    state = manifest.tree_state()
    if state["dirty"]:
        sys.exit("the tree is not clean: commit first")
    commit = frozen_commit()
    changed = subprocess.run(["git", "diff", "--quiet", commit, "HEAD", "--", "experiments", "cmb_analysis"], cwd=ROOT).returncode
    if changed:
        sys.exit(f"code has changed since the frozen commit {commit}: stage 7 runs only the frozen code")
    out = OUT / "run1"
    if (out / "result.json").exists():
        sys.exit(f"stage 7 has been made already: {out}. The real sky is read once.")
    inputs = {}
    for name in (stage0.SMICA, stage0.MASK):
        got, want = sha256_file(RAW / name), recorded_sha(name)
        if got != want:
            sys.exit(f"{name} is not the file recorded in data/SOURCES.tsv")
        inputs[name] = got
    keep_full = harness.full_mask(RAW / stage0.MASK)
    sky = harness.reduce_full(stage0.column(RAW / stage0.SMICA, "I_STOKES") * 1e6, keep_full, base.FINE)
    result = look(sky, "run", {"what": "stage 7: the real sky, read once by the frozen bank (docs/freeze.md)", "registered": True,
                               "inputs": {**inputs, "frozen commit": commit}})
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(base.for_json(result), indent=1) + "\n")
    say("written:", out / "result.json")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "test":
        cmd_test()
    elif command == "run":
        cmd_run()
    else:
        sys.exit(__doc__)
