"""Stage 3: which method goes forward, and does agreement find more? (docs/prereg/stage3.md)

    python -W error::RuntimeWarning -m experiments.stage3 smoke      a few minutes of everything, to prove the plumbing
    python -W error::RuntimeWarning -m experiments.stage3 blocks     the same over several blocks, to compare numbers of processes
    python -W error::RuntimeWarning -m experiments.stage3 pilot      the whole run in small, on building seeds
    python -W error::RuntimeWarning -m experiments.stage3 run        the registered run
    python -W error::RuntimeWarning -m experiments.stage3 report [pilot|run1]

`pilot` and `run` are the same code at two sizes. `run` must be made from a clean tree and is made once. The real
sky is not read. Summaries go to `docs/data/stage3/`; the bulky arrays stay on the local disk under
`data/derived/working/stage3/`.

CMB_WORKERS=n shares the work among n processes. The skies are worked through in blocks of 50 in seed order and
the blocks' results joined in block order, so the result is the same to the last bit whatever n is.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import multiprocessing
import os
import sys
import time
from pathlib import Path

import numpy as np
import healpy as hp

from cmb_analysis import floor, harness, manifest, methods, rng, shapes, skies

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "data" / "derived" / "working" / "stage3"
OUT = ROOT / "docs" / "data" / "stage3"

SETTING = harness.LOW
SIZES = {
    "smoke": {"A": (1, 20), "B": (1_001, 1_040), "C": (2_001, 2_010), "places_seed": 21, "places": 4,
              "checks_seed": 22, "checks": 3, "out": "smoke"},
    # the smoke at a size that spans several blocks of each set: run it with one process and with several, and compare
    "blocks": {"A": (1, 110), "B": (1_001, 1_110), "C": (2_001, 2_060), "places_seed": 21, "places": 5,
               "checks_seed": 22, "checks": 3, "out": "blocks"},
    "pilot": {"A": (1, 500), "B": (1_001, 1_500), "C": (2_001, 2_250), "places_seed": 21, "places": 40,
              "checks_seed": 22, "checks": 20, "out": "pilot"},
    "run": {"A": (60_001, 62_000), "B": (62_001, 64_000), "C": (64_001, 65_000), "places_seed": 65_001, "places": 150,
            "checks_seed": 65_002, "checks": 100, "out": "run1"},
}
BLOCK = 50                                           # skies in a block of work
PLACES_IN_A_BLOCK = 2
MATCHED = {f"M4 {shape}": shape for shape in shapes.SHAPES}                       # the mark: one filter for each shape
SIMPLE = ("M0 disk average", "M1 ring contrast", "M2 Mexican hat", "M5 edge finder")
BANDED = ("edge1", "bump")
BAND_NAMES = ("coarse", "medium", "fine")
BANK = "the bank"
BANK_OF = ("M4 disk", "M4 edge1", "M4 edge3", "M4 ramp", "M4 bump")
EITHER = {BANK: BANK_OF, "M2 or M5": ("M2 Mexican hat", "M5 edge finder"), "M4 edge1 or ramp": ("M4 edge1", "M4 ramp")}
BANDS = {f"three bands, {shape}": tuple(f"M4 {shape} {band}" for band in BAND_NAMES) for shape in BANDED}
PAIRS_OF = {"M1 and M5": ("M1 ring contrast", "M5 edge finder"), "M2 and M5": ("M2 Mexican hat", "M5 edge finder"),
            "M0 and M2": ("M0 disk average", "M2 Mexican hat")}
TOGETHER = {**BANDS, **PAIRS_OF}
ONE = " | one threshold"                             # the name's ending for a method scored under one threshold
ALIKE = (("M5 edge finder", "M4 edge1"), ("M2 Mexican hat", "M4 bump"), ("M1 ring contrast", "M2 Mexican hat"),
         ("M0 disk average", "M2 Mexican hat"), ("M2 Mexican hat", "M5 edge finder"), ("M0 disk average", "M5 edge finder"),
         ("M4 edge1", "M4 bump"))
CHECKED = (BANK, "three bands, edge1", "M2 and M5")  # the rules checked by planting for real
CHECK_AT = (0.995, 1.005)
CLEAR, NOT_HIDDEN = 0.95, 0.70
BLOCKS = 10
Z99 = 2.5758293035489004
EDGED, SMOOTH = ("disk", "edge025", "edge1", "edge3"), ("ramp", "bump")
# The bars of docs/prereg/stage3.md §7.
BARS = {"P1": 1.13, "P2a": (2.31, 3.05), "P2b_smooth": 0.86, "P2b_edged": 1.13, "P3a": 1.13, "P3b": 1.16, "P4a": 1.00,
        "P4b": 0.95, "P5_edged": 0.74, "P5_smooth": 1.07}
FALSE_ALARMS_JUDGED = (BANK, *MATCHED, "M5 edge finder", "M2 Mexican hat", "M1 ring contrast", "M0 disk average")

W = {}                                               # what a worker process needs, set before the processes start


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def build_methods(S):
    out = {"M0 disk average": methods.disk_average(S), "M1 ring contrast": methods.ring_contrast(S),
           "M2 Mexican hat": methods.mexican_hat(S), "M5 edge finder": methods.edge_finder(S)}
    out.update({name: methods.matched(shape, S) for name, shape in MATCHED.items()})
    out.update({f"M4 {shape} {band}": methods.matched_band(shape, b, S) for shape in BANDED for b, band in enumerate(BAND_NAMES)})
    return out


# ---------------------------------------------------------------- work in blocks, in any number of processes

def _call(args):
    function, block = args
    return globals()[function](block)


def in_blocks(function, items, size, workers):
    """Run the named function over consecutive blocks of `items`, and give the results in block order."""
    blocks = [(function, items[i:i + size]) for i in range(0, len(items), size)]
    if workers <= 1:
        for b in blocks:
            yield _call(b)
        return
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        yield from pool.imap(_call, blocks, chunksize=1)


def waves(seed):
    return harness.map_waves(skies.empty_sky(seed), W["S"])


def scores(alm):
    """Every method's standard scores for a map with these waves; cells a method does not search read zero."""
    return {name: np.where(W["searched"][name], W["M"][name].maps(alm) / W["sigma"][name], 0.0) for name in W["names"]}


