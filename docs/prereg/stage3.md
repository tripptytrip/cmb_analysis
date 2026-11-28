# Preregistration: stage 3 — which method goes forward, and does agreement find more?

**Written:** 2026-11-28, after stage 2's first look (`docs/decisions.md` D6, which claims nothing) and the owner's
five decisions on it, and before this stage's code, its pilot and its run. Every number below is set by a stated
rule. The run is made on seeds nobody has looked at.

## 1. What this stage decides

Stage 2 looked, on building seeds, at six methods and several rules that join them. It found that one bank of
matched filters does nearly as well as a filter told the shape, that the simple methods are each nearly a matched
filter for one family of shapes, and that asking methods to agree does not find more. A first look claims nothing.
This stage tests those findings on fresh seeds, with every bar fixed beforehand.

The plan's words for it: *registered bake-off on fresh seeds. Which method is best for each shape and size, and
what does agreement add? Decided by registered predictions, judged held, not held or not tested. The methods and
the agreement rule that go forward.*

The real sky is not read.

## 2. What stays as it was

- **The setting:** the masked base map read from multipole 2 to 256, scores on the Nside 128 grid.
- **The patterns:** six shapes at eleven radii, 66 kinds, planted with both signs at places spread evenly at random,
  put into a sky the way the sky itself gets into the map (`docs/prereg/stage1.md` §2).
- **The floor and the oracle** (stage 1, §3 and §5).
- **Standard scores:** a method's output over its own spread at that pixel and radius on empty skies.
- **The strength-to-find:** for every pair of an empty sky and a pattern, the exact strength at which the pattern
  is first found; the half-found strength is the median over pairs.
- **Three sets of skies:** one for the spreads, one for the thresholds, one for planting.

## 3. What the owner settled after stage 2 (D6)

1. **A pattern's size** is the radius at which it has fallen to half its central value. A filter reports the size
   it is tuned to in the same currency. A pattern is **found** if some searched cell reaches its threshold with the
   pattern's sign, at a pixel within half the pattern's size of its centre (never more than 5°), at a filter whose
   size is within a factor of 1.5 of the pattern's (the nearest filter, where none is).
2. **How clear a pattern is,** is the oracle's answer to it with the mask (1 on a whole sky). **Not hidden** means
   an answer of 0.70 or more, and every half-found strength below is over patterns that are not hidden.
3. **A method searches a cell** if a pattern of the kind its filter is tuned to, centred there, would not be hidden
   from it: its answer with the mask is at least 0.70 of its answer on a whole sky. A rule that joins methods to
   agree searches the cells that all of them search.
4. **The false-alarm allowance is shared out by radius.** A method has a threshold for each radius: the level that
   1 empty sky in 20 reaches at that radius alone, times one factor for the whole method, chosen so that 1 empty
   sky in 20 reaches the threshold at any radius. For a bank of several filters the factor is one for the whole
   bank. For a rule that joins methods to agree, the level at a radius is the one that 1 empty sky in 20 reaches
   with all its members together, and the factor is found the same way. All from set B.
5. **Agreement is not a detection method.** This stage still tests that it does not find more.

## 4. The methods and rules in the run

| | what | role |
|---|---|---|
| the oracle | the matched filter told the shape, size and place | the reference of stage 1 |
| the mark | the matched filter for the right shape, searched (one for each of the six shapes) | what a search told the shape would do |
| **the bank** | the matched filters for the disk, the 1° edge, the 3° edge, the ramp and the bump, under shared thresholds; found if any finds it | **the method proposed to go forward** |
| M5 | edge finder | built apart from the bank, as a check on it |
| M2 | Mexican hat | the same |
| M1 | ring contrast | compared |
| M0 | disk average | the baseline |
| three bands | the matched filter for the 1° edge cut into three bands of equal information, all three to agree; and the same for the bump | agreement across levels of detail |
| pairs | ring contrast with edge finder; Mexican hat with edge finder; disk average with Mexican hat | agreement between two methods |

Left out: the needlet (in the look a slightly worse Mexican hat, and blind at 90°). The disk blurred by 0.25° has
no filter of its own in the bank: at this setting its filter is the disk's (the look: the same numbers to two
figures). It is still planted, and its own filter still serves as its mark.

Reported and judged nothing: the Mexican hat and the edge finder as a bank of two; the matched filters for the 1°
edge and the ramp as a bank of two.

## 5. The run

| set | seeds | skies | used for |
|---|---|---|---|
| A | 60,001 to 62,000 | 2,000 | the spread of every method's output at every cell |
| B | 62,001 to 64,000 | 2,000 | the thresholds |
| C | 64,001 to 65,000 | 1,000 | planting, and the false alarms |

