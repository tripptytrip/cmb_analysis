# Preregistration: stage 6a — the frozen numbers

**Written:** 2026-11-30, after stage 4b (D12) and the owner's go for stage 6 (D12, his answer; D13), before the run.
Every number below is set by a stated rule. The run is made on seeds nobody has looked at.

## 1. What this part decides

The freeze, stage 6, writes down everything stage 7 will do before the real sky is read once (`docs/plan.md`). This
part fixes its numbers: the bank of six's spreads and thresholds, set on fresh skies made the long way, as the real
sky is brought down; and, measured on fresh skies made the same way, the false-alarm rate and two found-rates for
every kind of pattern. One is the strength at which half of a kind's patterns are found, the headline in every stage
so far. The other is the strength at which 95% are, which is what a limit in stage 7 would rest on: no pattern of
this shape and size stronger than that, at 95%.

It decides one thing: **whether the frozen numbers are this run's.** They are if the three predictions hold.

Nothing of the real sky is read.

## 2. What stays as it was

The bank of six and its setting (D10, D12): the finer map (Nside 512, 20′) not cut; the filters for the sharp disk
and the 0.25° blur reading to multipole 1024 on Nside 512, the other four to 256 on Nside 128; thresholds shared out
by radius, one factor for the bank, at 1 false alarm in 20 empty skies over the whole search. The found rule, hidden
and clear, the cells a method searches, and the strength-to-find (`docs/prereg/stage3.md` §3). The 88 kinds: the six
shapes and the theory's two (`docs/prereg/stage4b-look.md` §5), each at the eleven radii. Patterns made the short
way (D11: the same as made the long way, by the median). The half-found strength as in every stage before: the
median of the strengths-to-find of the patterns not hidden.

## 3. What is new

- **The calibration's skies are made the long way** (sets A and B): at full resolution, masked there, and brought
  down to the finer map, as the real sky is. Stage 4b found that the short way makes the fine disk filter's spread 1
  to 4% too large near the mask's edge (D11, D12), so thresholds set on such skies are a little cautious there.
- **The planting skies are made the long way too** (set C).
- **A second found-rate.** The strength at which 95% of a kind's patterns not hidden are found: the smallest
  strength-to-find that at least 95% of them do not exceed. Where more than 5% are never found there is none, and
  the share never found is reported. *Rule: the conventional 95%.*
- **The filters are the bank's six only.** The freeze needs no other.

## 4. Sizes and seeds

| what | seeds | skies |
|---|---|---|
| set A: the spreads | 80,001 to 81,000 | 1,000 |
| set B: the thresholds | 81,001 to 83,000 | 2,000 |
| set C: planting and false alarms | 83,001 to 84,000 | 1,000 |
| the places | seed 84,001 | 100 |
| the checks by planting for real | seed 84,002 | 200 |

*Rules for the sizes.*

- **Sets A and B, 1,000 and 2,000,** as in every stage since stage 3.
- **Set C, 1,000:** the false-alarm rate is a number the freeze hands on, so it is measured to about 0.7% (the
  binomial spread of 5% of 1,000 skies).
- **The places, 100,** as in stage 4b, where every kind had 61 to 91 not hidden.
- **The checks, 200,** as in every stage since stage 3.

**In parallel, without changing the answer,** in blocks of skies joined in order (D7).

**Where.** On a pod, from a clean tree, with numerical warnings as errors, made whole on one machine, its cost agreed
with the owner first. The pod fetches only the common mask, from the ESA archive. A small test of every part, on
building seeds (`python -m experiments.stage6 smoke`), is made on the same pod first, and the run only if it passes.
The same small test passed on this machine before this was written.

**No first look.** Stage 4b's registered run put 200 skies made the long way through the bank already, with the
short way's calibration (D12). All that changes here is the sky the calibration is made from, so its numbers set the
bars.

## 5. How the bars are set

Stage 4a's rule, as in stage 4b: each bar is the nearest measurement's worst value moved further out, by 5%, or by
three times its uncertainty and the run's together where that is more, and rounded outward to two decimals. The
nearest measurement is stage 4b's registered run: the bank's half-found strength in its skies made the long way over
its planting skies, 0.995 to 1.008 for all 88 kinds, each known to under 1%. So the 5% governs.

The false-alarm band is worked out from the sizes, as stage 4b's P2 and P6 were.

## 6. Predictions

Half-found strengths are over patterns that are not hidden.

- **F1. False alarms.** Of set C's 1,000 skies, between **29** and **71** reach the bank's thresholds. *(50 are
  expected. The count's own scatter is 6.9 and the thresholds' (set B, 2,000 skies) 4.9; together 8.4; 2.58 of those
  either way is 28.2 to 71.8, taken inward to whole skies.)*
- **F2. What the bank finds.** For each of the 88 kinds, the bank's half-found strength here over its half-found
  strength in stage 4b's registered run (its planting skies, made the short way, with the short way's calibration)
  is between **0.94** and **1.06**.
- **F3. The short cut is right for skies made the long way.** In all 200 checks by planting for real, the pattern is
  not found at 0.995 of its worked-out strength and is found at 1.005.

## 7. What goes forward

- **If all three hold, the frozen numbers are this run's:** the spreads (set A's, kept with their SHA-256), the
  thresholds, the false-alarm rate, and both found-rates of every kind. They go into the freeze (`docs/freeze.md`).
- If F1 or F2 does not hold, nothing is frozen from this run: what came out is reported, and the stage stops for the
  owner.
- F3 is the harness's own check. If it does not hold, no number from this run is relied on until it is mended, by a
  dated amendment and a repeat on unused seeds.

## 8. Reported, deciding nothing

Every half-found strength and 95%-found strength in µK, the bank's and the oracle's; the share of patterns never
found; the false alarms of each filter alone; the bank's reach; the thresholds and the factor they are raised by,
beside stage 4b's; the places not hidden; the time.

## 9. If a prediction does not hold

Nothing is adjusted and re-run until it holds. What came out is reported as it came out, and the stage stops for the
owner with it.

## 10. What is kept

`docs/data/stage6/run1/`: the result (the frozen thresholds, the spreads' SHA-256, every found-rate, the false
alarms, the checks), the places, a manifest, and the predictions judged (`predictions.json`, by `python -m
experiments.stage6 judge run1`, from the result alone and stage 4b's result). The frozen spreads (set A's arrays,
0.3 GB) and the strengths-to-find stay on the local disk. The spreads' SHA-256 is in the result, so that stage 7 can
check it reads the very numbers frozen here; they can also be made again, bit for bit, from the code and the seeds.
