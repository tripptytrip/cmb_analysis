"""Stage 2: the first look at the methods (docs/prereg/stage2-look.md). It claims nothing.

    python -W error::RuntimeWarning -m experiments.stage2 smoke      a few minutes of everything, to prove the plumbing
    python -W error::RuntimeWarning -m experiments.stage2 look       the look, on building seeds
    python -W error::RuntimeWarning -m experiments.stage2 report     the look's tables, from its saved summary

Every method and every agreement rule is put through the harness of stage 1: its threshold from one set of empty
skies, and from another the exact strength at which each planted pattern is first found. Summaries go to
`docs/data/stage2/`; the bulky arrays stay on the local disk under `data/derived/working/stage2/`.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import numpy as np
import healpy as hp

from cmb_analysis import floor, harness, manifest, methods, shapes, skies

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "data" / "derived" / "working" / "stage2"
OUT = ROOT / "docs" / "data" / "stage2"

SETTING = harness.LOW
SIZES = {
    "smoke": {"A": (1, 16), "B": (1_001, 1_040), "C": (2_001, 2_010), "places_seed": 21, "places": 4, "out": "smoke"},
    "look": {"A": (1, 400), "B": (1_001, 2_000), "C": (2_001, 2_300), "places_seed": 21, "places": 60, "out": "look2"},
}
MATCHED = {f"M4 {shape}": shape for shape in shapes.SHAPES}
BANDED = ("edge1", "bump")
BAND_NAMES = ("coarse", "medium", "fine")
# Agreement rules: every member must reach one common threshold at the same cell with the same sign.
TOGETHER = {
    "M0 and M5": ("M0 disk average", "M5 edge finder"),
    "M1 and M5": ("M1 ring contrast", "M5 edge finder"),
    "M2 and M5": ("M2 Mexican hat", "M5 edge finder"),
    "M0 and M2": ("M0 disk average", "M2 Mexican hat"),
    **{f"M4 {shape}, three bands": tuple(f"M4 {shape} {band}" for band in BAND_NAMES) for shape in BANDED},
}
# Either-or rules: several methods under shared thresholds, a pattern being found if any of them finds it.
EITHER = {
    "M4 any shape": tuple(MATCHED),
    "M4 edge1 or ramp": ("M4 edge1", "M4 ramp"),
    "M2 or M5": ("M2 Mexican hat", "M5 edge finder"),
}
BY_RADIUS = " | by radius"                          # the name's ending for a threshold shared out among the radii
ALIKE = ("M0 disk average", "M1 ring contrast", "M2 Mexican hat", "M3 needlet", "M5 edge finder", "M4 edge1", "M4 bump")
CLEAR, NOT_HIDDEN = 0.95, 0.70
BLOCKS = 10


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def build_methods(S):
    out = {"M0 disk average": methods.disk_average(S), "M1 ring contrast": methods.ring_contrast(S),
           "M2 Mexican hat": methods.mexican_hat(S), "M3 needlet": methods.needlet(S), "M5 edge finder": methods.edge_finder(S)}
    out.update({name: methods.matched(shape, S) for name, shape in MATCHED.items()})
    out.update({f"M4 {shape} {band}": methods.matched_band(shape, b, S) for shape in BANDED for b, band in enumerate(BAND_NAMES)})
    return out


def half_found(need, f1):
    """Half-found strength in floors of strengths-to-find (skies, places), and its spread over ten blocks of skies."""
    if need.shape[1] == 0:
        return None, None
    value = float(np.median(need) / f1)
    if not np.isfinite(value):
        return None, None
    blocks = np.array([np.median(b) / f1 for b in np.array_split(need, BLOCKS, axis=0)])
    return value, (float(blocks.std(ddof=1) / np.sqrt(BLOCKS)) if np.all(np.isfinite(blocks)) else None)


def reached_by(values, beyond):
    """The level that `beyond` of the values reach."""
    return float(np.sort(values)[::-1][beyond - 1])


def evaluate(tag):
    cfg = SIZES[tag]
    started = time.time()
    state = manifest.tree_state()
    out = (LOCAL if tag == "smoke" else OUT) / cfg["out"]
    out.mkdir(parents=True, exist_ok=True)
    clean = state["dirty"] is False
    local = LOCAL / (f"{cfg['out']}_{state['commit'][:10]}" if clean else f"{cfg['out']}_uncommitted")
    local.mkdir(parents=True, exist_ok=True)
    if not clean:
        for old in local.glob("*.npz"):
            old.unlink()
    S = SETTING
    timing = {}

    def seeds(name):
        a, b = cfg[name]
        return range(a, b + 1)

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
    radii = len(shapes.RADII)
    vec, sign = harness.places(cfg["places_seed"], P)
    oracle = harness.Oracle(S, vec)
    M = build_methods(S)
    names = list(M)
    searched = {name: harness.searched_by(M[name]) for name in names}        # each method searches where it can see
    kinds = len(harness.PAIRS)
    f1 = np.array([floor.one_sigma(shape, radius, S.source, S.top) for shape, radius in harness.PAIRS])
    size_of = np.array([harness.pattern_size(shape, radius) for shape, radius in harness.PAIRS])
    say(f"{len(names)} methods, {len(TOGETHER) + len(EITHER)} rules, {P} places, {kinds} kinds")

    def waves(seed):
        return harness.map_waves(skies.empty_sky(seed), S)

    # ---- A: the spread of every method's output on empty skies
    def phase_a():
        sq = {name: np.zeros((radii, hp.nside2npix(S.grid))) for name in names}
        sq_o = np.zeros((P, kinds))
        for n, seed in enumerate(seeds("A")):
            alm = waves(seed)
            sq_o += oracle.scores(alm) ** 2
            for name in names:
                sq[name] += M[name].maps(alm) ** 2
            if (n + 1) % 100 == 0:
                say(f"A: {n + 1} of {len(seeds('A'))} skies")
        count = len(seeds("A"))
        return {"sig_o": np.sqrt(sq_o / count), **{f"sig {name}": np.sqrt(sq[name] / count).astype(np.float32) for name in names}}

    a = saved("A", phase_a)
    sig_o = a["sig_o"]
    sigma = {name: np.where(searched[name], a[f"sig {name}"].astype(np.float64), 1.0) for name in names}

    def scores(alm):
        """Every method's standard scores for a map with these waves; cells a method does not search read zero."""
        return {name: np.where(searched[name], M[name].maps(alm) / sigma[name], 0.0) for name in names}

    # ---- B: thresholds, and how alike the methods' scores are on empty skies
    def phase_b():
        n_b = len(seeds("B"))
        tops = np.empty((n_b, len(names), radii))                               # the highest score at each radius
        tops_together = np.empty((n_b, len(TOGETHER)))
        alike = np.zeros((radii, len(ALIKE), len(ALIKE)))                       # by radius: the average of score times score
        both = np.array([np.logical_and.reduce([searched[m] for m in ALIKE]).sum(axis=1)])[0]
        for n, seed in enumerate(seeds("B")):
            z = scores(waves(seed))
            tops[n] = [np.abs(z[name]).max(axis=1) for name in names]
            tops_together[n] = [np.abs(harness.agree([z[m] for m in members])).max() for members in TOGETHER.values()]
            common = np.logical_and.reduce([searched[m] for m in ALIKE])
            stack = np.array([np.where(common, z[name], 0.0) for name in ALIKE]).transpose(1, 0, 2)    # (11, 7, pixels)
            alike += np.matmul(stack, stack.transpose(0, 2, 1)) / np.maximum(both, 1)[:, None, None]
            if (n + 1) % 100 == 0:
                say(f"B: {n + 1} of {n_b} skies")
        return {"tops": tops, "tops_together": tops_together, "alike": alike / n_b}

    b = saved("B", phase_b)
    tops = b["tops"]
    beyond = max(1, int(round(harness.FALSE_ALARMS * len(tops))))
    index = {name: i for i, name in enumerate(names)}
    # One threshold for a method: the level 1 empty sky in 20 reaches at any radius.
    one = {name: reached_by(tops[:, i].max(axis=1), beyond) for name, i in index.items()}
    # Shared out by radius: each radius's own 1-in-20 level, all raised by one factor so that 1 sky in 20 reaches any.
    own = np.array([[reached_by(tops[:, i, r], beyond) for r in range(radii)] for i in range(len(names))])     # (methods, 11)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(own > 0, tops / own, 0.0)                              # (skies, methods, 11)
    raised = {name: reached_by(ratio[:, i].max(axis=1), beyond) for name, i in index.items()}
    by_radius = {name: np.where(own[i] > 0, raised[name] * own[i], np.inf) for name, i in index.items()}
    together = {rule: reached_by(b["tops_together"][:, i], beyond) for i, rule in enumerate(TOGETHER)}
    either_one, either_raised = {}, {}
    for rule, members in EITHER.items():
        cols = [index[m] for m in members]
        either_one[rule] = reached_by(tops[:, cols].max(axis=(1, 2)), beyond)
        either_raised[rule] = reached_by(ratio[:, cols].max(axis=(1, 2)), beyond)
    say("one threshold:", "  ".join(f"{k} {v:.2f}" for k, v in {**one, **together, **either_one}.items()))
    say("raised by:", "  ".join(f"{k} {v:.2f}" for k, v in {**raised, **either_raised}.items()))

    # ---- the patterns: what each does to each method
    def phase_patterns():
        answer = np.zeros((P, kinds))
        planted = {name: harness.Planted() for name in names}
        for j in range(P):
            for k, (shape, radius) in enumerate(harness.PAIRS):
                alm = harness.map_waves(harness.pattern_map(shape, radius, vec[j], S.source, False), S)
                answer[j, k] = oracle.response(alm, j, k)
                for name in names:
                    planted[name].add(M[name], alm, vec[j], size_of[k], sigma[name], searched[name], keep_all=True)
            if (j + 1) % 5 == 0:
                say(f"patterns: {j + 1} of {P} places")
        arrays = {"answer": answer}
        for name in names:
            p = planted[name].close()
            arrays.update({f"size {name}": p.size.astype(np.int16), f"pix {name}": p.pix.astype(np.int32), f"ok {name}": p.ok,
                           f"gain {name}": p.gain, f"count {name}": p.count})
        return arrays

    pat = saved("patterns", phase_patterns)
    answer = pat["answer"]
    planted = {name: harness.Planted.from_arrays(pat[f"size {name}"], pat[f"pix {name}"], pat[f"gain {name}"],
                                                 np.zeros(len(pat[f"size {name}"]), dtype=np.float32), pat[f"count {name}"],
                                                 ok=pat[f"ok {name}"]) for name in names}
    shared = {}
    for rule, members in TOGETHER.items():                  # a rule's members share their cells; it searches where all do
        first = planted[members[0]]
        assert all(np.array_equal(planted[m].size, first.size) and np.array_equal(planted[m].pix, first.pix) for m in members)
        shared[rule] = np.logical_and.reduce([planted[m].ok for m in members])
    signs_flat = np.repeat(sign, kinds)

    # ---- C: planting
    everything = ([*names, *[n + BY_RADIUS for n in names], *TOGETHER, *EITHER, *[r + BY_RADIUS for r in EITHER], "oracle"])

    def phase_c():
        n_c = len(seeds("C"))
        need = {name: np.empty((n_c, P * kinds), dtype=np.float32) for name in everything}
        with np.errstate(over="ignore"):
            for n, seed in enumerate(seeds("C")):
                alm = waves(seed)
                z = scores(alm)
                for name in names:
                    need[name][n] = planted[name].least(planted[name].cell_needs(z[name], one[name], signs_flat))
                    need[name + BY_RADIUS][n] = planted[name].least(planted[name].cell_needs(z[name], by_radius[name], signs_flat))
                for rule, members in TOGETHER.items():
                    cells = np.maximum.reduce([planted[m].cell_needs(z[m], together[rule], signs_flat, ok=shared[rule]) for m in members])
                    need[rule][n] = planted[members[0]].least(cells)
                for rule, members in EITHER.items():
                    need[rule][n] = np.minimum.reduce([planted[m].least(planted[m].cell_needs(z[m], either_one[rule], signs_flat)) for m in members])
                    need[rule + BY_RADIUS][n] = np.minimum.reduce([planted[m].least(planted[m].cell_needs(
                        z[m], np.where(own[index[m]] > 0, either_raised[rule] * own[index[m]], np.inf), signs_flat)) for m in members])
                zo = oracle.scores(alm) / sig_o
                need["oracle"][n] = harness.strength_to_find(harness.TWO_SIDED_1_IN_20, sign[:, None], zo, answer / sig_o).ravel()
                if (n + 1) % 50 == 0:
                    say(f"C: {n + 1} of {n_c} skies")
        return {f"need {name}": v for name, v in need.items()}

    c = saved("C", phase_c)
    need = {key[5:]: v.astype(np.float64).reshape(len(v), P, kinds) for key, v in c.items()}

    # ---- the numbers
    table = {name: [] for name in everything}
    for k, (shape, radius) in enumerate(harness.PAIRS):
        # the summary keeps two groups; the per-place medians in places.npz let any other be worked out
        groups = {"not hidden": answer[:, k] >= NOT_HIDDEN, "clear": answer[:, k] >= CLEAR}
        for name in everything:
            row = {"shape": shape, "radius": radius}
            for group, sel in groups.items():
                value, error = half_found(need[name][:, sel, k], f1[k])
                row[group] = {"places": int(sel.sum()), "floors": value, "give_or_take": error}
            sel = groups["not hidden"]
            if sel.any():
                row["ever_found"] = float(np.isfinite(need[name][:, sel, k]).mean())
            table[name].append(row)

    timing["whole"] = round(time.time() - started, 1)
    result = {"registered": False, "claims": "nothing: a first look on building seeds", "setting": S._asdict(),
              "skies": {k: list(cfg[k]) for k in "ABC"}, "places": P, "methods": names,
              "rules": {"together": {k: list(v) for k, v in TOGETHER.items()}, "either": {k: list(v) for k, v in EITHER.items()}},
              "skies_beyond_threshold": beyond,
              "threshold": {"one": {**one, **together, **either_one}, "own_by_radius": {name: own[i].tolist() for name, i in index.items()},
                            "raised_by": {**raised, **either_raised}},
              "cells_searched": {name: [float(x.mean()) for x in searched[name]] for name in names},
              "floors_uK": [float(x) for x in f1], "sizes_deg": [float(x) for x in size_of],
              "alike": {"methods": list(ALIKE), "by_radius": b["alike"].tolist()}, "seconds": timing, "table": table}
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    np.savez_compressed(out / "places.npz", vec=vec, sign=sign, answer=answer, sig_o=sig_o, tops=tops.astype(np.float32),
                        tops_together=b["tops_together"],
                        **{f"median {name}": np.median(need[name], axis=0).astype(np.float32) for name in everything})
    manifest.write(out / "manifest.json", settings={"setting": S._asdict(), "sizes": {k: v for k, v in cfg.items() if k != "out"}},
                   seeds={k: list(cfg[k]) for k in "ABC"} | {"places": cfg["places_seed"]}, started=started, state=state,
                   extra={"registered": False})
    say(f"the {tag} is done in {timing['whole'] / 60:.0f} minutes (it claims nothing)")


