"""Stage 4b: realistic skies (docs/prereg/stage4b-look.md).

    python -W error::RuntimeWarning -m experiments.stage4b inputs RAW_DIR              the noise to multipole 4096
    python -W error::RuntimeWarning -m experiments.stage4b reduce SIMS_DIR FIRST LAST  Planck's simulated skies, brought to the finer map
    python -W error::RuntimeWarning -m experiments.stage4b smoke                       a few minutes of the look, to prove the plumbing
    python -W error::RuntimeWarning -m experiments.stage4b look                        the first look (it claims nothing)
    python -W error::RuntimeWarning -m experiments.stage4b smoke-run                   the registered run's new parts in small (a Planck sky stands in for the real one)
    python -W error::RuntimeWarning -m experiments.stage4b run                         the registered run (docs/prereg/stage4b.md)
    python -W error::RuntimeWarning -m experiments.stage4b judge [run1]                its predictions, judged from its result
    python -W error::RuntimeWarning -m experiments.stage4b report [look1]

`inputs` reads the two half-mission maps (their difference only, which holds the noise and not the sky) and the masks,
and writes `cmb_analysis/inputs/noise_tt_full.txt`, kept in the repository. `reduce` brings each of Planck's simulated
skies to the finer map exactly as the real sky will be brought, as the files arrive, and keeps the results on the local
disk under `data/derived/working/planck/`. The real sky's map is not read.

The look puts four kinds of sky through the bank of six with one calibration (stage 4a's look's): our skies made the
short way (as every sky so far), Planck's simulated skies, and our skies made the long way, each against the same
patterns at the same places; it plants the theory's two shapes; it compares patterns made the long way with the short;
and it rehearses the likeness check on the finer map with stand-ins, none of them the real sky.

CMB_WORKERS=n shares the work among n processes, in fixed blocks joined in order, so the result is the same to the last
bit whatever n is.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import healpy as hp

from cmb_analysis import floor, harness, inputs, likeness, manifest, methods, rng, shapes, skies, working
from cmb_analysis.blocks import in_blocks
from experiments import stage0, stage4

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "data" / "derived" / "working" / "stage4b"
PLANCK = ROOT / "data" / "derived" / "working" / "planck"
OUT = ROOT / "docs" / "data" / "stage4b"
RAW = ROOT / "data" / "raw"
SIMS = Path(os.environ.get("CMB_SIMS", "/media/michael/expansion/cmb-collisions-sims/raw"))

FINE = "w512s"                                       # the bank's map: the finer map, not cut (D10)
SIM_BYTES = 603_987_840                              # every simulated sky's file: two header blocks and the table
KINDS = ("cmb", "noise")                             # texture and noise, in the files' own words
# Where a calibration comes from: stage 4a's look (for 4b's look) or stage 4a's registered run (for 4b's run): its
# result, and the arrays of its highest scores (B.npz) and strengths-to-find (C.npz) kept on the local disk.
CALIBRATIONS = {"look1": (ROOT / "docs" / "data" / "stage4" / "look1", ROOT / "data" / "derived" / "working" / "pod" / "s4-look"),
                "run1": (ROOT / "docs" / "data" / "stage4" / "run1", ROOT / "data" / "derived" / "working" / "pod" / "s4-run")}

BANK = "bank of six"
BANK_OF = stage4.BANKS[BANK]
THEORY_MARKS = tuple(f"M4 {shape} low" for shape in shapes.THEORY)
KINDS_ALL = [*harness.PAIRS, *harness.THEORY_PAIRS]  # the six shapes' 66 kinds, then the theory's 22
SIZES = {
    "smoke": {"A": (1, 20), "B": (1_001, 1_040), "C": (2_001, 2_010), "places_seed": 21, "places": 4, "planck": (0, 3),
              "routes": (3_201, 3_203), "long_places": 1, "long_kinds": [("disk", 10), ("bump", 30)], "table": (4_001, 4_040),
              "stand_ins": 3, "stand_in_seeds": {"short way": 6_001, "5% stronger": 6_101, "no pixel factor": 6_201},
              "noise_only": (4_001, 4_010), "arrival": (0, 1), "calibration": "look1", "reuse": False, "check_c": False,
              "checks": 2, "checks_seed": 22, "real": False, "out": "smoke"},
    # the registered run's new parts in small: long-way table and stand-ins, checks, and a stand-in for the real sky
    "smoke-run": {"A": (1, 20), "B": (1_001, 1_040), "C": (2_001, 2_010), "places_seed": 21, "places": 3, "planck": (0, 3),
                  "routes": (3_201, 3_202), "long_places": 0, "long_kinds": None, "table": (4_001, 4_030), "table_kind": "long",
                  "stand_ins": 2, "stand_in_seeds": {"long way": 6_001, "long 5% stronger": 6_101, "long no pixel factor": 6_201},
                  "noise_only": (4_001, 4_010), "arrival": (0, 1), "calibration": "look1", "reuse": False, "check_c": False,
                  "checks": 2, "checks_seed": 22, "real": {"stand_in": 1}, "out": "smoke-run"},
    "look": {"A": (1, 400), "B": (1_001, 2_000), "C": (2_001, 2_300), "places_seed": 21, "places": 60, "planck": (0, 59),
             "routes": (3_201, 3_300), "long_places": 10, "long_kinds": None, "table": (4_001, 6_000),
             "stand_ins": 100, "stand_in_seeds": {"short way": 6_001, "5% stronger": 6_101, "no pixel factor": 6_201},
             "noise_only": (4_001, 4_200), "arrival": (0, 9), "calibration": "look1", "reuse": True, "check_c": True,
             "checks": 0, "checks_seed": 22, "real": False, "out": "look1"},
    # The registered run (docs/prereg/stage4b.md): stage 4a's registered calibration, and everything else fresh.
    "run": {"A": (70_001, 71_000), "B": (71_001, 73_000), "C": (74_001, 74_300), "places_seed": 74_301, "places": 100,
            "planck": (60, 299), "routes": (74_401, 74_600), "long_places": 0, "long_kinds": None, "table": (75_001, 77_000),
            "table_kind": "long", "stand_ins": 300,
            "stand_in_seeds": {"long way": 77_001, "long 5% stronger": 77_301, "long no pixel factor": 77_601},
            "noise_only": (77_901, 78_100), "arrival": (60, 69), "calibration": "run1", "reuse": True, "check_c": False,
            "checks": 100, "checks_seed": 74_302, "real": True, "out": "run1"},
}
BLOCK, PLACES_IN_A_BLOCK, PATTERNS_AT_A_TIME, LONG_IN_A_BLOCK = 50, 2, 2000, 2
LIKENESS_BANDS = ((250, 399), (400, 599), (600, 799), (800, 1023))
LIKENESS_NAMES = [f"band {a}-{b}" for a, b in LIKENESS_BANDS] + ["spread", "skewness", "kurtosis", "edge"]
ARRIVAL_BANDS = ((2, 30), (30, 100), (100, 300), (300, 600), (600, 900), (900, 1200), (1200, 1535))
# The bars of the registered run (docs/prereg/stage4b.md, section 6).
BARS = {"P1": (0.93, 1.06), "P2": (3, 21), "P3": (0.94, 1.06), "P4": 1.14, "P5_noise": (0.85, 1.15), "P5_wolf": 0.96,
        "P5_teeth": 0.95, "P6": (5, 25)}

W = {}                                               # what a worker process needs, set before the processes start


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def sim_name(kind, i):
    return f"dx12_v3_smica_{kind}_mc_{i:05d}_raw.fits"


def reduced_path(kind, i):
    return PLANCK / f"{kind}_{i:05d}_{FINE}.npy"


# ---------------------------------------------------------------- inputs

def cmd_inputs(raw):
    """The noise's strength in the full map up to multipole 4096, measured as `noise_tt.txt` was: half of the
    difference of the two half-mission maps, outside the common mask and the missing-pixel mask, divided by the share
    of sky used, averaged over bands of width max(4, a fifth of the multipole)."""
    raw = Path(raw)
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    lmax = skies.FULL_LMAX
    keep_hm = (stage0.column(raw / stage0.MASK, "TMASK") > 0.5) & (stage0.column(raw / stage0.MISSING, "TMASK") > 0.5)
    half = (stage0.column(raw / stage0.HALVES[0], "I_STOKES") - stage0.column(raw / stage0.HALVES[1], "I_STOKES")) * 0.5e6
    noise = stage0.smooth_noise(hp.alm2cl(working.waves(working.masked(half, keep_hm), lmax)) / keep_hm.mean())
    np.savetxt(inputs.HERE / "noise_tt_full.txt", np.column_stack([np.arange(lmax + 1), noise]), fmt=["%d", "%.9e"],
               header="multipole N_l in uK^2  (instrument noise in the full cleaned map, from the half-mission half-difference, "
                      "measured as noise_tt.txt was, up to multipole 4096; used above where noise_tt_fine.txt stops)")
    inputs.noise_strength.cache_clear()
    fine = inputs.noise_strength(FINE)
    ratio = noise[2: fine.size] / fine[2:]
    manifest.write(OUT / "inputs_manifest.json", settings={"lmax": lmax}, seeds=None, started=started,
                   extra={"noise_against_the_finer_table": [float(ratio.min()), float(ratio.max())],
                          "noise_at": {str(l): float(noise[l]) for l in (1000, 1535, 2000, 3000, 4000)},
                          "raw_files": [*stage0.HALVES, stage0.MASK, stage0.MISSING]})
    say(f"noise to multipole {lmax}: over the finer table, multipoles 2 to {fine.size - 1}: {ratio.min():.4f} to {ratio.max():.4f}")
    say("at 1000, 1535, 2000, 3000, 4000: " + " ".join(f"{noise[l]:.3e}" for l in (1000, 1535, 2000, 3000, 4000)))


# ---------------------------------------------------------------- Planck's simulated skies

def read_sim(path):
    """A simulated sky's intensity in µK, RING order, after checking that the file is what it should be."""
    from astropy.io import fits
    if path.stat().st_size != SIM_BYTES:
        raise ValueError(f"{path.name}: {path.stat().st_size} bytes, not {SIM_BYTES}")
    with fits.open(path, memmap=True) as h:
        head = h[1].header
        if head["NSIDE"] != skies.FULL_NSIDE or head["ORDERING"].strip() != "RING" or head["TUNIT1"].strip() != "K_CMB" \
                or head["TTYPE1"].strip() != "INTENSITY":
            raise ValueError(f"{path.name}: not a RING map of Nside 2048 in K_CMB")
        m = np.asarray(h[1].data["INTENSITY"], dtype=np.float64).ravel() * 1e6
    if not np.isfinite(m).all():
        raise ValueError(f"{path.name}: values that are not finite")
    return m


