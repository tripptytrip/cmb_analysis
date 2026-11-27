# Stage 2: the first look at the methods

**Not a preregistration.** A first look claims nothing. This file says what will be looked at and how, written on
2026-11-27 before any of it is built, so that the look is not shaped by what it finds. It uses building seeds only
(below 10,000). What it finds chooses what stage 3 registers, and stage 3 is run on seeds nobody has looked at.

The owner gave the go on 2026-11-27 (`docs/decisions.md` D5).

## 1. What the look is for

The plan's words: *first look: M0 to M5, six shapes, eleven sizes, low resolution, a few hundred skies. What works
where? Nothing is claimed. It chooses what stage 3 registers.*

Four questions.

1. **How near does a search get to the oracle?** The oracle makes one test. A search makes a great many, and must
   set its threshold higher for it. The matched filter for the right shape, searched over every place and radius,
   is the best a search can do. That is the mark every other method is measured against.
2. **What does not knowing the shape cost?** Each shape is searched for with every shape's filter.
3. **How near do the simple methods get,** and where?
4. **What does agreement between methods add?** The owner's direction was that several methods pointing at the
   same place would be useful verification. The look measures how often they agree by chance, and whether a rule
   that asks for agreement finds more than the best single method at the same false-alarm rate.

## 2. What stays as in stage 1

The setting (the masked base map read from multipole 2 to 256, scores on the Nside 128 grid), the six shapes and
eleven radii, how a pattern is put into a sky, the three sets of skies (one for the spread of each score, one for
the threshold, one for planting), the threshold rule (1 empty sky in 20 gives any candidate, over every place and
radius), the cells that are searched (those whose disk is at least 70% kept), and the exact strength at which each
pattern in each sky is first found.

## 3. Two changes to the scoring, from what stage 1 showed

Both are my choices. The owner was told of them and gave the go without objecting, which is not the same as
choosing them; they are his to overrule.

**The size of a pattern is the radius at which it has fallen to half its central value.** For the disk and its
blurred versions that is R. For the ramp it is where the cosine of the angle is halfway between 1 and cos R (0.71 R
for a small pattern). For the bump it is 0.59 R. *Why: a ramp or a bump has most of its weight near its centre and
the disk that answers it best is smaller than R. Under stage 1's rule a method was not credited for finding one at
that smaller radius unless the list happened to hold one within the factor.*

- A method reports, for each of its filters, the size that filter is tuned to, in the same currency: the radius
  for a filter tuned to a disk, the half-height radius for a matched filter tuned to a ramp or a bump.
- **Found** then reads: some searched cell reaches the threshold with the pattern's sign, at a pixel within half
  the pattern's size of its centre (never more than 5°), with a reported size within a factor of 1.5 of the
  pattern's size. Where no filter of a method is within the factor, its nearest one counts.

**How clear a pattern is, is the oracle's answer to it with the mask.** On a whole sky the oracle answers 1 to a
pattern of strength 1. With the mask it answers less, by the part of the pattern, as the oracle weighs it, that is
out of view. *Why: stage 1's saved numbers (spent seeds, so this too claims nothing) show that the mask's cost to
the oracle at a place is 1 over the square root of that answer, to within a few percent, all the way from an answer
of 0.1 to 1. The share of the disk that is kept orders places as well only for small patterns; at 45° and more it
hardly orders them at all, because an edged pattern's information is in its rim.*

Classes, by that answer: **clear** 0.95 or more, **mostly clear** 0.85 to 0.95, **partly hidden** 0.70 to 0.85,
**hidden** under 0.70. The headline numbers are over patterns that are **not hidden**.

## 4. The methods

Each method multiplies every multipole of the map by one number, for each of the eleven radii, and gives a score
at every pixel. Its standard score is that over its own spread at that pixel and radius on empty skies. All read
multipoles 2 to 256, except the plain disk average, which is the plain average of the map (0 to 256).

| | method | its filter at radius R | the size it reports |
|---|---|---|---|
| M0 | disk average | the average over the disk of radius R | R |
| M1 | ring contrast | the average over the disk less the average over the ring around it of the same area | R |
| M2 | Mexican hat | the spherical Mexican-hat wavelet whose positive middle has radius R (its scale is R/√2) | R |
| M3 | needlet | a band of multipoles from half to twice 2/R (R in radians), with the usual smooth needlet edges (B = 2) | R |
| M4 | matched filter, one for each of the six shapes | the pattern's transform over what the map holds, as the oracle's | the size of the pattern it is tuned to |
| M5 | edge finder | the average over a ring 1.4° wide just inside R less the average over one just outside | R |

*Rules.* M1: the equal-area ring is what the explorer's ranking uses. M2: R/√2 is the scale at which a Mexican hat
answers a disk of radius R most strongly. M3: 2/R is the multipole at which that Mexican hat peaks, so M2 and M3 sit
at the same place and differ only in how sharply they are cut off. M5: 1.4° is two of the finest waves read (180°
over 256, twice).