# ---------------------------------------------------------------- reading the look

def geometric(values):
    v = np.array([x for x in values if x is not None and np.isfinite(x)], dtype=float)
    return float(np.exp(np.mean(np.log(v)))) if v.size else None


def report(tag="look2"):
    """Print a look's tables from its saved summary. Every number is a half-found strength over patterns that are
    not hidden. The mark is the matched filter for the right shape, searched."""
    r = json.loads((OUT / tag / "result.json").read_text())
    T, radii, kinds = r["table"], list(shapes.RADII), harness.PAIRS
    floors = lambda name: np.array([row["not hidden"]["floors"] if row["not hidden"]["floors"] is not None else np.inf for row in T[name]])
    grid = lambda v: np.asarray(v, dtype=float).reshape(len(shapes.SHAPES), len(radii))

    def show(title, v, fmt="%6.2f"):
        print("\n" + title)
        print("  %-8s" % "" + " ".join("%6d" % x for x in radii))
        for shape, row in zip(shapes.SHAPES, grid(v)):
            print("  %-8s" % shape + " ".join(("   inf" if not np.isfinite(x) else fmt % x) for x in row))

    def by_shape(title, names, mark):
        print("\n" + title)
        print("  %-34s" % "" + " ".join("%8s" % s for s in shapes.SHAPES) + "      all")
        for name in names:
            ratio = grid(floors(name) / mark)
            cells = [geometric(row) if np.all(np.isfinite(row)) else None for row in ratio]
            whole = geometric(ratio.ravel()) if np.all(np.isfinite(ratio)) else None
            print("  %-34s" % name + " ".join("%8s" % ("never" if c is None else "%.2f" % c) for c in cells) + "   " + ("never" if whole is None else "%.2f" % whole))

    one, raised, own = r["threshold"]["one"], r["threshold"]["raised_by"], r["threshold"]["own_by_radius"]
    print("skies", r["skies"], "places", r["places"], "seconds", r["seconds"])
    print("places not hidden, by radius:", {shape: [row["not hidden"]["places"] for row in T["oracle"] if row["shape"] == shape] for shape in ("disk", "bump")})
    print("\nthresholds. One for the method: the level 1 empty sky in 20 reaches at any radius. Shared out by radius: each radius's own 1-in-20 level times 'raised by'.")
    print("  %-26s  one   raised by   " % "" + " ".join("%5d" % x for x in radii))
    for name in r["methods"]:
        print("  %-26s %5.2f   %5.2f      " % (name, one[name], raised[name]) + " ".join("%5.2f" % (raised[name] * q) for q in own[name]))
    for rule in [*r["rules"]["together"], *r["rules"]["either"]]:
        print("  %-26s %5.2f   %s" % (rule, one[rule], ("%5.2f" % raised[rule]) if rule in raised else ""))
    print("\ncells searched, share of the grid, by radius:")
    for name in r["methods"]:
        print("  %-26s " % name + " ".join("%5.2f" % x for x in r["cells_searched"][name]))

    oracle = floors("oracle")
    mark = np.array([floors(f"M4 {shape}")[k] for k, (shape, _) in enumerate(kinds)])
    mark_r = np.array([floors(f"M4 {shape}{BY_RADIUS}")[k] for k, (shape, _) in enumerate(kinds)])
    show("the oracle (one test at the true place, shape and size): half-found strength in floors", oracle)
    show("THE MARK, one threshold: the matched filter for the right shape, searched: half-found strength in floors", mark)
    show("the mark over the oracle: what searching costs", mark / oracle)
    show("THE MARK with its threshold shared out by radius: half-found strength in floors", mark_r)
    show("shared out by radius over one threshold, for the mark (under 1: sharing out helps)", mark_r / mark)
    singles = [n for n in r["methods"] if not any(n.endswith(b) for b in BAND_NAMES)]
    for name in [*singles, *r["rules"]["together"], *r["rules"]["either"]]:
        show(f"{name}: half-found strength over the mark's (one threshold each)", floors(name) / mark)
    by_shape("ONE THRESHOLD. By shape of the pattern: geometric mean over the eleven radii of (half-found strength over the mark's)",
             [*r["methods"], *r["rules"]["together"], *r["rules"]["either"]], mark)
    by_shape("SHARED OUT BY RADIUS. The same, both the method and the mark with thresholds shared out by radius",
             [n + BY_RADIUS for n in [*r["methods"], *r["rules"]["either"]]], mark_r)
    for name in ("M4 any shape", "M2 or M5", "M4 edge1 or ramp", "M0 disk average", "M1 ring contrast", "M5 edge finder", "M2 Mexican hat"):
        show(f"{name}, shared out by radius: half-found strength over the mark's shared out by radius", floors(name + BY_RADIUS) / mark_r)

    print("\nnever found (share of pairs, patterns not hidden): kinds where it is over 0.5%, method by method")
    for name in [*singles, *r["rules"]["together"], *r["rules"]["either"]]:
        bad = [(row["shape"], row["radius"], 1 - row["ever_found"]) for row in T[name] if row.get("ever_found") is not None and row["ever_found"] < 0.995]
        if bad:
            print("  %-26s %2d kinds: " % (name, len(bad)) + ", ".join("%s %d %.0f%%" % (a, b, 100 * c) for a, b, c in bad[:9]) + (" ..." if len(bad) > 9 else ""))

    alike = np.array(r["alike"]["by_radius"])                      # (11, methods, methods)
    names = r["alike"]["methods"]
    print("\nhow alike two methods' scores are at the same cell on empty skies (1 = the same, 0 = unrelated), by radius:")
    print("  %-34s" % "" + " ".join("%6d" % x for x in radii))
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            print("  %-34s" % (names[i][:15] + " ~ " + names[j][:15]) + " ".join("%6.2f" % alike[k, i, j] for k in range(len(radii))))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command in SIZES:
        evaluate(command)
    elif command == "report":
        report(*sys.argv[2:3])
    else:
        sys.exit(__doc__)
