"""Stage 4a: fine detail at Nside 512 (docs/prereg/stage4a-look.md).

    python -W error::RuntimeWarning -m experiments.stage4 inputs RAW_DIR    the finer map's mask and noise, from the Planck files
    python -W error::RuntimeWarning -m experiments.stage4 setting-smoke     step 1 in small, to prove the plumbing
    python -W error::RuntimeWarning -m experiments.stage4 setting           step 1 of the look: how the finer map is masked and how far up it is read
    python -W error::RuntimeWarning -m experiments.stage4 smoke             a few minutes of everything, to prove the plumbing
    python -W error::RuntimeWarning -m experiments.stage4 blocks            the same over several blocks, to compare numbers of processes
    python -W error::RuntimeWarning -m experiments.stage4 look              step 2 of the look, on building seeds (it claims nothing)
    python -W error::RuntimeWarning -m experiments.stage4 run               the registered run (docs/prereg/stage4a.md)
    python -W error::RuntimeWarning -m experiments.stage4 judge [run1]      the predictions, judged from a result
    python -W error::RuntimeWarning -m experiments.stage4 report [look1]

`inputs` reads the Planck mask files and the two half-mission maps (their difference only, which holds the noise and
not the sky) and writes `cmb_analysis/inputs/masks_fine.npz` and `noise_tt_fine.txt`, kept in the repository. The
real sky's map is not read, here or anywhere in this stage.

Step 1 (`setting`) asks the oracle alone how the finer map is best masked and how far up it can be read. Step 2
(`look`) puts the same empty skies and the same patterns through two settings read from the one map step 1 picks:
`fine` (to the top step 1 picks) and `low` (multipoles to 256, scores on Nside 128, which is stage 3's reading).
Only the filters whose shape gains from fine detail read to the fine top. Summaries go to `docs/data/stage4/`; the bulky arrays stay on the local disk
under `data/derived/working/stage4/`.

CMB_WORKERS=n shares the work among n processes. The skies are worked through in blocks of 50 in seed order and
the blocks' results joined in block order, so the result is the same to the last bit whatever n is.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import healpy as hp

from cmb_analysis import floor, harness, inputs, manifest, methods, rng, shapes, skies, working
from cmb_analysis.blocks import in_blocks
from experiments import stage0

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "data" / "derived" / "working" / "stage4"
OUT = ROOT / "docs" / "data" / "stage4"

FINE = "w512"
SET = {}                                             # step 2's two settings; `configure` fills them from step 1's pick
SHARP = ("disk", "edge025")                          # the shapes that gain from fine detail: their filters read to the fine top
LOW4 = ("edge1", "edge3", "ramp", "bump")            # the shapes that do not: their filters read to 256
SIZES = {
    "smoke": {"A": (1, 20), "B": (1_001, 1_040), "C": (2_001, 2_010), "places_seed": 21, "places": 4,
              "checks_seed": 22, "checks": 3, "out": "smoke"},
    # the smoke at a size that spans several blocks of each set: run it with one process and with several, and compare
    "blocks": {"A": (1, 110), "B": (1_001, 1_110), "C": (2_001, 2_060), "places_seed": 21, "places": 5,
               "checks_seed": 22, "checks": 3, "out": "blocks"},
    "look": {"A": (1, 400), "B": (1_001, 2_000), "C": (2_001, 2_300), "places_seed": 21, "places": 60,
             "checks_seed": 22, "checks": 40, "out": "look1"},
    "run": {"A": (70_001, 71_000), "B": (71_001, 73_000), "C": (73_001, 73_500), "places_seed": 73_501, "places": 150,
            "checks_seed": 73_502, "checks": 100, "out": "run1"},
}
CHECKED = ("bank of six", "bank of five, low")       # the banks checked by planting for real
CHECK_AT = (0.995, 1.005)
Z99 = 2.5758293035489004
# The bars of the registered run (docs/prereg/stage4a.md, section 7).
BARS = {"P1": 1.10, "P2_disk": 0.62, "P2_edge025": 0.86, "P3": 1.03, "P4": (0.95, 1.05), "P5": 1.15}
FALSE_ALARMS_JUDGED = ("bank of six", "bank of five, low", "M4 disk fine", "M4 edge025 fine",
                       *(f"M4 {shape} low" for shape in shapes.SHAPES))
BLOCK = 50                                           # skies in a block of work
PLACES_IN_A_BLOCK = 2
BANKS = {"bank of six": ("M4 disk fine", "M4 edge025 fine", *(f"M4 {shape} low" for shape in LOW4)),
         "bank of five, fine disk": ("M4 disk fine", *(f"M4 {shape} low" for shape in LOW4)),
         "bank of five, low": ("M4 disk low", *(f"M4 {shape} low" for shape in LOW4))}   # stage 3's bank
PATTERNS_AT_A_TIME = 2000                            # how many patterns' cells are worked at once
CLEAR, NOT_HIDDEN = 0.95, 0.70
CLEAR_PLACES = 20                                    # a kind is judged against the floor if it has this many clear places
WITHIN = 1.10                                        # the oracle with the mask is to be within this of the floor
BLOCKS = 10
LEAK_SKIES = 20
LEAK_BANDS = ((2, 32), (32, 96), (96, 160), (160, 224), (224, 288), (288, 352), (352, 416), (416, 480), (480, 512),
              (512, 640), (640, 768), (768, 1024))

# Step 1 of the look: which masked map, read how far up? The oracle only (docs/prereg/stage4a-look.md, "Before the
# look was run").
MAPS = {"cut": "w512", "not cut": "w512s"}
TOPS = (256, 512, 768, 1024)
GRID_FOR = {256: 128, 512: 256, 768: 512, 1024: 512}  # the coarsest of Planck's grids with a pixel under two thirds of the finest wave
STUDY = {"setting-smoke": {"A": (1, 20), "places_seed": 21, "places": 4, "out": "setting-smoke"},
         "setting": {"A": (1, 400), "places_seed": 21, "places": 60, "out": "setting1"}}

W = {}                                               # what a worker process needs, set before the processes start


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- inputs

def cmd_inputs(raw):
    """The finer working map's mask and noise, measured as stage 0 measured the base's."""
    raw = Path(raw)
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    nside, _ = working.pair(FINE)
    lmax = working.lmax_of(nside)
    factor = working.full_to_factor(FINE, inputs.blur())

    say("the full mask, and the share of unmasked sky behind each pixel of the finer map")
    keep_full = stage0.column(raw / stage0.MASK, "TMASK") > 0.5
    share = working.to_share(working.rebuild(working.waves(keep_full.astype(np.float64), lmax), lmax, factor, nside))
    np.savez_compressed(inputs.HERE / "masks_fine.npz", **{FINE: share})

    say("the noise further up: half of the difference of the two half-mission maps")
    keep_hm = keep_full & (stage0.column(raw / stage0.MISSING, "TMASK") > 0.5)
    half = (stage0.column(raw / stage0.HALVES[0], "I_STOKES") - stage0.column(raw / stage0.HALVES[1], "I_STOKES")) * 0.5e6
    alm = working.waves(working.masked(half, keep_hm), lmax)
    noise = stage0.smooth_noise(hp.alm2cl(alm) / keep_hm.mean())
    np.savetxt(inputs.HERE / "noise_tt_fine.txt", np.column_stack([np.arange(lmax + 1), noise]), fmt=["%d", "%.9e"],
               header="multipole N_l in uK^2  (instrument noise in the full cleaned map, from the half-mission half-difference, "
                      "measured as noise_tt.txt was, up to the finer working map's limit)")

    inputs.mask.cache_clear()
    inputs.noise_strength.cache_clear()
    m = inputs.mask(FINE)
    low = inputs.noise_strength()
    kept = {"full mask": float(keep_full.mean()), f"{FINE}, share 0.9 or more": float(m["keep"].mean()),
            f"{FINE}, share under 0.99 among the kept": float(m["edge"][m["keep"]].mean()),
            f"{FINE}, mean share": float(m["share"].mean())}
    ratio = noise[2: low.size] / low[2:]
    extra = {"sky_kept": kept, "noise_against_the_base_table_up_to_767": [float(ratio.min()), float(ratio.max())],
             "raw_files": [*stage0.HALVES, stage0.MASK, stage0.MISSING]}
    manifest.write(OUT / "inputs_manifest.json", settings={"fine": {FINE: list(working.pair(FINE))}, "keep_share": working.KEEP_SHARE},
                   seeds=None, started=started, extra=extra)
    for name, value in kept.items():
        say(f"  {name}: {100 * value:.2f}%")
    say(f"  the noise here over the base's table, multipoles 2 to {low.size - 1}: {ratio.min():.4f} to {ratio.max():.4f}")



# ---------------------------------------------------------------- the methods of step 2

def configure(source, top, grid):
    """The two settings of step 2: the fine one that step 1 picked, and the low one, both read from one map."""
    SET.clear()
    SET.update(fine=harness.Setting(source, top, grid), low=harness.Setting(source, 256, 128))


def chosen_setting(tag):
    """The fine setting step 1 picked by its rule. The small tests may be given another: CMB_SETTING="map top grid"."""
    override = os.environ.get("CMB_SETTING")
    if override and tag in ("smoke", "blocks"):
        source, top, grid = override.split()
        return source, int(top), int(grid)
    picked = json.loads((OUT / "setting1" / "result.json").read_text())["the fine setting"]
    if picked is None:
        sys.exit("step 1 picked no fine setting: there is nothing for step 2 to look at")
    return picked["source"], int(picked["top"]), int(picked["grid"])


def build_methods():
    """Every searching method of the look, by name. A name ends with its setting. Only the filters whose shape
    gains from fine detail read to the fine top."""
    out = {f"M4 {shape} fine": methods.matched(shape, SET["fine"]) for shape in SHARP}
    out["M5 fine"] = methods.edge_finder(SET["fine"])
    out.update({f"M4 {shape} low": methods.matched(shape, SET["low"]) for shape in shapes.SHAPES})
    out["M5 low"] = methods.edge_finder(SET["low"])
    return out


def tag_of(name):
    return name.rsplit(" ", 1)[1]


def mark_of(shape, fine=True):
    """The matched filter for the right shape, reading as far as the shape gains by."""
    return f"M4 {shape} fine" if fine and shape in SHARP else f"M4 {shape} low"


def waves(seed):
    """An empty sky's waves at each setting: the masked map's, to each setting's top."""
    alm = harness.map_waves(harness.sky_map(seed, SET["fine"].source, whole=False), SET["fine"])
    return {"fine": alm, "low": harness.cut(alm, SET["fine"].top, SET["low"].top)}


