"""Stage 1: does the harness measure what the floor predicts? (docs/prereg/stage1.md)

    python -W error::RuntimeWarning -m experiments.stage1 floor      the floor for each kind of pattern
    python -W error::RuntimeWarning -m experiments.stage1 smoke      two minutes of everything, to prove the plumbing
    python -W error::RuntimeWarning -m experiments.stage1 pilot      the whole run in small, on building seeds
    python -W error::RuntimeWarning -m experiments.stage1 run        the registered run

`pilot` and `run` are the same code at two sizes. `run` must be made from a clean tree and is made once. The real
sky is not read. Summaries go to `docs/data/stage1/`; the strength-to-find of every pair stays on the local disk
under `data/derived/working/stage1/`.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import numpy as np
import healpy as hp

from cmb_analysis import floor, harness, inputs, manifest, rng, shapes, skies, working

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "data" / "derived" / "working" / "stage1"
OUT = ROOT / "docs" / "data" / "stage1"

SETTING = harness.LOW
SIZES = {
    "smoke": {"A": (1, 24), "B": (1_001, 1_040), "C": (2_001, 2_020), "places_seed": 11, "places": 6,
              "whole_places": 3, "checks_seed": 12, "checks": 4, "out": "smoke"},
    "pilot": {"A": (1, 500), "B": (1_001, 1_500), "C": (2_001, 2_500), "places_seed": 11, "places": 100,
              "whole_places": 30, "checks_seed": 12, "checks": 30, "out": "pilot"},
    "run": {"A": (50_001, 52_000), "B": (52_001, 54_000), "C": (54_001, 56_000), "places_seed": 56_001, "places": 200,
            "whole_places": 50, "checks_seed": 56_002, "checks": 100, "out": "run1"},
}
CLASSES = [("clear", 0.95, np.inf), ("mostly clear", 0.85, 0.95), ("partly hidden", 0.70, 0.85), ("hidden", -np.inf, 0.70)]
LEAST_CLEAR_PLACES = 20          # P2 judges a kind only if it has this many clear places
WITHIN = (0.90, 1.10)            # the plan's 10%
LOWEST = 1.76                    # 1.96 floors less 10%: no half-found strength may be under it
CHECK_AT = (0.995, 1.005)        # planting for real just under and just over the worked-out strength
PLAN_STRENGTHS = (2, 3, 4, 5, 6, 8, 12)
BLOCKS = 10
Z99 = 2.5758293035489004         # a Gaussian stays within this many standard deviations 99 times in 100
T99_9 = 3.2498355415921258       # the same for Student's t with nine degrees of freedom (ten blocks)
# How fast the share of scores beyond 1.96 falls as the measured spread grows: 2 * 1.96 * the Gaussian density at 1.96,
# per unit of the logarithm of the spread.
RATE_PER_LOG_SPREAD = 0.2291


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def floors():
    return np.array([floor.one_sigma(shape, radius, SETTING.source, SETTING.top) for shape, radius in harness.PAIRS])


def cmd_floor():
    OUT.mkdir(parents=True, exist_ok=True)
    f = floors()
    print("the floor's one-sigma strength in µK, reading multipoles 2 to %d of the %s map; columns are radii %s"
          % (SETTING.top, SETTING.source, " ".join(str(r) for r in shapes.RADII)))
    for i, shape in enumerate(shapes.SHAPES):
        print("  %-8s" % shape, " ".join("%7.2f" % v for v in f[i * 11:(i + 1) * 11]))
    (OUT / "floor.json").write_text(json.dumps(
        {"setting": SETTING._asdict(), "radii": list(shapes.RADII),
         "one_sigma_uK": {shape: [float(v) for v in f[i * 11:(i + 1) * 11]] for i, shape in enumerate(shapes.SHAPES)}},
        indent=1) + "\n")


# ---------------------------------------------------------------- pieces of the run

def block_error(values_by_block):
    """The spread of ten block values over the square root of ten."""
    v = np.asarray(values_by_block, dtype=np.float64)
    return float(v.std(ddof=1) / np.sqrt(v.size)) if np.all(np.isfinite(v)) else None


def half_found(need, f1):
    """The half-found strength in floors of an array of strengths-to-find (skies, places), with its uncertainty
    from ten blocks of skies. None where there is no place."""
    if need.shape[1] == 0:
        return None, None
    with np.errstate(invalid="ignore"):
        value = float(np.median(need) / f1)
        blocks = [np.median(b) / f1 for b in np.array_split(need, BLOCKS, axis=0)]
    return (value if np.isfinite(value) else None), (block_error(blocks) if np.isfinite(value) else None)


def evaluate(tag):
    cfg = SIZES[tag]
    started = time.time()
    state = manifest.tree_state()
    out = (LOCAL if tag == "smoke" else OUT) / cfg["out"]
    if tag == "run":
        if state["dirty"]:
            sys.exit("the tree is not clean: commit first (docs/determinism.md, rule 5)")
        if (out / "result.json").exists():
            sys.exit(f"this run has been made already: its results are in {out}. A registered run is made once.")
    out.mkdir(parents=True, exist_ok=True)
    # What each part made is kept on the local disk, so a start that was interrupted can go on. Only for a clean
    # tree: with uncommitted changes nothing made earlier can be trusted to match the code.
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
        """Make a phase's arrays, or load them if this commit made them before (a run that was interrupted)."""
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

    # ---- the places, the methods, what the mask keeps
    P, PW = cfg["places"], cfg["whole_places"]
    vec, sign = harness.places(cfg["places_seed"], P)
    oracle = harness.Oracle(S, vec)
    search = harness.Search.disks(S)
    searched = harness.searched_cells(S)
    clear = oracle.clear()                                   # (P, 11): share of each place's disk that is kept
    f1 = floors()
    kinds = len(harness.PAIRS)
    radius_of = np.array([shapes.RADII.index(r) for _, r in harness.PAIRS])
    say(f"{P} places ({PW} of them used on the whole sky), {kinds} kinds; pixels searched by radius:",
        " ".join("%.2f" % c.mean() for c in searched))

    # ---- A: the spread of each method's output on empty skies
    def phase_a():
        count = len(seeds("A"))
        block = np.arange(count) * BLOCKS // count           # the oracle's sums are kept block by block, in seed order
        sq_w, sq_m = np.zeros((BLOCKS, PW, kinds)), np.zeros((BLOCKS, P, kinds))
        sq_d = np.zeros((len(shapes.RADII), hp.nside2npix(S.grid)))
        for n, seed in enumerate(seeds("A")):
            whole, masked = harness.both_maps(seed)
            sq_w[block[n]] += oracle.scores(harness.map_waves(whole, S), rows=slice(0, PW)) ** 2
            am = harness.map_waves(masked, S)
            sq_m[block[n]] += oracle.scores(am) ** 2
            sq_d += search.maps(am) ** 2
            if (n + 1) % 250 == 0:
                say(f"A: {n + 1:,} of {count:,} skies")
        in_block = np.bincount(block, minlength=BLOCKS)[:, None, None]
        # for each block, the average over places and kinds of the logarithm of the spread that block alone measures
        logs = {"log_w": 0.5 * np.log(sq_w / in_block).mean(axis=(1, 2)), "log_m": 0.5 * np.log(sq_m / in_block).mean(axis=(1, 2))}
        return {"sig_w": np.sqrt(sq_w.sum(axis=0) / count), "sig_m": np.sqrt(sq_m.sum(axis=0) / count),
                "sig_d": np.sqrt(sq_d / count), **logs}

    a = saved("A", phase_a)
    sig_w, sig_m = a["sig_w"], a["sig_m"]
    sig_d = np.where(searched, a["sig_d"], 1.0)              # cells that are not searched are never read

    # ---- B: the baseline's threshold
    def phase_b():
        tops = np.empty((len(seeds("B")), len(shapes.RADII)))
        for n, seed in enumerate(seeds("B")):
            z = search.maps(harness.map_waves(skies.empty_sky(seed), S)) / sig_d
            tops[n] = np.where(searched, np.abs(z), 0.0).max(axis=1)
            if (n + 1) % 250 == 0:
                say(f"B: {n + 1:,} of {len(seeds('B')):,} skies")
        return {"tops": tops}

    tops_b = saved("B", phase_b)["tops"]
    beyond = int(round(harness.FALSE_ALARMS * len(tops_b)))                 # how many B skies reach the threshold
    threshold = float(np.sort(tops_b.max(axis=1))[::-1][beyond - 1])
    say(f"the baseline's threshold: {threshold:.3f} ({beyond} of {len(tops_b):,} B skies reach it)")

    # ---- the patterns: what each does to each method
    def phase_patterns():
        resp_w, resp_m = np.zeros((PW, kinds)), np.zeros((P, kinds))
        planted = harness.Planted()
        for j in range(P):
            for k, (shape, radius) in enumerate(harness.PAIRS):
                drawn = harness.draw(shape, radius, vec[j], S.source)
                am = harness.map_waves(harness.mask_like_a_sky(drawn), S)
                resp_m[j, k] = oracle.response(am, j, k)
                planted.add(search, am, vec[j], radius, sig_d, searched)
                if j < PW:
                    resp_w[j, k] = oracle.response(harness.map_waves(drawn, S), j, k)
            if (j + 1) % 10 == 0:
                say(f"patterns: {j + 1} of {P} places")
        planted.close()
        return {"resp_w": resp_w, "resp_m": resp_m, "size": planted.size, "pix": planted.pix, "gain": planted.gain,
                "away": planted.away, "count": planted.count}

    pat = saved("patterns", phase_patterns)
    resp_w, resp_m = pat["resp_w"], pat["resp_m"]
    planted = harness.Planted.from_arrays(pat["size"], pat["pix"], pat["gain"], pat["away"], pat["count"])
    signs_flat = np.repeat(sign, kinds)

    # ---- C: planting, and the false alarms
    def phase_c():
        n_c = len(seeds("C"))
        need_w = np.empty((n_c, PW, kinds))
        need_m = np.empty((n_c, P, kinds))
        need_d = np.empty((n_c, P * kinds))
        first_d = np.empty((n_c, P * kinds), dtype=np.int32)
        pass_w, pass_m, top_d = np.empty(n_c), np.empty(n_c), np.empty(n_c)
        cut_at = harness.TWO_SIDED_1_IN_20
        for n, seed in enumerate(seeds("C")):
            whole, masked = harness.both_maps(seed)
            zw = oracle.scores(harness.map_waves(whole, S), rows=slice(0, PW)) / sig_w
            am = harness.map_waves(masked, S)
            zm = oracle.scores(am) / sig_m
            pass_w[n], pass_m[n] = np.mean(np.abs(zw) >= cut_at), np.mean(np.abs(zm) >= cut_at)
            need_w[n] = harness.strength_to_find(cut_at, sign[:PW, None], zw, resp_w / sig_w)
            need_m[n] = harness.strength_to_find(cut_at, sign[:, None], zm, resp_m / sig_m)
            z = search.maps(am) / sig_d
            top_d[n] = np.where(searched, np.abs(z), 0.0).max()
            need_d[n], first_d[n] = planted.strengths(z, threshold, signs_flat)
            if (n + 1) % 250 == 0:
                say(f"C: {n + 1:,} of {n_c:,} skies")
        return {"need_w": need_w, "need_m": need_m, "need_d": need_d, "first_d": first_d,
                "pass_w": pass_w, "pass_m": pass_m, "top_d": top_d}

    c = saved("C", phase_c)
    need_w, need_m = c["need_w"], c["need_m"]
    need_d = c["need_d"].reshape(len(need_m), P, kinds)
    first_d = c["first_d"].reshape(len(need_m), P, kinds)
    n_c = len(need_m)

    # ---- the numbers
    def by_class(need, k):
        """Half-found strength in floors for each class of places, for kind k."""
        share = clear[:, radius_of[k]]
        rows = {}
        for name, lo, hi in CLASSES:
            sel = (share >= lo) & (share < hi)
            value, error = half_found(need[:, sel, k], f1[k])
            rows[name] = {"places": int(sel.sum()), "floors": value, "give_or_take": error}
        sel = share >= harness.CLEAR_SHARE
        value, error = half_found(need[:, sel, k], f1[k])
        rows["not hidden"] = {"places": int(sel.sum()), "floors": value, "give_or_take": error}
        return rows

    table = []
    for k, (shape, radius) in enumerate(harness.PAIRS):
        value, error = half_found(need_w[:, :, k], f1[k])
        row = {"shape": shape, "radius": radius, "floor_uK": float(f1[k]),
               "oracle_whole": {"places": PW, "floors": value, "give_or_take": error, "over_1.96": value / harness.TWO_SIDED_1_IN_20},
               "oracle_masked": by_class(need_m, k), "baseline": by_class(need_d, k)}
        for name in row["oracle_masked"]:
            v = row["oracle_masked"][name]["floors"]
            row["oracle_masked"][name]["over_1.96"] = None if v is None else v / harness.TWO_SIDED_1_IN_20
        # the baseline on patterns that are not hidden: found at the plan's strengths, and where the finding cell lies
        sel = clear[:, radius_of[k]] >= harness.CLEAR_SHARE
        if sel.any():
            nd, fd = need_d[:, sel, k], first_d[:, sel, k]
            row["baseline"]["found_at_floors"] = {str(m): float(np.mean(nd <= m * f1[k])) for m in PLAN_STRENGTHS}
            ok = np.isfinite(nd)
            row["baseline"]["ever_found"] = float(ok.mean())
            if ok.any():
                row["baseline"]["finding_cell"] = {
                    "median_distance_over_radius": float(np.median(planted.away[fd[ok]]) / radius),
                    "radius_smaller": float(np.mean(np.array(shapes.RADII)[planted.size[fd[ok]]] < radius)),
                    "radius_right": float(np.mean(np.array(shapes.RADII)[planted.size[fd[ok]]] == radius)),
                    "radius_larger": float(np.mean(np.array(shapes.RADII)[planted.size[fd[ok]]] > radius))}
        table.append(row)

    # ---- false alarms
    def rate(passes, block_logs):
        """The oracle's false alarms on set C against 1 in 20. Two things move the measured share: which skies set C
        holds, and how well set A measured the spread the scores are divided by. Both are allowed for."""
        from_c = float(passes.std(ddof=1) / np.sqrt(passes.size))
        from_a = float(RATE_PER_LOG_SPREAD * block_logs.std(ddof=1) / np.sqrt(block_logs.size))
        both = float(np.hypot(from_c, from_a))
        return {"mean": float(passes.mean()), "from_set_C": from_c, "from_set_A": from_a, "both": both,
                "band": [harness.FALSE_ALARMS - T99_9 * both, harness.FALSE_ALARMS + T99_9 * both],
                "ok": bool(abs(passes.mean() - harness.FALSE_ALARMS) <= T99_9 * both)}

    alarms_d = int(np.sum(c["top_d"] >= threshold))
    scatter = np.sqrt(harness.FALSE_ALARMS * (1 - harness.FALSE_ALARMS) * (n_c + n_c ** 2 / len(tops_b)))
    band = [int(np.ceil(harness.FALSE_ALARMS * n_c - Z99 * scatter)), int(np.floor(harness.FALSE_ALARMS * n_c + Z99 * scatter))]
    false_alarms = {"oracle_whole": rate(c["pass_w"], a["log_w"]), "oracle_masked": rate(c["pass_m"], a["log_m"]),
                    "baseline": {"skies_reaching_threshold": alarms_d, "of": n_c, "band": band, "ok": band[0] <= alarms_d <= band[1]}}

    # ---- checks by planting for real
    def phase_checks():
        gen = rng.stream(cfg["checks_seed"], "checks")
        first_seed = cfg["C"][0]
        m_base = inputs.masks()["base"]
        rows = []
        for method, need in (("oracle_whole", need_w), ("oracle_masked", need_m), ("baseline", need_d)):
            ok = np.flatnonzero((need > 0) & np.isfinite(need))
            for flat in np.sort(gen.choice(ok, size=cfg["checks"], replace=False)):
                e, j, k = np.unravel_index(flat, need.shape)
                shape, radius = harness.PAIRS[k]
                whole = skies.whole_sky(first_seed + int(e), "base")
                drawn = harness.draw(shape, radius, vec[j], S.source)
                found = []
                for factor in CHECK_AT:
                    m = whole + sign[j] * factor * need[e, j, k] * drawn
                    if method != "oracle_whole":
                        m = harness.mask_like_a_sky(m)
                    alm = harness.map_waves(m, S)
                    if method == "baseline":
                        size, pix = harness.match_cells(S.grid, vec[j], radius)
                        hit = False
                        for s in np.unique(size):
                            here = pix[size == s]
                            here = here[searched[s, here]]
                            hit = hit or bool(np.any(sign[j] * search.one(alm, s)[here] / sig_d[s, here] >= threshold))
                        found.append(hit)
                    else:
                        sig = sig_w if method == "oracle_whole" else sig_m
                        found.append(bool(sign[j] * oracle.response(alm, j, k) / sig[j, k] >= harness.TWO_SIDED_1_IN_20))
                rows.append([["oracle_whole", "oracle_masked", "baseline"].index(method), int(e), int(j), int(k),
                             float(need[e, j, k]), int(found[0]), int(found[1])])
            say(f"checks: {method} done")
        return {"rows": np.array(rows)}

    checks = saved("checks", phase_checks)["rows"]
    check_names = ["oracle_whole", "oracle_masked", "baseline"]
    checks_summary = {name: {"pairs": int(np.sum(checks[:, 0] == i)),
                             "not_found_just_under": int(np.sum((checks[:, 0] == i) & (checks[:, 5] == 0))),
                             "found_just_over": int(np.sum((checks[:, 0] == i) & (checks[:, 6] == 1)))}
                      for i, name in enumerate(check_names)}

    # ---- the predictions
    lo, hi = WITHIN
    p1_out = [f"{r['shape']} {r['radius']}" for r in table if not lo <= r["oracle_whole"]["over_1.96"] <= hi]
    judged = [r for r in table if r["oracle_masked"]["clear"]["places"] >= LEAST_CLEAR_PLACES]
    p2_out = [f"{r['shape']} {r['radius']}" for r in judged if not lo <= r["oracle_masked"]["clear"]["over_1.96"] <= hi]
    p3 = all(v["not_found_just_under"] == v["pairs"] and v["found_just_over"] == v["pairs"] for v in checks_summary.values())
    p4 = false_alarms["oracle_whole"]["ok"] and false_alarms["oracle_masked"]["ok"] and false_alarms["baseline"]["ok"]
    every = [r["oracle_whole"]["floors"] for r in table]
    for r in table:
        for method in ("oracle_masked", "baseline"):
            every += [v["floors"] for v in r[method].values() if isinstance(v, dict) and v.get("floors") is not None]
    p5_beaten = [f"{r['shape']} {r['radius']}" for r in table
                 if None not in (r["baseline"]["not hidden"]["floors"], r["oracle_masked"]["not hidden"]["floors"])
                 and not r["baseline"]["not hidden"]["floors"] > r["oracle_masked"]["not hidden"]["floors"]]
    predictions = {
        "P1": {"held": not p1_out, "kinds": len(table), "outside": p1_out,
               "least": min(r["oracle_whole"]["over_1.96"] for r in table), "most": max(r["oracle_whole"]["over_1.96"] for r in table)},
        "P2": {"held": bool(judged) and not p2_out, "kinds_judged": len(judged), "outside": p2_out,
               "least": min((r["oracle_masked"]["clear"]["over_1.96"] for r in judged), default=None),
               "most": max((r["oracle_masked"]["clear"]["over_1.96"] for r in judged), default=None),
               "radii_judged": sorted({r["radius"] for r in judged})},
        "P3": {"held": bool(p3), **checks_summary},
        "P4": {"held": bool(p4), **false_alarms},
        "P5": {"held": not p5_beaten and min(every) > LOWEST, "baseline_under_oracle": p5_beaten, "lowest_floors": float(min(every))},
    }
    passes = all(v["held"] for v in predictions.values())

    timing["whole"] = round(time.time() - started, 1)
    result = {"registered": tag == "run", "passes": bool(passes), "predictions": predictions, "setting": S._asdict(),
              "skies": {k: list(cfg[k]) for k in "ABC"}, "places": P, "whole_places": PW,
              "threshold": threshold, "threshold_by_single_radius": [float(np.sort(t)[::-1][beyond - 1]) for t in tops_b.T],
              "pixels_searched": [float(x.mean()) for x in searched],
              "baseline_spread_uK": [float(np.median(s[m])) for s, m in zip(a["sig_d"], searched)],
              "clear_places_by_radius": {str(r): int(np.sum(clear[:, i] >= 0.95)) for i, r in enumerate(shapes.RADII)},
              "seconds": timing, "table": table}
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    np.savez_compressed(out / "places.npz", vec=vec, sign=sign, clear=clear, sig_w=sig_w, sig_m=sig_m, resp_w=resp_w,
                        resp_m=resp_m, oracle_masked_median=np.median(need_m, axis=0), baseline_median=np.median(need_d, axis=0),
                        tops_b=tops_b, top_c=c["top_d"], pass_w=c["pass_w"], pass_m=c["pass_m"], checks=checks, floors=f1)
    manifest.write(out / "manifest.json", settings={"setting": S._asdict(), "sizes": {k: v for k, v in cfg.items() if k != "out"},
                                                    "within": WITHIN, "least_clear_places": LEAST_CLEAR_PLACES},
                   seeds={k: list(cfg[k]) for k in "ABC"} | {"places": cfg["places_seed"], "checks": cfg["checks_seed"]},
                   started=started, state=state, extra={"registered": tag == "run"})
    for key, v in predictions.items():
        say(key, "held" if v["held"] else "NOT HELD", {k: x for k, x in v.items() if k in ("least", "most", "outside", "kinds_judged", "lowest_floors", "baseline_under_oracle")})
    say("false alarms:", json.dumps(false_alarms))
    say("checks:", json.dumps(checks_summary))
    say(("the registered run" if tag == "run" else f"the {tag} (it claims nothing)"), "PASSES" if passes else "DOES NOT PASS",
        f"in {timing['whole'] / 60:.0f} minutes")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "floor":
        cmd_floor()
    elif command in SIZES:
        evaluate(command)
    else:
        sys.exit(__doc__)
