# Stage 6b: the checks on a candidate, and their pass rules

**Written:** 2026-11-30, while stage 6a's registered run was being made (it touches nothing of 6a), after the owner's
word on how the checks may read the real maps (D13). Every number below is set by a stated rule.

## 1. What this part decides

The plan fixes the checks on a real-sky candidate in advance, each with a pass rule "set on planted skies, by how
often a true pattern passes it" (`docs/plan.md`, the ingredients). This part writes down each check, how it reads the
maps, and its pass rule, so that stage 7 applies them as they stand. It reads nothing of the real sky's CMB: only the
differences between maps, which hold none (D13), and the masks.

## 2. A candidate, and its score in a map

A candidate is what the frozen bank hands stage 7: a searched cell (a place), a radius, the member of the bank that
reached its threshold there (so a shape), and a sign. Its **score** in a map is that member's output at that cell
over the member's frozen spread there (6a), exactly as in the search. The same filter and the same spread are used for
every map, so two maps' scores can be compared directly.

**Why differences hold no CMB.** A true pattern is part of the CMB, and the CMB is the same in every map below once
each is brought to one blur. So the difference of two maps' scores at a place is the score of the difference of the
two maps there: their noise, their leftover foregrounds, and what each map's processing does differently. The
filters are linear, so a true pattern passes a check at a place **exactly when the leftovers there do**, whatever its
strength. The share of places where the leftovers pass is the share of true patterns that pass. That is how "set on
planted skies, by how often a true pattern passes it" is met for checks 1 to 4; planting is still done, as a check of
the code (section 5).

## 3. The checks

Each map is brought to the finer map's blur (20′) with its own beam, then down the long way, as the real sky is, and
scored by the frozen bank. Where a map is too coarse for 20′ (30 GHz, WMAP), it is compared at the coarser map's blur
(40′), through the bank's members reading to multipole 256, and a candidate from a member reading to 1024 is read
there by the member of the same shape family reading to 256 (the disk and the 0.25° blur by the low disk filter).

