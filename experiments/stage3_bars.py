"""Stage 3: every bar against a result's own uncertainty (docs/prereg/stage3.md, "After the pilot").

    python -m experiments.stage3_bars pilot data/derived/working/pod/s3-pilot

How far is the nearest value of each prediction from its bar, counted in the result's own uncertainty on that value?
It is rough, it is made on a result that claims nothing, and it claims nothing itself. It says which bars a run could
miss by luck, before the run is made.

The uncertainty of a ratio of two half-found strengths is put together from two parts.

- **The thresholds,** which rest on set B. Its skies are drawn again with replacement, 1,000 times, and every rule's
  thresholds are worked out afresh each time, so that what two rules owe to the same skies moves together. A change
  in a threshold moves a half-found strength by a little more than its own share; how much more is read off the
  matched filters, which the run scores under two sets of thresholds.
- **The skies and the places of set C.** Both are drawn again with replacement, 300 times.

Left out as small: the luck of set A, whose spreads divide the scores of sets B and C alike.

The chance that a run of four times the size misses a bar is worked out with that run's uncertainty taken as half
this result's, and with the true value known only as well as this result knows it. Over the six nearest kinds of a
prediction the chances are joined as if they were independent, which overstates them a little.

It reads a run's saved arrays (`B.npz`, `C.npz`), which stay on the local disk.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
from math import erf, sqrt
from pathlib import Path

import numpy as np

from cmb_analysis import harness, rng, shapes
from experiments import stage3 as s3

SEED = 23                                            # a building seed, stream "resampling"
DRAWS_B, DRAWS_C = 1000, 300
NEXT_OVER_THIS = 0.5                                 # the next run's uncertainty over this one's: four times the size
NEAREST = 6


def bars(tag, arrays):
    r = json.loads((s3.OUT / tag / "result.json").read_text())
    arrays = Path(arrays)
    with np.load(arrays / "B.npz") as z:
        tops, tops_together = z["tops"], z["tops_together"]
    with np.load(arrays / "C.npz") as z:
        need = z["need"]
    with np.load(s3.OUT / tag / "places.npz") as z:
        answer = z["answer"]
    names, kinds, radii, P = r["methods"], harness.PAIRS, list(shapes.RADII), r["places"]
    index = {name: i for i, name in enumerate(names)}
    entries = [*s3.SIMPLE, *s3.MATCHED, *[m + s3.ONE for m in s3.MATCHED], *s3.EITHER, s3.BANK + s3.ONE, *s3.TOGETHER, "oracle"]
    where = {name: i for i, name in enumerate(entries)}
    n_c = need.shape[1]
    need = need.reshape(len(entries), n_c, P, len(kinds))
    n_b = len(tops)
    beyond = max(1, int(round(harness.FALSE_ALARMS * n_b)))
    table = r["table"]
    floors = lambda name: np.array([row["not hidden"]["floors"] if row["not hidden"]["floors"] is not None else np.inf for row in table[name]])
    mark = np.array([floors(f"M4 {shape}")[k] for k, (shape, _) in enumerate(kinds)])
    bank_members = [index[m] for m in s3.BANK_OF]
    gen = rng.stream(SEED, "resampling")

    def thresholds(sel):
        """Every rule's thresholds by radius from these skies of set B, as the run works them out."""
        out = {name: harness.shared_out(tops[sel][:, index[name]], beyond)[2] for name in [*s3.SIMPLE, *s3.MATCHED]}
        of_the_bank = harness.shared_out(tops[sel][:, bank_members], beyond)[2]
        out.update({"bank " + m: of_the_bank[i] for i, m in enumerate(s3.BANK_OF)})
        out["bank one"] = np.full(len(radii), harness.reached_by(tops[sel][:, bank_members].max(axis=(1, 2)), beyond))
        out.update({rule: harness.shared_out(tops_together[sel][:, i], beyond)[2] for i, rule in enumerate(s3.TOGETHER)})
        return out

    drawn = [thresholds(gen.integers(0, n_b, n_b)) for _ in range(DRAWS_B)]
    with np.errstate(divide="ignore"):
        log = {key: np.log(np.array([d[key] for d in drawn])) for key in drawn[0]}          # (draws, radii)

    # How much a threshold's change moves a half-found strength: read off the mark, scored by radius and under one threshold.
    moves = []
    for k, (shape, radius) in enumerate(kinds):
        name = f"M4 {shape}"
        by, one = r["threshold"]["by_radius"][name][radii.index(radius)], r["threshold"]["one"][name]
        h_by, h_one = floors(name)[k], floors(name + s3.ONE)[k]
        if by is not None and np.isfinite(h_by) and np.isfinite(h_one) and abs(np.log(by / one)) > 0.03:
            moves.append(np.log(h_by / h_one) / np.log(by / one))
    kappa = float(np.median(moves))

    size = np.array([harness.pattern_size(shape, radius) for shape, radius in kinds])
    near = lambda k: int(np.argmin(np.abs(np.log(np.array(radii) / size[k]))))   # the filter of a disk's sizes nearest the pattern's
    own = lambda k: radii.index(kinds[k][1])
    of_mark = lambda k: (f"M4 {kinds[k][0]}", own(k))
    of_bank = lambda k: (("bank M4 " + kinds[k][0]) if ("M4 " + kinds[k][0]) in s3.BANK_OF else "bank M4 disk", own(k))
    below = lambda x: 0.5 * (1 + erf(x / sqrt(2)))

    def skies_and_places(num, den, k):
        sel = np.flatnonzero(answer[:, k] >= s3.NOT_HIDDEN)
        a, b = need[where[num]][:, sel, k].astype(float), need[where[den]][:, sel, k].astype(float)
        out = []
        for _ in range(DRAWS_C):
            i, j = gen.integers(0, n_c, n_c)[:, None], gen.integers(0, len(sel), len(sel))[None, :]
            out.append(np.log(np.median(a[i, j]) / np.median(b[i, j])))
        return float(np.std(out, ddof=1))

    lines = []

    def line(what, bar, side, num, den, t_num, t_den, ks):
        """side +1: the value is to stay under the bar; -1: over it."""
        values = floors(num)[ks] / (mark[ks] if den == "mark" else floors(den)[ks])
        rows = []
        for value, k in zip(values, ks):
            if not np.isfinite(value):
                continue
            moved = log[t_num(k)[0]][:, t_num(k)[1]] - (log[t_den(k)[0]][:, t_den(k)[1]] if t_den is not None else 0.0)
            rows.append((side * (bar - value) / value, float(value), int(k), float(np.std(moved, ddof=1))))
        rows.sort()
        holds, shown = 1.0, []
        for gap, value, k, of_thresholds in rows[:NEAREST]:
            u = float(np.hypot(kappa * of_thresholds, skies_and_places(num, f"M4 {kinds[k][0]}" if den == "mark" else den, k)))
            miss = below(-gap / (u * sqrt(1 + NEXT_OVER_THIS ** 2)))
            holds *= 1 - miss
            shown.append({"kind": f"{kinds[k][0]} {kinds[k][1]}", "value": value, "uncertainty": u, "away": gap / u, "miss": miss})
        lines.append({"what": what, "bar": bar, "miss": 1 - holds, "nearest": shown})
        first = shown[0]
        print("%-44s %5.2f  %-11s %6.3f  %4.1f%%  %5.1f  %5.1f%%" % (what, bar, first["kind"], first["value"], 100 * first["uncertainty"],
                                                                 first["away"], 100 * (1 - holds)))

    sh, rd = np.array([s for s, _ in kinds]), np.array([x for _, x in kinds])
    every = np.arange(len(kinds))
    edged, smooth = np.flatnonzero(np.isin(sh, s3.EDGED)), np.flatnonzero(np.isin(sh, s3.SMOOTH))
    one = lambda k: ("bank one", 0)
    B_ = s3.BARS
    print(f"{tag}: set B of {n_b} skies ({beyond} beyond a level), set C of {n_c}, {P} places; a threshold's change moves a half-found "
          f"strength by {kappa:.2f} of its share")
    print("%-44s %5s  %-11s %6s  %5s  %5s  %6s" % ("", "bar", "nearest", "value", "its u", "u away", "misses"))
    line("P1 the bank over the mark, at most", B_["P1"], +1, s3.BANK, "mark", of_bank, of_mark, every)
    for shape in s3.EDGED:
        ks = np.flatnonzero(sh == shape)
        line(f"P2a the mark over the oracle, {shape}, at least", B_["P2a"][0], -1, f"M4 {shape}", "oracle", of_mark, None, ks)
        line(f"P2a the mark over the oracle, {shape}, at most", B_["P2a"][1], +1, f"M4 {shape}", "oracle", of_mark, None, ks)
    line("P2b by radius over one threshold, smooth", B_["P2b_smooth"], +1, s3.BANK, s3.BANK + s3.ONE, of_bank, one,
         np.flatnonzero(np.isin(sh, s3.SMOOTH) & (rd >= 45)))
    line("P2b by radius over one threshold, edged", B_["P2b_edged"], +1, s3.BANK, s3.BANK + s3.ONE, of_bank, one, edged)
    line("P3a the edge finder over the mark", B_["P3a"], +1, "M5 edge finder", "mark", lambda k: ("M5 edge finder", near(k)), of_mark,
         np.flatnonzero(np.isin(sh, ("disk", "edge025", "edge1"))))
    line("P3b the Mexican hat over the mark, bump", B_["P3b"], +1, "M2 Mexican hat", "mark", lambda k: ("M2 Mexican hat", near(k)), of_mark,
         np.flatnonzero(sh == "bump"))
    bands = {"edge1": np.flatnonzero(sh == "edge1"), "bump": np.flatnonzero((sh == "bump") & (rd <= 60))}
    for shape, ks in bands.items():
        rule = f"three bands, {shape}"
        line(f"P4a three bands over the mark, {shape}", B_["P4a"], -1, rule, "mark", lambda k, rule=rule: (rule, own(k)), of_mark, ks)
    for rule in s3.PAIRS_OF:
        line(f"P4b {rule} over the mark", B_["P4b"], -1, rule, "mark", lambda k, rule=rule: (rule, near(k)), of_mark, every)
    line("P5 the bank over the disk average, edged", B_["P5_edged"], +1, s3.BANK, "M0 disk average", of_bank,
         lambda k: ("M0 disk average", near(k)), edged)
    line("P5 the bank over the disk average, smooth", B_["P5_smooth"], +1, s3.BANK, "M0 disk average", of_bank,
         lambda k: ("M0 disk average", near(k)), smooth)
    print("as registered, before the amendments:")
    for shape, ks in bands.items():
        rule = f"three bands, {shape}"
        line(f"  P4a three bands over the mark, {shape}", s3.AS_REGISTERED["P4a"], -1, rule, "mark", lambda k, rule=rule: (rule, own(k)), of_mark, ks)
    for rule in s3.PAIRS_OF:
        line(f"  P4b {rule} over the bank", s3.AS_REGISTERED["P4b_of_the_bank"], -1, rule, s3.BANK, lambda k, rule=rule: (rule, near(k)), of_bank, every)
    out = s3.OUT / tag / "bars.json"
    out.write_text(json.dumps({"what": "every bar against this result's own uncertainty; rough, and it claims nothing",
                               "seed": SEED, "draws": [DRAWS_B, DRAWS_C], "a_threshold_moves_a_strength_by": kappa,
                               "next_run_uncertainty_over_this": NEXT_OVER_THIS, "lines": lines}, indent=1) + "\n")
    print("written:", out.relative_to(s3.ROOT))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    bars(sys.argv[1], sys.argv[2])