- **150 places,** stream `places`, seed 65,001. Each carries all 66 kinds: 9,900 patterns.
- **Checks by planting for real:** 100 pairs each for the bank, for the three bands of the 1° edge, and for the
  Mexican hat with the edge finder, drawn at random among pairs whose worked-out strength is positive and finite
  (stream `checks`, seed 65,002). The pattern is really added to the sky's map at 0.995 and at 1.005 of the
  worked-out strength and the map put through the rule from the start.

*Rules for the sizes.* Set A as in stage 1 (a spread known to 1.6%). Set B has 2,000 because every comparison
rests on thresholds: a level then rests on 100 skies beyond it. Set C has 1,000 because the half-found strengths
are medians over 1,000 skies and 50 to 130 places, which the skies alone fix to well under a point; more skies
there would not sharpen what the thresholds leave uncertain. 150 places so that every kind has at least 50 that
are not hidden if the look's shares hold (the fewest there was 21 of 60).

**In parallel, without changing the answer.** The skies are worked through in blocks of 50, in seed order, and the
blocks' results are joined in block order. So the result is the same, to the last bit, however many processes
share the work. A test holds this.

**Where.** On pods (the owner's word, D6: about $0.65 for this stage, each launch and its cost reported): a pilot,
then the run, from a clean tree, with numerical warnings as errors. Each is made whole on one machine.

**The pilot.** The same code on building seeds at a quarter of the size: sets A and B of 500 (seeds 1 to 500 and
1,001 to 1,500), set C of 250 (2,001 to 2,250), 40 places (seed 21), 20 checks a rule. Its numbers are added under
"After the pilot" before the run, and claim nothing.

## 6. How the bars are set

**Each bar is the look's worst value moved 5% further out, and rounded outward to two decimals.** *Why 5%: a
number from the look and the same number from this run each carry about 1 to 1.5% of luck (the thresholds, the
places, the skies), so 5% is about three times the two together.* The look's values are look 2's with thresholds
shared out by radius (`docs/data/stage2/look2/result.json`). Two predictions have no number from the look, because
the look scored the agreement rules under one threshold only. Their bars are given here by argument, the pilot
measures them, and if the pilot puts either within two of its own uncertainties of its bar the bar is looked at
again before the run, in a dated note that says why.

## 7. Predictions

Half-found strengths are over patterns that are not hidden, with thresholds shared out by radius unless it says
otherwise.

- **P1. The bank is nearly as good as being told the shape.** For each of the 66 kinds, the bank's half-found
  strength is at most **1.13** times the mark's. *(The look: 0.98 to 1.07.)*
- **P2. What searching costs.** (a) For each of the 44 kinds with an edge (the disk and its three blurred
  versions), the mark's half-found strength is between **2.31** and **3.05** times the oracle's. *(The look: 2.43
  to 2.90.)* (b) Sharing the allowance out by radius helps large smooth patterns and costs edged ones little: for
  the ramp and the bump at 45°, 60° and 90°, the bank's half-found strength is at most **0.86** of what it is
  under one threshold; for every kind with an edge it is at most **1.13** times. *(The look: 0.65 to 0.81, and
  0.95 to 1.07.)*
- **P3. Two methods built apart from the bank agree with it.** (a) The edge finder's half-found strength is at
  most **1.13** times the mark's for the disk, the disk blurred by 0.25° and the 1° edge at every radius (33
  kinds). *(The look: 1.02 to 1.07.)* (b) The Mexican hat's is at most **1.16** times the mark's for the bump at
  every radius (11 kinds). *(The look: 1.01 to 1.10.)*
- **P4. Agreement does not find more.** (a) For the 1° edge at every radius, and for the bump at every radius up
  to 60°, the three-band rule's half-found strength is at least **1.00** times the mark's: asking three levels of
  detail to agree never beats the plain matched filter for that shape. *(By argument: for a known shape in a Gaussian sky
  the matched filter's score holds all there is. Under one threshold the look gave 1.05 to 1.21. 90° is left out
  for the bump, whose three bands there are single multipoles.)* (b) For each of the 66 kinds, no pair rule's
  half-found strength is under **0.95** of the bank's. *(By argument: a pair of methods that agree adds nothing
  the bank's filters do not hold. Under one threshold the look had pairs ahead of the mark by up to 14%, which it
  put down to their one threshold being lower; shared out by radius that should go.)*
- **P5. The bank against the baseline.** For each kind with an edge the bank's half-found strength is at most
  **0.74** of the plain disk average's. For the ramp and the bump it is at most **1.07** times. *(The look: 0.16
  to 0.70, and 0.50 to 1.01: for large smooth patterns the disk average is as good as anything.)*
