# Preregistration: stage 1 — does the harness measure what the floor predicts?

**Written:** 2026-11-26, after a first look on building seeds (§8, which claims nothing) and before the pilot and the
registered run. The harness exists in draft; it is committed after this file. Every number below is set by a stated
rule. The owner gave the go for this stage the same day (`docs/decisions.md` D3).

## 1. What this stage decides

Every later stage plants patterns in simulated skies, runs a method, and reports how strong a pattern must be for
the method to find it. That number is only worth something if the machinery that produces it is right. So before
any method is compared with another, the machinery is run on the one case where the right answer can be worked out
beforehand with pencil and paper: the best possible detector, told exactly what to look for and where.

The plan's words for this stage: *the harness, the baseline and the ceiling, at low resolution. Does the harness
measure what the floor predicts? Decided by: the ceiling's half-found strength lands on the floor within 10%, with
and without the mask.*

The real sky is not read in this stage.

## 2. The patterns

A pattern is round. It has a shape, a radius R, a strength, a sign and a place.

**Six shapes** (`cmb_analysis/shapes.py`), each 1 at full strength:

| name | shape | strength means |
|---|---|---|
| disk | flat: 1 inside R, 0 outside | the disk's height |
| edge025 | the disk seen through a Gaussian blur 0.25° wide (full width at half height) | the unblurred disk's height |
| edge1 | the same with a blur 1° wide | the same |
| edge3 | the same with a blur 3° wide | the same |
| ramp | falls in a straight line in the cosine of the angle from the centre, from 1 at the centre to 0 at R | the value at the centre |
| bump | a Gaussian with standard deviation R/2, no edge anywhere | the value at the centre |

*Rule: the plan's six. The blurred disks and the bump are defined so that they give back the plan's table of floors
for a 10° pattern at full resolution: 15.7, 46.5, 76.7, 106.6, 156.7 and 207.8 µK against the plan's 16, 46, 77,
106, 157 and 208.*

**Eleven radii:** 2, 3, 5, 7, 10, 15, 20, 30, 45, 60 and 90°. *Rule: the plan's.* Six shapes at eleven radii make
66 kinds of pattern.

**Sign.** Patterns are planted with both signs, turn and turn about down the list of places.

**Place.** Anywhere on the sphere, evenly at random, not tied to pixel centres. Stream `places`.

**How a pattern gets into a sky.** The same way the sky itself gets into the map:
- it is drawn on the base grid as the base map would show it on a whole sky (its Legendre transform times the base
  map's smoothing and pixel factor, multipoles 2 to 767; a pattern has no average level and no dipole, since the
  maps have none);
- with the mask, it is then weakened by the mask's share and cut by the base mask, exactly as an empty sky is
  (`docs/prereg/stage0.md` §3).

Every step is linear, so a sky with a pattern of strength A in it is the empty sky plus A times the pattern alone.

## 3. The floor

For a pattern of known shape, radius and place in a background of known strengths, the matched filter is the best
possible test, and for a pattern of strength 1 its signal-to-noise squared is the sum over multipoles of
(2l+1)/(4π) × t_l² / total_l, where t_l is the pattern's transform as the map shows it and total_l is what the map
holds at that multipole (`cmb_analysis/floor.py`). The strength at which this equals 1 is the floor's **one-sigma
strength**. No method can do better on a whole sky, and masking only takes data away, so the floor bounds every
method with or without the mask.

**The floor here is the floor at this stage's setting** (§4): multipoles 2 to 256. It is not the full-resolution
floor of the plan's table. What the low setting keeps of the full-resolution information:

