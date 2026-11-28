# Stage 4a: fine detail at Nside 512 — the first look

**Not a preregistration.** A first look claims nothing. This file says what will be looked at and how. It was
written on 2026-11-28, before any of the look's own code and before any sky was put through a method at the finer
setting, so that the look is not shaped by what it finds. (§2 was added later the same day, when the reading of
the theory came back, and before any number of the look was seen.) It uses building seeds only (below 10,000). What it finds
chooses what the registered run of stage 4a registers, and that run is made on seeds nobody has looked at.

The owner gave the go on 2026-11-28 (`docs/decisions.md` D8): stage 4 in two parts, each ending with his go or
stop. **4a** is this one: Nside 512, on our own skies. **4b** is full resolution and Planck's own simulated skies.

## 1. What the stage is for

The plan's words: *fine detail. Does the sharp edge's advantage survive the mask, the blur and realistic skies? The
same scoring at Nside 512 and at full resolution, for the edged shapes only.*

Everything so far read the sky up to multipole 256. That keeps all there is to know about a smooth pattern, and
little about a sharp edge. Stage 4a reads one octave further, to multipole 512.

## 2. The theory on the edge

The plan asks that stage 4 open with a reading of the current theory on the edge. It is `docs/theory-edge.md`,
with its sources and their words. What it comes to:

- **The theory predicts no jump at the edge.** Every theory paper from 2011 on has the temperature continuous
  there, with at most a change of slope (a kink), and that kink rounded over about a degree by sound waves before
  the light was released. The first search (2011) allowed a jump and found none; the later ones dropped it.
- **The predicted pattern is this project's ramp,** or something gentler. All there is to know about it lies in
  the large features of the sky, well under multipole 256.
- **So fine detail is a search for what the theory does not predict.** It is where a jump would show if there
  were one, and a jump would then be seen much further down. The owner's family of shapes runs from the sharpest
  edge to none (D1), and this stage is for its sharp end.
- **No search in Planck's maps has been published,** as far as the reading could find. The published searches
  all used WMAP.

## 3. What the floor says before anything is built

The floor is a calculation, not a measurement: the best any method could do for a pattern of known shape, size and
place (`cmb_analysis/floor.py`). Two tables from it, worked out before any sky was made at the finer setting.

**How much of all there is to know about a pattern lies at or below a multipole** (a 10° pattern; other radii give
the same to within a point or two, the ramp aside; "all" is up to multipole 2000, above which the noise is stronger
than the sky; worked out with the noise table of the explorer's reduction, which reaches that far and is not in
the repository, where the table stops at 1535):

| shape | 256 | 512 | 1024 | 1535 |
|---|---|---|---|---|
| sharp disk | 6% | 12% | 27% | 56% |
| disk blurred by 0.25° | 51% | 80% | 98.5% | 100% |
| 1° edge | 99.7% | 100% | | |
| 3° edge, bump | 100% | | | |
| ramp | 99% (86% at 2°) | 99% (92% at 2°) | 99.6% (96% at 2°) | |

**What reading to 512 instead of 256 does to the strength a pattern needs** (the floor's one-sigma strength at 512
over the same at 256, on the finer map):

| shape | every radius |
|---|---|
| sharp disk | 0.71 |
| disk blurred by 0.25° | 0.79 to 0.80 |
| 1° edge | 0.999 |
| 3° edge, bump | 1.000 |
| ramp | 0.97 at 2°, 0.985 at 3°, 0.99 or more from 5° |

So **only two of the six shapes have anything to gain from finer detail:** the sharp disk (a pattern 1.4 times
weaker at 512, 2.1 times at 1024, 4 times at full resolution) and the disk blurred by 0.25° (1.25 times at 512, 1.4
times at 1024, and nothing after that). For the other four the search of stage 3 already reads all there is.

## 4. The questions

1. **Can the finer map be read to multipole 512 with its mask?** Stage 1 found that a map cut at its mask's edge
   holds its own waves cleanly only up to about its Nside. The finer map's Nside is 512.
2. **Does the oracle get what the floor promises?** With the mask, for patterns in the clear.
3. **What does searching cost at this fineness?** A filter that reads finer detail has more places to be wrong in,
   so its threshold is higher. At multipole 256 searching cost 2.4 to 2.8 times the oracle.