def pattern_waves(shape, radius, centre):
    alm = harness.map_waves(harness.pattern_map(shape, radius, centre, SET["fine"].source, False), SET["fine"])
    return {"fine": alm, "low": harness.cut(alm, SET["fine"].top, SET["low"].top)}


def standard(name, alm):
    """A method's standard scores for a map with these waves; cells it does not search read zero."""
    return np.where(W["searched"][name], W["M"][name].maps(alm[tag_of(name)]) / W["sigma"][name], 0.0)


# ---------------------------------------------------------------- the work of one block

def block_a(seeds):
    """The sums of squares of every method's output over a block of empty skies. The sums are large on a fine grid,
    so a block leaves them in a file of its own and hands back the file's path."""
    names, M = W["names"], W["M"]
    total = {name: np.zeros((len(shapes.RADII), hp.nside2npix(M[name].nside))) for name in names}
    total_o = {tag: 0.0 for tag in SET}
    for seed in seeds:
        alm = waves(seed)
        for tag in SET:
            total_o[tag] = total_o[tag] + W["oracle"][tag].scores(alm[tag]) ** 2
        for name in names:
            total[name] += M[name].maps(alm[tag_of(name)]) ** 2
    path = W["spill"] / f"sums_{seeds[0]}.npz"
    np.savez(path, **total)
    return total_o, path


def block_b(seeds):
    """For a block of empty skies: the highest score of every method at each radius."""
    names = W["names"]
    tops = np.empty((len(seeds), len(names), len(shapes.RADII)))
    for n, seed in enumerate(seeds):
        alm = waves(seed)
        for i, name in enumerate(names):
            tops[n, i] = np.abs(standard(name, alm)).max(axis=1)
    return tops


def block_patterns(places):
    """What every pattern at a block of places does to every method: the oracle's answer to it at each setting, how
    much of that answer the best pixel of the grid keeps, and for each method the cells where a candidate would
    count with the pattern's push on the score there. Methods whose filters report the same sizes on the same grid
    have the same cells, which are kept once."""
    names, M, keys = W["names"], W["M"], W["keys"]
    kinds = harness.PAIRS
    answer = {tag: np.zeros((len(places), len(kinds))) for tag in SET}
    best = {tag: np.full((len(places), len(kinds)), np.nan) for tag in SET}
    planted = {name: harness.Planted() for name in names}
    for row, j in enumerate(places):
        for k, (shape, radius) in enumerate(kinds):
            alm = pattern_waves(shape, radius, W["vec"][j])
            for tag in SET:
                answer[tag][row, k] = W["oracle"][tag].response(alm[tag], j, k)
            for name in names:
                planted[name].add(M[name], alm[tag_of(name)], W["vec"][j], W["size_of"][k], W["sigma"][name], W["searched"][name],
                                  keep_all=True)
            own = shapes.RADII.index(radius)
            for tag in SET:
                name = f"M4 {shape} {tag}"
                if name not in planted:
                    continue
                p = planted[name]
                at = p.size[-1] == own
                raw = p.gain[-1][at] * W["sigma"][name][own, p.pix[-1][at]]
                if answer[tag][row, k] > 0 and raw.size:
                    best[tag][row, k] = float(raw.max()) / answer[tag][row, k]
    cells, gains = {}, {}
    for name in names:
        p = planted[name].close()
        key = keys[name]
        if key not in cells:
            cells[key] = (p.size.astype(np.int16), p.pix.astype(np.int32), p.count)
        else:
            assert np.array_equal(cells[key][0], p.size) and np.array_equal(cells[key][1], p.pix)
        gains[name] = (p.gain.astype(np.float32), p.ok)
    return answer, best, cells, gains