1. **The four cleaned maps.** The candidate's score in NILC, SEVEM and Commander, each minus its score in SMICA.
2. **The two halves.** Its score in the first half-mission map minus its score in the second (SMICA's halves). A
   pattern present in both and absent from their difference is this one check.
3. **The frequencies.** Its score at 70, 100, 143 and 217 GHz, each minus its score in SMICA. **Nothing unusual at
   30 or 857 GHz:** its score in the 30 GHz map minus SMICA (at 40′), and in the 857 GHz map (dust; in its own units,
   over the spread of that map's scores), each inside what the rest of the sky shows.
4. **WMAP.** Its score in WMAP's V and W maps (foreground-reduced) minus its score in SMICA, at 40′.
5. **The mask.** The candidate's disk is not hidden (at least 70% clear), and no small hole of the common mask (a
   point source: a hole of at most 1 square degree) lies within 1° of its rim.
6. **The band check.** See section 6: it is looked at first, and the owner decides what it becomes.

**The pass rule for checks 1 to 4.** A score difference passes if it is within **k** times the leftovers' local
spread: the root mean square of the same difference over the searched cells around the candidate, at the same
radius, weighted by a Gaussian of 10° full width at half height (or of the radius, if larger). For each check, member and radius, **k is set so that 99% of the searched
cells pass** (and the 30 and 857 GHz scores so that 99% of cells are inside). *Rule: a true pattern passes each check
99 times in 100; there are nine score checks, so it passes all of them about 91 times in 100 at the worst, if they
were unrelated.* The look reports how far that is from the truth for these maps, whose leftovers are related.

**The pass rule for check 5** is geometric, as stated. The share of places that pass it is measured over 10,000
random places.

## 4. What is read, and from where

The real maps: SMICA (full and both halves), NILC, SEVEM, Commander (2018), the frequency maps at 30, 70, 100, 143,
217 and 857 GHz, WMAP's nine-year foreground-reduced V and W maps, the common mask and WMAP's KQ85 mask
(`data/SOURCES.tsv`: each file's size and SHA-256). Their beams: Planck's instrument model files (RIMO) and WMAP's
beam transfer functions, fetched from the same archives. Only differences of maps are scored, and the 857 GHz map,
which holds no CMB that the check could use. **No candidate's score in SMICA, and no statistic of SMICA alone, is
read.**

## 5. Checks of the code

- **Planting through each map's beam.** The rule rests on a true pattern coming out the same in every map once each
  map's own beam is divided out. For each map compared with SMICA, three patterns (a sharp disk of 5°, a 1° edge of
  10°, a bump of 20°) at random places are made as that map would show them and as SMICA would, both brought down,
  and scored by the bank: what is left of the pattern's own score in their difference is reported. It should be a
  small fraction of the pattern's own score; where it is not, a true pattern could fail that check by its own
  strength, and the check is reported as unfit until mended.

## 6. The band check: a look first

The plan gives the band check the job of separating a pattern from a chance fluctuation: whether a candidate shows in
coarse, medium and fine detail in the proportions its shape predicts. There is an argument that it cannot, for a
candidate the bank found: the matched filter's output carries all the evidence the map holds about a pattern of that
shape, and what is left over (how the strength splits among the bands) is the same whether or not a pattern is there.
A chance Gaussian fluctuation strong enough to reach the threshold splits among the bands as a true pattern would. If
so, only the false-alarm rate separates them, and the band check's use is against what is not the CMB's kind of
fluctuation (leftover foregrounds, point sources) and against a candidate whose shape is not the one that found it.

**The look** (on building seeds, claiming nothing): each member's strength split into three bands of multipoles that
carry a third of its signal-to-noise each; the spread of the split for (a) patterns planted at their half-found
strength and (b) the cells of empty skies of ours that reach a looser threshold (one candidate per empty sky on
average, the plan's loose setting). If the argument holds, (a) and (b) are the same. The owner then decides what the
band check becomes in the freeze.

## 7. What is kept

`docs/data/stage6/checks/`: for each check, member and radius, the factor k and the share of places passing; the
mask check's share; the planting checks; the band check's look. The leftover maps stay on the local disk.

## Before any leftover was computed (2026-11-30): the beams are matched before masking

The first planting through each map's beam (section 5) found the cleaned maps right (at most 0.05% of a pattern's own
score left in a difference) and the frequency maps wrong: up to 135% at 70 GHz and 41% at 100 GHz. Each map had been
masked first and its beam divided out after, as SMICA alone is brought down for the search; dividing a beam out after
masking magnifies what the mask's edge does to a pattern, differently for each beam, so a pattern (and the CMB) near
the edge would not cancel. The run was stopped before any leftover was computed or written. **Mended:** each map is now
brought to one blur over the whole sky first, through its own beam and grid, then masked at full resolution, then
brought down (`experiments/stage6b.py`, `bring_down`). Everything in sections 3 to 5 is computed again with it.
Nothing else changes.

## Amendment 1 (2026-12-01): the mask check's rule, which failed true patterns

The mask check as written in section 3 was computed (on the mask alone, which holds nothing of the sky) and failed
true patterns almost always: the common mask has 3,180 small holes (masked point sources), so a hole lies within 1°
of the rim of 76% of random places at 2° and of nearly all from 15° up. The plan asks for each check's pass rule to be
set by how often a true pattern passes it, so the rule is unfit, and is changed before it is used:

- the candidate's disk is not hidden (at least 70% clear), as before; and
- **the masked share of the band within 1° of its rim is no more than 99% of the not-hidden places show,** radius by
  radius, over the same 10,000 random places.

So among places not hidden, a true pattern passes 99 times in 100, as with the other checks; what fails is a rim
running along more mask than nearly any place's. The outputs now also record the commit they came from, and checks 1
to 5 are computed again from the amended code.

## Correction (2026-12-01): the number of verdicts

Section 3 counted nine score checks; there are twelve (the three cleaned maps, the halves, six frequencies, WMAP's two
bands), and the mask makes thirteen. So a true pattern passes all of them at least 87 times in 100, not 91; D15's "all
ten at least 90 times in 100" is corrected the same way in D17.