4. **What does a bank that reads fine detail gain for the sharp shapes, and what does it cost the others?** The
   bank shares one false-alarm allowance among its filters.
5. **Does the edge finder, built apart, still agree with the bank?**

## 5. The finer map

- **`w512`: Nside 512, smoothed to 20′.** Planck's own pair of grid and smoothing, one step finer than the base
  (Nside 256, 40′). It is made straight from the full map, as the base is: masked at full resolution, split into
  waves, each wave rescaled from the map's own blur to the new one, rebuilt on the new grid.
- **Its mask and its noise** are measured as stage 0 measured the base's (`python -m experiments.stage4 inputs`):
  the share of unmasked sky behind each pixel, from the common mask, and the noise's strength up to multipole 1535,
  from half the difference of the two half-mission maps. The real sky's map is not read.
- **An empty sky** is made on this grid from a seed: waves with the model's strengths as this map shows them, noise
  as this map shows it, then weakened by the mask's share and cut where the share is under 0.9, exactly as on the
  base. Its waves are drawn multipole by multipole, from streams of their own, so that one seed gives the same sky
  at every fineness. *A finer sky of a seed is not the base sky of that seed.*
- **A pattern** is put into a sky the way the sky gets into the map, as before.

**What is not checked here.** Stage 0 compared our empty skies with the real sky on the base map and coarser ones.
Nothing has compared them at this fineness. That belongs to 4b, with Planck's own simulated skies. What 4a finds
holds for skies made this way.

## 6. The settings

| | reads | scores on | what it is |
|---|---|---|---|
| **fine** | the finer map, multipoles 2 to 512 | Nside 256 | the new one |
| **low again** | the finer map, multipoles 2 to 256 | Nside 128 | stage 3's reading, made from the finer map: the control |

*Rules.* The top of the fine setting is the map's own Nside, as the low setting's was. The grid is the coarsest of
Planck's that samples the finest wave read at least one and a half times (0.23° pixels for 0.35° waves), as the
low setting's was.

**If the finer map cannot be read to 512** (question 1, judged as §8 says), the same map is tried **not cut:**
weakened by the mask's share everywhere and cut nowhere. Stage 1 found that it is the cut that spills large-scale
strength into fine waves, and not the mask as such. If that fails too, the look stops there and says so.

## 7. The methods

| | what | setting |
|---|---|---|
| the oracle | the matched filter told the shape, size and place | fine, and low again |
| the mark | the matched filter for the right shape, searched: one for each of the six shapes | fine |
| the bank of six | the six matched filters under shared thresholds | fine |
| the bank of five | stage 3's bank (no filter of its own for the 0.25° blur) | fine, and low again |
| M5 | the edge finder, its rings two of the finest waves wide (0.70° here) | fine, and low again |

All as in stage 3 (`docs/prereg/stage3.md` §3): thresholds shared out by radius, 1 empty sky in 20 for a whole
method or bank; a pattern's size is where it falls to half its central value; a pattern is not hidden if the
oracle's answer to it with the mask is 0.70 or more; a method searches a cell if a pattern of the kind its filter
is tuned to, centred there, would not be hidden from it.

Planted: all six shapes at all eleven radii. The plan says the edged shapes only; the two smooth ones are kept in
because question 4 asks what a finer bank costs them.

## 8. How each question is answered

1. **Reading to 512.** On 20 empty skies: what the masked map holds at each multipole, over what the whole map
   holds times the share of sky kept. Reported as a curve. *Judged by question 2, not by the curve.*