| shape | share of the full-resolution information (multipoles up to 2,000, as in the plan's table) kept at multipoles up to 256 |
|---|---|
| disk | 6% |
| edge025 | 49 to 51% |
| edge1 | 99.7% |
| edge3 | 100% |
| ramp | 86% at 2°, 97% at 5°, over 99% from 15° |
| bump | 100% |

So the low setting serves four of the six shapes in full. The disk and edge025 keep most of their information in
finer detail, which is stage 4's business. They are still planted here: the harness must be right for them too.

## 4. The setting: which waves are read

**The methods read the masked base map's waves (Nside 256, smoothed to 40′) from multipole 2 up to 256, and a
searching method gives its scores on the Nside 128 grid.**

*Rule for 256: the highest multipole at which the cut at the mask's edge adds less than 10% to what the map holds
(the first look, §8: 8% at 256, 22% at 300, 180% at 384). Rule for the grid: the coarsest whose own limit, twice
its Nside, reaches 256.*

This replaces the coarser working maps of stage 0 as the methods' input. Stage 0 found that a grid holds
multipoles above twice its Nside only roughly. That was on whole skies. With the mask there is a tighter limit: a
map cut at its mask's edge holds its own waves cleanly only up to about its Nside.

## 5. The ceiling: the oracle

The oracle is the matched filter told the true shape, radius and place (`cmb_analysis/harness.py`, `Oracle`).

- Its filter multiplies multipole l of the map by t_l / total_l, with total_l the whole-sky strength of §3, scaled
  so that on a whole sky a pattern of strength 1 gives 1. The same filter is used with the mask.
- Its output is read exactly at the pattern's place, not at the nearest pixel centre
  (`cmb_analysis/points.py`).
- Its **standard score** is its output divided by its own spread at that place, measured on empty skies (set A, §9).
- It makes one test, and its score is a weighted sum of a Gaussian sky, so it is Gaussian. **It finds a pattern if
  its standard score, taken with the pattern's sign, reaches 1.96.** *Rule: the plan's 1 empty sky in 20, either
  sign.* The oracle is not told the sign.

**The plan called this the ceiling that no method can beat. That is exact on a whole sky, where the oracle is the
best possible test and its spread equals the floor's one-sigma strength. With the mask it is not exact:** the oracle
is then a good filter applied to a sky with holes, not the best possible use of that sky. What no method can beat,
mask or no mask, is the floor. The oracle with the mask shows how near to the floor a simple filter gets.

## 6. The baseline: the disk average, searched

The plain average of the map inside a disk, at every pixel of the grid and every radius of the list
(`harness.Search.disks`). As a filter it multiplies multipole l (0 to 256) by the disk's transform over the disk's
area. Masked pixels are zero, so it averages what is kept.

- **Standard score:** the average divided by its own spread at that pixel and radius, measured on empty skies
  (set A).
- **Searched cells.** A cell is a pixel and a radius. It is searched if at least 70% of its disk is kept by the
  base mask. *Rule: the plan's 70%.* (The share is worked out with the same disk filter applied to the mask.)
- **Threshold.** The highest absolute standard score over all searched cells is found for each empty sky of a
  second set (set B). The threshold is the value that exactly 1 in 20 of those skies reach. *Rule: the plan's 1
  empty sky in 20 gives any candidate at all, over every place and size.* A second set is used because a sky that
  helped measure the spread flatters its own scores.
- **Found.** A planted pattern is found if some searched cell reaches the threshold with the pattern's sign, at a
  pixel within half the pattern's radius of its centre (never more than 5°) and a radius within a factor of 1.5 of
  the pattern's. *Rule: the plan's.* A candidate here is any cell at or over the threshold; merging neighbouring
  cells into one candidate is left to the stage that needs it.

## 7. The half-found strength

Because everything is linear, a planted pattern moves each standard score by its strength times a fixed amount. So
for every pair of an empty sky and a pattern, the harness works out **the exact strength at which that pattern in
that sky is first found**. The **half-found strength** of a method for a kind of pattern is the median of those
over all pairs: the strength at which half are found. It is given in µK and **in floors**: divided by the floor's
one-sigma strength for that kind.

For the oracle on a whole sky the right answer is known beforehand. Its score is the pattern's strength in floors
plus a standard Gaussian, so half are found at **1.96 floors**.

**How clear a pattern is.** The share of its own disk (radius R) that the base mask keeps. Classes:

| class | share kept | |
|---|---|---|
| clear | 95% or more | the pattern is all but whole |
| mostly clear | 85 to 95% | |
| partly hidden | 70 to 85% | |
| hidden | under 70% | counted separately, as the plan says |

*Rule: 70% is the plan's line; 95% leaves at most a twentieth hidden, which by itself would raise the half-found
strength by under 3%; 85% splits the rest.*

**Uncertainty.** The evaluation skies are split into ten blocks in seed order. A number's uncertainty is the
spread of its ten block values over the square root of ten.

## 8. The first look (building seeds; it claims nothing)

Made with draft code on seeds below 10,000, with 60 to 120 skies and 10 to 40 places. It was used to settle the
design above, and it is why §4 and §5 read as they do.

- **Whole sky.** The oracle's spread came out at 0.97 to 1.04 of the floor's one-sigma strength for all 66 kinds,
  and its answer to a planted pattern of strength 1 was 1.000 for all 66.
- **The cut leaks.** My first setting read a coarser map (Nside 128, cut at its own mask's edge) up to multipole
  256. With the mask that map held 13 times its whole-sky strength at multipole 256: the sharp cut at the mask's
  edge spills large-scale strength into the fine waves, where the smoothing has left almost nothing of the sky to
  compete with it. The masked base map read to the same multipole holds 1.08 times. Hence §4.
- **The filter.** A filter built from the masked map's own measured strength gave the same results as the one
  built from the whole-sky strength, to about 1%. The simpler one is used (§5).
- **What the mask costs the oracle** (half-found strength over the floor's, by class): 0.95 to 1.06 for clear
  patterns at every radius that has any; 1.0 to 1.3 for partly hidden ones; far more, or never found, for small
  patterns that are mostly inside the mask. No place gave a clear pattern at 60° or 90°: a disk that size cannot
  be 95% kept by a mask that hides a quarter of the sky.
- **The baseline.** Its threshold came out near 4.8, set mostly by the smallest radius. Its half-found strength
  was 5 to 22 floors against the oracle's 2.

## 9. The run

**Skies.** Three sets of 2,000 empty skies, each made once and used both whole and masked (the same sky with and
without the mask):

| set | seeds | used for |
|---|---|---|
| A | 50,001 to 52,000 | the spread of each method's output, at each place and at each cell |
| B | 52,001 to 54,000 | the baseline's threshold |
| C | 54,001 to 56,000 | planting: the strengths at which patterns are found, and the false alarms |

*Rule for 2,000: a spread measured on 2,000 skies is known to 1.6%; the threshold rests on 100 skies beyond it, so
its false-alarm rate is known to a tenth; and the median over 2,000 skies of the oracle's strength-to-find is known
to 1.4% even where places add nothing (the largest patterns). The 10% of the pass rule is seven times that.*

**Places.** 200 places from stream `places`, seed 56,001. With the mask all 200 are used; on a whole sky the first
50. *Rule: with the mask, places differ and the classes of §7 need filling: 200 gives each radius up to 45° at
least 20 clear places if the first look's shares hold (33 expected at 45°). On a whole sky every place is like
every other.* Each place carries all 66 kinds, so 13,200 patterns with the mask and 3,300 without.

**Checks by planting for real.** For 100 pairs of sky and pattern with the oracle on a whole sky, 100 with the
oracle and the mask, and 100 with the baseline, chosen at random among pairs whose worked-out strength is positive
and finite (stream `checks`, seed 56,002), the pattern is really added to the sky's map at 0.995 and at 1.005 of
the worked-out strength, and the map is put through the method from the start. *Rule for the half percent: the
short cut and the real thing should agree to rounding, a part in a billion or better; half a percent is far outside
that and far inside anything that matters.*

**Cost.** About 75 minutes on one core, on this machine, under the governor, from a clean tree with numerical
warnings as errors. The time is measured in the pilot.

**The pilot.** The same code on building seeds, at a quarter of the size (500 skies a set, 100 places). It proves
the plumbing and measures what the predictions below rest on. Its numbers are added under "After the pilot" before
the run, and claim nothing.

## 10. Predictions and the pass rule

- **P1. Whole sky.** For each of the 66 kinds, the oracle's half-found strength is between 0.90 and 1.10 of 1.96
  floors.
- **P2. With the mask.** For each kind that has at least 20 clear places, the oracle's half-found strength over
  those places is between 0.90 and 1.10 of 1.96 floors. *Rule for 20: with places differing by a few percent, the
  median over 20 is steady to about 1%.* The first look says this will be the 54 kinds with radius up to 45°.
- **P3. The short cut is right.** In all 300 checks by planting for real, the pattern is not found at 0.995 of its
  worked-out strength and is found at 1.005.
- **P4. False alarms are what they are meant to be.**
  (a) The oracle: over set C, the share of its tests that pass with no pattern planted is 1 in 20. Judged on the
  average over the 2,000 skies of each sky's share (over its places and kinds), which must lie within 2.58 of its
  own standard errors of 0.05, the standard error being the spread between skies over the square root of 2,000.
  Whole sky and masked are judged separately.
  (b) The baseline: of the 2,000 skies of set C, between 65 and 135 reach the threshold somewhere. *Rule: 100 are
  expected; the count's own scatter is 9.7 and the threshold's, from set B, another 9.7; together 13.8; 2.58 of
  those either way, which a sound harness stays inside 99 times in 100.*
- **P5. Nothing beats the floor, and the baseline does not beat the oracle.** For every kind, the baseline's
  half-found strength over the patterns that are not hidden is above the oracle's over the same patterns, and
  every half-found strength in the run is above 1.76 floors (1.96 less 10%).

**Stage 1 passes if P1 and P2 hold** (the plan's rule), **and P3, P4 and P5 hold** (the harness's own checks).

## 11. Reported, deciding nothing

- The floor's one-sigma strength for each of the 66 kinds, in µK.
- What the mask costs the oracle, by class and kind, and for 60° and 90°, where no pattern is clear.
- The baseline's threshold, its half-found strength in floors for each kind and class, the share of patterns found
  at 2, 3, 4, 5, 6, 8 and 12 floors (the plan's strengths), and how far from the true centre and radius the cell
  that first finds a pattern lies.
- The time each part takes.

## 12. If it does not pass

Nothing is adjusted and re-run until it passes. What came out is reported as it came out.

- **P1 fails:** the harness is wrong on the simplest case. It is diagnosed on building seeds, the fix is written
  here as a dated amendment, and the run is repeated on seeds that have not been used.
- **P2 fails with P1 holding:** the mask costs clear patterns more than a tenth. That is a finding about the mask's
  treatment and not necessarily a fault. The stage stops for the owner with what was measured.
- **P3 fails:** the short cut and the real thing disagree, and no number from the harness is relied on until that
  is mended, by the same route as P1.
- **P4 or P5 fails:** diagnosed and reported; the stage stops for the owner.

## 13. What is kept

`docs/data/stage1/run1/`: the settings, the floor for each kind, every half-found strength with its uncertainty,
by method, kind and class; the per-place numbers behind them; the thresholds; the false-alarm counts; the 300
checks; the predictions judged; a manifest. The pilot's are in `docs/data/stage1/pilot/`. The strength-to-find of
every pair (26 million numbers a method) stays on the local disk.

## 14. Where this departs from the plan, said plainly

1. **The ceiling with the mask is not a strict bound.** The floor is (§5).
2. **"With the mask" is tested on clear patterns**, radii up to 45°. At 60° and 90° no pattern can be clear, and
   what the mask costs there is reported, not judged.
3. **The floor is the floor at this setting** (multipoles up to 256), not the full-resolution floor (§3).
4. **The setting** is the masked base map read up to multipole 256, not a coarser working map (§4).
5. **A candidate is a cell**, not yet a merged peak (§6).

## After the pilots (2026-11-26, before the run; none of this claims anything)

Two pilots were made on building seeds at a quarter of the run's size: 500 skies a set, 100 places (30 of them also
on the whole sky), 30 checks a method. The first (code at 6d8af6a) took 27 minutes. Going through its results I
found a fault in one of my own predictions, set out below, and mended it. The second pilot (code at ec3deae) is the
same seeds through the mended code. Every number the two share agrees to better than
a part in ten trillion; the mended bookkeeping adds set A's sums in a different order, and that is all the
difference there is.

The second pilot was stopped once and started again. Three jobs from different sessions were sharing the machine and
two of them were stalling each other, so mine waited for the one that was there first. On starting again it took its
sets A and B from its own earlier start, and the pattern responses from the first pilot's saved file: that part of
the code, and everything it reads, is the same in both (checked: the baseline's spread maps and set B's scores are
identical to the last bit).

**What the predictions rest on, as the second pilot measured it.**

| | what | the pilot, on 500 skies and 100 places |
|---|---|---|
| P1 | oracle on the whole sky: half-found strength over 1.96 floors, all 66 kinds | 0.975 to 1.030 |
| P2 | the same with the mask, clear patterns, the 48 kinds with 20 or more clear places (radii up to 30°) | 0.987 to 1.039 |
| P3 | checks by planting for real | 90 of 90 not found just under, 90 of 90 found just over |
| P4 (a) | the oracle's share of false alarms | whole sky 0.0507, where the mended band is 0.0479 to 0.0521; with the mask 0.0498, band 0.0483 to 0.0517 |
| P4 (b) | the baseline's false alarms: skies of set C that reach the threshold | 15 of 500 (25 expected; the band for 500 skies is 8 to 42) |
| P5 | the lowest half-found strength anywhere; kinds where the baseline beats the oracle | 1.91 floors; none |

**Clear places.** Of the 100 places, by radius from 2° to 90°: 63, 61, 52, 52, 50, 38, 34, 27, 11, 4 and 0. With
200 places the run should have about 22 at 45° and about 8 at 60°. So whether the six kinds at 45° are judged under
P2 hangs on the draw of places, and is likely but not sure; P2 will judge 48 kinds or 54. The first look had no clear
place at 60°. The pilot had 4, and over them the oracle's half-found strength was 1.02 to 1.12 of 1.96 floors.

**Time.** 27 minutes for a pilot with the machine to itself; about 75 for the run, and more when other work shares
the machine (the governor makes room for it).

### Amendment 1: prediction P4 (a)

**As registered,** the oracle's share of false alarms on set C had to lie within 2.58 standard errors of 0.05, the
standard error taken from the spread between set C's skies.

**The fault.** That leaves out the luck of set A. The oracle's scores are divided by a spread that set A measured.
If set A's measure comes out a little high, every sky of set C scores a little low together, and the spread between
set C's skies cannot show it. It is the mistake D3 records against me in stage 0, the luck of the table left out of
a "give or take", caught this time before the run and not after.

**Mended so.**
- The spread is also worked out from each of ten blocks of set A apart (in seed order). For each block: the
  average, over places and kinds, of the logarithm of the spread it measures. The scatter of those ten numbers over
  the square root of ten says how well the whole of set A knows the spread. Times 0.2291 it becomes the effect on
  the share of false alarms. *0.2291 is 2 × 1.96 × the Gaussian density at 1.96: how fast the share of scores
  beyond 1.96 changes with the spread they are divided by.*
- That is combined with set C's standard error, as the root of the sum of the squares.
- **P4 (a) holds if the share lies within 3.25 of that combined figure from 0.05**, whole sky and masked judged
  apart. *Rule for 3.25: the 99% point of Student's t with nine degrees of freedom, since the larger part of the
  figure rests on ten blocks.*

**How much it mattered.** In the second pilot set A's share of the combined figure is nearly as large as set C's
(0.00037 against 0.00051 on the whole sky, 0.00029 against 0.00042 with the mask). As registered, the band was
about a fifth too narrow, and a sound harness would have missed this check about 7 times in 100 where 2 were meant.

**The other predictions were gone through for the same fault.** P1's and P2's 10% has room for set A: its measure
of any one spread is good to 1.6% (§9). P4 (b)'s band already holds the threshold's luck, and set A's cancels there
because sets B and C are divided by the same spreads. P3 has no luck in it. P5 compares numbers far apart.

### Correction to §4

The rule for 256 is loosely worded. In the first look the cut's leakage passes 10% at about multipole 270 (a
running average over nine multipoles), not just above 256. The setting stays at 256: the base grid's own Nside, and
the nearest round number under 270.

### A caution on every "give or take" in the results

It is the spread between ten blocks of set C's skies. So it shows the luck of set C only. The luck of set A (up to
1.6% on any one kind's spread) and of the draw of places is not in it.