def block_a(seeds):
    """The sums of squares of every method's output over a block of empty skies."""
    names, M, oracle = W["names"], W["M"], W["oracle"]
    total = np.zeros((len(names), len(shapes.RADII), hp.nside2npix(W["S"].grid)))
    total_o = 0.0
    for seed in seeds:
        alm = waves(seed)
        total_o = total_o + oracle.scores(alm) ** 2
        for i, name in enumerate(names):
            total[i] += M[name].maps(alm) ** 2
    return total_o, total


def block_b(seeds):
    """For a block of empty skies: the highest score of every method and every agreement rule at each radius, and
    the sums that say how alike two methods' scores are."""
    names, searched = W["names"], W["searched"]
    tops = np.empty((len(seeds), len(names), len(shapes.RADII)))
    tops_together = np.empty((len(seeds), len(TOGETHER), len(shapes.RADII)))
    alike = np.zeros((len(ALIKE), len(shapes.RADII)))
    for n, seed in enumerate(seeds):
        z = scores(waves(seed))
        tops[n] = [np.abs(z[name]).max(axis=1) for name in names]
        tops_together[n] = [np.abs(harness.agree([z[m] for m in members])).max(axis=1) for members in TOGETHER.values()]
        for i, (a, b) in enumerate(ALIKE):
            both = searched[a] & searched[b]
            alike[i] += np.where(both, z[a] * z[b], 0.0).sum(axis=1) / np.maximum(both.sum(axis=1), 1)
    return tops, tops_together, alike


def block_patterns(places):
    """What every pattern at a block of places does to every method: the oracle's answer to it, and for each method
    the cells where a candidate would count with the pattern's push on the score there."""
    names, M, S = W["names"], W["M"], W["S"]
    answer = np.zeros((len(places), len(harness.PAIRS)))
    planted = {name: harness.Planted() for name in names}
    for row, j in enumerate(places):
        for k, (shape, radius) in enumerate(harness.PAIRS):
            alm = harness.map_waves(harness.pattern_map(shape, radius, W["vec"][j], S.source, False), S)
            answer[row, k] = W["oracle"].response(alm, j, k)
            for name in names:
                planted[name].add(M[name], alm, W["vec"][j], W["size_of"][k], W["sigma"][name], W["searched"][name], keep_all=True)
    out = {}
    for name in names:
        p = planted[name].close()
        out[name] = (p.size.astype(np.int16), p.pix.astype(np.int32), p.gain.astype(np.float32), p.ok, p.count)
    return answer, out