2. **The oracle against the floor.** Over patterns in the clear (the oracle's answer with the mask 0.95 or more),
   the oracle's half-found strength in floors of the fine setting. **The fine setting is taken forward if this is
   at most 1.10 times 1.96 for every kind** that has at least 20 clear places. *Rule: the plan's criterion for
   stage 1, the ceiling within 10% of the floor with the mask. Stage 1 measured 1.00 to 1.04 at the low setting.*
   Beside it, the gain itself: the oracle's strength at the fine setting over the same at low again, against the
   floor's 0.71, 0.80 and 1.00.
3. **Searching.** The mark over the oracle at the fine setting, for each kind, beside the same at low again.
4. **The bank.** (a) The bank of six at the fine setting over the bank of five at low again, for each kind: under 1
   is the gain from fine detail, over 1 is its price. (b) The bank of six over the bank of five, both at the fine
   setting: what a filter for the 0.25° blur adds. (c) The bank of six over the mark.
5. **The edge finder** over the mark at the fine setting, for the sharp disk, the 0.25° blur and the 1° edge.

Also reported:

- **The control.** Every number at low again beside stage 3's registered number for it. They read the same
  multipoles from two different maps, so they should agree to a few percent.
- **The grid.** How much of the oracle's answer the best pixel of the grid keeps, at each setting. If the fine
  setting keeps over two points less than low again does, a grid twice as fine is tried.
- Thresholds, the factor each bank is raised by, false alarms on the planting skies, and the time a sky takes.

## 9. Sizes and seeds

- Set A (spreads): seeds 1 to 400. Set B (thresholds): 1,001 to 2,000. Set C (planting): 2,001 to 2,300.
- 60 places, stream `places`, seed 21. Each carries all 66 kinds.
- *Rule: look 2's sizes of stage 2.* The skies are finer skies, so they are new skies under old numbers: nothing
  seen at these seeds before bears on them.

**Where.** On a pod, as stage 3's runs were, its cost confirmed by the owner first.

## 10. What the look hands on

- Whether the fine setting stands, and how the finer map is to be masked.
- For the sharp disk and the 0.25° blur: what fine detail gains, for the oracle, for a search told the shape, and
  for the bank.
- For the other four shapes: what a bank that reads fine detail costs them.
- A proposal for the registered run: the predictions, their bars by rule, and the sizes. Before that run the
  look's own uncertainty is measured, as stage 3 learned to (D7).
- What it suggests for 4b: whether reading further up is worth its cost, and for which shapes.

## Before the look was run (2026-11-28): two steps, and a map that is not cut

**What was seen.** While the look's code was being proved on a few building skies, the curve of question 1 came
out. It is the first thing the code makes: on 20 empty skies (seeds 1 to 20), what the masked finer map holds in
each band of multipoles, over what a whole map would hold there. 1.00 is a map that holds no more than its own.

| multipoles | 224–288 | 288–352 | 352–416 | 416–480 | 480–512 | 512–640 | 640–768 | 768–1024 |
|---|---|---|---|---|---|---|---|---|
| cut, as §5 has it | 1.01 | 1.06 | 1.18 | 1.23 | 1.21 | 1.29 | 1.75 | 3.58 |
| not cut | 1.01 | 1.02 | 1.06 | 1.05 | 1.04 | 1.04 | 1.08 | 1.09 |

So the cut map holds about a fifth too much over the upper third of the fine setting's band. The same map **not
cut** (weakened by the mask's share everywhere, with no pixel set to nothing) holds its own waves to within a tenth
all the way to multipole 1024, which is twice as far as this look meant to read.

*Why that is believable.* The cut is made after the map is smoothed. What it spills into fine waves is therefore
not smoothed, while the sky's own fine waves are, so the spill grows against them the further up one reads. The
mask's share is smoothed along with the map, and what it spills stays in proportion. A map that is not cut is also
simply what masking a sky at full resolution and then smoothing it gives.

**What changes.** §6 had the uncut map as a fallback, to be tried only if the cut one failed. Instead the look is
made in two steps, and both maps are measured.

### Step 1: how the map is masked, and how far up it is read

The oracle only, so it is cheap.

- **Two masked maps of the same skies:** cut, and not cut.
- **Four tops:** multipoles 256, 512, 768 and 1024. *Rule: stage 0's limit for a grid is twice its Nside.*
- **The measure,** for each map, top and kind: the oracle's one-sigma strength with the mask (its spread on empty
  skies over its answer to the pattern) in floors of that top, as the median over clear places (the oracle's
  answer there 0.95 or more).
- **The bar** is §8's: at most 1.10 for every kind with at least 20 clear places.
- **The rule that picks the fine setting:** the highest top over 256 at which a masked map is within the bar for
  every kind judged. If both maps are within it there, the cut one, since every earlier stage used it.
- **The grid** that goes with a top is the coarsest of Planck's whose pixel is under two thirds of the finest wave
  read: Nside 256 for 512, Nside 512 for 768 and for 1024.
- 400 skies (seeds 1 to 400), 60 places (seed 21), all 66 kinds.

### Step 2: the look itself, at the setting step 1 picks

As §7 and §8, with three things made definite.

- **Every filter reads the one map** that step 1 picks.
- **A filter reads to the fine top only if its shape gains by it:** the sharp disk's, the 0.25° blur's, and the
  edge finder. The other four (the 1° edge, the 3° edge, the ramp, the bump) read to 256 and score on Nside 128,
  where §3 says they already have all there is. *Rule: a shape's filter reads fine if the floor's ratio, the fine
  top over 256, is under 0.99 at every radius.*
- **The bank of six** is the two fine filters and the four low ones under shared thresholds. Beside it: the bank
  of five with the fine disk (what a filter for the 0.25° blur adds), and stage 3's bank of five at 256 (the
  control, and what fine detail is measured against).