def cmd_reduce(sims, first, last, wait_hours=6.0):
    """Bring realizations FIRST to LAST to the finer map as they arrive. A file is taken once it has its full size;
    one that never arrives is reported and skipped after `wait_hours`."""
    sims = Path(sims)
    PLANCK.mkdir(parents=True, exist_ok=True)
    keep_full = harness.full_mask(RAW / stage0.MASK)
    log = PLANCK / "reduced.tsv"
    if not log.exists():
        log.write_text("file\tmap\trms_uK\tseconds\tcommit\n")
    commit = manifest.tree_state()
    say(f"reduce realizations {first} to {last} from {sims}; the commit is {commit['commit'][:10]}{' (not clean)' if commit['dirty'] else ''}")
    for i in range(first, last + 1):
        for kind in KINDS:
            out, path = reduced_path(kind, i), sims / sim_name(kind, i)
            if out.exists():
                continue
            waited = 0.0
            while not (path.exists() and path.stat().st_size == SIM_BYTES):
                if waited > wait_hours * 3600:
                    say(f"GAVE UP waiting for {path.name}")
                    break
                time.sleep(20)
                waited += 20
            if not (path.exists() and path.stat().st_size == SIM_BYTES):
                continue
            t = time.time()
            m = harness.reduce_full(read_sim(path), keep_full, FINE)
            tmp = out.with_suffix(".part.npy")
            np.save(tmp, m)
            tmp.rename(out)
            if i >= int(os.environ.get("CMB_DELETE_RAW_FROM", "1000000")):     # on a pod only: keep its disk small
                path.unlink()
            with log.open("a") as f:
                f.write(f"{path.name}\t{out.name}\t{m.std():.4f}\t{time.time() - t:.1f}\t{commit['commit'][:10]}{'+' if commit['dirty'] else ''}\n")
        if (i + 1) % 10 == 0:
            say(f"reduced up to realization {i}")
    say("reduce: done")


def wait_for(paths, hours=6.0, size=None):
    """Wait until every file is there (with the given size, if one is given), as files still arriving will be."""
    waited = 0.0
    while not all(p.exists() and (size is None or p.stat().st_size == size) for p in paths):
        if waited > hours * 3600:
            raise TimeoutError(f"still missing after {hours} h: " + ", ".join(p.name for p in paths if not p.exists())[:500])
        time.sleep(20)
        waited += 20


def planck_sky(i, kinds=KINDS):
    """Planck's simulated sky i on the finer map: its texture plus its noise, each brought down as the real sky is."""
    return sum(np.load(reduced_path(kind, i)) for kind in kinds)


# ---------------------------------------------------------------- the look: skies, and their waves

def short_way(seed):
    """Our sky made the short way, as every sky so far."""
    return harness.sky_map(seed, FINE, whole=False)


def long_way(seed):
    """The same sky made at full resolution and brought down the long way, as the real sky is."""
    return harness.long_way(seed, W["keep_full"], FINE)


def stand_in(seed, kind):
    """A stand-in for the likeness rehearsal: one of our skies made the short way, or made 5% too strong, or made
    without the finer grid's pixel factor."""
    if kind == "short way":
        return short_way(seed)
    nside, fwhm = working.pair(FINE)
    lmax = working.lmax_of(nside)
    texture = skies.draw_waves_by_multipole(rng.stream(seed, "sky by multipole"),
                                            inputs.model_strength(lmax) * (1.05 if kind == "5% stronger" else 1.0))
    shown = hp.gauss_beam(np.radians(fwhm / 60.0), lmax=lmax) if kind == "no pixel factor" else working.window(nside, fwhm, lmax)
    noise = skies.draw_waves_by_multipole(rng.stream(seed, "noise by multipole"), inputs.noise_strength(FINE)[: lmax + 1])
    alm = hp.almxfl(texture, shown) + hp.almxfl(noise, working.full_to_factor(FINE, inputs.blur()))
    return harness.mask_like_a_sky(hp.alm2map(alm, nside, lmax=lmax), FINE)


def long_stand_in(seed, kind):
    """A stand-in made at full resolution and brought down the long way: one of our skies as it is, or made 5% too
    strong, or brought down without the finer grid's pixel factor (a mistake one could make with the real sky)."""
    keep_full = W["keep_full"]
    if kind == "long way":
        return long_way(seed)
    if kind == "long 5% stronger":
        lmax = skies.FULL_LMAX
        texture = skies.draw_waves_by_multipole(rng.stream(seed, "sky by multipole"), inputs.model_strength(lmax) * 1.05)
        noise = skies.draw_waves_by_multipole(rng.stream(seed, "noise by multipole"), inputs.noise_strength("full")[: lmax + 1])
        full = hp.alm2map(hp.almxfl(texture, skies.full_window(lmax)) + noise, skies.FULL_NSIDE, lmax=lmax)
        return harness.reduce_full(full, keep_full, FINE)
    if kind == "long no pixel factor":
        nside, fwhm = working.pair(FINE)
        top = working.lmax_of(nside)
        factor = hp.gauss_beam(np.radians(fwhm / 60.0), lmax=top) / skies.full_window(top)
        return working.rebuild(working.waves(working.masked(skies.full_sky(seed), keep_full), top), top, factor, nside)
    raise KeyError(kind)


def noise_only(seed):
    nside, _ = working.pair(FINE)
    return harness.mask_like_a_sky(hp.alm2map(skies.fine_waves(seed, FINE, sky=False), nside, lmax=working.lmax_of(nside)), FINE)


