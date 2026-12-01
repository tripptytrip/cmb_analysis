"""Stage 6a: the frozen numbers (docs/prereg/stage6a.md).

    python -W error::RuntimeWarning -m experiments.stage6 smoke    a small test of every part, on building seeds; it
                                                                  claims nothing (made on the pod before the run)
    python -W error::RuntimeWarning -m experiments.stage6 run      the registered run: once, from a clean tree
    python -m experiments.stage6 judge run1                        the predictions, judged from the result alone
    python -m experiments.stage6 report run1

The bank of six (D10), as stage 4b left it (D12), with its spreads (set A) and its thresholds (set B) set on fresh
skies of ours made the long way, as the real sky is brought down (D11, D12). Then, on fresh skies made the same way
(set C): the false-alarm rate, and for each of the 88 kinds the strength at which half of its patterns not hidden are
found and the strength at which 95% are. Nothing of the real sky is read.

The work of one block (making a sky, filtering it, planting, measuring) is stage 4b's, run with this stage's settings
(`experiments/stage4b.py` reads them from `stage4b.W`). Only the skies of sets A and B are new here: stage 4b made its
calibration's skies the short way, and these are made the long way.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import hashlib
import json
import os
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import floor, harness, manifest, rng, shapes, working
from cmb_analysis.blocks import in_blocks
from experiments import stage0, stage4
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "data" / "derived" / "working" / "stage6"
OUT = ROOT / "docs" / "data" / "stage6"
FINE, BANK, BANK_OF, KINDS_ALL = base.FINE, base.BANK, base.BANK_OF, base.KINDS_ALL
W = base.W                                           # stage 4b's block functions read their settings from here
say, for_json = base.say, base.for_json
BLOCK, PLACES_IN_A_BLOCK = base.BLOCK, base.PLACES_IN_A_BLOCK
FOUND = 0.95                                         # the second found-rate: what a limit in stage 7 rests on
SIZES = {
    "smoke": {"A": (1, 10), "B": (1_001, 1_020), "C": (2_001, 2_006), "places_seed": 21, "places": 3,
              "checks": 2, "checks_seed": 22, "out": "smoke"},
    # The registered run (docs/prereg/stage6a.md): everything fresh, everything made the long way.
    "run": {"A": (80_001, 81_000), "B": (81_001, 83_000), "C": (83_001, 84_000), "places_seed": 84_001, "places": 100,
            "checks": 200, "checks_seed": 84_002, "out": "run1"},
}
# The bars of the registered run (docs/prereg/stage6a.md, section 6).
BARS = {"F1": (29, 71), "F2": (0.94, 1.06)}
STAGE4B = ROOT / "docs" / "data" / "stage4b" / "run1"


# ---------------------------------------------------------------- the work of one block

def block_spreads(seeds):
    """Sums of squares of every filter's output, and of the oracle's, over a block of skies of set A made the long way.
    The sums are large, so a block leaves them in a file of its own."""
    names, M = W["names"], W["M"]
    total = {name: np.zeros((len(shapes.RADII), hp.nside2npix(M[name].nside))) for name in names}
    total_o = {tag: 0.0 for tag in ("fine", "low")}
    for seed in seeds:
        alm = base.waves_of(base.long_way(seed))
        for tag in total_o:
            total_o[tag] = total_o[tag] + W["oracle"][tag].scores(alm[tag]) ** 2
        for name in names:
            total[name] += M[name].maps(alm[stage4.tag_of(name)]) ** 2
    path = W["spill"] / f"sums_{seeds[0]}.npz"
    np.savez(path, **total)
    return total_o, path


def block_tops(seeds):
    """For a block of skies of set B made the long way: the highest score of each filter at each radius."""
    names = W["names"]
    tops = np.empty((len(seeds), len(names), len(shapes.RADII)))
    for n, seed in enumerate(seeds):
        alm = base.waves_of(base.long_way(seed))
        for i, name in enumerate(names):
            tops[n, i] = np.abs(base.standard(name, alm)).max(axis=1)
    return tops


# ---------------------------------------------------------------- the run

def spreads_digest(a, names):
    """SHA-256 of the frozen spreads as they are kept (float32, filter by filter in the bank's order, then the oracle's
    two), so that stage 7 can check it reads the very numbers frozen here."""
    h = hashlib.sha256()
    for key in [*(f"sig {name}" for name in names), "sig_o fine", "sig_o low"]:
        h.update(key.encode())
        h.update(np.ascontiguousarray(a[key]).tobytes())
    return h.hexdigest()


def found_at(v, share):
    """The strength at which `share` of the patterns are found: the smallest strength-to-find that at least that
    share of them do not exceed. None if there are no patterns, or if more than the rest are never found."""
    if v.size == 0:
        return None
    value = float(np.quantile(v, share, method="inverted_cdf"))
    return value if np.isfinite(value) else None


def half_found(v):
    """As in every stage before: the median of the strengths-to-find."""
    if v.size == 0:
        return None
    value = float(np.median(v))
    return value if np.isfinite(value) else None


def cmd_freeze(tag):
    cfg = SIZES[tag]
    registered = tag == "run"
    workers = int(os.environ.get("CMB_WORKERS", "1"))
    started = time.time()
    state = manifest.tree_state()
    out = (LOCAL if tag.startswith("smoke") else OUT) / cfg["out"]
    if registered:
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
    every = stage4.build_methods()
    M = {name: every[name] for name in BANK_OF}
    names = list(BANK_OF)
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
    keep_full = harness.full_mask(base.RAW / stage0.MASK)
    W.update(M=M, names=names, vec=vec, sign=sign, size_of=size_of, keys=keys, spill=local, keep_full=keep_full,
             oracle={t: harness.Oracle(S[t], vec, kinds=KINDS_ALL) for t in S},
             searched={name: harness.searched_by(M[name]) for name in names})
    say(f"stage 6a, {tag}: the bank of six, {P} places, {K} kinds, {workers} process(es); the fine setting {S['fine']}")

    # ---- A: the spread of every filter's output, on skies made the long way
    def phase_a():
        seeds = span(cfg["A"])
        total, total_o, done = None, None, 0
        for part_o, path in in_blocks(block_spreads, seeds, BLOCK, workers):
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
            say(f"A: {min(done, len(seeds)):,} skies")
        return {**{f"sig_o {t}": np.sqrt(total_o[t] / len(seeds)) for t in total_o},
                **{f"sig {name}": np.sqrt(total[name] / len(seeds)).astype(np.float32) for name in names}}

    a = saved("A", phase_a)
    digest = spreads_digest(a, names)
    W.update(sig_o={t: a[f"sig_o {t}"] for t in S},
             sigma={name: np.where(W["searched"][name], a[f"sig {name}"].astype(np.float64), 1.0) for name in names})
    del a

    # ---- B: the thresholds, from the highest scores of skies made the long way
    def phase_b():
        return {"tops": np.concatenate(list(in_blocks(block_tops, span(cfg["B"]), BLOCK, workers)))}

    tops_b = saved("B", phase_b)["tops"]
    beyond = max(1, int(round(harness.FALSE_ALARMS * len(tops_b))))
    level_own, raised = {}, {}
    for i, name in enumerate(names):
        _, raised[name], level_own[name] = harness.shared_out(tops_b[:, i], beyond)
    _, raised[BANK], thresholds = harness.shared_out(tops_b, beyond)   # the filters are the bank's, in its order
    level_bank = {m: thresholds[i] for i, m in enumerate(BANK_OF)}
    say("raised by:", "  ".join(f"{k} {v:.3f}" for k, v in raised.items()))

    # ---- the patterns: all 88 kinds at the places, as in stage 4b
    def phase_patterns():
        answers, cells, gains, done = {t: [] for t in S}, {}, {name: [] for name in names}, 0
        for answer, part_cells, part_gains in in_blocks(base.block_patterns, list(range(P)), PLACES_IN_A_BLOCK, workers):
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
             signs={name: signs_at[number_of[keys[name]]] for name in names}, squares=False)

    # ---- C: planting and false alarms, on fresh skies made the long way
    def phase_c():
        items = [("long", s) for s in span(cfg["C"])]
        needs, reach, tops, done = [], [], [], 0
        for need, r, t, _stats, _path in in_blocks(base.block_measure, items, BLOCK, workers):
            needs.append(need)
            reach.append(r)
            tops.append(t)
            done += len(r)
            say(f"C: {done} of {len(items)} skies")
        return {"need": np.concatenate(needs, axis=1), "reach": np.concatenate(reach), "tops": np.concatenate(tops)}

    c = saved("C", phase_c)

    # ---- checks by planting for real: is the short cut right for skies made the long way?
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
        need_bank = c["need"][entries.index(BANK)]                               # (skies, patterns)
        idents = span(cfg["C"])
        ok = np.flatnonzero((need_bank > 0) & np.isfinite(need_bank))
        rows = []
        for flat in np.sort(gen.choice(ok, size=cfg["checks"], replace=False)):
            e, pattern = np.unravel_index(flat, need_bank.shape)
            j, k = divmod(int(pattern), K)
            shape, radius = KINDS_ALL[k]
            sky = base.source("long", idents[e])
            drawn = harness.pattern_map(shape, radius, vec[j], FINE, False)
            found = [found_by_bank(base.waves_of(sky + sign[j] * factor * float(need_bank[e, pattern]) * drawn), j, k, sign[j])
                     for factor in stage4.CHECK_AT]
            rows.append([int(e), j, k, float(need_bank[e, pattern]), int(found[0]), int(found[1])])
        say("checks: done")
        return {"rows": np.array(rows)}

    checks = saved("checks", phase_checks)["rows"]

    # ---- the numbers
    not_hidden = answer["low"] >= stage4.NOT_HIDDEN
    n_skies = c["need"].shape[1]

    def per_kind(rule):
        out = {}
        for e, name in enumerate(entries):
            v = c["need"][e].reshape(n_skies, P, K)
            out[name] = [rule(v[:, not_hidden[:, k], k]) for k in range(K)]
        return out

    half = per_kind(half_found)
    most = per_kind(lambda v: found_at(v, FOUND))
    never = per_kind(lambda v: float(np.mean(~np.isfinite(v))) if v.size else None)
    at = {name: i for i, name in enumerate(reaches)}
    alarms = {"skies": int(len(c["reach"])), "bank": int(np.sum(c["reach"][:, at[BANK]] >= 1.0)),
              "each filter": {name: int(np.sum(c["reach"][:, at[name]] >= 1.0)) for name in names},
              "bank's reach, median": float(np.median(c["reach"][:, at[BANK]]))}
    checks_summary = {"pairs": int(len(checks)), "not_found_just_under": int(np.sum(checks[:, 4] == 0)),
                      "found_just_over": int(np.sum(checks[:, 5] == 1))}
    as_list = lambda level: [None if not np.isfinite(x) else float(x) for x in level]

    timing["whole"] = round(time.time() - started, 1)
    what = ("stage 6a's registered run: the bank of six frozen on skies made the long way, and its false-alarm rate and "
            "found-rates measured on fresh skies made the same way") if registered else f"stage 6a's {tag}: it claims nothing"
    result = {"registered": registered, "what": what,
              "settings": {t: setting._asdict() for t, setting in S.items()}, "sizes": {k: v for k, v in cfg.items() if k != "out"},
              "workers": workers, "methods": names, "bank": list(BANK_OF), "kinds": [list(k) for k in KINDS_ALL],
              "frozen": {"skies": "ours, made the long way", "spreads": {"set": cfg["A"], "sha256": digest},
                         "thresholds": {"set": cfg["B"], "skies_beyond": beyond, "raised_by": raised,
                                        "each filter alone": {name: as_list(level_own[name]) for name in names},
                                        "the bank": {m: as_list(level_bank[m]) for m in BANK_OF}}},
              "half_found_uK": half, "found95_uK": most, "never_found": never, "false_alarms": alarms,
              "checks": checks_summary, "places_not_hidden": not_hidden.sum(axis=0).tolist(),
              "floors_uK": {t: f1[t].tolist() for t in S}, "seconds": timing}
    (out / "result.json").write_text(json.dumps(for_json(result), indent=1) + "\n")
    np.savez_compressed(out / "places.npz", vec=vec, sign=sign, **{f"answer {t}": answer[t] for t in S},
                        reach=c["reach"], tops=c["tops"].astype(np.float32), checks=checks)
    manifest.write(out / "manifest.json", settings={"settings": {t: setting._asdict() for t, setting in S.items()},
                                                    "sizes": {k: v for k, v in cfg.items() if k != "out"}, "block": BLOCK, "workers": workers},
                   seeds={k: cfg[k] for k in ("A", "B", "C")} | {"places": cfg["places_seed"], "checks": cfg["checks_seed"]},
                   started=started, state=state, extra={"registered": registered})
    say(f"stage 6a's {tag} is done in {timing['whole'] / 60:.0f} minutes")


# ---------------------------------------------------------------- the registered run's predictions

def judge(tag="run1"):
    """The predictions of docs/prereg/stage6a.md, judged from the result alone (and stage 4b's, for F2)."""
    where = (LOCAL if tag.startswith("smoke") else OUT) / tag
    r = json.loads((where / "result.json").read_text())
    before = json.loads((STAGE4B / "result.json").read_text())
    kinds = [tuple(k) for k in r["kinds"]]
    as_array = lambda v: np.array([np.nan if x is None else x for x in v], dtype=float)
    ratio = as_array(r["half_found_uK"][BANK]) / as_array(before["half_found_uK"]["ours"][BANK])
    bad = ~np.isfinite(ratio) | (ratio < BARS["F2"][0]) | (ratio > BARS["F2"][1])
    finite = ratio[np.isfinite(ratio)]
    alarms, checks = r["false_alarms"], r["checks"]
    f1 = {"held": BARS["F1"][0] <= alarms["bank"] <= BARS["F1"][1], "of": alarms["skies"], "reached": alarms["bank"], "band": list(BARS["F1"])}
    f2 = {"held": bool(not bad.any()), "kinds": len(kinds), "least": float(finite.min()) if finite.size else None,
          "most": float(finite.max()) if finite.size else None, "outside": [f"{s} {rad}" for (s, rad), b in zip(kinds, bad) if b]}
    f3 = {"held": checks["pairs"] > 0 and checks["not_found_just_under"] == checks["pairs"] and checks["found_just_over"] == checks["pairs"],
          **checks}
    predictions = {"F1": f1, "F2": f2, "F3": f3}
    held = all(p["held"] for p in predictions.values())
    out = {"registered": r["registered"], "of": tag, "bars": {k: list(v) for k, v in BARS.items()}, "predictions": predictions,
           "what goes forward": {"the frozen numbers are this run's": held}}
    (where / "predictions.json").write_text(json.dumps(for_json(out), indent=1) + "\n")
    for key, v in predictions.items():
        print(key, "held" if v["held"] else "NOT HELD", json.dumps(for_json({k: x for k, x in v.items() if k != "held"}))[:600])
    print("what goes forward:", json.dumps(out["what goes forward"]))


# ---------------------------------------------------------------- reading a result

def report(tag="run1"):
    where = (LOCAL if tag.startswith("smoke") else OUT) / tag
    r = json.loads((where / "result.json").read_text())
    radii = list(shapes.RADII)
    kinds = [tuple(k) for k in r["kinds"]]
    rows_of = [*shapes.SHAPES, *shapes.THEORY]

    def show(title, values, fmt="%7.3f"):
        print(title)
        print("          " + "".join(f"{x:>7}" for x in radii))
        for shape in rows_of:
            cells = []
            for rad in radii:
                v = values[kinds.index((shape, rad))] if (shape, rad) in kinds else None
                cells.append("      -" if v is None else fmt % v)
            print(f"  {shape:8}" + "".join(cells))
        print()

    print(r["what"])
    print("processes", r["workers"], "| seconds", r["seconds"])
    fr = r["frozen"]
    print("frozen on", fr["skies"], "| spreads from", fr["spreads"]["set"], "sha256", fr["spreads"]["sha256"][:16], "...",
          "| thresholds from", fr["thresholds"]["set"], "| raised by", {k: round(v, 4) for k, v in fr["thresholds"]["raised_by"].items()})
    print()
    show("the bank's half-found strength, µK", r["half_found_uK"][BANK], "%7.0f")
    show("the strength at which the bank finds 95%, µK", r["found95_uK"][BANK], "%7.0f")
    show("the share the bank never finds", r["never_found"][BANK], "%7.3f")
    show("the oracle (low reading), half-found, µK", r["half_found_uK"]["oracle low"], "%7.0f")
    if STAGE4B.exists():
        before = json.loads((STAGE4B / "result.json").read_text())
        mine, theirs = r["half_found_uK"][BANK], before["half_found_uK"]["ours"][BANK]
        show("the bank's half-found strength over stage 4b's (its planting skies, the short way's calibration)",
             [None if a is None or b is None else a / b for a, b in zip(mine, theirs)])
    a = r["false_alarms"]
    print(f"false alarms: the bank {a['bank']} of {a['skies']} skies ({100 * a['bank'] / a['skies']:.1f}%); each filter alone",
          a["each filter"], "; the bank's reach, median", round(a["bank's reach, median"], 3))
    print("checks by planting for real:", r["checks"])
    print("places not hidden, least to most over the kinds:", min(r["places_not_hidden"]), "to", max(r["places_not_hidden"]))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command in ("smoke", "run"):
        cmd_freeze(command)
    elif command == "judge":
        judge(*sys.argv[2:3])
    elif command == "report":
        report(*sys.argv[2:3])
    else:
        sys.exit(__doc__)
