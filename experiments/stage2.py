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
    "smoke": {"A": (1, 16), "B": (1_001, 1_020), "C": (2_001, 2_010), "places_seed": 21, "places": 4, "out": "smoke"},
    "look": {"A": (1, 400), "B": (1_001, 1_400), "C": (2_001, 2_300), "places_seed": 21, "places": 50, "out": "look1"},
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
ANY = "M4 any shape"                                  # the six matched filters under one threshold
ALIKE = ("M0 disk average", "M1 ring contrast", "M2 Mexican hat", "M3 needlet", "M5 edge finder", "M4 edge1", "M4 bump")
CLASSES = [("clear", 0.95, np.inf), ("mostly clear", 0.85, 0.95), ("partly hidden", 0.70, 0.85), ("hidden", -np.inf, 0.70)]
NOT_HIDDEN = 0.70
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
    vec, sign = harness.places(cfg["places_seed"], P)
    oracle = harness.Oracle(S, vec)
    M = build_methods(S)
    names = list(M)
    searched = harness.searched_cells(S)
    kinds = len(harness.PAIRS)
    f1 = np.array([floor.one_sigma(shape, radius, S.source, S.top) for shape, radius in harness.PAIRS])
    size_of = np.array([harness.pattern_size(shape, radius) for shape, radius in harness.PAIRS])
    say(f"{len(names)} methods, {len(TOGETHER) + 1} rules, {P} places, {kinds} kinds")

    def waves(seed):
        return harness.map_waves(skies.empty_sky(seed), S)

    # ---- A: the spread of every method's output on empty skies
    def phase_a():
        sq = {name: np.zeros((len(shapes.RADII), hp.nside2npix(S.grid))) for name in names}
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
    sigma = {name: np.where(searched, a[f"sig {name}"].astype(np.float64), 1.0) for name in names}

    def scores(alm):
        """Every method's standard scores for a map with these waves; cells that are not searched read zero."""
        return {name: np.where(searched, M[name].maps(alm) / sigma[name], 0.0) for name in names}

    # ---- B: thresholds, and how alike the methods' scores are on empty skies
    def phase_b():
        n_b = len(seeds("B"))
        tops = np.empty((n_b, len(names)))
        tops_together = np.empty((n_b, len(TOGETHER)))
        alike = np.zeros((len(shapes.RADII), len(ALIKE), len(ALIKE)))        # by radius: the average of score times score
        for n, seed in enumerate(seeds("B")):
            z = scores(waves(seed))
            tops[n] = [np.abs(z[name]).max() for name in names]
            tops_together[n] = [np.abs(harness.agree([z[m] for m in members])).max() for members in TOGETHER.values()]
            stack = np.array([z[name] for name in ALIKE]).transpose(1, 0, 2)    # (11, 7, pixels)
            alike += np.matmul(stack, stack.transpose(0, 2, 1)) / searched.sum(axis=1)[:, None, None]
            if (n + 1) % 100 == 0:
                say(f"B: {n + 1} of {n_b} skies")
        return {"tops": tops, "tops_together": tops_together, "alike": alike / n_b}

    b = saved("B", phase_b)
    beyond = max(1, int(round(harness.FALSE_ALARMS * len(b["tops"]))))
    pick = lambda column: float(np.sort(column)[::-1][beyond - 1])
    threshold = {name: pick(b["tops"][:, i]) for i, name in enumerate(names)}
    threshold.update({rule: pick(b["tops_together"][:, i]) for i, rule in enumerate(TOGETHER)})
    threshold[ANY] = pick(b["tops"][:, [names.index(n) for n in MATCHED]].max(axis=1))
    say("thresholds:", "  ".join(f"{k} {v:.2f}" for k, v in threshold.items()))

    # ---- the patterns: what each does to each method
    def phase_patterns():
        answer = np.zeros((P, kinds))
        planted = {name: harness.Planted() for name in names}
        for j in range(P):
            for k, (shape, radius) in enumerate(harness.PAIRS):
                alm = harness.map_waves(harness.pattern_map(shape, radius, vec[j], S.source, False), S)
                answer[j, k] = oracle.response(alm, j, k)
                for name in names:
                    planted[name].add(M[name], alm, vec[j], size_of[k], sigma[name], searched)
            if (j + 1) % 5 == 0:
                say(f"patterns: {j + 1} of {P} places")
        arrays = {"answer": answer}
        for name in names:
            p = planted[name].close()
            arrays.update({f"size {name}": p.size.astype(np.int16), f"pix {name}": p.pix.astype(np.int32),
                           f"gain {name}": p.gain, f"away {name}": p.away.astype(np.float32), f"count {name}": p.count})
        return arrays

    pat = saved("patterns", phase_patterns)
    answer = pat["answer"]
    planted = {name: harness.Planted.from_arrays(pat[f"size {name}"].astype(np.int64), pat[f"pix {name}"].astype(np.int64),
                                                 pat[f"gain {name}"], pat[f"away {name}"], pat[f"count {name}"]) for name in names}
    for members in TOGETHER.values():                       # a rule's members must share their cells
        first = planted[members[0]]
        assert all(np.array_equal(planted[m].size, first.size) and np.array_equal(planted[m].pix, first.pix) for m in members)
    signs_flat = np.repeat(sign, kinds)

    # ---- C: planting
    def phase_c():
        n_c = len(seeds("C"))
        need = {name: np.empty((n_c, P * kinds), dtype=np.float32) for name in [*names, *TOGETHER, ANY, "oracle"]}
        with np.errstate(over="ignore"):
            for n, seed in enumerate(seeds("C")):
                alm = waves(seed)
                z = scores(alm)
                for name in names:
                    need[name][n] = planted[name].least(planted[name].cell_needs(z[name], threshold[name], signs_flat))
                for rule, members in TOGETHER.items():
                    cells = np.maximum.reduce([planted[m].cell_needs(z[m], threshold[rule], signs_flat) for m in members])
                    need[rule][n] = planted[members[0]].least(cells)
                need[ANY][n] = np.minimum.reduce([planted[m].least(planted[m].cell_needs(z[m], threshold[ANY], signs_flat)) for m in MATCHED])
                zo = oracle.scores(alm) / sig_o
                need["oracle"][n] = harness.strength_to_find(harness.TWO_SIDED_1_IN_20, sign[:, None], zo, answer / sig_o).ravel()
                if (n + 1) % 50 == 0:
                    say(f"C: {n + 1} of {n_c} skies")
        return {f"need {name}": v for name, v in need.items()}

    c = saved("C", phase_c)
    need = {key[5:]: v.astype(np.float64).reshape(len(v), P, kinds) for key, v in c.items()}

    # ---- the numbers
    everything = [*names, *TOGETHER, ANY, "oracle"]
    table = {name: [] for name in everything}
    for k, (shape, radius) in enumerate(harness.PAIRS):
        # the summary keeps two groups; the per-place medians in places.npz let any other be worked out
        groups = {"not hidden": answer[:, k] >= NOT_HIDDEN, "clear": answer[:, k] >= CLASSES[0][1]}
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
              "skies": {k: list(cfg[k]) for k in "ABC"}, "places": P, "methods": names, "rules": {**{k: list(v) for k, v in TOGETHER.items()}, ANY: list(MATCHED)},
              "threshold": threshold, "skies_beyond_threshold": beyond, "floors_uK": [float(x) for x in f1],
              "sizes_deg": [float(x) for x in size_of], "alike": {"methods": list(ALIKE), "by_radius": b["alike"].tolist()},
              "seconds": timing, "table": table}
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    np.savez_compressed(out / "places.npz", vec=vec, sign=sign, answer=answer, sig_o=sig_o, tops=b["tops"], tops_together=b["tops_together"],
                        **{f"median {name}": np.median(need[name], axis=0).astype(np.float32) for name in everything})
    manifest.write(out / "manifest.json", settings={"setting": S._asdict(), "sizes": {k: v for k, v in cfg.items() if k != "out"}},
                   seeds={k: list(cfg[k]) for k in "ABC"} | {"places": cfg["places_seed"]}, started=started, state=state,
                   extra={"registered": False})
    say(f"the {tag} is done in {timing['whole'] / 60:.0f} minutes (it claims nothing)")