def waves_of(m):
    S = stage4.SET
    alm = harness.map_waves(m, S["fine"])
    return {"fine": alm, "low": harness.cut(alm, S["fine"].top, S["low"].top)}


def likeness_stats(m, alm_fine):
    """The look's likeness statistics of one finer map (docs/prereg/stage4b-look.md §5, item 6)."""
    share = inputs.mask(FINE)["share"]
    keep, edge = share >= working.KEEP_SHARE, share < working.EDGE_SHARE
    cl = hp.alm2cl(alm_fine)
    weight = 2.0 * np.arange(cl.size) + 1.0
    out = [float(np.sum(weight[a:b + 1] * cl[a:b + 1]) / np.sum(weight[a:b + 1])) for a, b in LIKENESS_BANDS]
    out.extend(likeness.moments(m[keep]))
    out.append(float(m[keep & edge].std() / m[keep & ~edge].std()))
    return np.array(out)


def source(kind, ident):
    if kind == "ours":
        return short_way(ident)
    if kind == "long":
        return long_way(ident)
    if kind == "planck":
        return planck_sky(ident)
    if kind == "noise planck":
        return np.load(reduced_path("noise", ident))
    if kind == "noise ours":
        return noise_only(ident)
    if kind.startswith("long "):
        return long_stand_in(ident, kind)
    return stand_in(ident, kind)


# ---------------------------------------------------------------- the look: the work of one block

def block_spreads(seeds):
    """Sums of squares of every method's output, and of the oracle's, over a block of our skies (set A). The sums are
    large, so a block leaves them in a file of its own."""
    names, M = W["names"], W["M"]
    total = {name: np.zeros((len(shapes.RADII), hp.nside2npix(M[name].nside))) for name in names}
    total_o = {tag: 0.0 for tag in ("fine", "low")}
    for seed in seeds:
        alm = waves_of(short_way(seed))
        for tag in total_o:
            total_o[tag] = total_o[tag] + W["oracle"][tag].scores(alm[tag]) ** 2
        for name in names:
            total[name] += M[name].maps(alm[stage4.tag_of(name)]) ** 2
    path = W["spill"] / f"sums_{seeds[0]}.npz"
    np.savez(path, **total)
    return total_o, path


def standard(name, alm):
    return np.where(W["searched"][name], W["M"][name].maps(alm[stage4.tag_of(name)]) / W["sigma"][name], 0.0)


def block_tops(seeds):
    """For a block of our skies (set B): the highest score of each of the chosen methods at each radius."""
    names = W["tops_of"]
    tops = np.empty((len(seeds), len(names), len(shapes.RADII)))
    for n, seed in enumerate(seeds):
        alm = waves_of(short_way(seed))
        for i, name in enumerate(names):
            tops[n, i] = np.abs(standard(name, alm)).max(axis=1)
    return tops


def block_patterns(places):
    """What every pattern (all 88 kinds) at a block of places does to every method: the oracle's answer at each
    setting, and for each method the cells where a candidate would count with the pattern's push there."""
    names, M, keys = W["names"], W["M"], W["keys"]
    answer = {tag: np.zeros((len(places), len(KINDS_ALL))) for tag in ("fine", "low")}
    planted = {name: harness.Planted() for name in names}
    for row, j in enumerate(places):
        for k, (shape, radius) in enumerate(KINDS_ALL):
            alm = waves_of(harness.pattern_map(shape, radius, W["vec"][j], FINE, False))
            for tag in answer:
                answer[tag][row, k] = W["oracle"][tag].response(alm[tag], j, k)
            for name in names:
                planted[name].add(M[name], alm[stage4.tag_of(name)], W["vec"][j], W["size_of"][k], W["sigma"][name],
                                  W["searched"][name], keep_all=True)
    cells, gains = {}, {}
    for name in names:
        p = planted[name].close()
        key = keys[name]
        if key not in cells:
            cells[key] = (p.size.astype(np.int16), p.pix.astype(np.int32), p.count)
        else:
            assert np.array_equal(cells[key][0], p.size) and np.array_equal(cells[key][1], p.pix)
        gains[name] = (p.gain.astype(np.float32), p.ok)
    return answer, cells, gains


def measure(alm, sums=None):
    """For one sky's waves: every entry's strength-to-find for every pattern; how far every method's and the bank's
    highest score comes to its thresholds; and every method's highest score at each radius. If `sums` is given (a
    dict), every method's output squared is added into it, in place (for the spreads)."""
    names, planted, signs, own, of_bank = W["names"], W["planted"], W["signs"], W["level_own"], W["level_bank"]
    where = {name: i for i, name in enumerate(W["entries"])}
    at = {name: i for i, name in enumerate(W["reaches"])}
    patterns = planted[names[0]].count.size
    need = np.empty((len(W["entries"]), patterns), dtype=np.float32)
    reach = np.zeros(len(W["reaches"]))
    tops = np.empty((len(names), len(shapes.RADII)))
    bank = np.full(patterns, np.inf)
    pieces = [(a, min(a + PATTERNS_AT_A_TIME, patterns)) for a in range(0, patterns, PATTERNS_AT_A_TIME)]
    with np.errstate(over="ignore"):
        for i, name in enumerate(names):
            raw = W["M"][name].maps(alm[stage4.tag_of(name)])
            z = np.where(W["searched"][name], raw / W["sigma"][name], 0.0)
            if sums is not None:                       # squared in place, and held once: memory is what a pod runs out of
                np.multiply(raw, raw, out=raw)
                if name in sums:
                    sums[name] += raw
                else:
                    sums[name] = raw
            del raw
            tops[i] = np.abs(z).max(axis=1)
            p = planted[name]
            levels = {"own": np.asarray(own[name], dtype=np.float64)}
            if name in BANK_OF:
                levels["bank"] = np.asarray(of_bank[name], dtype=np.float64)
            least = {which: np.empty(patterns) for which in levels}
            for a, b in pieces:
                lo, hi = p.starts[a], (p.starts[b] if b < patterns else p.size.size)
                size, gain, ok = p.size[lo:hi], p.gain[lo:hi], p.ok[lo:hi]
                got = z[size, p.pix[lo:hi]]
                first = p.starts[a:b] - lo
                for which, level in levels.items():
                    cell = np.where(ok, harness.strength_to_find(level[size], signs[name][lo:hi], got, gain), np.inf)
                    least[which][a:b] = np.minimum.reduceat(cell, first)
            del z
            need[where[name]] = least["own"]
            reach[at[name]] = float(np.max(tops[i] / levels["own"]))
            if "bank" in least:
                bank = np.minimum(bank, least["bank"])
                reach[at[BANK]] = max(reach[at[BANK]], float(np.max(tops[i] / levels["bank"])))
        need[where[BANK]] = bank
        for tag in ("fine", "low"):
            zo = W["oracle"][tag].scores(alm[tag]) / W["sig_o"][tag]
            need[where[f"oracle {tag}"]] = harness.strength_to_find(harness.TWO_SIDED_1_IN_20, W["sign"][:, None], zo,
                                                                  W["answer"][tag] / W["sig_o"][tag]).ravel()
    return need, reach, tops


def block_measure(items):
    """For a block of skies, each given as (kind, number): `measure` for each, their likeness statistics, and, if
    asked, the sums of their methods' squared output, left in a file."""
    needs, reaches, tops, stats = [], [], [], []
    sums = {} if W["squares"] else None
    for kind, ident in items:
        m = source(kind, ident)
        alm = waves_of(m)
        need, reach, top = measure(alm, sums)
        needs.append(need)
        reaches.append(reach)
        tops.append(top)
        stats.append(likeness_stats(m, alm["fine"]))
    path = None
    if W["squares"]:
        path = W["spill"] / f"squares_{items[0][0].replace(' ', '_')}_{items[0][1]}.npz"
        np.savez(path, **sums)
    return np.stack(needs, axis=1), np.array(reaches), np.array(tops), np.array(stats), path