def block_c(seeds):
    """For a block of empty skies: the strength at which every pattern is first found by every method and bank, and
    how far each method's and bank's highest score came to its thresholds. One method at a time, and its cells a
    few thousand patterns at a time, to keep the memory small."""
    names, planted, signs = W["names"], W["planted"], W["signs"]
    own, of_bank, entries, reaches = W["level_own"], W["level_bank"], W["entries"], W["reaches"]
    patterns = planted[names[0]].count.size
    need = np.empty((len(entries), len(seeds), patterns), dtype=np.float32)
    reach = np.zeros((len(seeds), len(reaches)))
    where = {name: i for i, name in enumerate(entries)}
    at = {name: i for i, name in enumerate(reaches)}
    pieces = [(a, min(a + PATTERNS_AT_A_TIME, patterns)) for a in range(0, patterns, PATTERNS_AT_A_TIME)]

    with np.errstate(over="ignore"):
        for n, seed in enumerate(seeds):
            alm = waves(seed)
            together = {bank: np.full(patterns, np.inf) for bank in BANKS}
            for name in names:
                z = standard(name, alm)
                tops = np.abs(z).max(axis=1)
                p = planted[name]
                levels = {name: np.asarray(own[name], dtype=np.float64)}
                levels.update({bank: np.asarray(of_bank[bank][name], dtype=np.float64) for bank, members in BANKS.items() if name in members})
                least = {which: np.empty(patterns) for which in levels}
                for a, b in pieces:
                    lo = p.starts[a]
                    hi = p.starts[b] if b < patterns else p.size.size
                    size, gain, ok = p.size[lo:hi], p.gain[lo:hi], p.ok[lo:hi]
                    got = z[size, p.pix[lo:hi]]                             # the scores at the cells that count
                    first = p.starts[a:b] - lo
                    for which, level in levels.items():
                        cell = np.where(ok, harness.strength_to_find(level[size], signs[name][lo:hi], got, gain), np.inf)
                        least[which][a:b] = np.minimum.reduceat(cell, first)
                del z
                need[where[name], n] = least[name]
                reach[n, at[name]] = float(np.max(tops / own[name]))
                for bank in levels:
                    if bank != name:
                        together[bank] = np.minimum(together[bank], least[bank])
                        reach[n, at[bank]] = max(reach[n, at[bank]], float(np.max(tops / of_bank[bank][name])))
            for bank in BANKS:
                need[where[bank], n] = together[bank]
            for tag in SET:
                zo = W["oracle"][tag].scores(alm[tag]) / W["sig_o"][tag]
                need[where[f"oracle {tag}"], n] = harness.strength_to_find(
                    harness.TWO_SIDED_1_IN_20, W["sign"][:, None], zo, W["answer"][tag] / W["sig_o"][tag]).ravel()
    return need, reach


# ---------------------------------------------------------------- how far up the masked map holds its own waves

def leak():
    """What the masked finer map holds at each multipole, over what the whole map holds times the share of sky
    kept, band by band, on a few empty skies: cut as the base is, and not cut (weakened by the mask's share only)."""
    m = inputs.mask(FINE)
    nside, _ = working.pair(FINE)
    lmax = working.lmax_of(nside)
    weights = {"cut": m["share"] * m["keep"], "not cut": m["share"]}
    total = {"whole": np.zeros(lmax + 1), **{name: np.zeros(lmax + 1) for name in weights}}
    for seed in range(1, LEAK_SKIES + 1):
        whole = skies.whole_sky(seed, FINE)
        total["whole"] += hp.alm2cl(working.waves(whole, lmax))
        total["cut"] += hp.alm2cl(working.waves(harness.mask_like_a_sky(whole, FINE), lmax))           # as every sky here is masked
        w = weights["not cut"]
        total["not cut"] += hp.alm2cl(working.waves(w * (whole - np.sum(w * whole) / np.sum(w)), lmax))
    ell = np.arange(lmax + 1)
    out = {"bands": [list(b) for b in LEAK_BANDS]}
    for name, w in weights.items():
        out[name] = [float(np.sum((2 * ell[a:b] + 1) * total[name][a:b]) / (np.mean(w ** 2) * np.sum((2 * ell[a:b] + 1) * total["whole"][a:b])))
                     for a, b in LEAK_BANDS]
    return out


# ---------------------------------------------------------------- step 1: how the map is masked, and how far up it is read

def study_a(seeds):
    """The sums of squares of the oracle's output at every place, for every kind, over a block of empty skies: on
    the whole map and on each masked map, read to each top."""
    lmax = working.lmax_of(working.pair(FINE)[0])
    total = {(name, top): 0.0 for name in ("whole", *MAPS) for top in TOPS}
    for seed in seeds:
        whole = skies.whole_sky(seed, FINE)
        versions = {"whole": whole, **{name: harness.mask_like_a_sky(whole, source) for name, source in MAPS.items()}}
        for name, m in versions.items():
            alm = working.waves(m, lmax)
            for top in TOPS:
                total[name, top] = total[name, top] + W["oracle"][top].scores(harness.cut(alm, lmax, top)) ** 2
    return total


def study_patterns(places):
    """The oracle's answer to every pattern at a block of places, on each masked map, read to each top. (On the
    whole map the answer is 1 by the filter's making; it is read for the first place of a block, as a check.)"""
    lmax = working.lmax_of(working.pair(FINE)[0])
    kinds = harness.PAIRS
    answer = {(name, top): np.zeros((len(places), len(kinds))) for name in MAPS for top in TOPS}
    whole = {top: np.zeros(len(kinds)) for top in TOPS}
    for row, j in enumerate(places):
        for k, (shape, radius) in enumerate(kinds):
            drawn = harness.draw(shape, radius, W["vec"][j], FINE)
            for name, source in MAPS.items():
                alm = working.waves(harness.mask_like_a_sky(drawn, source), lmax)
                for top in TOPS:
                    answer[name, top][row, k] = W["oracle"][top].response(harness.cut(alm, lmax, top), j, k)
            if row == 0:
                alm = working.waves(drawn, lmax)
                for top in TOPS:
                    whole[top][k] = W["oracle"][top].response(harness.cut(alm, lmax, top), j, k)
    return answer, whole