def block_c(seeds):
    """For a block of empty skies: the strength at which every pattern is first found by every method and rule, and
    how far each method's highest score came to its thresholds."""
    names, planted, level, signs = W["names"], W["planted"], W["level"], W["signs"]
    entries = W["entries"]
    need = np.empty((len(entries), len(seeds), planted[names[0]].count.size), dtype=np.float32)
    reach = np.empty((len(seeds), len(FALSE_ALARMS_JUDGED)))
    where = {name: i for i, name in enumerate(entries)}

    def cells(name, got, threshold, ok=None):
        p = planted[name]
        lv = np.asarray(threshold, dtype=np.float64)
        lv = lv[p.size] if lv.ndim else lv
        return np.where(p.ok if ok is None else ok, harness.strength_to_find(lv, signs[name], got[name], p.gain), np.inf)

    with np.errstate(over="ignore"):
        for n, seed in enumerate(seeds):
            alm = waves(seed)
            z = scores(alm)
            got = {name: z[name][planted[name].size, planted[name].pix] for name in names}
            for name in [*SIMPLE, *MATCHED]:
                need[where[name], n] = planted[name].least(cells(name, got, level["by radius"][name]))
            for name in MATCHED:
                need[where[name + ONE], n] = planted[name].least(cells(name, got, level["one"][name]))
            for rule, members in EITHER.items():
                need[where[rule], n] = np.minimum.reduce([planted[m].least(cells(m, got, level["either"][rule][m])) for m in members])
            need[where[BANK + ONE], n] = np.minimum.reduce([planted[m].least(cells(m, got, level["bank one"])) for m in BANK_OF])
            for rule, members in TOGETHER.items():
                joined = np.maximum.reduce([cells(m, got, level["together"][rule], ok=W["shared"][rule]) for m in members])
                need[where[rule], n] = planted[members[0]].least(joined)
            zo = W["oracle"].scores(alm) / W["sig_o"]
            need[where["oracle"], n] = harness.strength_to_find(harness.TWO_SIDED_1_IN_20, W["sign"][:, None], zo, W["answer"] / W["sig_o"]).ravel()
            tops = {name: np.abs(z[name]).max(axis=1) for name in names}
            for i, name in enumerate(FALSE_ALARMS_JUDGED):
                if name == BANK:
                    reach[n, i] = max(float(np.max(tops[m] / level["either"][BANK][m])) for m in BANK_OF)
                else:
                    reach[n, i] = float(np.max(tops[name] / level["by radius"][name]))
    return need, reach


# ---------------------------------------------------------------- thresholds

def reached_by(values, beyond):
    """The level that `beyond` of the values reach."""
    return float(np.sort(values)[::-1][beyond - 1])


def shared_out(tops, beyond):
    """Thresholds shared out by radius for one method, or for several under one factor. `tops` is the highest score
    at each radius on each empty sky: (skies, radii), or (skies, members, radii). Each radius's own level is the
    one that `beyond` skies reach there; all are raised by one factor so that `beyond` skies reach any of them."""
    own = np.apply_along_axis(reached_by, 0, tops, beyond)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(own > 0, tops / own, 0.0)
    raised = reached_by(ratio.reshape(len(tops), -1).max(axis=1), beyond)
    return own, raised, np.where(own > 0, raised * own, np.inf)


def half_found(need, f1):
    """Half-found strength in floors of strengths-to-find (skies, places), and its spread over ten blocks of skies."""
    if need.shape[1] == 0:
        return None, None
    value = float(np.median(need) / f1)
    if not np.isfinite(value):
        return None, None
    blocks = np.array([np.median(b) / f1 for b in np.array_split(need, BLOCKS, axis=0)])
    return value, (float(blocks.std(ddof=1) / np.sqrt(BLOCKS)) if np.all(np.isfinite(blocks)) else None)


# ---------------------------------------------------------------- the run

