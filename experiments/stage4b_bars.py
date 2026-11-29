"""Stage 4b: the look's numbers against their own uncertainty, before anything is registered on them.

    python -m experiments.stage4b_bars look1 data/derived/working/pod/s4b-look

For each ratio a prediction of the registered run could rest on: its value for every kind, and how uncertain that
value is in the look. Rough, made on a result that claims nothing, and claiming nothing itself. Stage 3 learned to
measure this and not to guess it (docs/decisions.md D7).

- **Planck's skies over ours, and the long way over the short way.** The skies of each set, and the places (the same
  draw for both sets, since both carry the same patterns), are drawn again with replacement, 300 times. The two sets
  share their thresholds, so the thresholds' luck mostly cancels and is left out. For the long way over the short
  way the skies are drawn in pairs, since each long-way sky is a short-way sky's twin.
- **The theory's shapes, the bank over the mark.** As `experiments/stage4_bars.py`: the skies and places drawn again,
  and the thresholds' luck from set B's skies drawn again 1,000 times, a threshold's change moving a half-found
  strength by 1.13 of its share (stage 3).
- **The bank's reach,** Planck's median over ours: the skies drawn again.

It reads the look's arrays (`B.npz`, `C.npz`, `planck.npz`, `long.npz`, `short.npz`), which stay on the local disk.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
from pathlib import Path

import numpy as np

from cmb_analysis import harness, rng, shapes
from experiments import stage4, stage4b

SEED = 27                                            # a building seed, stream "resampling"
DRAWS, DRAWS_B = 300, 1000
KAPPA = 1.13


def bars(tag, arrays):
    base = stage4b.OUT / tag
    r = json.loads((base / "result.json").read_text())
    arrays = Path(arrays)
    load = lambda name: dict(np.load(arrays / f"{name}.npz"))
    sets = {name: load(name) for name in ("C", "planck", "long", "short")}
    sets["ours"] = sets.pop("C")
    tops_b = load("B")["tops"]
    with np.load(base / "places.npz") as z:
        answer = z["answer low"]
    names, kinds = r["methods"], [tuple(k) for k in r["kinds"]]
    P, K = answer.shape
    entries = [*names, stage4b.BANK, "oracle fine", "oracle low"]
    where = {name: i for i, name in enumerate(entries)}
    need = {kind: s["need"].reshape(len(entries), s["need"].shape[1], P, K) for kind, s in sets.items()}
    not_hidden = answer >= stage4.NOT_HIDDEN
    gen = rng.stream(SEED, "resampling")
    lines = []

    def median(v):
        m = float(np.median(v)) if v.size else np.nan
        return m if np.isfinite(m) and m > 0 else np.nan

    def paired_ratio(entry_a, set_a, entry_b, set_b, k, pairs=False):
        """A ratio of two half-found strengths for kind k, and its uncertainty: the skies of each set and the places
        drawn again (the places alike for both; the skies alike too if the sets are pairs)."""
        sel = np.flatnonzero(not_hidden[:, k])
        a, b = need[set_a][where[entry_a]][:, sel, k].astype(float), need[set_b][where[entry_b]][:, sel, k].astype(float)
        value = median(a) / median(b)
        out = []
        for _ in range(DRAWS):
            j = gen.integers(0, len(sel), len(sel))[None, :]
            ia = gen.integers(0, a.shape[0], a.shape[0])[:, None]
            ib = ia if pairs else gen.integers(0, b.shape[0], b.shape[0])[:, None]
            out.append(np.log(median(a[ia, j]) / median(b[ib, j])))
        out = np.array(out)
        out = out[np.isfinite(out)]
        return value, (float(np.std(out, ddof=1)) if out.size > 2 else np.nan)

    def line(what, rows):
        rows = [x for x in rows if np.isfinite(x["value"])]
        if not rows:
            return
        lines.append({"what": what, "rows": rows})
        low, high = min(rows, key=lambda x: x["value"]), max(rows, key=lambda x: x["value"])
        us = [x["uncertainty"] for x in rows if np.isfinite(x["uncertainty"])]
        print("%-58s %7.3f (%-10s) to %7.3f (%-10s)   u %4.1f%% to %4.1f%%" % (what, low["value"], low["kind"], high["value"], high["kind"],
                                                                         100 * min(us), 100 * max(us)))

    label = lambda k: f"{kinds[k][0]} {kinds[k][1]}"
    six = [k for k, (shape, _) in enumerate(kinds) if shape in shapes.SHAPES]
    theory = [k for k, (shape, _) in enumerate(kinds) if shape in shapes.THEORY]
    mark = lambda k: stage4.mark_of(kinds[k][0]) if kinds[k][0] in shapes.SHAPES else f"M4 {kinds[k][0]} low"

    print(f"{tag}: our planting skies {need['ours'].shape[1]}, Planck's {need['planck'].shape[1]}, paired {need['long'].shape[1]}; {P} places")
    for entry in (stage4b.BANK, "oracle fine", "oracle low"):
        rows = []
        for k in range(K):
            v, u = paired_ratio(entry, "planck", entry, "ours", k)
            rows.append({"kind": label(k), "value": v, "uncertainty": u})
        line(f"{entry}, Planck's skies over ours", rows)
    for entry in (stage4b.BANK, "oracle fine", "oracle low"):
        rows = []
        for k in range(K):
            v, u = paired_ratio(entry, "long", entry, "short", k, pairs=True)
            rows.append({"kind": label(k), "value": v, "uncertainty": u})
        line(f"{entry}, the long way over the short way (paired)", rows)

    # the theory's shapes: the bank over the mark, with the thresholds' luck
    index = {name: i for i, name in enumerate(names)}
    beyond = max(1, int(round(harness.FALSE_ALARMS * len(tops_b))))
    bank_members = [index[m] for m in stage4b.BANK_OF]

    def thresholds(sel):
        out = {name: harness.shared_out(tops_b[sel][:, index[name]], beyond)[2] for name in names}
        of_bank = harness.shared_out(tops_b[sel][:, bank_members], beyond)[2]
        out.update({("bank", m): of_bank[i] for i, m in enumerate(stage4b.BANK_OF)})
        return out

    drawn = [thresholds(gen.integers(0, len(tops_b), len(tops_b))) for _ in range(DRAWS_B)]
    with np.errstate(divide="ignore"):
        log = {key: np.log(np.array([d[key] for d in drawn])) for key in drawn[0]}
    radii = list(shapes.RADII)
    for what, ks in (("the bank over the mark, the theory's shapes, in our skies", theory),
                     ("the bank over the mark, the six shapes, in our skies", six)):
        rows = []
        for k in ks:
            shape, radius = kinds[k]
            v, u_sky = paired_ratio(stage4b.BANK, "ours", mark(k), "ours", k, pairs=True)
            if shape in stage4.SHARP:
                member = f"M4 {shape} fine"
            elif f"M4 {shape} low" in stage4b.BANK_OF:
                member = f"M4 {shape} low"
            else:
                member = "M4 ramp low"                     # the theory's shapes: the ramp's filter is the nearest member
            i = radii.index(radius)
            moved = log[("bank", member)][:, i] - log[mark(k)][:, i]
            u = float(np.hypot(KAPPA * np.std(moved, ddof=1), u_sky))
            rows.append({"kind": label(k), "value": v, "uncertainty": u})
        line(what, rows)

    at = {name: i for i, name in enumerate([*names, stage4b.BANK])}
    reach = {kind: s["reach"][:, at[stage4b.BANK]] for kind, s in sets.items()}
    draws = [np.median(gen.choice(reach["planck"], reach["planck"].size)) / np.median(gen.choice(reach["ours"], reach["ours"].size))
             for _ in range(DRAWS)]
    value = float(np.median(reach["planck"]) / np.median(reach["ours"]))
    print("the bank's reach, Planck's median over ours: %.4f, give or take %.4f" % (value, np.std(draws, ddof=1)))
    paired = reach["long"] / reach["short"]
    print("the bank's reach, the long way over the short, sky by sky: median %.4f (%.4f to %.4f)" % (np.median(paired), paired.min(), paired.max()))
    out = base / "bars.json"
    out.write_text(json.dumps(stage4b.for_json({"what": "the look's ratios against their own uncertainty; rough, and it claims nothing",
                                                "seed": SEED, "draws": [DRAWS, DRAWS_B], "lines": lines,
                                                "reach": {"planck over ours": [value, float(np.std(draws, ddof=1))],
                                                          "long over short": [float(np.median(paired)), float(paired.min()), float(paired.max())]}}),
                              indent=1) + "\n")
    print("written:", out.relative_to(stage4b.ROOT))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    bars(sys.argv[1], sys.argv[2])