def setting(tag):
    """Step 1 of the look. For each masked map and each top: the oracle's one-sigma strength with the mask (its
    spread on empty skies over its answer to the pattern) in floors of that top, over patterns in the clear."""
    cfg = STUDY[tag]
    workers = int(os.environ.get("CMB_WORKERS", "1"))
    started = time.time()
    state = manifest.tree_state()
    out = (LOCAL if tag.endswith("smoke") else OUT) / cfg["out"]
    out.mkdir(parents=True, exist_ok=True)
    clean = state["dirty"] is False
    local = LOCAL / (f"{cfg['out']}_{state['commit'][:10]}" if clean else f"{cfg['out']}_uncommitted")
    local.mkdir(parents=True, exist_ok=True)
    if not clean:
        for old in local.glob("*.npz"):
            old.unlink()
    timing = {}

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
        return arrays

    P = cfg["places"]
    vec, sign = harness.places(cfg["places_seed"], P)
    kinds = harness.PAIRS
    K = len(kinds)
    seeds = list(range(cfg["A"][0], cfg["A"][1] + 1))
    f1 = {top: np.array([floor.one_sigma(shape, radius, FINE, top) for shape, radius in kinds]) for top in TOPS}
    harness.pixel_vectors(working.pair(FINE)[0])
    for shape, radius in kinds:
        harness.shown_table(shape, radius, FINE)
    W.update(vec=vec, oracle={top: harness.Oracle(harness.Setting(FINE, top, GRID_FOR[top]), vec) for top in TOPS})
    say(f"{len(MAPS)} masked maps, {len(TOPS)} tops, {P} places, {K} kinds, {len(seeds)} skies, {workers} process(es)")
    key = lambda name, top: f"{name} {top}"

    leaks = json.loads(str(saved("leak", lambda: {"json": np.array(json.dumps(leak()))})["json"]))

    def phase_a():
        total, done = None, 0
        for part in in_blocks(study_a, seeds, BLOCK, workers):
            total = part if total is None else {k: total[k] + part[k] for k in total}
            done += BLOCK
            if done % 100 == 0:
                say(f"A: {min(done, len(seeds)):,} of {len(seeds):,} skies")
        return {key(*k): np.sqrt(v / len(seeds)) for k, v in total.items()}

    spread = saved("A", phase_a)                                              # (places, kinds) for each map and top
    if not all(np.isfinite(v).all() for v in spread.values()):
        sys.exit("a spread is not finite: nothing from this run can be used")

    def phase_patterns():
        answers, wholes, done = {k: [] for k in ((name, top) for name in MAPS for top in TOPS)}, [], 0
        for answer, whole in in_blocks(study_patterns, list(range(P)), PLACES_IN_A_BLOCK, workers):
            for k in answers:
                answers[k].append(answer[k])
            wholes.append(np.array([whole[top] for top in TOPS]))
            done += PLACES_IN_A_BLOCK
            if done % 10 == 0:
                say(f"patterns: {min(done, P)} of {P} places")
        return {**{key(*k): np.concatenate(v) for k, v in answers.items()}, "whole": np.array(wholes)}

    answer = saved("patterns", phase_patterns)
    if not all(np.isfinite(v).all() for v in answer.values()):
        sys.exit("an answer is not finite: nothing from this run can be used")

    # ---- the numbers
    table, judged = {}, {}
    for name in MAPS:
        for top in TOPS:
            a, sig = answer[key(name, top)], spread[key(name, top)]
            with np.errstate(divide="ignore", invalid="ignore"):
                cost = np.where(a > 0, sig / (a * f1[top][None, :]), np.inf)   # one-sigma strength with the mask, in floors
            rows = []
            for k, (shape, radius) in enumerate(kinds):
                row = {"shape": shape, "radius": radius}
                for group, least in (("clear", CLEAR), ("not hidden", NOT_HIDDEN)):
                    sel = a[:, k] >= least
                    row[group] = {"places": int(sel.sum()), "floors": float(np.median(cost[sel, k])) if sel.any() else None}
                rows.append(row)
            table[key(name, top)] = rows
            values = np.array([row["clear"]["floors"] if row["clear"]["places"] >= CLEAR_PLACES else np.nan for row in rows])
            ok = np.isfinite(values)
            judged[key(name, top)] = {"held": bool(np.all(values[ok] <= WITHIN)) if ok.any() else None, "kinds": int(ok.sum()),
                                      "least": float(values[ok].min()) if ok.any() else None, "most": float(values[ok].max()) if ok.any() else None,
                                      "outside": [f"{s} {r}" for (s, r), v in zip(kinds, values) if np.isfinite(v) and v > WITHIN]}
    whole_rows = {str(top): [float(np.median(spread[key("whole", top)][:, k] / f1[top][k])) for k in range(K)] for top in TOPS}
    whole_answer = {str(top): [float(answer["whole"][:, i, k].min()) for k in range(K)] + [float(answer["whole"][:, i, :].max())]
                    for i, top in enumerate(TOPS)}
    # The rule: the highest top at which a masked map is within the bar for every kind judged; the cut map if both are.
    chosen = None
    for top in sorted(TOPS, reverse=True):
        passing = [name for name in MAPS if judged[key(name, top)]["held"]]
        if passing and top > TOPS[0]:
            chosen = {"map": passing[0], "source": MAPS[passing[0]], "top": top, "grid": GRID_FOR[top]}
            break
    timing["whole"] = round(time.time() - started, 1)
    result = {"registered": False, "what": "step 1 of the first look of stage 4a, on building seeds; it claims nothing",
              "the fine setting": chosen, "within": WITHIN, "clear_places_needed": CLEAR_PLACES, "against the floor": judged,
              "maps": MAPS, "tops": list(TOPS), "grids": {str(k): v for k, v in GRID_FOR.items()}, "skies": list(cfg["A"]), "places": P,
              "workers": workers, "floors_uK": {str(top): [float(x) for x in f1[top]] for top in TOPS}, "leak": leaks,
              "whole_sky_spread_in_floors": whole_rows, "whole_sky_answer_least_and_most": {k: [min(v[:-1]), v[-1]] for k, v in whole_answer.items()},
              "seconds": timing, "table": table}
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    np.savez_compressed(out / "places.npz", vec=vec, sign=sign, **{f"spread {k}": v.astype(np.float32) for k, v in spread.items()},
                        **{f"answer {k}": v.astype(np.float32) for k, v in answer.items() if k != "whole"})
    manifest.write(out / "manifest.json", settings={"maps": MAPS, "tops": list(TOPS), "sizes": {k: v for k, v in cfg.items() if k != "out"},
                                                    "block": BLOCK, "workers": workers},
                   seeds={"A": list(cfg["A"]), "places": cfg["places_seed"]}, started=started, state=state, extra={"registered": False})
    for k, v in judged.items():
        say(k, json.dumps(v))
    say("the fine setting by the rule:", json.dumps(chosen))
    say(f"step 1 ({tag}; it claims nothing) is done in {timing['whole'] / 60:.0f} minutes")