def evaluate(tag):
    cfg = SIZES[tag]
    workers = int(os.environ.get("CMB_WORKERS", "1"))
    started = time.time()
    state = manifest.tree_state()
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
    S = SETTING
    timing = {}
    radii = len(shapes.RADII)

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
    M = build_methods(S)
    names = list(M)
    kinds = len(harness.PAIRS)
    f1 = np.array([floor.one_sigma(shape, radius, S.source, S.top) for shape, radius in harness.PAIRS])
    size_of = np.array([harness.pattern_size(shape, radius) for shape, radius in harness.PAIRS])
    W.update(S=S, M=M, names=names, vec=vec, sign=sign, size_of=size_of, oracle=harness.Oracle(S, vec),
             searched={name: harness.searched_by(M[name]) for name in names})
    say(f"{len(names)} filters' worth of methods, {len(EITHER) + len(TOGETHER)} rules, {P} places, {kinds} kinds, {workers} process(es)")

    # ---- A: the spread of every method's output on empty skies
    def phase_a():
        total, total_o, done = 0.0, 0.0, 0
        for part_o, part in in_blocks("block_a", seeds("A"), BLOCK, workers):
            total_o, total, done = total_o + part_o, total + part, done + BLOCK
            if done % 250 == 0:
                say(f"A: {min(done, len(seeds('A'))):,} of {len(seeds('A')):,} skies")
        count = len(seeds("A"))
        return {"sig_o": np.sqrt(total_o / count), "sig": np.sqrt(total / count).astype(np.float32)}

    a = saved("A", phase_a)
    W.update(sig_o=a["sig_o"], sigma={name: np.where(W["searched"][name], a["sig"][i].astype(np.float64), 1.0) for i, name in enumerate(names)})

    # ---- B: thresholds, and how alike the methods' scores are on empty skies
    def phase_b():
        parts, done = [], 0
        for part in in_blocks("block_b", seeds("B"), BLOCK, workers):
            parts.append(part)
            done += BLOCK
            if done % 250 == 0:
                say(f"B: {min(done, len(seeds('B'))):,} of {len(seeds('B')):,} skies")
        alike = 0.0
        for part in parts:
            alike = alike + part[2]
        return {"tops": np.concatenate([p[0] for p in parts]), "tops_together": np.concatenate([p[1] for p in parts]),
                "alike": alike / len(seeds("B"))}

    b = saved("B", phase_b)
    tops = b["tops"]                                                           # (skies, methods, radii)
    beyond = max(1, int(round(harness.FALSE_ALARMS * len(tops))))
    index = {name: i for i, name in enumerate(names)}
    level = {"by radius": {}, "one": {}, "either": {}, "together": {}}
    raised, own = {}, {}
    for name, i in index.items():
        own[name], raised[name], level["by radius"][name] = shared_out(tops[:, i], beyond)
        level["one"][name] = reached_by(tops[:, i].max(axis=1), beyond)
    for rule, members in EITHER.items():
        _, raised[rule], thresholds = shared_out(tops[:, [index[m] for m in members]], beyond)
        level["either"][rule] = {m: thresholds[i] for i, m in enumerate(members)}
    level["bank one"] = reached_by(tops[:, [index[m] for m in BANK_OF]].max(axis=(1, 2)), beyond)
    for i, rule in enumerate(TOGETHER):
        own[rule], raised[rule], level["together"][rule] = shared_out(b["tops_together"][:, i], beyond)
    say("raised by:", "  ".join(f"{k} {v:.3f}" for k, v in raised.items()))

    # ---- the patterns: what each does to each method
    def phase_patterns():
        answers, parts, done = [], {name: [] for name in names}, 0
        for answer, part in in_blocks("block_patterns", list(range(P)), PLACES_IN_A_BLOCK, workers):
            answers.append(answer)
            for name in names:
                parts[name].append(part[name])
            done += PLACES_IN_A_BLOCK
            if done % 10 == 0:
                say(f"patterns: {min(done, P)} of {P} places")
        arrays = {"answer": np.concatenate(answers)}
        for name in names:
            for field, slot in (("size", 0), ("pix", 1), ("gain", 2), ("ok", 3), ("count", 4)):
                arrays[f"{field} {name}"] = np.concatenate([p[slot] for p in parts[name]])
        return arrays

    pat = saved("patterns", phase_patterns)
    answer = pat["answer"]
    planted = {name: harness.Planted.from_arrays(pat[f"size {name}"], pat[f"pix {name}"], pat[f"gain {name}"],
                                                 np.zeros(1, dtype=np.float32), pat[f"count {name}"], ok=pat[f"ok {name}"]) for name in names}
    signs_flat = np.repeat(sign, kinds)
    # Methods whose filters report the same sizes have the same cells: let them share the arrays, and the signs.
    first, signs_at = {}, {}
    for name in names:
        key = tuple(M[name].sizes)
        if key in first:
            base = planted[first[key]]
            assert np.array_equal(planted[name].size, base.size) and np.array_equal(planted[name].pix, base.pix)
            planted[name].size, planted[name].pix, planted[name].owner = base.size, base.pix, base.owner
        else:
            first[key] = name
            signs_at[key] = signs_flat[planted[name].owner].astype(np.float32)
    shared = {rule: np.logical_and.reduce([planted[m].ok for m in members]) for rule, members in TOGETHER.items()}
    entries = [*SIMPLE, *MATCHED, *[m + ONE for m in MATCHED], *EITHER, BANK + ONE, *TOGETHER, "oracle"]
    W.update(planted=planted, level=level, answer=answer, shared=shared, entries=entries,
             signs={name: signs_at[tuple(M[name].sizes)] for name in names})

    # ---- C: planting, and the false alarms
    def phase_c():
        needs, reaches, done = [], [], 0
        for need, reach in in_blocks("block_c", seeds("C"), BLOCK, workers):
            needs.append(need)
            reaches.append(reach)
            done += BLOCK
            if done % 100 == 0:
                say(f"C: {min(done, len(seeds('C'))):,} of {len(seeds('C')):,} skies")
        return {"need": np.concatenate(needs, axis=1), "reach": np.concatenate(reaches)}

    c = saved("C", phase_c)
    n_c = c["need"].shape[1]
    need = {name: c["need"][i].astype(np.float64).reshape(n_c, P, kinds) for i, name in enumerate(entries)}

    # ---- checks by planting for real
    def found_by(rule, alm, j, k, the_sign):
        """Does this rule find pattern k at place j in a map with these waves? Worked out from the start."""
        size = size_of[k]
        if rule == BANK:
            for m in BANK_OF:
                which, pix = harness.match_cells(S.grid, vec[j], size, M[m].sizes)
                for s in np.unique(which):
                    here = pix[which == s]
                    here = here[W["searched"][m][s, here]]
                    if np.any(the_sign * M[m].one(alm, s)[here] / W["sigma"][m][s, here] >= level["either"][BANK][m][s]):
                        return True
            return False
        members = TOGETHER[rule]
        which, pix = harness.match_cells(S.grid, vec[j], size, M[members[0]].sizes)
        for s in np.unique(which):
            here = pix[which == s]
            here = here[np.logical_and.reduce([W["searched"][m][s, here] for m in members])]
            together = np.logical_and.reduce([the_sign * M[m].one(alm, s)[here] / W["sigma"][m][s, here] >= level["together"][rule][s] for m in members])
            if np.any(together):
                return True
        return False

    def phase_checks():
        gen = rng.stream(cfg["checks_seed"], "checks")
        rows = []
        for r, rule in enumerate(CHECKED):
            ok = np.flatnonzero((need[rule] > 0) & np.isfinite(need[rule]))
            for flat in np.sort(gen.choice(ok, size=cfg["checks"], replace=False)):
                e, j, k = np.unravel_index(flat, need[rule].shape)
                shape, radius = harness.PAIRS[k]
                whole = skies.whole_sky(cfg["C"][0] + int(e), "base")
                drawn = harness.draw(shape, radius, vec[j], S.source)
                found = [found_by(rule, harness.map_waves(harness.mask_like_a_sky(whole + sign[j] * factor * need[rule][e, j, k] * drawn), S),
                                  j, k, sign[j]) for factor in CHECK_AT]
                rows.append([r, int(e), int(j), int(k), float(need[rule][e, j, k]), int(found[0]), int(found[1])])
            say(f"checks: {rule} done")
        return {"rows": np.array(rows)}

    checks = saved("checks", phase_checks)["rows"]
    checks_summary = {rule: {"pairs": int(np.sum(checks[:, 0] == r)),
                             "not_found_just_under": int(np.sum((checks[:, 0] == r) & (checks[:, 5] == 0))),
                             "found_just_over": int(np.sum((checks[:, 0] == r) & (checks[:, 6] == 1)))}
                      for r, rule in enumerate(CHECKED)}

    # ---- the numbers
    table = {name: [] for name in entries}
    for k, (shape, radius) in enumerate(harness.PAIRS):
        groups = {"not hidden": answer[:, k] >= NOT_HIDDEN, "clear": answer[:, k] >= CLEAR}
        for name in entries:
            row = {"shape": shape, "radius": radius}
            for group, sel in groups.items():
                value, error = half_found(need[name][:, sel, k], f1[k])
                row[group] = {"places": int(sel.sum()), "floors": value, "give_or_take": error}
            sel = groups["not hidden"]
            if sel.any():
                row["ever_found"] = float(np.isfinite(need[name][:, sel, k]).mean())
            table[name].append(row)

    def strength(name):
        return np.array([row["not hidden"]["floors"] if row["not hidden"]["floors"] is not None else np.inf for row in table[name]])

    kind_of = harness.PAIRS
    mark = np.array([strength(f"M4 {shape}")[k] for k, (shape, _) in enumerate(kind_of)])
    bank, oracle_h, m0 = strength(BANK), strength("oracle"), strength("M0 disk average")
    is_edged = np.array([shape in EDGED for shape, _ in kind_of])
    which = lambda test: np.array([test(shape, radius) for shape, radius in kind_of])
    label = lambda mask: [f"{s} {r}" for (s, r), bad in zip(kind_of, mask) if bad]

    def judged(values, where, low=None, high=None):
        v = values[where]
        bad = np.zeros(len(values), dtype=bool)
        bad[where] = ~np.isfinite(v) if high is None and low is None else ((v < low) if low is not None else False) | ((v > high) if high is not None else False) | np.isnan(v)
        finite = v[np.isfinite(v)]
        return {"held": not bad.any(), "kinds": int(where.sum()), "least": float(finite.min()) if finite.size else None,
                "most": float(v.max()) if np.all(np.isfinite(v)) else None, "outside": label(bad)}

    with np.errstate(invalid="ignore", divide="ignore"):
        p1 = judged(bank / mark, np.ones(kinds, dtype=bool), high=BARS["P1"])
        p2a = judged(mark / oracle_h, is_edged, low=BARS["P2a"][0], high=BARS["P2a"][1])
        over_one = bank / strength(BANK + ONE)
        p2b_smooth = judged(over_one, which(lambda s, r: s in SMOOTH and r >= 45), high=BARS["P2b_smooth"])
        p2b_edged = judged(over_one, is_edged, high=BARS["P2b_edged"])
        p3a = judged(strength("M5 edge finder") / mark, which(lambda s, r: s in ("disk", "edge025", "edge1")), high=BARS["P3a"])
        p3b = judged(strength("M2 Mexican hat") / mark, which(lambda s, r: s == "bump"), high=BARS["P3b"])
        p4a_edge = judged(strength("three bands, edge1") / mark, which(lambda s, r: s == "edge1"), low=BARS["P4a"])
        p4a_bump = judged(strength("three bands, bump") / mark, which(lambda s, r: s == "bump" and r <= 60), low=BARS["P4a"])
        best_pair = np.minimum.reduce([strength(rule) for rule in PAIRS_OF])
        p4b = judged(best_pair / bank, np.ones(kinds, dtype=bool), low=BARS["P4b"])
        p5_edged = judged(bank / m0, is_edged, high=BARS["P5_edged"])
        p5_smooth = judged(bank / m0, ~is_edged, high=BARS["P5_smooth"])

    scatter = np.sqrt(harness.FALSE_ALARMS * (1 - harness.FALSE_ALARMS) * (n_c + n_c ** 2 / len(tops)))
    band = [int(np.ceil(harness.FALSE_ALARMS * n_c - Z99 * scatter)), int(np.floor(harness.FALSE_ALARMS * n_c + Z99 * scatter))]
    alarms = {name: int(np.sum(c["reach"][:, i] >= 1.0)) for i, name in enumerate(FALSE_ALARMS_JUDGED)}
    outside = [name for name, count in alarms.items() if not band[0] <= count <= band[1]]
    p7 = all(v["not_found_just_under"] == v["pairs"] and v["found_just_over"] == v["pairs"] for v in checks_summary.values())
    predictions = {
        "P1": p1,
        "P2": {"held": p2a["held"] and p2b_smooth["held"] and p2b_edged["held"], "a": p2a, "b_smooth": p2b_smooth, "b_edged": p2b_edged},
        "P3": {"held": p3a["held"] and p3b["held"], "a": p3a, "b": p3b},
        "P4": {"held": p4a_edge["held"] and p4a_bump["held"] and p4b["held"], "a_edge1": p4a_edge, "a_bump": p4a_bump, "b": p4b},
        "P5": {"held": p5_edged["held"] and p5_smooth["held"], "edged": p5_edged, "smooth": p5_smooth},
        "P6": {"held": len(outside) <= 1 and BANK not in outside, "skies_reaching_a_threshold": alarms, "of": n_c, "band": band, "outside": outside},
        "P7": {"held": bool(p7), **checks_summary},
    }
    goes_forward = {"the bank goes forward": p1["held"], "agreement stays out of detection": predictions["P4"]["held"],
                    "the harness's own checks hold": predictions["P6"]["held"] and predictions["P7"]["held"]}

    timing["whole"] = round(time.time() - started, 1)
    result = {"registered": tag == "run", "predictions": predictions, "what goes forward": goes_forward, "bars": BARS,
              "setting": S._asdict(), "skies": {k: list(cfg[k]) for k in "ABC"}, "places": P, "workers": workers,
              "methods": names, "rules": {"either": {k: list(v) for k, v in EITHER.items()}, "together": {k: list(v) for k, v in TOGETHER.items()}},
              "skies_beyond_a_level": beyond,
              "threshold": {"by_radius": {k: [None if not np.isfinite(x) else float(x) for x in v] for k, v in level["by radius"].items()},
                            "one": level["one"], "bank_one": level["bank one"], "raised_by": raised,
                            "either": {rule: {m: [None if not np.isfinite(x) else float(x) for x in v] for m, v in members.items()} for rule, members in level["either"].items()},
                            "together": {k: [None if not np.isfinite(x) else float(x) for x in v] for k, v in level["together"].items()}},
              "cells_searched": {name: [float(x.mean()) for x in W["searched"][name]] for name in names},
              "floors_uK": [float(x) for x in f1], "sizes_deg": [float(x) for x in size_of],
              "alike": {"pairs": [list(p) for p in ALIKE], "by_radius": b["alike"].tolist()}, "seconds": timing, "table": table}
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    np.savez_compressed(out / "places.npz", vec=vec, sign=sign, answer=answer, sig_o=W["sig_o"], tops=tops.astype(np.float32),
                        tops_together=b["tops_together"].astype(np.float32), reach=c["reach"], checks=checks,
                        **{f"median {name}": np.median(need[name], axis=0).astype(np.float32) for name in entries})
    manifest.write(out / "manifest.json", settings={"setting": S._asdict(), "sizes": {k: v for k, v in cfg.items() if k != "out"}, "bars": BARS,
                                                    "block": BLOCK, "workers": workers},
                   seeds={k: list(cfg[k]) for k in "ABC"} | {"places": cfg["places_seed"], "checks": cfg["checks_seed"]},
                   started=started, state=state, extra={"registered": tag == "run"})
    for key, v in predictions.items():
        say(key, "held" if v["held"] else "NOT HELD")
    say("P1", {k: p1[k] for k in ("least", "most", "outside")}, "| P4b", {k: p4b[k] for k in ("least", "most", "outside")})
    say("false alarms:", alarms, "band", band)
    say("checks:", json.dumps(checks_summary))
    say(("the registered run" if tag == "run" else f"the {tag} (it claims nothing)"), "is done in", f"{timing['whole'] / 60:.0f} minutes;",
        json.dumps(goes_forward))