def block_stats(items):
    """Likeness statistics only, for a block of skies given as (kind, number); for noise skies, the spread of the
    pixels deep inside the mask (share 0.99 or more), where how the mask gets in no longer matters."""
    keep = inputs.mask(FINE)["share"] >= working.EDGE_SHARE
    out = []
    for kind, ident in items:
        m = source(kind, ident)
        if kind.startswith("noise"):
            out.append([float(m[keep].std())])
        else:
            out.append(likeness_stats(m, waves_of(m)["fine"]))
    return np.array(out)


def block_long(items):
    """For each (place, kind of the six shapes): the oracle's answer at each setting, and each member of the bank's
    push at its best cell, for the pattern made at full resolution and brought down the long way, and made the short
    way."""
    out = []
    for j, k in items:
        shape, radius = harness.PAIRS[k]
        kk = KINDS_ALL.index((shape, radius))
        rows = []
        for way in ("long", "short"):
            m = (harness.pattern_map_long(shape, radius, W["vec"][j], W["keep_full"], FINE) if way == "long"
                 else harness.pattern_map(shape, radius, W["vec"][j], FINE, False))
            alm = waves_of(m)
            row = [W["oracle"][tag].response(alm[tag], j, kk) for tag in ("fine", "low")]
            for name in BANK_OF:
                M = W["M"][name]
                which, pix = harness.match_cells(M.nside, W["vec"][j], W["size_of"][kk], M.sizes)
                best = -np.inf
                for size in np.unique(which):
                    here = pix[which == size]
                    here = here[W["searched"][name][size, here]]
                    if here.size:
                        best = max(best, float(np.max(M.one(alm[stage4.tag_of(name)], size)[here] / W["sigma"][name][size, here])))
                row.append(best)
            rows.append(row)
        out.append(rows)
    return np.array(out)                                  # (items, 2 ways, 2 answers + 6 members)


# ---------------------------------------------------------------- the look

