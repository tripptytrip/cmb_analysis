"""Stage 4a: the look's numbers against their own uncertainty, before anything is registered on them.

    python -m experiments.stage4_bars look1 data/derived/working/pod/s4-look

For each ratio of two half-found strengths that a prediction could rest on: its value for every kind, and how
uncertain that value is in the result it comes from. It is rough, it is made on a result that claims nothing, and it
claims nothing itself. Stage 3 learned to measure this before a run and not to guess it (docs/decisions.md D7).

The uncertainty of a ratio is put together from two parts, as in `experiments/stage3_bars.py`.

- **The thresholds,** which rest on set B. Its skies are drawn again with replacement, 1,000 times, and every
  method's and bank's thresholds are worked out afresh each time, so that what two of them owe to the same skies
  moves together. A threshold's change moves a half-found strength by a little more than its own share (1.13 of it,
  as stage 3 measured).
- **The skies and the places of set C.** Both are drawn again with replacement, 300 times.

Left out as small: the luck of set A, whose spreads divide the scores of sets B and C alike.

It reads a result's saved arrays (`B.npz`, `C.npz`), which stay on the local disk.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
from pathlib import Path

import numpy as np

from cmb_analysis import harness, rng, shapes
from experiments import stage4 as s4

SEED = 25                                            # a building seed, stream "resampling"
DRAWS_B, DRAWS_C = 1000, 300
KAPPA = 1.13                                         # how much of a threshold's change a half-found strength takes (stage 3)


def bars(tag, arrays):
    base = (s4.LOCAL if tag in ("smoke", "blocks") else s4.OUT) / tag
    r = json.loads((base / "result.json").read_text())
    arrays = Path(arrays)
    with np.load(arrays / "B.npz") as z:
        tops = z["tops"]
    with np.load(arrays / "C.npz") as z:
        need = z["need"]
    with np.load(base / "places.npz") as z:
        answer = z["answer low"]
    names, banks, kinds, radii, P = r["methods"], r["banks"], harness.PAIRS, list(shapes.RADII), r["places"]
    sharp = tuple(r["sharp"])
    index = {name: i for i, name in enumerate(names)}
    entries = [*names, *banks, "oracle fine", "oracle low"]
    where = {name: i for i, name in enumerate(entries)}
    n_c = need.shape[1]
    need = need.reshape(len(entries), n_c, P, len(kinds))
    n_b = len(tops)
    beyond = max(1, int(round(harness.FALSE_ALARMS * n_b)))
    T = r["table"]
    value = lambda name: np.array([row["not hidden"]["uK"] if row["not hidden"]["uK"] is not None else np.inf for row in T[name]])
    mark_name = lambda shape, fine=True: f"M4 {shape} fine" if fine and shape in sharp else f"M4 {shape} low"
    gen = rng.stream(SEED, "resampling")

    def thresholds(sel):
        out = {name: harness.shared_out(tops[sel][:, index[name]], beyond)[2] for name in names}
        for bank, members in banks.items():
            of_bank = harness.shared_out(tops[sel][:, [index[m] for m in members]], beyond)[2]
            out.update({(bank, m): of_bank[i] for i, m in enumerate(members)})
        return out

    drawn = [thresholds(gen.integers(0, n_b, n_b)) for _ in range(DRAWS_B)]
    with np.errstate(divide="ignore"):
        log = {key: np.log(np.array([d[key] for d in drawn])) for key in drawn[0]}          # (draws, radii)

    size = np.array([harness.pattern_size(shape, radius) for shape, radius in kinds])
    near = lambda k: int(np.argmin(np.abs(np.log(np.array(radii) / size[k]))))   # the filter of a disk's sizes nearest the pattern's
    own = lambda k: radii.index(kinds[k][1])

    def rests_on(entry, k):
        """The threshold a kind's finding by this entry rests on: its key and the filter's place in the list of
        radii. None for the oracle, whose threshold is fixed."""
        shape = kinds[k][0]
        if entry.startswith("oracle"):
            return None
        if entry in banks:
            for member in (f"M4 {shape} fine", f"M4 {shape} low", "M4 disk fine", "M4 disk low"):
                if member in banks[entry]:
                    return (entry, member), own(k)
        if entry.startswith("M5"):
            return entry, near(k)
        return entry, own(k)

    def of_thresholds(num, den, k):
        moved = 0.0
        for entry, way in ((num, 1.0), (den, -1.0)):
            on = rests_on(entry, k) if entry is not None else None
            if on is not None:
                moved = moved + way * log[on[0]][:, on[1]]
        return float(np.std(moved, ddof=1)) if np.ndim(moved) else 0.0

    def of_skies_and_places(num, den, k):
        sel = np.flatnonzero(answer[:, k] >= s4.NOT_HIDDEN)
        a = need[where[num]][:, sel, k].astype(float)
        b = need[where[den]][:, sel, k].astype(float) if den is not None else None
        out = []
        for _ in range(DRAWS_C):
            i, j = gen.integers(0, n_c, n_c)[:, None], gen.integers(0, len(sel), len(sel))[None, :]
            top, bottom = float(np.median(a[i, j])), (float(np.median(b[i, j])) if b is not None else 1.0)
            if top > 0 and bottom > 0 and np.isfinite(top) and np.isfinite(bottom):   # a tiny sample can give a median of nothing
                out.append(np.log(top / bottom))
        return float(np.std(out, ddof=1)) if len(out) > 1 else float("nan")

    lines = []

    def line(what, num, den, ks):
        """`num` and `den` name an entry, or are functions of the shape that name one; `den` None is the strength itself."""
        rows = []
        for k in ks:
            shape, radius = kinds[k]
            n = num(shape) if callable(num) else num
            d = den(shape) if callable(den) else den
            v = value(n)[k] / (value(d)[k] if d is not None else 1.0)
            if not np.isfinite(v):
                continue
            u = float(np.hypot(KAPPA * of_thresholds(n, d, k), of_skies_and_places(n, d, k)))
            rows.append({"kind": f"{shape} {radius}", "value": float(v), "uncertainty": u})
        if not rows:
            return
        low, high = min(rows, key=lambda x: x["value"]), max(rows, key=lambda x: x["value"])
        lines.append({"what": what, "rows": rows})
        us = [x["uncertainty"] for x in rows]
        print("%-62s %7.3f (%-10s) to %7.3f (%-10s)   u %4.1f%% to %4.1f%%" % (
            what, low["value"], low["kind"], high["value"], high["kind"], 100 * min(us), 100 * max(us)))

    sh = np.array([s for s, _ in kinds])
    every = np.arange(len(kinds))
    of = lambda *shapes_: np.flatnonzero(np.isin(sh, shapes_))
    others = tuple(s for s in shapes.SHAPES if s not in sharp)
    print(f"{tag}: set B of {n_b} skies ({beyond} beyond a level), set C of {n_c}, {P} places")
    for shape in sharp:
        line(f"the oracle, fine over low, {shape}", "oracle fine", "oracle low", of(shape))
    line("the oracle, fine over low, the other four shapes", "oracle fine", "oracle low", of(*others))
    for shape in sharp:
        line(f"the mark over the oracle, fine, {shape}", f"M4 {shape} fine", "oracle fine", of(shape))
    line("the mark over the oracle, low, shapes with an edge", lambda s: f"M4 {s} low", "oracle low", of("disk", "edge025", "edge1", "edge3"))
    for shape in sharp:
        line(f"the mark, fine over low, {shape}", f"M4 {shape} fine", f"M4 {shape} low", of(shape))
    for shape in sharp:
        line(f"the bank of six over the bank of five at low, {shape}", "bank of six", "bank of five, low", of(shape))
    line("the bank of six over the bank of five at low, the other four", "bank of six", "bank of five, low", of(*others))
    line("the bank of six over the bank of five with a fine disk, edge025", "bank of six", "bank of five, fine disk", of("edge025"))
    line("the bank of six over the bank of five with a fine disk, the rest", "bank of six", "bank of five, fine disk", of(*(s for s in shapes.SHAPES if s != "edge025")))
    line("the bank of six over the mark, sharp shapes", "bank of six", mark_name, of(*sharp))
    line("the bank of six over the mark, the other four", "bank of six", mark_name, of(*others))
    line("the edge finder, fine, over the mark, sharp shapes", "M5 fine", mark_name, of(*sharp))
    line("the bank of six itself, in µK (every kind)", "bank of six", None, every)
    line("the bank of five at low itself, in µK (every kind)", "bank of five, low", None, every)
    out = base / "bars.json"
    out.write_text(json.dumps({"what": "the look's ratios against their own uncertainty; rough, and it claims nothing",
                               "seed": SEED, "draws": [DRAWS_B, DRAWS_C], "a_threshold_moves_a_strength_by": KAPPA,
                               "lines": lines}, indent=1) + "\n")
    print("written:", out.relative_to(s4.ROOT))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    bars(sys.argv[1], sys.argv[2])
