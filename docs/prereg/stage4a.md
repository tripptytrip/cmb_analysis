# Preregistration: stage 4a — does fine detail earn its place in the bank?

**Written:** 2026-11-28, after stage 4a's first look (`docs/prereg/stage4a-look.md` and `docs/decisions.md` D9, which
claim nothing) and before the registered run. Every number below is set by a stated rule. The run is made on seeds
nobody has looked at.

## 1. What this stage decides

Stage 3 settled on one bank of five matched filters, reading the sky up to multipole 256. The look of this stage
found, on building seeds, that a finer map left uncut can be read four times as far, and that two filters reading
that far find sharp-edged patterns at a fraction of the strength. A first look claims nothing. This run tests it on
fresh seeds, with every bar fixed beforehand. It decides three things.

1. **Whether the fine setting stands:** the finer map, not cut, read to multipole 1024.
2. **Whether the bank goes forward as six filters,** two of them reading fine detail, in place of stage 3's five.
3. **Whether the finer map, not cut, can serve every filter,** those that read only to 256 as well.

The real sky is not read.

## 2. What the theory says, and why this is run all the same

`docs/theory-edge.md`. The theory of a collision predicts no jump at the edge of its imprint, and the pattern it
does predict (this project's ramp, or gentler) is fully read at multipole 256. Fine detail is where a jump would
show if there were one. The owner chose a family of shapes that runs from the sharpest edge to none (D1), and was
told of the reading before he gave the word for this stage's runs (D9). So this run asks two things of a bank that
reads fine detail: what it gains for a sharp edge, and what it costs the shapes the theory predicts.

## 3. What stays as it was

The six shapes and eleven radii, how a pattern is put into a sky, the floor and the oracle, standard scores, the
strength-to-find and the half-found strength, the three sets of skies, and everything the owner settled after
stage 2 (`docs/prereg/stage3.md` §3): a pattern's size, what hidden and clear mean, which cells a method searches,
and thresholds shared out by radius at 1 empty sky in 20 for a whole method or bank.

## 4. The setting and the methods

**The map.** The finer working map (Nside 512, smoothed to 20′), not cut: weakened by the mask's share everywhere,
with no pixel set to nothing (`docs/prereg/stage4a-look.md`). Every filter reads this one map.

**Two readings of it.**

| | reads | scores on |
|---|---|---|
| fine | multipoles 2 to 1024 | Nside 512 |
| low | multipoles 2 to 256 | Nside 128 |

**The methods and banks.**

| | what | reads |
|---|---|---|
| the oracle | the matched filter told the shape, size and place | fine, and low |
| the matched filter for the sharp disk, and for the 0.25° blur | searched | fine |
| the matched filter for each of the six shapes | searched | low |
| **the bank of six** | the two fine filters, and the low filters for the 1° edge, the 3° edge, the ramp and the bump, under shared thresholds | **proposed to go forward** |
| the bank of five with a fine disk | the same without the 0.25° blur's filter | reported |
| the bank of five at low | stage 3's bank, read from this map | the control, and what the gain and the price are measured against |
| the edge finder | its rings two of the finest waves wide | fine, and low; reported |

**The mark** for a kind is the matched filter for its own shape, searched: the fine one for the two sharp shapes,
the low one for the other four.

*Why these.* The map and its top are what step 1 of the look picked by its rule. Only the two sharp shapes'
filters read to 1024 because only they gain by it (the floor, and the look's plan). The grid stays at Nside 512:
the look tried one twice as fine for the sharp disk's filter and did not take it (D9).

## 5. The run

| set | seeds | skies | used for |
|---|---|---|---|
| A | 70,001 to 71,000 | 1,000 | the spread of every method's output at every cell |
| B | 71,001 to 73,000 | 2,000 | the thresholds |
| C | 73,001 to 73,500 | 500 | planting, and the false alarms |

- **150 places,** stream `places`, seed 73,501. Each carries all 66 kinds: 9,900 patterns.
- **Checks by planting for real:** 100 pairs each for the bank of six and for the bank of five at low, drawn at
  random among pairs whose worked-out strength is positive and finite (stream `checks`, seed 73,502). The pattern is
  really added to the sky's map at 0.995 and at 1.005 of the worked-out strength and the map put through the bank
  from the start.

The skies are finer skies, drawn from their own streams (`cmb_analysis/skies.py`).

*Rules for the sizes.* At the fine reading a sky and a pattern each cost eight or nine times what they did in
stage 3, so each set is as large as its job needs and no larger.

- **Set B has 2,000,** as in stage 3: every comparison rests on thresholds, and a level then rests on 100 skies
  beyond it.
- **Set A has 1,000.** A cell's spread is then known to 2.2%, which raises a threshold of 6 by 0.8% (D9). Stage
  3's 2,000 would raise it by 0.4%. The difference touches both banks alike and is small beside every bar below.
- **Set C has 500.** The half-found strengths are medians over 500 skies and 65 places or more, which the skies
  alone fix to a fraction of a point.
- **150 places,** as in stage 3, so that every kind has at least 50 that are not hidden, and so that the kinds up
  to 30° have the 20 clear places P1 asks for.

**In parallel, without changing the answer.** As in stage 3: blocks of 50 skies in seed order, joined in block
order. The whole of this stage's code was run over several blocks of each set with two processes and with one, at
a cheaper reading of the same map (to multipole 512): all 9,989 numbers of the two summaries and all 52 saved
arrays are the same to the last bit.

**Where.** On a pod, from a clean tree, with numerical warnings as errors, made whole on one machine. Its cost is
within what the owner agreed for this stage (D9) and is reported with the result.

**No separate pilot.** The look's second step ran this same code, the checks by planting included, on building
seeds at about a third of this size. The judging (`python -m experiments.stage4 judge`) reads a result and nothing
else, and was tried on the look's result before this run.

## 6. How the bars are set

**Each bar is the look's worst value moved further out, and rounded outward to two decimals.** How far out: by
5%, or by three times the look's and the run's uncertainties together where that is more. The uncertainties are
measured on the look (`experiments/stage4_bars.py`), kind by kind, and not assumed: stage 3 learned that (D7). The
run's uncertainty is taken as 0.7 of the look's (its thresholds rest on twice the skies), so the two together are
1.22 times the look's.

Two bars are not set from the look. P1's is the plan's own, as it was for the look's rule. P6's is worked out from
the sizes of the sets, as in stage 3.

**One thing the bars allow for.** The look measured its spreads on 400 skies and this run measures them on 1,000,
so this run's thresholds sit about 1% lower than the look's for that reason alone (D9). It moves a filter against
the oracle, and hardly moves one bank against another.

## 7. Predictions

Half-found strengths are over patterns that are not hidden, unless it says otherwise.

- **P1. The fine setting holds.** Over clear patterns, the oracle's half-found strength at the fine reading is at
  most **1.10** times 1.96 floors of that reading, for every kind with at least 20 clear places. *(The plan's bar
  for stage 1, and the look's own rule. The look: 0.99 to 1.03 over the 40 kinds it could judge.)*
- **P2. What fine detail gains.** The bank of six's half-found strength is at most **0.62** of the bank of five's
  at low for the sharp disk at every radius, and at most **0.86** for the disk blurred by 0.25°. *(The look: 0.56
  to 0.58, and 0.79 to 0.82, each known there to 1.6% or better.)*
- **P3. What it costs the other shapes.** For the 1° edge, the 3° edge, the ramp and the bump at every radius (44
  kinds), the bank of six's half-found strength is at most **1.03** times the bank of five's at low. *(The bar is
  the one put to the owner before the look's runs: more than a few percent and he is asked (D9). The look: 0.996
  to 1.001, each known to 0.4%.)*
- **P4. The finer map, not cut, serves the low filters as stage 3's map did.** Over clear patterns, in floors: for
  each of the six shapes, the median over radii of this run's bank of five at low over stage 3's registered bank
  lies between **0.95** and **1.05**. The radii counted are those with at least 20 clear places in both runs.
  *(Within 5% either way, the size this project treats as material. The look: 1.01 to 1.02 for every shape, of
  which about one point is the look's smaller set A.)*
- **P5. The bank of six is nearly as good as being told the shape.** For each of the 66 kinds its half-found
  strength is at most **1.15** times the mark's. *(The look: 0.97 to 1.09.)*
- **P6. False alarms are what they are meant to be.** For the bank of six, the bank of five at low, the two fine
  filters and the six low ones, each: of set C's 500 empty skies, between **11** and **39** reach a threshold
  somewhere. *(25 are expected; the count's own scatter is 4.9 and the thresholds', from set B, 2.4; together 5.5;
  2.58 of those either way is 11.0 to 39.0. With ten of these judged, P6 holds if at most one is outside and the
  bank of six's own is inside.)*
- **P7. The short cut is right.** In all 200 checks by planting for real, the pattern is not found at 0.995 of its
  worked-out strength and is found at 1.005.

**Each bar against the look's own uncertainty.** P2: the look's worst values, moved out by three times the two
uncertainties together, come to 0.616 and 0.857. P3: the look's worst is six of those uncertainties from the bar.
P5: 1.148. P1 and P4 are far from anything the look saw. None is within two of the look's uncertainties of its
bar, which is the mistake stage 3 had to mend (D7).

## 8. What goes forward

- **The fine setting stands if P1 holds.**
- **The bank of six goes forward as the detection method if P2 and P3 hold.** If P2 holds and P3 does not, the
  owner decides between the gain and the price, with both in front of him.
- **The finer map, not cut, serves every filter if P4 holds.** If it does not, the filters that read to 256 stay
  on stage 3's map, and how the two maps share one false-alarm allowance is settled before the freeze.
- **P6 and P7 are the harness's own checks.** If either fails, no number from this run is relied on until it is
  mended, by a dated amendment and a repeat on unused seeds.
- P5 is judged held or not held and decides nothing by itself.

## 9. Reported, deciding nothing

Every method's and bank's half-found strength for every kind, in µK; the same over clear patterns; the thresholds;
what searching costs at the fine reading; the oracle's gain against the floor's; the edge finder at both readings;
the bank of five with a fine disk; how much of the oracle's answer the best pixel of the grid keeps; the share of
patterns each method never finds.

## 10. If a prediction does not hold

Nothing is adjusted and re-run until it holds. What came out is reported as it came out, and the stage stops for
the owner with it.

## 11. What is kept

`docs/data/stage4/run1/`: the settings, thresholds, every half-found strength with its spread over ten blocks of
set C, the false-alarm counts, the checks, a manifest, and the predictions judged (`predictions.json`). The
strength-to-find of every pair stays on the local disk.