- **P6. False alarms are what they are meant to be.** For the bank, the mark's six filters, M5, M2, M1 and M0,
  each: of set C's 1,000 empty skies, between **29** and **71** reach a threshold somewhere. *(50 are expected;
  the count's own scatter is 6.9 and the thresholds', from set B, 4.9; together 8.4; 2.58 of those either way is
  28.3 to 71.7, taken inward to whole skies as in stage 1. With eleven of these judged, one may fall outside by chance about one run in nine; P6
  holds if at most one does and the bank's own is inside.)*
- **P7. The short cut is right.** In all 300 checks by planting for real, the pattern is not found at 0.995 of its
  worked-out strength and is found at 1.005.

## 8. What goes forward

- **The bank goes forward as the detection method if P1 holds.**
- **Agreement stays out of detection if P4 holds.** If a part of P4 fails, the rule that beat its bar is carried
  into stage 4 beside the bank, and the owner decides.
- **P6 and P7 are the harness's own checks.** If either fails, no number from this run is relied on until it is
  mended, by a dated amendment and a repeat on unused seeds.
- P2, P3 and P5 are judged held or not held and decide nothing by themselves.

## 9. Reported, deciding nothing

Every method's and rule's half-found strength for every kind, in floors and in µK; the same over clear patterns;
the thresholds; what not knowing the shape costs, filter by filter; how alike two methods' scores are on empty
skies; the share of patterns each method never finds; the two banks of two.

## 10. If a prediction does not hold

Nothing is adjusted and re-run until it holds. What came out is reported as it came out, and the stage stops for
the owner with it.

## 11. What is kept

`docs/data/stage3/run1/`: the settings, thresholds, every half-found strength with its spread over ten blocks of
set C, the false-alarm counts, the 300 checks, the predictions judged, a manifest. The pilot's in
`docs/data/stage3/pilot/`. The strength-to-find of every pair stays on the local disk.

## After the pilot (2026-11-28, before the run; none of this claims anything)

The pilot was made on building seeds at a quarter of the run's size (sets A and B of 500 skies, set C of 250, 40
places, 20 checks a rule), on a 4-core pod, with the code at c3cfd4f. It took 14 minutes and cost about four cents.
Its numbers: `docs/data/stage3/pilot/`.

**One process and several give the same bits.** A test in the suite holds it for the joining of blocks
(`tests/test_blocks.py`). The whole of this stage's code was also run at c3cfd4f over several blocks of each set
with three processes and with one: all 16,377 numbers of the two summaries and all 34 saved arrays are the same to
the last bit.

### How uncertain the pilot's numbers are

§6 took a number from the look and the same number from the run to carry about 1 to 1.5% of luck each. Before the
run I measured it on the pilot, by drawing the pilot's skies and places again (`experiments/stage3_bars.py`, which
says how; its table is `docs/data/stage3/pilot/bars.json`). **The pilot's own uncertainty on a ratio of two
half-found strengths is 1.2 to 3.8%.** That makes the look's about 0.9 to 2.7% (its thresholds rest on twice the
skies) and the run's about 0.6 to 1.9% (four times). It is largest for the agreement rules and for large smooth
patterns, whose thresholds rest on fewer independent places. So §6's figure was about right for the run and low
for the look on those.

### What the predictions rest on, as the pilot measured it

"Away" is how far the pilot's value nearest the bar is from it, counted in the pilot's own uncertainty on that
value. "Misses" is the chance that the run misses the bar with nothing wrong, if the pilot were all that is known.

| | bar | the pilot | away | misses |
|---|---|---|---|---|
| P1 the bank over the mark, 66 kinds | at most 1.13 | 0.985 to 1.065 | 4.6 | under 0.1% |
| P2 (a) the mark over the oracle, 44 kinds with an edge | 2.31 to 3.05 | 2.44 to 2.92 | 2.7 | 3% |
| P2 (b) the bank, shared out by radius over one threshold: ramp and bump at 45°, 60°, 90° | at most 0.86 | 0.65 to 0.80 | 3.5 | 0.1% |
| P2 (b) the same for the kinds with an edge | at most 1.13 | 0.95 to 1.07 | 4.0 | 0.1% |
| P3 (a) the edge finder over the mark, 33 kinds | at most 1.13 | 1.04 to 1.08 | 3.5 | 0.4% |
| P3 (b) the Mexican hat over the mark, the bump | at most 1.16 | 1.02 to 1.13 | 1.9 | 5% |
| P4 (a) as registered: three bands over the mark, the 1° edge, and the bump up to 60° | at least 1.00 | 1.10 to 1.17, and 1.02 to 1.26 | 0.7 | 47% |
| **P4 (a) as amended below** | at least 0.95 | the same | 2.3 | 3.5% |
| P4 (b) as registered: the best pair rule over the bank, 66 kinds | at least 0.95 | 0.98 to 2.52 | 1.7 | 22% |
| **P4 (b) as amended below: the best pair rule over the mark** | at least 0.95 | 1.03 to 2.65 | 3.0 | 2.4% |
| P5 the bank over the disk average, kinds with an edge | at most 0.74 | 0.35 to 0.70 | 2.4 | 2.4% |
| P5 the same for the ramp and the bump | at most 1.07 | 0.50 to 1.02 | 1.9 | 7% |
| P6 skies of set C reaching a threshold, eleven methods | 2 to 23 of 250 for the pilot's size | 5 to 13 | | |
| P7 checks by planting for real | all | 60 of 60 | | |