def report_setting(tag="setting1"):
    r = json.loads(((LOCAL if tag.endswith("smoke") else OUT) / tag / "result.json").read_text())
    radii = list(shapes.RADII)
    grid = lambda v: np.asarray(v, dtype=float).reshape(len(shapes.SHAPES), len(radii))

    def show(title, v, fmt="%6.2f"):
        print("\n" + title)
        print("  %-8s" % "" + " ".join("%6d" % x for x in radii))
        for shape, row in zip(shapes.SHAPES, grid(v)):
            print("  %-8s" % shape + " ".join(("     -" if not np.isfinite(x) else fmt % x) for x in row))

    print(r["what"], "| skies", r["skies"], "| places", r["places"], "| processes", r["workers"], "| seconds", r["seconds"])
    print("the fine setting by the rule:", json.dumps(r["the fine setting"]))
    print("\nhow far up the masked finer map holds its own waves (1.00 is no more than a whole map would hold):")
    print("  %-10s" % "multipoles" + " ".join("%9s" % f"{a}-{b}" for a, b in r["leak"]["bands"]))
    for name in r["maps"]:
        print("  %-10s" % name + " ".join("%9.2f" % x for x in r["leak"][name]))
    print("\nthe oracle with the mask against the floor, over clear patterns (kinds with %d clear places or more; the bar is %.2f):" % (
        r["clear_places_needed"], r["within"]))
    for k, v in r["against the floor"].items():
        print("  %-14s" % k, json.dumps(v))
    print("\non a whole map: the oracle's spread in floors (median over places), least and most over the 66 kinds; and its answer to a pattern:")
    for top in r["tops"]:
        v = r["whole_sky_spread_in_floors"][str(top)]
        print("  to %4d: spread %.3f to %.3f | answer %.4f to %.4f" % (top, min(v), max(v), *r["whole_sky_answer_least_and_most"][str(top)]))
    for name in r["maps"]:
        for top in r["tops"]:
            rows = r["table"][f"{name} {top}"]
            show(f"{name}, read to {top}: the oracle's one-sigma strength with the mask in floors, over clear patterns",
                 [row["clear"]["floors"] if row["clear"]["floors"] is not None and row["clear"]["places"] >= r["clear_places_needed"] else np.nan for row in rows], "%6.3f")
    for name in r["maps"]:
        show(f"{name}, read to 512: clear places", [row["clear"]["places"] for row in r["table"][f"{name} 512"]], "%6.0f")
        show(f"{name}, read to 512: the same over all patterns not hidden", [np.nan if row["not hidden"]["floors"] is None else row["not hidden"]["floors"] for row in r["table"][f"{name} 512"]], "%6.3f")



# ---------------------------------------------------------------- step 2: the look itself

def half_found(need):
    """Half-found strength (µK) of strengths-to-find (skies, places), and its spread over ten blocks of skies."""
    if need.shape[1] == 0:
        return None, None
    value = float(np.median(need))
    if not np.isfinite(value):
        return None, None
    blocks = np.array([float(np.median(b)) for b in np.array_split(need, BLOCKS, axis=0)])
    return value, (float(blocks.std(ddof=1) / np.sqrt(BLOCKS)) if np.all(np.isfinite(blocks)) else None)