**What this does to the plan above.** One curve of the look was seen, on 20 building skies, before any run of
it. The change does not narrow what is measured to suit that curve: it measures both maps at four tops and fixes
the choice by a rule written here first.

**One thing step 1 cannot settle.** Our empty skies are masked the short way: the smoothed sky times the mask's
smoothed share. A real sky is masked at full resolution and then smoothed. For large features under a sharp mask
the two are the same thing. Where they differ, by my reckoning the short way spills more into fine waves and not
less, so it should err on the careful side. That is an argument and not a measurement. 4b measures it, on skies
masked at full resolution.

## After step 1 (2026-11-28)

Step 1 was run as written above (the code at 9903dbd; on a pod, 42 minutes, $0.21; `docs/data/stage4/setting1/`).
It is on building seeds and claims nothing.

**What it found.** The oracle's one-sigma strength with the mask, in floors, over clear patterns: the least and
the most over the kinds judged (39 or 40 of the 66 have 20 clear places or more).

| | to 256 | to 512 | to 768 | to 1024 |
|---|---|---|---|---|
| cut | 0.99 to 1.01 | 0.99 to 1.04 | 0.99 to 1.07 | 0.99 to 2.01, seven kinds over the bar |
| not cut | 0.98 to 1.02 | 0.98 to 1.02 | 0.98 to 1.02 | 0.98 to 1.03 |

For the sharp disk alone, which has the most to lose: cut, 1.01 to 1.04 at 512, 1.04 to 1.07 at 768 and 1.5 to 2.0
at 1024; not cut, 0.99 to 1.02, 0.99 to 1.02 and 1.01 to 1.04.

**The fine setting, by the rule: the map not cut, read to multipole 1024, scored on Nside 512.** That is one
octave further than this look set out to read.

**Two checks on a whole map,** where there is no mask to blame. The oracle's spread is 0.97 to 1.01 of the floor
at every top. Its answer to a pattern of strength 1 is 1.000 at 256, 512 and 768, and 0.996 to 1.000 at 1024:
that top is at the grid's limit of twice its Nside, and at most 0.4% is lost there.

**Step 2 at this setting.** A small test at it took about 6 seconds a sky and 2 seconds a pattern on one core, so a
look of §9's sizes is about 5 hours of one core, and about $0.50 on a pod.

**Added to step 2: checks by planting for real,** 40 for each of two banks (the bank of six, and stage 3's bank of
five at 256). With them the look runs exactly the code a registered run would, so no separate pilot is needed
before one.

## After step 2 (2026-11-28)

Step 2 was run as written (the code at c362f67; on a pod, 79 minutes, $0.51; `docs/data/stage4/look1/`). What it
found is in `docs/decisions.md` D9. In a line: the bank of six finds sharp disks at 0.56 to 0.58 of the strength
stage 3's bank needs and the 0.25° blur at 0.79 to 0.82, and costs the other four shapes nothing that can be
measured.

**The grid (§8).** The best pixel keeps 93% of the oracle's answer for the sharp disk at the fine reading, against
97% at the low one, so by §8 a grid twice as fine was tried: small, on this machine, with its criterion set first
(`experiments/stage4_grid.py`, `docs/data/stage4/grid_trial.json`). It would lower the strength a sharp disk needs
by a point and a half. Not taken.

**The look's own uncertainty** was measured before anything was registered on it
(`experiments/stage4_bars.py`, `docs/data/stage4/look1/bars.json`): a ratio of two half-found strengths is known
to 0.2 to 1.7%, and a bank's own strength to 1.1 to 2.2%.

**The judging of the registered run was tried on the look's result** (`docs/data/stage4/look1/predictions.json`).
It claims nothing: the bars were set from this same result.