**M4 for any shape:** the six matched filters together, under one threshold, a pattern being found if any of them
finds it. This is what a search would use when the shape is not known.

## 5. Agreement

- **By chance.** On empty skies, how alike are two methods' scores at the same cell? Two methods that read the
  same fluctuations will flag the same places by chance, and their agreeing means little.
- **As a rule.** For a pair of methods: a cell counts only if both reach a common threshold there with the same
  sign, and that threshold is set so that 1 empty sky in 20 has any such cell. The rule is then scored like any
  method. The pairs: disk average with edge finder, Mexican hat with edge finder, ring contrast with edge finder
  (a blob method with an edge method), and disk average with Mexican hat (two blob methods).
- **Across levels of detail.** The matched filter for a shape is split into three filters, each reading a band of
  multipoles that holds a third of the pattern's information: coarse, medium and fine. The rule asks all three to
  reach a common threshold at the same cell with the same sign. Tried for the 1° edge and for the bump.

A point of theory to be checked against what comes out. For a pattern of known shape in a Gaussian sky, the
matched filter's score holds everything the map has to say about whether the pattern is there. So against the
sky's own fluctuations no agreement rule should beat the matched filter for the right shape. If agreement earns
its place it will be when the shape is not known, or against things the simulated skies leave out.

## 6. Sizes and seeds

- Set A (spreads): seeds 1 to 400. Set B (thresholds): 1,001 to 1,400. Set C (planting): 2,001 to 2,300.
- 50 places, stream `places`, seed 21. Each carries all 66 kinds: 3,300 patterns.
- *Rule: the plan's "a few hundred skies". With 400 skies a threshold rests on 20 skies beyond it and is rough;
  that is good enough to see what works where and not good enough to claim it.*

## 7. What the look hands on

- For every method and rule: its threshold, and its half-found strength in floors for each of the 66 kinds, over
  patterns that are not hidden.
- The mark: the matched filter for the right shape, searched. Every other number as a multiple of it.
- What not knowing the shape costs.
- What agreement adds.
- A proposal for what stage 3 registers: which methods go forward, the predictions, and how many skies each needs.

## After look 1 (2026-11-27): one fault mended, two things added, and a second look

Look 1 was made as written above (code at 20cb42b; `docs/data/stage2/look1/`). It ran on a pod, because two other
sessions' jobs held this machine: the owner confirmed the cost first, and it came to nine cents.

**The fault.** §3 changed how a pattern is called hidden (by the oracle's answer) and §2 left the cells that are
searched as in stage 1 (those whose disk is at least 70% kept). The two do not fit. A large edged pattern can have
most of its rim in view, and so not be hidden, while less than 70% of its disk is kept, so that no cell near its
centre was searched by anything. In look 1 that made 21 to 36% of the not-hidden patterns at 45° and 60°
unfindable by every method, the matched filters included, and its numbers at those radii are not to be used.

**Mended so, in look 2.** A method searches a cell if a pattern of the kind its filter is tuned to, centred there,
would not be hidden from it: its answer to that pattern with the mask is at least 70% of its answer on a whole sky.
For a matched filter the kind is its own shape; for every other method it is the flat disk of that radius. For the
plain disk average this is stage 1's rule, near enough (the share of the disk kept; over 99% of cells agree up to
30°). An agreement rule searches the cells that all its members search.

**Added, because look 1 raised them.**

- **A threshold shared out by radius.** With one threshold for all radii, the small radii, which have the most
  independent places, set it, and a large pattern has to clear a bar set for small ones. Look 1 showed it: for
  bumps of 30° and more the plain disk average beat the matched filter for a bump, not by reading the sky better
  but because its one threshold was lower (4.7 against 5.2). So each method is also scored with a threshold for
  each radius: that radius's own 1-in-20 level, all raised by one factor so that 1 empty sky in 20 still reaches
  any of them. Both ways are reported. *This is a choice about how the false-alarm allowance is spread over
  sizes, and it is the owner's to make before stage 3 registers anything.*
- **Two either-or rules,** to see how few filters do when the shape is not known: the matched filters for the 1°
  edge and the ramp together, and the Mexican hat with the edge finder.

**Also corrected.** §1 called the matched filter for the right shape, searched, "the best a search can do". It is
the best single test at one cell. Over a whole search the threshold matters as much as the filter, and look 1 shows
another method can come out ahead of it. It stays the mark the others are measured against, and is not a bound.

**Sizes for look 2:** set A 1 to 400, set B 1,001 to 2,000 (a thousand, so that a level by radius rests on 50 skies
beyond it), set C 2,001 to 2,300, and 60 places from seed 21.