def evaluate(tag):
    cfg = SIZES[tag]
    workers = int(os.environ.get("CMB_WORKERS", "1"))
    started = time.time()
    state = manifest.tree_state()
    configure(*chosen_setting(tag))
    source = SET["fine"].source
    out = (LOCAL if tag in ("smoke", "blocks") else OUT) / cfg["out"]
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

    def seeds(name):
        a, b = cfg[name]
        return list(range(a, b + 1))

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
        return arrays

    P = cfg["places"]
    vec, sign = harness.places(cfg["places_seed"], P)
    M = build_methods()
    names = list(M)
    kinds = harness.PAIRS
    K = len(kinds)
    f1 = {t: np.array([floor.one_sigma(shape, radius, source, S.top) for shape, radius in kinds]) for t, S in SET.items()}
    size_of = np.array([harness.pattern_size(shape, radius) for shape, radius in kinds])
    keys = {name: (tag_of(name), tuple(M[name].sizes)) for name in names}
    for nside in {working.pair(source)[0], *(S.grid for S in SET.values())}:
        harness.pixel_vectors(nside)                                   # made once, before the processes start
    for shape, radius in kinds:
        harness.shown_table(shape, radius, source)
    W.update(M=M, names=names, vec=vec, sign=sign, size_of=size_of, keys=keys, spill=local,
             oracle={t: harness.Oracle(S, vec) for t, S in SET.items()},
             searched={name: harness.searched_by(M[name]) for name in names})
    say(f"the fine setting: {SET['fine']}; {len(names)} filters' worth of methods, {len(BANKS)} banks, {P} places, {K} kinds, "
        f"{workers} process(es)")

    # ---- A: the spread of every method's output on empty skies
    def phase_a():
        total, total_o, done = None, None, 0
        for part_o, path in in_blocks(block_a, seeds("A"), BLOCK, workers):       # in block order, whatever the number of processes
            with np.load(path) as z:
                part = {name: z[name] for name in names}
            path.unlink()
            if total is None:
                total_o, total = part_o, part
            else:
                total_o = {t: total_o[t] + part_o[t] for t in SET}
                for name in names:
                    total[name] = total[name] + part[name]
            done += BLOCK
            if done % 100 == 0:
                say(f"A: {min(done, len(seeds('A'))):,} of {len(seeds('A')):,} skies")
        count = len(seeds("A"))
        return {**{f"sig_o {t}": np.sqrt(total_o[t] / count) for t in SET},
                **{f"sig {name}": np.sqrt(total[name] / count).astype(np.float32) for name in names}}

    a = saved("A", phase_a)
    if not all(np.isfinite(v).all() for v in a.values()):
        sys.exit("a spread is not finite: nothing from this run can be used")
    W.update(sig_o={t: a[f"sig_o {t}"] for t in SET},
             sigma={name: np.where(W["searched"][name], a[f"sig {name}"].astype(np.float64), 1.0) for name in names})
    del a

    # ---- B: thresholds
    def phase_b():
        parts, done = [], 0
        for part in in_blocks(block_b, seeds("B"), BLOCK, workers):
            parts.append(part)
            done += BLOCK
            if done % 250 == 0:
                say(f"B: {min(done, len(seeds('B'))):,} of {len(seeds('B')):,} skies")
        return {"tops": np.concatenate(parts)}

    tops = saved("B", phase_b)["tops"]                                         # (skies, methods, radii)
    if not np.isfinite(tops).all():
        sys.exit("a highest score is not finite: nothing from this run can be used")
    beyond = max(1, int(round(harness.FALSE_ALARMS * len(tops))))
    index = {name: i for i, name in enumerate(names)}
    level_own, level_bank, raised = {}, {}, {}
    for name, i in index.items():
        _, raised[name], level_own[name] = harness.shared_out(tops[:, i], beyond)
    for bank, members in BANKS.items():
        _, raised[bank], thresholds = harness.shared_out(tops[:, [index[m] for m in members]], beyond)
        level_bank[bank] = {m: thresholds[i] for i, m in enumerate(members)}
    say("raised by:", "  ".join(f"{k} {v:.3f}" for k, v in raised.items()))

    # ---- the patterns: what each does to each method
    def phase_patterns():
        answers, bests, cells, gains, done = {t: [] for t in SET}, {t: [] for t in SET}, {}, {name: [] for name in names}, 0
        for answer, best, part_cells, part_gains in in_blocks(block_patterns, list(range(P)), PLACES_IN_A_BLOCK, workers):
            for t in SET:
                answers[t].append(answer[t])
                bests[t].append(best[t])
            for key, part in part_cells.items():
                cells.setdefault(key, []).append(part)
            for name in names:
                gains[name].append(part_gains[name])
            done += PLACES_IN_A_BLOCK
            if done % 10 == 0:
                say(f"patterns: {min(done, P)} of {P} places")
        arrays = {**{f"answer {t}": np.concatenate(answers[t]) for t in SET}, **{f"best {t}": np.concatenate(bests[t]) for t in SET}}
        for number, key in enumerate(sorted(cells)):
            for field, slot in (("size", 0), ("pix", 1), ("count", 2)):
                arrays[f"{field} {number}"] = np.concatenate([part[slot] for part in cells[key]])
        for name in names:
            arrays[f"gain {name}"] = np.concatenate([part[0] for part in gains[name]])
            arrays[f"ok {name}"] = np.concatenate([part[1] for part in gains[name]])
        return arrays

    pat = saved("patterns", phase_patterns)
    answer = {t: pat[f"answer {t}"] for t in SET}
    if not all(np.isfinite(answer[t]).all() for t in SET) or not all(np.isfinite(pat[f"gain {name}"]).all() for name in names):
        sys.exit("an answer to a pattern is not finite: nothing from this run can be used")
    number_of = {key: number for number, key in enumerate(sorted(set(keys.values())))}
    planted, signs_at = {}, {}
    signs_flat = np.repeat(sign, K)
    for name in names:
        number = number_of[keys[name]]
        planted[name] = harness.Planted.from_arrays(pat[f"size {number}"], pat[f"pix {number}"], pat[f"gain {name}"],
                                                    np.zeros(1, dtype=np.float32), pat[f"count {number}"], ok=pat[f"ok {name}"])
        if number not in signs_at:
            signs_at[number] = signs_flat[planted[name].owner].astype(np.float32)
    entries = [*names, *BANKS, *(f"oracle {t}" for t in SET)]
    reaches = [*names, *BANKS]
    W.update(planted=planted, level_own=level_own, level_bank=level_bank, answer=answer, entries=entries, reaches=reaches,
             signs={name: signs_at[number_of[keys[name]]] for name in names})

    # ---- C: planting, and the false alarms
    def phase_c():
        needs, reached, done = [], [], 0
        for need, reach in in_blocks(block_c, seeds("C"), BLOCK, workers):
            needs.append(need)
            reached.append(reach)
            done += BLOCK
            if done % 100 == 0:
                say(f"C: {min(done, len(seeds('C'))):,} of {len(seeds('C')):,} skies")
        return {"need": np.concatenate(needs, axis=1), "reach": np.concatenate(reached)}

    c = saved("C", phase_c)
    if np.isnan(c["need"]).any() or not np.isfinite(c["reach"]).all():
        sys.exit("a strength-to-find is not a number: nothing from this run can be used")
    n_c = c["need"].shape[1]
    need = {name: c["need"][i].reshape(n_c, P, K) for i, name in enumerate(entries)}          # views, single precision

    # ---- checks by planting for real: is the short cut right at this setting?
    def found_by(bank, alm, j, k, the_sign):
        """Does this bank find pattern k at place j in a map with these waves? Worked out from the start."""
        for m in BANKS[bank]:
            which, pix = harness.match_cells(M[m].nside, vec[j], size_of[k], M[m].sizes)
            for size in np.unique(which):
                here = pix[which == size]
                here = here[W["searched"][m][size, here]]
                if np.any(the_sign * M[m].one(alm[tag_of(m)], size)[here] / W["sigma"][m][size, here] >= level_bank[bank][m][size]):
                    return True
        return False

    def phase_checks():
        gen = rng.stream(cfg["checks_seed"], "checks")
        rows = []
        for b, bank in enumerate(CHECKED):
            ok = np.flatnonzero((need[bank] > 0) & np.isfinite(need[bank]))
            for flat in np.sort(gen.choice(ok, size=cfg["checks"], replace=False)):
                e, j, k = np.unravel_index(flat, need[bank].shape)
                shape, radius = kinds[k]
                whole = skies.whole_sky(cfg["C"][0] + int(e), source)
                drawn = harness.draw(shape, radius, vec[j], source)
                found = []
                for factor in CHECK_AT:
                    full = harness.map_waves(harness.mask_like_a_sky(whole + sign[j] * factor * float(need[bank][e, j, k]) * drawn, source),
                                             SET["fine"])
                    found.append(found_by(bank, {"fine": full, "low": harness.cut(full, SET["fine"].top, SET["low"].top)}, j, k, sign[j]))
                rows.append([b, int(e), int(j), int(k), float(need[bank][e, j, k]), int(found[0]), int(found[1])])
            say(f"checks: {bank} done")
        return {"rows": np.array(rows)}

    checks = saved("checks", phase_checks)["rows"]
    checks_summary = {bank: {"pairs": int(np.sum(checks[:, 0] == b)),
                             "not_found_just_under": int(np.sum((checks[:, 0] == b) & (checks[:, 5] == 0))),
                             "found_just_over": int(np.sum((checks[:, 0] == b) & (checks[:, 6] == 1)))}
                      for b, bank in enumerate(CHECKED)}

    # ---- the numbers, in µK
    groups = {"not hidden": answer["low"] >= NOT_HIDDEN, "clear": answer["low"] >= CLEAR, "clear fine": answer["fine"] >= CLEAR}
    table = {name: [] for name in entries}
    for k, (shape, radius) in enumerate(kinds):
        for name in entries:
            row = {"shape": shape, "radius": radius}
            for group, mask in groups.items():
                sel = mask[:, k]
                value, error = half_found(need[name][:, sel, k])
                row[group] = {"places": int(sel.sum()), "uK": value, "give_or_take_uK": error}
            sel = groups["not hidden"][:, k]
            if sel.any():
                row["ever_found"] = float(np.isfinite(need[name][:, sel, k]).mean())
            table[name].append(row)

    def kept_by_best_pixel(t):
        values = []
        for k in range(K):
            v = pat[f"best {t}"][:, k][groups["not hidden"][:, k]]
            v = v[np.isfinite(v)]
            values.append(float(np.median(v)) if v.size else None)
        return values

    alarms = {name: int(np.sum(c["reach"][:, i] >= 1.0)) for i, name in enumerate(reaches)}
    timing["whole"] = round(time.time() - started, 1)
    none = lambda v: [None if not np.isfinite(x) else float(x) for x in v]
    result = {"registered": tag == "run",
              "what": "the registered run of stage 4a" if tag == "run" else "step 2 of the first look of stage 4a, on building seeds; it claims nothing",
              "settings": {t: S._asdict() for t, S in SET.items()}, "sharp": list(SHARP), "skies": {k: list(cfg[k]) for k in "ABC"},
              "places": P, "workers": workers, "methods": names, "banks": {k: list(v) for k, v in BANKS.items()},
              "skies_beyond_a_level": beyond,
              "threshold": {"by_radius": {name: none(level_own[name]) for name in names}, "raised_by": raised,
                            "bank": {bank: {m: none(v) for m, v in members.items()} for bank, members in level_bank.items()}},
              "cells_searched": {name: [float(x.mean()) for x in W["searched"][name]] for name in names},
              "floors_uK": {t: [float(x) for x in f1[t]] for t in SET}, "sizes_deg": [float(x) for x in size_of],
              "false_alarms": {"skies_reaching_a_threshold": alarms, "of": n_c}, "checks": checks_summary,
              "best_pixel_keeps": {t: kept_by_best_pixel(t) for t in SET}, "seconds": timing, "table": table}
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    np.savez_compressed(out / "places.npz", vec=vec, sign=sign, tops=tops.astype(np.float32), reach=c["reach"], checks=checks,
                        **{f"answer {t}": answer[t] for t in SET}, **{f"best {t}": pat[f"best {t}"] for t in SET},
                        **{f"sig_o {t}": W["sig_o"][t] for t in SET},
                        **{f"median {name}": np.median(need[name], axis=0).astype(np.float32) for name in entries})
    manifest.write(out / "manifest.json", settings={"settings": {t: S._asdict() for t, S in SET.items()},
                                                    "sizes": {k: v for k, v in cfg.items() if k != "out"}, "block": BLOCK, "workers": workers},
                   seeds={k: list(cfg[k]) for k in "ABC"} | {"places": cfg["places_seed"], "checks": cfg["checks_seed"]},
                   started=started, state=state, extra={"registered": tag == "run"})
    say("false alarms:", alarms, "of", n_c)
    say("checks:", json.dumps(checks_summary))
    say(("the registered run" if tag == "run" else f"the {tag} (it claims nothing)"), f"is done in {timing['whole'] / 60:.0f} minutes")