def for_json(value):
    """A result made fit for JSON: numbers that are not finite become null."""
    if isinstance(value, dict):
        return {k: for_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [for_json(v) for v in value]
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def cmd_look(tag):
    cfg = SIZES[tag]
    workers = int(os.environ.get("CMB_WORKERS", "1"))
    started = time.time()
    state = manifest.tree_state()
    out = (LOCAL if tag.startswith("smoke") else OUT) / cfg["out"]
    if tag == "run":
        if state["dirty"]:
            sys.exit("the tree is not clean: commit first (docs/determinism.md, rule 5)")
        if (out / "result.json").exists():
            sys.exit(f"this run has been made already: its results are in {out}. A registered run is made once.")
    out.mkdir(parents=True, exist_ok=True)
    clean = state["dirty"] is False
    local = LOCAL / (f"{cfg['out']}_{state['commit'][:10]}" if clean else f"{cfg['out']}_uncommitted")
    local.mkdir(parents=True, exist_ok=True)
    if not clean:
        for old in local.glob("*.npz"):
            old.unlink()
    timing = {}

    def span(pair):
        return list(range(pair[0], pair[1] + 1))

    def saved(name, make):
        path = local / f"{name}.npz"
        if path.exists():
            say(f"{name}: found on the local disk from an earlier start of this same commit")
            with np.load(path) as z:
                return {k: z[k] for k in z.files}
        t = time.time()
        arrays = make()
        np.savez(path, **arrays)
        timing[name] = round(time.time() - t, 1)
        say(f"{name}: done in {timing[name] / 60:.1f} minutes")
        return arrays

    stage4.configure(FINE, 1024, 512)
    S = stage4.SET
    M = stage4.build_methods()
    for shape in shapes.THEORY:
        M[f"M4 {shape} low"] = methods.matched(shape, S["low"])
    names = list(M)
    P = cfg["places"]
    vec, sign = harness.places(cfg["places_seed"], P)
    K = len(KINDS_ALL)
    f1 = {t: np.array([floor.one_sigma(shape, radius, FINE, S[t].top) for shape, radius in KINDS_ALL]) for t in S}
    size_of = np.array([harness.pattern_size(shape, radius) for shape, radius in KINDS_ALL])
    keys = {name: (stage4.tag_of(name), tuple(M[name].sizes)) for name in names}
    for nside in {working.pair(FINE)[0], *(setting.grid for setting in S.values())}:
        harness.pixel_vectors(nside)                                   # made once, before the processes start
    for shape, radius in KINDS_ALL:
        harness.shown_table(shape, radius, FINE)
    keep_full = harness.full_mask(RAW / stage0.MASK)
    W.update(M=M, names=names, vec=vec, sign=sign, size_of=size_of, keys=keys, spill=local, keep_full=keep_full,
             oracle={t: harness.Oracle(S[t], vec, kinds=KINDS_ALL) for t in S},
             searched={name: harness.searched_by(M[name]) for name in names})
    say(f"{len(names)} methods, {P} places, {K} kinds, {workers} process(es); the fine setting {S['fine']}")

    # ---- arrival: Planck's skies against the model and SMICA's blur, and their noise against ours
    def phase_arrival():
        lmax = working.lmax_of(working.pair(FINE)[0])
        model = inputs.model_strength(lmax) * skies.full_window(lmax) ** 2
        ours = inputs.noise_strength("full")[: lmax + 1]
        weight = 2.0 * np.arange(lmax + 1) + 1.0
        band = lambda cl, ref: [float(np.sum(weight[a:b] * cl[a:b]) / np.sum(weight[a:b] * ref[a:b])) for a, b in ARRIVAL_BANDS]
        rows = []
        wait_for([SIMS / sim_name(kind, i) for i in span(cfg["arrival"]) for kind in KINDS], size=SIM_BYTES)
        for i in span(cfg["arrival"]):
            texture, noise = read_sim(SIMS / sim_name("cmb", i)), read_sim(SIMS / sim_name("noise", i))
            cl_t = hp.alm2cl(working.waves(texture, lmax))
            cl_n = hp.alm2cl(working.waves(working.masked(noise, keep_full), lmax)) / keep_full.mean()
            rows.append(band(cl_t, model) + band(cl_n, ours))
        return {"rows": np.array(rows)}

    arrival = saved("arrival", phase_arrival)["rows"]

    # ---- A: the spread of every method's output on our skies
    def phase_a():
        total, total_o, done = None, None, 0
        for part_o, path in in_blocks(block_spreads, span(cfg["A"]), BLOCK, workers):
            with np.load(path) as z:
                part = {name: z[name] for name in names}
            path.unlink()
            if total is None:
                total_o, total = part_o, part
            else:
                total_o = {t: total_o[t] + part_o[t] for t in total_o}
                for name in names:
                    total[name] = total[name] + part[name]
            done += BLOCK
            say(f"A: {min(done, len(span(cfg['A']))):,} skies")
        count = len(span(cfg["A"]))
        return {**{f"sig_o {t}": np.sqrt(total_o[t] / count) for t in total_o},
                **{f"sig {name}": np.sqrt(total[name] / count).astype(np.float32) for name in names}}

    a = saved("A", phase_a)
    W.update(sig_o={t: a[f"sig_o {t}"] for t in S},
             sigma={name: np.where(W["searched"][name], a[f"sig {name}"].astype(np.float64), 1.0) for name in names})
    del a

    # ---- B: the thresholds; the calibration's highest scores used again if a few skies give the same bits
    calib_dir, calib_arrays = CALIBRATIONS[cfg["calibration"]]

    def phase_b():
        seeds = span(cfg["B"])
        if cfg["reuse"] and (calib_arrays / "B.npz").exists():
            calib = json.loads((calib_dir / "result.json").read_text())
            with np.load(calib_arrays / "B.npz") as z:
                old = z["tops"]
            W["tops_of"] = calib["methods"]
            again = np.concatenate(list(in_blocks(block_tops, seeds[:2], BLOCK, 1)))
            if np.array_equal(again, old[:2]):
                say(f"B: two of the calibration's ({cfg['calibration']}) skies worked out again give the same bits; its highest scores are used")
                W["tops_of"] = list(THEORY_MARKS)
                theory = np.concatenate(list(in_blocks(block_tops, seeds, BLOCK, workers)))
                tops = np.stack([old[:, calib["methods"].index(name)] if name in calib["methods"] else theory[:, THEORY_MARKS.index(name)]
                                 for name in names], axis=1)
                return {"tops": tops, "reused": np.array(1)}
            say(f"B: the calibration's ({cfg['calibration']}) skies did NOT come out the same here; all worked out again")
        W["tops_of"] = names
        return {"tops": np.concatenate(list(in_blocks(block_tops, seeds, BLOCK, workers))), "reused": np.array(0)}

    b = saved("B", phase_b)
    tops_b = b["tops"]
    beyond = max(1, int(round(harness.FALSE_ALARMS * len(tops_b))))
    index = {name: i for i, name in enumerate(names)}
    level_own, raised = {}, {}
    for name, i in index.items():
        _, raised[name], level_own[name] = harness.shared_out(tops_b[:, i], beyond)
    _, raised[BANK], thresholds = harness.shared_out(tops_b[:, [index[m] for m in BANK_OF]], beyond)
    level_bank = {m: thresholds[i] for i, m in enumerate(BANK_OF)}
    same_thresholds = None
    if int(b["reused"]):
        old = json.loads((calib_dir / "result.json").read_text())["threshold"]["bank"][BANK]
        same_thresholds = all(np.array_equal(level_bank[m], np.array(old[m], dtype=np.float64)) for m in BANK_OF)
    say("raised by:", "  ".join(f"{k} {v:.3f}" for k, v in raised.items()), f"| the bank's thresholds as the calibration's ({cfg['calibration']}):",
        same_thresholds)

    # ---- the patterns: all 88 kinds at the places
    def phase_patterns():
        answers, cells, gains, done = {t: [] for t in S}, {}, {name: [] for name in names}, 0
        for answer, part_cells, part_gains in in_blocks(block_patterns, list(range(P)), PLACES_IN_A_BLOCK, workers):
            for t in S:
                answers[t].append(answer[t])
            for key, part in part_cells.items():
                cells.setdefault(key, []).append(part)
            for name in names:
                gains[name].append(part_gains[name])
            done += PLACES_IN_A_BLOCK
            if done % 10 == 0:
                say(f"patterns: {min(done, P)} of {P} places")
        arrays = {f"answer {t}": np.concatenate(answers[t]) for t in S}
        for number, key in enumerate(sorted(cells)):
            for field, slot in (("size", 0), ("pix", 1), ("count", 2)):
                arrays[f"{field} {number}"] = np.concatenate([part[slot] for part in cells[key]])
        for name in names:
            arrays[f"gain {name}"] = np.concatenate([part[0] for part in gains[name]])
            arrays[f"ok {name}"] = np.concatenate([part[1] for part in gains[name]])
        return arrays

    pat = saved("patterns", phase_patterns)
    answer = {t: pat[f"answer {t}"] for t in S}
    number_of = {key: number for number, key in enumerate(sorted(set(keys.values())))}
    planted, signs_at = {}, {}
    signs_flat = np.repeat(sign, K)
    for name in names:
        number = number_of[keys[name]]
        planted[name] = harness.Planted.from_arrays(pat[f"size {number}"], pat[f"pix {number}"], pat[f"gain {name}"],
                                                    np.zeros(1, dtype=np.float32), pat[f"count {number}"], ok=pat[f"ok {name}"])
        if number not in signs_at:
            signs_at[number] = signs_flat[planted[name].owner].astype(np.float32)
    entries = [*names, BANK, "oracle fine", "oracle low"]
    reaches = [*names, BANK]
    W.update(planted=planted, level_own=level_own, level_bank=level_bank, answer=answer, entries=entries, reaches=reaches,
             signs={name: signs_at[number_of[keys[name]]] for name in names})

    # ---- measuring sets of skies: ours, Planck's, and ours made both ways
    def phase_measure(items, squares, label):
        def make():
            W["squares"] = squares
            needs, reach, tops, stats, sums, done = [], [], [], [], None, 0
            for need, r, t, st, path in in_blocks(block_measure, items, BLOCK if not squares else 10, workers):
                needs.append(need)
                reach.append(r)
                tops.append(t)
                stats.append(st)
                if path is not None:
                    with np.load(path) as z:
                        part = {name: z[name] for name in names}
                    path.unlink()
                    sums = part if sums is None else {name: sums[name] + part[name] for name in names}
                done += len(r)
                say(f"{label}: {done} of {len(items)} skies")
            arrays = {"need": np.concatenate(needs, axis=1), "reach": np.concatenate(reach), "tops": np.concatenate(tops),
                      "stats": np.concatenate(stats)}
            if sums is not None:
                arrays.update({f"sig {name}": np.sqrt(sums[name] / len(items)).astype(np.float32) for name in names})
            return arrays
        return saved(label, make)

    c = phase_measure([("ours", s) for s in span(cfg["C"])], False, "C")
    long = phase_measure([("long", s) for s in span(cfg["routes"])], True, "long")
    short = phase_measure([("ours", s) for s in span(cfg["routes"])], True, "short")

    reproduces = None
    if cfg["check_c"] and (calib_arrays / "C.npz").exists():
        look1 = json.loads((calib_dir / "result.json").read_text())
        old_entries = [*look1["methods"], *look1["banks"], "oracle fine", "oracle low"]
        with np.load(calib_arrays / "C.npz") as z:
            old = z["need"][old_entries.index(BANK), :2]
        mine = c["need"][entries.index(BANK), :2].reshape(2, P, K)[:, :, :len(harness.PAIRS)].reshape(2, -1)
        reproduces = bool(np.array_equal(mine, old))
        say("the bank's strengths-to-find in two of 4a's look's skies, as 4a's look had them:", reproduces)

    # ---- patterns made the long way, at the first places
    def phase_long():
        kinds = [harness.PAIRS.index(k) for k in cfg["long_kinds"]] if cfg["long_kinds"] else list(range(len(harness.PAIRS)))
        items = [(j, k) for j in range(cfg["long_places"]) for k in kinds]
        parts, done = [], 0
        for part in in_blocks(block_long, items, LONG_IN_A_BLOCK, workers):
            parts.append(part)
            done += len(part)
            if done % 66 == 0:
                say(f"long patterns: {done} of {len(items)}")
        return {"items": np.array(items), "values": np.concatenate(parts)}

    lp = saved("long_patterns", phase_long) if cfg["long_places"] else {"items": np.zeros((0, 2), dtype=int), "values": np.zeros((0, 2, 2 + len(BANK_OF)))}

    # ---- the likeness check, rehearsed
    def phase_likeness():
        groups = {"table": [(cfg.get("table_kind", "ours"), s) for s in span(cfg["table"])]}
        for kind, first in cfg["stand_in_seeds"].items():
            groups[kind] = [(kind, s) for s in range(first, first + cfg["stand_ins"])]
        groups["noise ours"] = [("noise ours", s) for s in span(cfg["noise_only"])]
        groups["noise planck"] = [("noise planck", i) for i in span(cfg["planck"])]
        arrays = {}
        for label, items in groups.items():
            arrays[label] = np.concatenate(list(in_blocks(block_stats, items, BLOCK, workers)))
            say(f"likeness: {label} done")
        return arrays

    lk = saved("likeness", phase_likeness)

    # ---- the real sky's statistics (the registered run only): its finer map and its half-mission half-difference
    def phase_real():
        keep_hm = keep_full & (stage0.column(RAW / stage0.MISSING, "TMASK") > 0.5)
        if cfg["real"] is True:
            assert tag == "run", "the real sky is read by the registered run only"
            sky = harness.reduce_full(stage0.column(RAW / stage0.SMICA, "I_STOKES") * 1e6, keep_full, FINE)
            half = (stage0.column(RAW / stage0.HALVES[0], "I_STOKES") - stage0.column(RAW / stage0.HALVES[1], "I_STOKES")) * 0.5e6
        else:                      # the plumbing proved on a stand-in: one of Planck's skies plays the real one, its noise the halves
            i = cfg["real"]["stand_in"]
            half = read_sim(SIMS / sim_name("noise", i))
            sky = harness.reduce_full(read_sim(SIMS / sim_name("cmb", i)) + half, keep_full, FINE)
        noise = harness.reduce_full(half, keep_hm, FINE)
        lmax = working.lmax_of(working.pair(FINE)[0])
        share_hm = working.rebuild(working.waves(keep_hm.astype(np.float64), lmax), lmax, working.full_to_factor(FINE, inputs.blur()),
                                   working.pair(FINE)[0])
        return {"stats": likeness_stats(sky, waves_of(sky)["fine"]), "noise": np.array(float(noise[share_hm >= working.EDGE_SHARE].std()))}

    real = saved("real", phase_real) if cfg["real"] else None

    # ---- Planck's skies: last, so that on a pod their fetching overlaps everything above
    wait_for([reduced_path(kind, i) for i in span(cfg["planck"]) for kind in KINDS])
    planck = phase_measure([("planck", i) for i in span(cfg["planck"])], True, "planck")
    sets = {"ours": c, "planck": planck, "long": long, "short": short}

    # ---- checks by planting for real: is the short cut right for Planck's skies and ours?
    def found_by_bank(alm, j, k, the_sign):
        for m in BANK_OF:
            method = M[m]
            which, pix = harness.match_cells(method.nside, vec[j], size_of[k], method.sizes)
            for size in np.unique(which):
                here = pix[which == size]
                here = here[W["searched"][m][size, here]]
                if np.any(the_sign * method.one(alm[stage4.tag_of(m)], size)[here] / W["sigma"][m][size, here] >= level_bank[m][size]):
                    return True
        return False

    def phase_checks():
        gen = rng.stream(cfg["checks_seed"], "checks")
        rows = []
        for number, (kind, arrays, idents) in enumerate((("planck", planck, span(cfg["planck"])), ("ours", c, span(cfg["C"])))):
            need_bank = arrays["need"][entries.index(BANK)]                       # (skies, patterns)
            ok = np.flatnonzero((need_bank > 0) & np.isfinite(need_bank))
            for flat in np.sort(gen.choice(ok, size=cfg["checks"], replace=False)):
                e, pattern = np.unravel_index(flat, need_bank.shape)
                j, k = divmod(int(pattern), K)
                shape, radius = KINDS_ALL[k]
                sky = source(kind, idents[e])
                drawn = harness.pattern_map(shape, radius, vec[j], FINE, False)
                found = [found_by_bank(waves_of(sky + sign[j] * factor * float(need_bank[e, pattern]) * drawn), j, k, sign[j])
                         for factor in stage4.CHECK_AT]
                rows.append([number, int(e), j, k, float(need_bank[e, pattern]), int(found[0]), int(found[1])])
            say(f"checks: {kind} done")
        return {"rows": np.array(rows)}

    checks = saved("checks", phase_checks)["rows"] if cfg["checks"] else np.zeros((0, 7))
    checks_summary = {kind: {"pairs": int(np.sum(checks[:, 0] == number)),
                             "not_found_just_under": int(np.sum((checks[:, 0] == number) & (checks[:, 5] == 0))),
                             "found_just_over": int(np.sum((checks[:, 0] == number) & (checks[:, 6] == 1)))}
                      for number, kind in enumerate(("planck", "ours"))}


    # ---- the numbers
    not_hidden = answer["low"] >= stage4.NOT_HIDDEN
    mark_of = lambda shape: stage4.mark_of(shape) if shape in shapes.SHAPES else f"M4 {shape} low"

    def half_found(v):
        if v.size == 0:
            return None
        value = float(np.median(v))
        return value if np.isfinite(value) else None

    def strengths(arrays):
        n = arrays["need"].shape[1]
        out = {}
        for e, name in enumerate(entries):
            v = arrays["need"][e].reshape(n, P, K)
            out[name] = [half_found(v[:, not_hidden[:, k], k]) for k in range(K)]
        return out

    hf = {kind: strengths(arrays) for kind, arrays in sets.items()}
    as_array = lambda v: np.array([np.inf if x is None else x for x in v], dtype=float)
    mark = {kind: np.array([as_array(hf[kind][mark_of(shape)])[k] for k, (shape, _) in enumerate(KINDS_ALL)]) for kind in sets}
    with np.errstate(divide="ignore", invalid="ignore"):
        ratios = {f"{what} {a} over {b}": (as_array(hf[a][what]) / as_array(hf[b][what])).tolist()
                  for what in (BANK, "oracle fine", "oracle low") for a, b in (("planck", "ours"), ("long", "ours"), ("short", "ours"), ("long", "short"))}
        ratios.update({f"mark {a} over {b}": (mark[a] / mark[b]).tolist() for a, b in (("planck", "ours"), ("long", "short"))})
        theory = {"bank over mark": (as_array(hf["ours"][BANK]) / mark["ours"]).tolist(),
                  "mark over oracle": (mark["ours"] / as_array(hf["ours"]["oracle low"])).tolist(),
                  "bank over oracle": (as_array(hf["ours"][BANK]) / as_array(hf["ours"]["oracle low"])).tolist(),
                  "floors_uK": f1["low"].tolist()}
    at = {name: i for i, name in enumerate(reaches)}
    alarms = {kind: {"skies": int(len(arrays["reach"])), "bank": int(np.sum(arrays["reach"][:, at[BANK]] >= 1.0)),
                     "each method": {name: int(np.sum(arrays["reach"][:, at[name]] >= 1.0)) for name in names},
                     "bank's reach, median": float(np.median(arrays["reach"][:, at[BANK]]))} for kind, arrays in sets.items()}
    calib_median = np.median(tops_b, axis=0)                                     # (methods, radii)
    highest = {kind: {name: (np.median(arrays["tops"][:, i], axis=0) / calib_median[i]).tolist() for i, name in enumerate(names)}
               for kind, arrays in sets.items()}
    paired = {"highest, long over short, mean over skies": {name: np.mean(long["tops"][:, i] / short["tops"][:, i], axis=0).tolist()
                                                           for i, name in enumerate(names)},
              "bank's reach, long over short": np.sort(long["reach"][:, at[BANK]] / short["reach"][:, at[BANK]]).tolist()}

    def spread_ratio(new, ref):
        """The spread on the new skies over the reference's, for each method and radius: the root of the ratio of the
        two variances summed over the cells of a group. (A median of cell-by-cell ratios would carry the bias of a
        spread measured on few skies: one in three times their number.)"""
        out = {}
        for name in names:
            share = harness.answers(M[name])
            new_var, ref_var = new[f"sig {name}"].astype(np.float64) ** 2, ref(name) ** 2
            groups = {"clear": share >= stage4.CLEAR, "near the edge": (share >= stage4.NOT_HIDDEN) & (share < stage4.CLEAR)}
            out[name] = {label: [float(np.sqrt(new_var[i][g[i]].sum() / ref_var[i][g[i]].sum())) if g[i].any() else None
                                 for i in range(len(shapes.RADII))] for label, g in groups.items()}
        return out

    with np.errstate(divide="ignore", invalid="ignore"):
        spreads = {"planck over ours": spread_ratio(planck, lambda name: W["sigma"][name]),
                   "long over ours": spread_ratio(long, lambda name: W["sigma"][name]),
                   "short over ours": spread_ratio(short, lambda name: W["sigma"][name]),
                   "long over short": spread_ratio(long, lambda name: short[f"sig {name}"].astype(np.float64))}

    values = lp["values"]
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(np.isfinite(values[:, 0, :]) & np.isfinite(values[:, 1, :]) & (values[:, 1, :] > 0),
                         values[:, 0, :] / values[:, 1, :], np.nan)                    # long over short

    def spread_of(v):
        v = v[np.isfinite(v)]
        return [float(v.min()), float(np.median(v)), float(v.max())] if v.size else None

    long_patterns = {}
    for shape in shapes.SHAPES:
        rows = [n for n, (j, k) in enumerate(lp["items"]) if harness.PAIRS[k][0] == shape and not_hidden[j, KINDS_ALL.index(harness.PAIRS[k])]]
        if rows:
            r = ratio[rows]
            long_patterns[shape] = {"patterns": len(rows), "oracle fine": spread_of(r[:, 0]), "oracle low": spread_of(r[:, 1]),
                                    "bank's best push, by member": {m: spread_of(r[:, 2 + i]) for i, m in enumerate(BANK_OF)}}

    table = lk["table"]
    outside_at = max(1, int(round(likeness.OUTSIDE * len(table) / 10_000)))

    def judge(row):
        below, above = (table < row).sum(axis=0), (table > row).sum(axis=0)
        least = np.minimum(below, above)
        return {"outside": int(np.sum((least < outside_at) & (least > 0))), "beyond all": int(np.sum(least == 0)),
                "passes": bool(np.sum(least == 0) == 0 and np.sum(least < outside_at) <= 1)}

    stand_ins = {label: lk[label] for label in cfg["stand_in_seeds"]}
    stand_ins.update({"planck": planck["stats"], "long way (the paired seeds)": long["stats"], "short way (the paired seeds)": short["stats"]})
    rehearsal = {label: {"skies": int(len(rows)), "pass": int(sum(judge(r)["passes"] for r in rows)),
                         "how often each statistic is outside or beyond": [int(sum(1 for r in rows if min((table[:, i] < r[i]).sum(), (table[:, i] > r[i]).sum()) < outside_at))
                                                                            for i in range(len(LIKENESS_NAMES))],
                         "median against the table's median": (np.median(rows, axis=0) / np.median(table, axis=0)).tolist()}
                 for label, rows in stand_ins.items()}
    noise_ratio = float(np.mean(lk["noise planck"]) / np.mean(lk["noise ours"]))
    real_sky = None
    if real is not None:
        verdict = judge(real["stats"])
        below, above = (table < real["stats"]).sum(axis=0), (table > real["stats"]).sum(axis=0)
        real_sky = {"statistics": [{"name": n, "real": float(v), "below": int(b), "above": int(a), "table_median": float(m)}
                                   for n, v, b, a, m in zip(LIKENESS_NAMES, real["stats"], below, above, np.median(table, axis=0))],
                    **verdict, "noise, real over ours": float(real["noise"]) / float(np.mean(lk["noise ours"]))}

    timing["whole"] = round(time.time() - started, 1)
    result = {"registered": False, "what": "the first look of stage 4b, on building seeds and Planck's realizations "
                                           f"{cfg['planck'][0]} to {cfg['planck'][1]}; it claims nothing",
              "settings": {t: setting._asdict() for t, setting in S.items()}, "sizes": {k: v for k, v in cfg.items() if k != "out"},
              "workers": workers, "methods": names, "bank": list(BANK_OF), "kinds": [list(k) for k in KINDS_ALL],
              "calibration": {"reused stage 4a's look's highest scores": bool(int(b["reused"])), "the bank's thresholds as 4a's look's": same_thresholds,
                              "the bank's strengths-to-find as 4a's look's (two skies)": reproduces,
                              "raised_by": raised, "skies_beyond_a_level": beyond,
                              "thresholds": {name: [None if not np.isfinite(x) else float(x) for x in level_own[name]] for name in names},
                              "bank": {m: [None if not np.isfinite(x) else float(x) for x in level_bank[m]] for m in BANK_OF}},
              "arrival": {"realizations": span(cfg["arrival"]), "bands": [list(bd) for bd in ARRIVAL_BANDS], "texture over the model": arrival[:, :len(ARRIVAL_BANDS)].tolist(),
                          "noise over ours": arrival[:, len(ARRIVAL_BANDS):].tolist()},
              "half_found_uK": hf, "marks": {kind: v.tolist() for kind, v in mark.items()}, "ratios": ratios, "theory": theory,
              "false_alarms": alarms, "highest_over_the_calibration": highest, "paired": paired, "spreads": spreads,
              "long_patterns": long_patterns, "likeness": {"names": LIKENESS_NAMES, "table": int(len(table)), "outside_if_fewer_than": outside_at,
                                                            "rehearsal": rehearsal, "noise, planck over ours": noise_ratio, "the real sky": real_sky},
              "checks": checks_summary,
              "places_not_hidden": not_hidden.sum(axis=0).tolist(), "floors_uK": {t: f1[t].tolist() for t in S}, "seconds": timing}
    (out / "result.json").write_text(json.dumps(for_json(result), indent=1) + "\n")
    np.savez_compressed(out / "places.npz", vec=vec, sign=sign, **{f"answer {t}": answer[t] for t in S}, long_items=lp["items"], long_values=lp["values"],
                        **{f"reach {kind}": arrays["reach"] for kind, arrays in sets.items()},
                        **{f"tops {kind}": arrays["tops"].astype(np.float32) for kind, arrays in sets.items()},
                        **{f"stats {label}": rows for label, rows in stand_ins.items()}, likeness_table=table)
    manifest.write(out / "manifest.json", settings={"settings": {t: setting._asdict() for t, setting in S.items()},
                                                    "sizes": {k: v for k, v in cfg.items() if k != "out"}, "block": BLOCK, "workers": workers},
                   seeds={k: cfg[k] for k in ("A", "B", "C", "routes", "table", "noise_only")} | {"places": cfg["places_seed"], "planck": cfg["planck"],
                                                                                             "stand_ins": cfg["stand_in_seeds"]},
                   started=started, state=state, extra={"registered": False})
    say(f"the {tag} (it claims nothing) is done in {timing['whole'] / 60:.0f} minutes")


# ---------------------------------------------------------------- the registered run's predictions

def judge(tag="run1"):
    """The predictions of docs/prereg/stage4b.md, judged from a result alone."""
    base = (LOCAL if tag.startswith("smoke") else OUT) / tag
    r = json.loads((base / "result.json").read_text())
    kinds = [tuple(k) for k in r["kinds"]]
    six = np.array([shape in shapes.SHAPES for shape, _ in kinds])
    theory = ~six
    label = lambda mask: [f"{s} {rad}" for (s, rad), b in zip(kinds, mask) if b]

    def within(values, low, high, where=None):
        v = np.array([np.nan if x is None else x for x in values], dtype=float)
        where = np.ones(v.size, dtype=bool) if where is None else where
        bad = where & (~np.isfinite(v) | (v < low) | (v > high))
        w = v[where & np.isfinite(v)]
        return {"held": bool(not bad.any()), "kinds": int(where.sum()), "least": float(w.min()) if w.size else None,
                "most": float(w.max()) if w.size else None, "outside": label(bad)}

    ratios, alarms, lk = r["ratios"], r["false_alarms"], r["likeness"]
    p1 = within(ratios["bank of six planck over ours"], *BARS["P1"])
    p2 = {"held": BARS["P2"][0] <= alarms["planck"]["bank"] <= BARS["P2"][1], "of": alarms["planck"]["skies"], "reached": alarms["planck"]["bank"],
          "band": list(BARS["P2"])}
    p3 = within(ratios["bank of six long over short"], *BARS["P3"])
    p4 = within(r["theory"]["bank over mark"], -np.inf, BARS["P4"], where=theory)
    real = lk.get("the real sky")
    rehearsal = lk["rehearsal"]
    passed = lambda name: rehearsal[name]["pass"] / rehearsal[name]["skies"]
    p5a = {"held": None if real is None else bool(real["passes"] and BARS["P5_noise"][0] <= real["noise, real over ours"] <= BARS["P5_noise"][1]),
           **({} if real is None else {"passes": real["passes"], "outside": real["outside"], "beyond all": real["beyond all"],
                                        "noise, real over ours": real["noise, real over ours"]})}
    wolf = [name for name in rehearsal if name == "long way"]
    p5b = {"held": bool(passed("long way") >= BARS["P5_wolf"]), "pass": rehearsal["long way"]["pass"], "of": rehearsal["long way"]["skies"]} if wolf else {"held": None}
    teeth = {name: 1.0 - passed(name) for name in ("long 5% stronger", "long no pixel factor") if name in rehearsal}
    p5c = {"held": bool(teeth and all(v >= BARS["P5_teeth"] for v in teeth.values())), "fail": teeth}
    p6 = {"held": BARS["P6"][0] <= alarms["ours"]["bank"] <= BARS["P6"][1], "of": alarms["ours"]["skies"], "reached": alarms["ours"]["bank"],
          "band": list(BARS["P6"])}
    checks = {k: v for k, v in r.get("checks", {}).items() if v["pairs"] > 0}
    p7 = {"held": (all(v["not_found_just_under"] == v["pairs"] and v["found_just_over"] == v["pairs"] for v in checks.values())
                   if checks else None), **checks}
    held = lambda *parts: None if any(x["held"] is None for x in parts) else all(x["held"] for x in parts)
    predictions = {"P1": p1, "P2": p2, "P3": p3, "P4": p4, "P5": {"held": held(p5a, p5b, p5c), "a": p5a, "b": p5b, "c": p5c}, "P6": p6, "P7": p7}
    forward = {"our skies calibrate the bank for realistic skies": held(p1, p2), "the short way can stand for the bank": p3["held"],
               "no filter is added for the theory's shapes": p4["held"], "the real sky is like our skies at the finer map": predictions["P5"]["held"],
               "the harness's own checks hold": held(p6, p7)}
    out = {"registered": r["registered"], "of": tag, "bars": {k: list(v) if isinstance(v, tuple) else v for k, v in BARS.items()},
           "predictions": predictions, "what goes forward": forward}
    (base / "predictions.json").write_text(json.dumps(for_json(out), indent=1) + "\n")
    for key, v in predictions.items():
        print(key, {True: "held", False: "NOT HELD", None: "not judged"}[v["held"]], json.dumps(for_json({k: x for k, x in v.items() if k != "held"}))[:600])
    print("what goes forward:", json.dumps(forward))


# ---------------------------------------------------------------- reading a result

def report(tag="look1"):
    r = json.loads(((LOCAL if tag.startswith("smoke") else OUT) / tag / "result.json").read_text())
    radii = list(shapes.RADII)
    rows_of = [*shapes.SHAPES, *shapes.THEORY]

    def grid(values):
        v = np.array([np.nan if x is None else x for x in values], dtype=float)
        return v.reshape(len(rows_of), len(radii))

    def show(title, values, fmt="%6.3f", only=None):
        print("\n" + title)
        print("  %-8s" % "" + " ".join("%6d" % x for x in radii))
        for shape, row in zip(rows_of, grid(values)):
            if only is None or shape in only:
                print("  %-8s" % shape + " ".join(("     -" if not np.isfinite(x) else fmt % x) for x in row))

    def span(values):
        v = np.array([np.nan if x is None else x for x in values], dtype=float)
        v = v[np.isfinite(v)]
        return "%.3f to %.3f" % (v.min(), v.max()) if v.size else "-"

    print(r["what"])
    print("processes", r["workers"], "| seconds", r["seconds"])
    print("calibration:", {k: v for k, v in r["calibration"].items() if k in ("reused stage 4a's look's highest scores",
          "the bank's thresholds as 4a's look's", "the bank's strengths-to-find as 4a's look's (two skies)")})
    a = r["arrival"]
    print("\non arrival, realizations %s: the texture (whole sky) over the model with SMICA's blur, by band %s:" % (a["realizations"], a["bands"]))
    for i, row in zip(a["realizations"], a["texture over the model"]):
        print("  %3d  " % i + " ".join("%.3f" % x for x in row))
    print("  the noise (under the common mask) over ours, by band:")
    for i, row in zip(a["realizations"], a["noise over ours"]):
        print("  %3d  " % i + " ".join("%.3f" % x for x in row))
    ratios = r["ratios"]
    show("THE BANK, Planck's skies over ours: half-found strength", ratios["bank of six planck over ours"])
    show("the oracle (fine reading), Planck's over ours", ratios["oracle fine planck over ours"])
    show("THE BANK, our skies made the long way over the same skies made the short way", ratios["bank of six long over short"])
    show("the oracle (fine reading), long over short", ratios["oracle fine long over short"])
    show("the bank, the long way over our calibration's planting skies", ratios["bank of six long over ours"])
    show("the bank, the short way (the paired seeds) over our calibration's planting skies", ratios["bank of six short over ours"])
    print("\nfalse alarms (skies reaching a threshold) and the bank's reach:")
    for kind, v in r["false_alarms"].items():
        print("  %-7s %4d skies: the bank %3d (%.1f%%); its reach, median %.3f; each method: %s" % (
            kind, v["skies"], v["bank"], 100 * v["bank"] / v["skies"], v["bank's reach, median"],
            " ".join("%d" % n for n in v["each method"].values())))
    print("\nhighest scores, median over skies, over the calibration's (set B), least to most over the radii:")
    for kind, v in r["highest_over_the_calibration"].items():
        print("  %-7s " % kind + "; ".join("%s %s" % (name.replace("M4 ", ""), span(x)) for name, x in v.items()))
    print("  long over short, paired, mean over skies: " + "; ".join("%s %s" % (name.replace("M4 ", ""), span(x))
                                                                    for name, x in r["paired"]["highest, long over short, mean over skies"].items()))
    rr = np.array(r["paired"]["bank's reach, long over short"])
    print("  the bank's reach, long over short, sky by sky: median %.4f, from %.4f to %.4f" % (np.median(rr), rr.min(), rr.max()))
    print("\nspreads, median over cells, least to most over the radii (in the clear | near the edge):")
    for comparison, v in r["spreads"].items():
        print("  " + comparison + ": " + "; ".join("%s %s | %s" % (name.replace("M4 ", ""), span(x["clear"]), span(x["near the edge"]))
                                                  for name, x in v.items()))
    print("\npatterns made the long way over the same made the short way (least, median, most), not hidden:")
    for shape, v in r["long_patterns"].items():
        print("  %-8s %3d patterns: the oracle (fine) %s, (low) %s; the bank's best push: %s" % (
            shape, v["patterns"], v["oracle fine"], v["oracle low"],
            "; ".join("%s %s" % (m.replace("M4 ", ""), x) for m, x in v["bank's best push, by member"].items())))
    t = r["theory"]
    show("the theory's shapes: the bank over the mark (their own matched filter, searched)", t["bank over mark"], only=shapes.THEORY)
    show("the mark over the oracle", t["mark over oracle"], only=shapes.THEORY)
    show("the bank over the oracle", t["bank over oracle"], only=shapes.THEORY)
    show("the bank's half-found strength in our skies, µK", r["half_found_uK"]["ours"]["bank of six"], "%6.0f")
    lk = r["likeness"]
    print("\nthe likeness check, rehearsed against %d of our skies (outside if fewer than %d beyond):" % (lk["table"], lk["outside_if_fewer_than"]))
    print("  %-30s %5s %5s   " % ("stand-ins", "skies", "pass") + " ".join("%9s" % n[:9] for n in lk["names"]))
    for label, v in lk["rehearsal"].items():
        print("  %-30s %5d %5d   " % (label, v["skies"], v["pass"]) + " ".join("%9d" % n for n in v["how often each statistic is outside or beyond"]))
    for label, v in lk["rehearsal"].items():
        print("  %-30s median over the table's: " % label + " ".join("%.4f" % x for x in v["median against the table's median"]))
    print("  the noise, Planck's over ours: %.4f" % lk["noise, planck over ours"])
    if lk.get("the real sky"):
        real = lk["the real sky"]
        print("\nTHE REAL SKY against %d of our skies: passes %s (outside %d, beyond all %d); the noise, real over ours %.4f" % (
            lk["table"], real["passes"], real["outside"], real["beyond all"], real["noise, real over ours"]))
        for row in real["statistics"]:
            print("  %-12s real %.6g   our median %.6g   below %5d   above %5d" % (row["name"], row["real"], row["table_median"], row["below"], row["above"]))
    if r.get("checks"):
        print("\nchecks by planting for real:", json.dumps(r["checks"]))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "inputs" and len(sys.argv) == 3:
        cmd_inputs(sys.argv[2])
    elif command == "reduce" and len(sys.argv) == 5:
        cmd_reduce(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif command in SIZES:
        cmd_look(command)
    elif command == "report":
        report(*sys.argv[2:3])
    elif command == "judge":
        judge(*sys.argv[2:3])
    else:
        sys.exit(__doc__)
