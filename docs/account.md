# Round imprints in the Planck sky: the account

**Written:** 2026-12-01, at the end of the search (stage 8). It tells the search as one story. The decisions log
(`docs/decisions.md`, D1 to D19) holds every step as it was taken, and every result is in `docs/data/` as it came out.

## The question

If our universe is one bubble among many, a collision with a neighbour early on could have left a round mark on the
microwave background: a disk of slightly different temperature, up to tens of degrees across. We asked whether
Planck's cleaned map of the sky holds such a mark and, if it holds none, how strong one could be and still have
escaped.

The theory, read at the start of stage 4 (`docs/theory-edge.md`, D9), predicts the mark's shape: no jump at its edge,
but a ramp rising from the edge inwards, its kink rounded over about a degree. The search looked for that shape, for
the theory's other form (the squared start), and for six shapes spanning every sharpness of edge: a disk with a sharp
edge, disks blurred by 0.25°, 1° and 3°, a ramp, and a smooth bump. Each at eleven sizes, from 2° to 90° in radius:
88 kinds in all, either sign.

## Searching without looking

The real sky was the one thing never to be tuned on. Everything was built and tested on simulated skies, each made
from a numbered seed and used once (`docs/seeds.md`), with every test written down before it was run
(`docs/prereg/`).

- **Stage 0.** Our empty skies agree with the real one in its spectrum, its spread and its noise, as far as a check
  that can see about 5% in strength can tell (D2, D3).
- **Stage 1.** The harness measures what the best possible test, told where and what the pattern is, predicts (D4, D5).
- **Stages 2 and 3.** Of the methods tried, one bank of matched filters, one per shape, does nearly everything; methods
  agreeing with one another find no more (D6 to D8).
- **Stage 4.** Reading fine detail, to multipole 1024 on a finer map, lets the bank find a sharp-edged disk at a little
  over half the strength (D9, D10). Planck's own simulated skies, made through Planck's processing, behave like ours
  for the bank, and the real sky is like our skies at that fineness (D11, D12). The theory's shapes need at most 7%
  more from the bank than from filters made for them.
- **Stage 5,** a learned detector, was left out: the bank is within 8% of a filter told the shape, and what separates
  that filter from the best possible test is the cost of searching the whole sky, which no detector escapes.

## The freeze

Before the real sky was read, everything was written down (`docs/freeze.md`; D13 to D17):

- **The bank of six filters,** with its spreads and thresholds set on fresh skies made the way the real sky is
  processed. It gives a false alarm in 40 of 1,000 fresh empty skies: about 1 in 25.
- **What it finds:** for all 88 kinds, the strength at which it finds half of the patterns, and the strength at which it
  finds 95 of 100.
- **The checks on a candidate:** the same score in Planck's three other cleaned maps, in the two halves of the
  mission, at the frequencies where the background is strongest and the foregrounds faint, and in WMAP's map; and the
  mask. A true pattern passes all thirteen verdicts at least 87 times in 100. They tell the microwave background from
  what is not: noise, foregrounds, one map's processing. Nothing can tell a pattern from a chance fluctuation of the
  background once the search has found it on the same map; a look showed that the plan's band check cannot either
  (D16). Only the false-alarm rate does that.

## The result

The real sky was read once by the frozen code (stage 7, D18). **No filter reached its threshold anywhere: there is no
candidate.** So no round pattern of these shapes and sizes, of either sign, at a place the mask does not hide, is as
strong as this (µK), since one would have given a candidate 95 times in 100:

| | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sharp disk | 123 | 102 | 78 | 65 | 56 | 45 | 41 | 35 | 30 | 27 | 24 |
| disk blurred by 0.25° | 181 | 148 | 113 | 95 | 80 | 65 | 59 | 50 | 44 | 39 | 35 |
| 1° edge | 281 | 220 | 163 | 137 | 115 | 94 | 86 | 72 | 63 | 57 | 51 |
| 3° edge | 497 | 320 | 217 | 177 | 150 | 123 | 112 | 95 | 84 | 75 | 68 |
| ramp | 369 | 307 | 261 | 235 | 217 | 206 | 203 | 208 | 216 | 239 | 332 |
| bump | 451 | 377 | 322 | 296 | 276 | 263 | 257 | 259 | 271 | 300 | 450 |
| **rounded ramp (the theory's shape)** | 428 | 332 | 269 | 239 | 220 | 207 | 204 | 208 | 216 | 239 | 332 |
| squared start (the theory's other form) | 460 | 363 | 303 | 276 | 253 | 239 | 231 | 234 | 240 | 250 | 306 |

**What this does not show.** The limits are averaged over the places the mask leaves in view; near its edge a pattern
would need to be stronger, and behind it nothing can be said. They hold at the eleven sizes searched. They are for one
pattern in a sky. They say how strong a mark could be and still have escaped, not whether a collision happened: the
theory does not fix the strength.

## Afterwards: how close the real sky came (two looks, D19 and D21)

Outside the freeze, and claiming nothing. The bank's nearest approach to a threshold in the real sky was 95% of one,
which 171 of 1,000 empty skies pass: an ordinary sky. Filter by filter and radius by radius the real sky is ordinary too
(D21): its fine detail is as our skies', at every radius. The Cold Spot, known since 2004, is where the bump's and the
ramp's filters came nearest, an ordinary maximum for this bank; the 3° edge came nearest at 60°. What does stand out is
the largest scales: the smooth filters at 30° to 90° see a real sky well below our skies' typical strength, the side of
the low spread stage 4b saw (D12) and of the low power at the largest scales Planck's own papers report.

*Corrected 2026-12-01:* D19 first read the fine detail as running low; that came from setting the real sky against the
bank's thresholds and the empty skies against each filter's own, and D21 corrected it.

## What went wrong on the way, and was mended in the open

- Stage 0's first run missed one of the check's own tests by one sky; it was diagnosed, amended and repeated on fresh
  seeds, both runs kept (D2, D3).
- Stage 3: two bars of mine were mended before the run, on the pilot's measured uncertainty (D7).
- Stage 4b: two starts of the registered run were lost to a pod's memory and then its disk before the run was made;
  nothing was read from either (D12). Its result also labelled itself as a look; the labels were left as they came out
  and explained.
- Stage 6b: planting found the frequency maps' beams handled in the wrong order, before any rule was computed; the mask
  check's first rule failed true patterns and was amended before use; the number of verdicts was miscounted and
  corrected (D15, D17).
- The seeds of two registered runs were entered in the ledger only after their runs (D12, D14).
- The first look after stage 7 compared the real sky and the empty skies against different thresholds, filter by
  filter, and read a shortfall into it; the second look found and corrected it (D19, D21).

## Cost

Pods, each agreed with the owner first: $12.59 in all (stage 2 $0.24, stage 3 $0.23, stage 4a $1.73, stage 4b $6.98
with its two lost starts, stage 6a $3.41). Everything else ran on this machine.

## Where things are

`docs/plan.md` (the plan as agreed), `docs/decisions.md` (D1 to D19), `docs/prereg/` (every preregistration, with its
dated notes), `docs/freeze.md`, `docs/seeds.md`, `docs/data/` (every result as it came out), `experiments/` and
`cmb_analysis/` (the code), `cloud/` (the pods), `data/SOURCES.tsv` (every file read, with its SHA-256; not in the
repository).