# ---------------------------------------------------------------- the predictions of the registered run

def judge(tag="run1"):
    """The predictions of docs/prereg/stage4a.md, judged from a result. It reads the result and nothing else, so it
    can be tried on the look's result before the registered run is made."""
    base = (LOCAL if tag in ("smoke", "blocks") else OUT) / tag
    r = json.loads((base / "result.json").read_text())
    T, kinds = r["table"], harness.PAIRS
    K = len(kinds)
    sharp = tuple(r["sharp"])
    sh = np.array([shape for shape, _ in kinds])
    value = lambda name, group="not hidden": np.array([row[group]["uK"] if row[group]["uK"] is not None else np.inf for row in T[name]])
    places = lambda name, group: np.array([row[group]["places"] for row in T[name]])
    mark = np.array([value(mark_of(shape))[k] for k, (shape, _) in enumerate(kinds)])
    f_fine, f_low = np.array(r["floors_uK"]["fine"]), np.array(r["floors_uK"]["low"])
    label = lambda bad: [f"{s} {rad}" for (s, rad), b in zip(kinds, bad) if b]

    def judged(values, where, low=None, high=None):
        v = values[where]
        bad = np.zeros(K, dtype=bool)
        bad[where] = np.isnan(v) | ((v < low) if low is not None else False) | ((v > high) if high is not None else False)
        finite = v[np.isfinite(v)]
        return {"held": None if low is None and high is None else bool(not bad.any()), "kinds": int(where.sum()),
                "least": float(finite.min()) if finite.size else None, "most": float(v.max()) if v.size and np.all(np.isfinite(v)) else None,
                "outside": label(bad)}

    with np.errstate(invalid="ignore", divide="ignore"):
        against_floor = value("oracle fine", "clear fine") / f_fine / harness.TWO_SIDED_1_IN_20
        p1 = judged(against_floor, places("oracle fine", "clear fine") >= CLEAR_PLACES, high=BARS["P1"])
        gain = value("bank of six") / value("bank of five, low")
        p2 = {shape: judged(gain, sh == shape, high=BARS[f"P2_{shape}"]) for shape in sharp}
        p3 = judged(gain, ~np.isin(sh, sharp), high=BARS["P3"])
        # P4, the control: over clear patterns, this map's bank of five at low against stage 3's registered bank, both in
        # floors; for each shape, the median over the radii that have enough clear places in both runs.
        stage3 = json.loads((ROOT / "docs" / "data" / "stage3" / "run1" / "result.json").read_text())["table"]["the bank"]
        was = np.array([row["clear"]["floors"] if row["clear"]["floors"] is not None else np.nan for row in stage3])
        enough = (places("bank of five, low", "clear") >= CLEAR_PLACES) & (np.array([row["clear"]["places"] for row in stage3]) >= CLEAR_PLACES)
        control = value("bank of five, low", "clear") / f_low / was
        medians = {shape: float(np.median(control[enough & (sh == shape)])) if (enough & (sh == shape)).any() else None for shape in shapes.SHAPES}
        inside = [v is not None and BARS["P4"][0] <= v <= BARS["P4"][1] for v in medians.values()]
        p4 = {"held": bool(all(inside)), "median_by_shape": medians, "kinds": int(enough.sum()),
              "least": float(np.nanmin(control[enough])) if enough.any() else None, "most": float(np.nanmax(control[enough])) if enough.any() else None,
              "outside": [shape for shape, ok in zip(medians, inside) if not ok]}
        p5 = judged(value("bank of six") / mark, np.ones(K, dtype=bool), high=BARS["P5"])
    n_c, n_b = r["false_alarms"]["of"], r["skies"]["B"][1] - r["skies"]["B"][0] + 1
    scatter = np.sqrt(harness.FALSE_ALARMS * (1 - harness.FALSE_ALARMS) * (n_c + n_c ** 2 / n_b))
    band = [int(np.ceil(harness.FALSE_ALARMS * n_c - Z99 * scatter)), int(np.floor(harness.FALSE_ALARMS * n_c + Z99 * scatter))]
    alarms = {name: r["false_alarms"]["skies_reaching_a_threshold"][name] for name in FALSE_ALARMS_JUDGED}
    outside = [name for name, count in alarms.items() if not band[0] <= count <= band[1]]
    checks = r["checks"]
    p7 = all(v["not_found_just_under"] == v["pairs"] and v["found_just_over"] == v["pairs"] for v in checks.values())
    held = lambda *parts: None if any(x["held"] is None for x in parts) else all(x["held"] for x in parts)
    predictions = {
        "P1": p1,
        "P2": {"held": held(*p2.values()), **p2},
        "P3": p3,
        "P4": p4,
        "P5": p5,
        "P6": {"held": len(outside) <= 1 and "bank of six" not in outside, "skies_reaching_a_threshold": alarms, "of": n_c, "band": band,
               "outside": outside},
        "P7": {"held": bool(p7), **checks},
    }
    forward = {"the fine setting stands": p1["held"],
               "the bank of six goes forward": held(p2[sharp[0]], p2[sharp[1]], p3) if len(sharp) == 2 else None,
               "the finer map not cut serves the filters that read to 256": p4["held"],
               "the harness's own checks hold": predictions["P6"]["held"] and predictions["P7"]["held"]}
    out = {"registered": r["registered"], "of": tag, "bars": BARS, "predictions": predictions, "what goes forward": forward}
    (base / "predictions.json").write_text(json.dumps(out, indent=1) + "\n")
    for key, v in predictions.items():
        print(key, {True: "held", False: "NOT HELD", None: "no bar set"}[v["held"]],
              json.dumps({k: x for k, x in v.items() if k != "held"})[:700])
    print("what goes forward:", json.dumps(forward))