# ---------------------------------------------------------------- reading the look

def geometric(values):
    v = np.array([x for x in values if x is not None and np.isfinite(x)], dtype=float)
    return float(np.exp(np.mean(np.log(v)))) if v.size else None


def report(tag="look1"):
    """Print the look's tables from its saved summary. Every number is a half-found strength over patterns that are
    not hidden, and the mark is the matched filter for the right shape, searched."""
    r = json.loads((OUT / tag / "result.json").read_text())
    T, radii, kinds = r["table"], list(shapes.RADII), harness.PAIRS
    floors = lambda name: np.array([row["not hidden"]["floors"] if row["not hidden"]["floors"] is not None else np.inf for row in T[name]])
    mark = np.array([floors(f"M4 {shape}")[k] for k, (shape, _) in enumerate(kinds)])
    oracle = floors("oracle")
    grid = lambda v: v.reshape(len(shapes.SHAPES), len(radii))
    def show(title, v, fmt="%6.2f"):
        print("\n" + title)
        print("  %-8s" % "" + " ".join("%6d" % x for x in radii))
        for shape, row in zip(shapes.SHAPES, grid(np.asarray(v, dtype=float))):
            print("  %-8s" % shape + " ".join(("   inf" if not np.isfinite(x) else fmt % x) for x in row))

    print("skies", r["skies"], "places", r["places"], "seconds", r["seconds"])
    print("\nthresholds (1 empty sky in 20 reaches it somewhere):")
    for name, value in r["threshold"].items():
        print("  %-28s %5.2f" % (name, value))
    show("the oracle (one test at the true place, shape and size): half-found strength in floors", oracle)
    show("THE MARK: the matched filter for the right shape, searched: half-found strength in floors", mark)
    show("the mark over the oracle: what searching costs", mark / oracle)
    for name in [n for n in T if n not in ("oracle",) and not any(n.endswith(b) for b in BAND_NAMES)]:
        show(f"{name}: half-found strength over the mark's", floors(name) / mark)

    print("\nby shape, the geometric mean over the eleven radii of (half-found strength over the mark's); columns are the patterns' shapes")
    print("  %-28s" % "" + " ".join("%8s" % s for s in shapes.SHAPES) + "      all")
    for name in T:
        if name == "oracle":
            continue
        ratio = grid(floors(name) / mark)
        cells = [geometric(row) if np.all(np.isfinite(row)) else None for row in ratio]
        whole = geometric(ratio.ravel()) if np.all(np.isfinite(ratio)) else None
        print("  %-28s" % name + " ".join("%8s" % ("never" if c is None else "%.2f" % c) for c in cells) + "   " + ("never" if whole is None else "%.2f" % whole))

    print("\nthe best method that does not need to be told the shape, kind by kind (over the mark):")
    blind = [n for n in T if n != "oracle" and not n.startswith("M4 ") or n == ANY]
    blind = [n for n in blind if n != "oracle"]
    best = np.array([[floors(n)[k] for n in blind] for k in range(len(kinds))])
    show("  its half-found strength over the mark's", best.min(axis=1) / mark)
    names = np.array(blind)[best.argmin(axis=1)].reshape(len(shapes.SHAPES), len(radii))
    for shape, row in zip(shapes.SHAPES, names):
        print("  %-8s" % shape + " | ".join(n.replace("M4 any shape", "M4any").replace(" and ", "+").split(" ")[0] if " and " not in n else n.replace(" and ", "+") for n in row))

    print("\nnever found, share of pairs (patterns not hidden), where it is not zero:")
    for name in T:
        for row in T[name]:
            ever = row.get("ever_found")
            if ever is not None and ever < 0.995:
                print("  %-28s %-8s %2d   %.0f%%" % (name, row["shape"], row["radius"], 100 * (1 - ever)))

    alike = np.array(r["alike"]["by_radius"])                      # (11, methods, methods)
    names = r["alike"]["methods"]
    print("\nhow alike two methods' scores are at the same cell on empty skies (1 = the same, 0 = unrelated), by radius:")
    print("  %-34s" % "" + " ".join("%6d" % x for x in radii))
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            print("  %-34s" % (names[i].split(" ", 1)[0] + " " + names[i].split(" ", 1)[1][:12] + " ~ " + names[j].split(" ", 1)[0] + " " + names[j].split(" ", 1)[1][:10])
                  + " ".join("%6.2f" % alike[k, i, j] for k in range(len(radii))))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command in SIZES:
        evaluate(command)
    elif command == "report":
        report(*sys.argv[2:3])
    else:
        sys.exit(__doc__)