### Amendment 1: the bar of P4 (a) is 0.95, not 1.00

§6 said that the two bars set by argument would be looked at again if the pilot put either within two of its own
uncertainties of its bar. For P4 (a) it did: for the bump at 30° the three-band rule came out at 1.02 times the
mark, which is 0.7 of the pilot's uncertainty there (3.0%) from 1.00.

**The argument I gave for 1.00 was wrong for a search, and I should have known it.** That the matched filter's
score holds all there is to know is true of one test at one cell. In a search a rule's thresholds matter as much
as its filter, and a rule can come out a few percent ahead or behind through them alone. Stage 2's look had shown
exactly this, and D6 says so. A bar at 1.00 leaves no room for it: by the pilot's numbers the run would miss it
about one time in two, with nothing found.

**So P4 (a) reads: for the 1° edge at every radius, and for the bump at every radius up to 60°, the three-band
rule's half-found strength is at least 0.95 times the mark's.** What the stage asks is unchanged: agreement does
not find more, to within the few percent that thresholds alone can move a rule.

### Amendment 2: P4 (b) is judged against the mark, not against the bank

The provision catches P4 (b) as well. Two pair rules came within two of the pilot's uncertainties of 0.95 of the
bank: the ring contrast with the edge finder (0.984 for the 1° edge at 5°, 1.8 uncertainties away) and the disk
average with the Mexican hat (0.997 for the bump at 45°, 1.7 away). The third, the Mexican hat with the edge
finder, came within 2.1 (0.992 for the 1° edge at 3°).

**Looking again, the fault is in what the bar is set against, not in its number.** The bank pays for covering five
shapes: its thresholds are higher than one filter's, and P1 allows it to need up to 13% more than the mark for
that. At those three kinds it needs 4 to 5% more. A pair rule covers one family of shapes and pays no such price.
So a pair rule can come out ahead of the bank without agreement having found anything, and that is what the pilot
shows: at those same kinds the pair rules need 3 to 4% *more* than the plain matched filter for the right shape.

What P4 asks is whether asking methods to agree finds more than one method can. The proposal the owner agreed to
said it that way (D6: "no agreement rule beats the best single method by more than a stated margin anywhere").
Setting the pair rules against the bank was my wording in §7, and it let the bank's price, which is P1's business,
into P4.

**So P4 (b) reads: for each of the 66 kinds, no pair rule's half-found strength is under 0.95 of the mark's.** That
is the same thing P4 (a) is set against, and the same margin.

- *Why the mark and not "the best single method".* The mark is fixed beforehand; the best of ten methods would be
  picked after the run, partly by luck among them. It is also the harder test of the two, since nothing single is
  counted as better than the mark. In the pilot the best single method was the mark, or within 2.6% of it, for
  every kind.
- **What the registered wording would have said is still worked out and reported,** for both parts of P4, beside
  the amended ones (`as_registered_before_the_amendments` in the result). It is judged nothing.

Both amendments are made before the run, on building seeds. The code that judges changes by the one bar and the
one reference, and adds the registered wording's own answer.

### Left as registered

The other bars come from the look by §6's rule and are not touched. Two of them are within two of the pilot's
uncertainties of the pilot's nearest value: P3 (b) (the Mexican hat on the bump at 5°: 1.13 against 1.16) and the
smooth part of P5 (the bank against the plain disk average on the bump at 45°: 1.02 against 1.07). §6's provision
is for the two bars set by argument and does not reach these. Neither decides anything by itself (§8). If either
misses, it is reported as it came out.

**Taken together,** if the pilot were all that is known, the chance that the run misses some bar with nothing
wrong is about one in five, and over half of that is those two. The look, whose thresholds rest on twice the
pilot's skies (the pilot's are among them), gave much the same values, so the real chance is somewhat smaller.

### The run

On an 8-core pod with 16 GB, six processes, about 45 minutes, about $0.22. The pilot's four cents and this make
about a quarter of a dollar of the $0.65 agreed for the stage.