# ---------------------------------------------------------------- reading a result

def report(tag="look1"):
    r = json.loads(((LOCAL if tag in ("smoke", "blocks") else OUT) / tag / "result.json").read_text())
    T, radii, kinds = r["table"], list(shapes.RADII), harness.PAIRS
    sharp = np.array([shape in r["sharp"] for shape, _ in kinds])
    value = lambda name, group="not hidden": np.array([row[group]["uK"] if row[group]["uK"] is not None else np.inf for row in T[name]])
    mark = lambda fine=True, group="not hidden": np.array([value(mark_of(shape, fine), group)[k] for k, (shape, _) in enumerate(kinds)])
    grid = lambda v: np.asarray(v, dtype=float).reshape(len(shapes.SHAPES), len(radii))
    f_fine, f_low = np.array(r["floors_uK"]["fine"]), np.array(r["floors_uK"]["low"])

    def show(title, v, fmt="%6.2f", only=None):
        print("\n" + title)
        print("  %-8s" % "" + " ".join("%6d" % x for x in radii))
        for shape, row in zip(shapes.SHAPES, grid(v)):
            if only is None or shape in only:
                print("  %-8s" % shape + " ".join(("     -" if not np.isfinite(x) else fmt % x) for x in row))

    print(r["what"], "| settings", r["settings"], "| skies", r["skies"], "| places", r["places"], "| processes", r["workers"],
          "| seconds", r["seconds"])
    with np.errstate(invalid="ignore", divide="ignore"):
        show("the oracle at the fine setting, over patterns clear there, in floors of that setting over 1.96",
             value("oracle fine", "clear fine") / f_fine / harness.TWO_SIDED_1_IN_20)
        show("the oracle: fine over low, in µK (the gain from reading further up)", value("oracle fine") / value("oracle low"))
        show("the floor's own ratio for it", f_fine / f_low)
        show("the mark over the oracle, fine (what searching costs at this fineness)", mark(True) / value("oracle fine"), only=r["sharp"])
        show("the mark over the oracle, low", mark(False) / value("oracle low"))
        show("the mark: fine over low, in µK", mark(True) / mark(False), only=r["sharp"])
        show("THE BANK OF SIX, µK", value("bank of six"), "%6.0f")
        show("the bank of six over the bank of five at low (under 1: what fine detail gains; over 1: its price)",
             value("bank of six") / value("bank of five, low"))
        show("the bank of six over the bank of five with a fine disk (what a filter for the 0.25 degree blur adds)",
             value("bank of six") / value("bank of five, fine disk"))
        show("the bank of six over the mark", value("bank of six") / mark(True))
        show("the bank of five at low over the mark at low", value("bank of five, low") / mark(False))
        show("the edge finder, fine, over the mark", value("M5 fine") / mark(True), only=("disk", "edge025", "edge1"))
        show("the edge finder, low, over the mark at low", value("M5 low") / mark(False), only=("disk", "edge025", "edge1"))
        for name in (f"M4 {shape} fine" for shape in r["sharp"]):
            show(f"{name} over the mark (what the wrong shape costs)", value(name) / mark(True), only=("disk", "edge025", "edge1"))
        show("how much of the oracle's answer the best pixel keeps, fine", [np.nan if x is None else x for x in r["best_pixel_keeps"]["fine"]], "%6.3f",
             only=r["sharp"])
        show("the same at low", [np.nan if x is None else x for x in r["best_pixel_keeps"]["low"]], "%6.3f")
    stage3 = ROOT / "docs" / "data" / "stage3" / "run1" / "result.json"
    if stage3.exists():
        s3 = json.loads(stage3.read_text())["table"]
        was = lambda name: np.array([row["not hidden"]["floors"] if row["not hidden"]["floors"] is not None else np.inf for row in s3[name]])
        with np.errstate(invalid="ignore", divide="ignore"):
            show("the control: the oracle at low over stage 3's registered oracle, both in floors", value("oracle low") / f_low / was("oracle"))
            show("the control: the mark at low over stage 3's", mark(False) / f_low / np.array([was(f"M4 {shape}")[k] for k, (shape, _) in enumerate(kinds)]))
            show("the control: the bank of five at low over stage 3's bank", value("bank of five, low") / f_low / was("the bank"))
            show("the control: the edge finder at low over stage 3's", value("M5 low") / f_low / was("M5 edge finder"))
    print("\nthresholds shared out by radius (each radius's own 1-in-20 level times 'raised by'):")
    print("  %-22s raised by  " % "" + " ".join("%5d" % x for x in radii))
    for name in r["methods"]:
        print("  %-22s %5.3f      " % (name, r["threshold"]["raised_by"][name]) + " ".join("  inf" if x is None else "%5.2f" % x for x in r["threshold"]["by_radius"][name]))
    for bank, members in r["threshold"]["bank"].items():
        print("  %s is raised by %.3f; its filters' thresholds:" % (bank, r["threshold"]["raised_by"][bank]))
        for m, v in members.items():
            print("  %-22s            " % m + " ".join("  inf" if x is None else "%5.2f" % x for x in v))
    print("\nskies of the planting set reaching a threshold, of %d:" % r["false_alarms"]["of"], r["false_alarms"]["skies_reaching_a_threshold"])
    print("checks by planting for real:", json.dumps(r.get("checks")))
    print("\nnever found (percent of pairs, patterns not hidden), where over 0.5%:")
    for name in [*r["banks"], *r["methods"]]:
        bad = [(row["shape"], row["radius"], 100 * (1 - row["ever_found"])) for row in T[name] if row.get("ever_found") is not None and row["ever_found"] < 0.995]
        if bad:
            print("  %-24s %2d kinds: " % (name, len(bad)) + ", ".join("%s %d %.0f%%" % x for x in bad[:8]) + (" ..." if len(bad) > 8 else ""))
    print("\nplaces not hidden:", {s: [row["not hidden"]["places"] for row in T["oracle low"] if row["shape"] == s] for s in ("disk", "ramp", "bump")})


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "inputs" and len(sys.argv) == 3:
        cmd_inputs(sys.argv[2])
    elif command in STUDY:
        setting(command)
    elif command in SIZES:
        evaluate(command)
    elif command == "judge":
        judge(*sys.argv[2:3])
    elif command == "report":
        tag = sys.argv[2] if len(sys.argv) > 2 else "look1"
        (report_setting if tag.startswith("setting") else report)(tag)
    else:
        sys.exit(__doc__)