# ---------------------------------------------------------------- reading a result

def report(tag="run1"):
    r = json.loads((OUT / tag / "result.json").read_text())
    T, radii, kinds = r["table"], list(shapes.RADII), harness.PAIRS
    floors = lambda name: np.array([row["not hidden"]["floors"] if row["not hidden"]["floors"] is not None else np.inf for row in T[name]])
    grid = lambda v: np.asarray(v, dtype=float).reshape(len(shapes.SHAPES), len(radii))

    def show(title, v, fmt="%6.2f"):
        print("\n" + title)
        print("  %-8s" % "" + " ".join("%6d" % x for x in radii))
        for shape, row in zip(shapes.SHAPES, grid(v)):
            print("  %-8s" % shape + " ".join(("   inf" if not np.isfinite(x) else fmt % x) for x in row))

    print("registered:", r["registered"], "| skies", r["skies"], "| places", r["places"], "| processes", r["workers"], "| seconds", r["seconds"])
    print("what goes forward:", r["what goes forward"])
    for key, v in r["predictions"].items():
        print(key, "held" if v["held"] else "NOT HELD", json.dumps({k: x for k, x in v.items() if k != "held"})[:900])
    print("\nthresholds shared out by radius (each radius's own 1-in-20 level times 'raised by'):")
    print("  %-22s raised by  " % "" + " ".join("%5d" % x for x in radii))
    for name in [*SIMPLE, *MATCHED]:
        print("  %-22s %5.3f      " % (name, r["threshold"]["raised_by"][name]) + " ".join("  inf" if x is None else "%5.2f" % x for x in r["threshold"]["by_radius"][name]))
    for rule in r["rules"]["together"]:
        print("  %-22s %5.3f      " % (rule, r["threshold"]["raised_by"][rule]) + " ".join("  inf" if x is None else "%5.2f" % x for x in r["threshold"]["together"][rule]))
    print("  the bank is raised by %.3f; its filters' thresholds:" % r["threshold"]["raised_by"][BANK])
    for m, v in r["threshold"]["either"][BANK].items():
        print("  %-22s            " % m + " ".join("  inf" if x is None else "%5.2f" % x for x in v))
    oracle, bank = floors("oracle"), floors(BANK)
    mark = np.array([floors(f"M4 {shape}")[k] for k, (shape, _) in enumerate(kinds)])
    f1 = np.array(r["floors_uK"])
    show("the oracle: half-found strength in floors", oracle)
    show("the mark (the matched filter for the right shape, searched): in floors", mark)
    show("the mark over the oracle: what searching costs", mark / oracle)
    show("THE BANK: half-found strength in floors", bank)
    show("the bank in µK", bank * f1, "%6.0f")
    show("the bank over the mark", bank / mark)
    show("the bank, shared out by radius over one threshold", bank / floors(BANK + ONE))
    for name in ("M5 edge finder", "M2 Mexican hat", "M1 ring contrast", "M0 disk average", "M2 or M5", "M4 edge1 or ramp"):
        show(f"{name} over the mark", floors(name) / mark)
    show("the bank over the plain disk average", bank / floors("M0 disk average"))
    for rule in r["rules"]["together"]:
        show(f"{rule} over the mark", floors(rule) / mark)
        show(f"{rule} over the bank", floors(rule) / bank)
    for name, shape in MATCHED.items():
        show(f"{name} over the mark (what the wrong shape costs)", floors(name) / mark)
    print("\nnever found (share of pairs, patterns not hidden), where over 0.5%:")
    for name in [BANK, *SIMPLE, *r["rules"]["together"]]:
        bad = [(row["shape"], row["radius"], 1 - row["ever_found"]) for row in T[name] if row.get("ever_found") is not None and row["ever_found"] < 0.995]
        if bad:
            print("  %-22s %2d kinds: " % (name, len(bad)) + ", ".join("%s %d %.0f%%" % x for x in bad[:8]) + (" ..." if len(bad) > 8 else ""))
    print("\nhow alike two methods' scores are at the same cell on empty skies, by radius:")
    for pair, row in zip(r["alike"]["pairs"], r["alike"]["by_radius"]):
        print("  %-34s" % (pair[0][:15] + " ~ " + pair[1][:15]) + " ".join("%6.2f" % x for x in row))
    print("\nplaces not hidden:", {s: [row["not hidden"]["places"] for row in T["oracle"] if row["shape"] == s] for s in ("disk", "ramp", "bump")})


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command in SIZES:
        evaluate(command)
    elif command == "report":
        report(*sys.argv[2:3])
    else:
        sys.exit(__doc__)
