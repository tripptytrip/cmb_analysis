# What the theory says about the edge of a collision's imprint

**Written:** 2026-11-28, at the opening of stage 4, as the plan asks (`docs/plan.md`, the first risk: *if the true
edge is smooth, the search is limited by the texture's large features. Stage 4 opens with a reading of the current
theory on the edge*).

**How it was made.** A delegated reading of the papers themselves, 25 of them, with every statement tagged by
where it was read. The quotes this note rests on were then checked against the papers' text. They are given
verbatim below. Numbers marked *(worked out)* are arithmetic from a paper's formula, not a figure the paper prints.

## In short

1. **No jump at the edge.** Every theory paper from 2011 on says the temperature is continuous across the edge of
   the disk a collision would leave. At most its slope changes there (a kink). The later simulations allow a
   gentler start still.
2. **The kink is rounded over about a degree,** by sound waves in the plasma before the light was released.
3. **So the signal lives in the large features of the sky.** The searches that modelled this found the weight at
   low multipoles, and judged multipole 256 enough.
4. **A jump was allowed for in the first search (2011) and dropped afterwards.** The data showed none.
5. **Every published search used WMAP.** None was found that uses Planck. Two of the papers explain why one would
   not gain: for a pattern without a jump, WMAP already read all the sky has to say.

## The profile inside the disk

- **A straight line in the cosine of the angle, reaching zero at the edge** (this project's *ramp*). Chang, Kleban
  & Levi 2009; Czech et al. 2010; Kleban, Levi & Sigurdson 2011 (δT/T ∝ Θ(θc − θ)(cos θ − cos θc)); Gobbetti &
  Kleban 2012; Osborne, Senatore & Smith 2013.
- **Or a power of it.** Wainwright et al. 2014a fitted (cos θ − cos θc)^κ with κ from about 2 to 3.5, for one
  model. Wainwright et al. 2014b revised that: "the analytic and numerical results support a power-law fit with an
  index 1 < κ ≲ 2", and for unlike bubbles "a power law is not an accurate fit". Feeney et al. 2015 use a straight
  part plus a squared part.

## The edge

| paper | what it says |
|---|---|
| Chang, Kleban & Levi 2009 | a kink: the field is continuous at the edge, only its slope changes |
| Feeney et al. 2011 | added a jump of its own to the template. The earlier authors "did not predict the existence of a temperature discontinuity zcrit. While further work is needed … we allow bubble collisions to produce modulations" with and without one. The data favoured none |
| Kleban, Levi & Sigurdson 2011 | with the full physics of the plasma, the profile "decreases linearly in cos θ, and then smoothly transitions to a constant at θ = θc (with no edge or discontinuity)" |
| Gobbetti & Kleban 2012 | "a 'step' discontinuity present at the start of inflation evolves into a kink (a discontinuity in the derivative)" |
| McEwen et al. 2012 | "we restrict our attention to zcrit ∼ 0 µK", and a smooth cut-off in place of the sharp one |
| Feeney et al. 2013 | "theoretical work … suggests that there is no discontinuity in temperature at the causal boundary, and we therefore restrict our attention to zcrit = 0" |
| Osborne, Senatore & Smith 2013 | fitted both, with and without a jump: "there is some disagreement in the literature as to which … is better motivated" |
| Wainwright et al. 2014a | "the perturbation smoothly increases from R = 0 — there is no sharp edge to the collision boundary" |
| Wainwright et al. 2014b | a kink in some models, a smooth squared start in others |
| Johnson et al. 2016 | an observer on the far side of the collision would see the signal "spreading … out over the whole CMB sky", not a disk |

**Where they disagree.** On the jump: allowed in 2011, excluded by the theory papers of 2011 and 2012, left open
by the 2013 analysis that fitted both. On how gentle the start is: a kink (κ = 1), or between a kink and a squared
start (κ from 1 to 2).

## What rounds the edge, and over what scale

- **Sound waves.** The kink "spreads at the sound-speed … in the plasma, and evolves into a smooth profile confined
  within the sound horizon" (Kleban, Levi & Sigurdson 2011). The sound horizon is about 0.6° on the sky. For a disk
  of about 90° the rounded ring is "θs ≈ 2θsh = 1.3°. For smaller disks, θs is larger". *(Worked out* from their
  formula: 1.4° at 60°, 2.5° at 30°, about 8° at 10°.)
- "The effect of including the CMB transfer function is to smooth sharp features in the profile, with smoothing
  length ≈ 1° given by the CMB acoustic scale" (Osborne, Senatore & Smith 2013).
- **Where the weight lies.** For a pattern without a jump, "the statistical weight comes entirely from angular
  scales of order 1 degree or larger". "The bubble signal comes mainly from low ℓ in the ramp model, and from
  intermediate ℓ in the step model" (Osborne, Senatore & Smith 2013). McEwen et al. 2012 stop at multipole 256
  "since this is sufficient to represent the bubble collision signatures of interest".

**A point that cuts the other way.** Sound waves round the sky's own fine detail as much as they round a pattern's
edge. So if a jump did exist before the light was released, its fine detail would still stand out against the
sky's, and finer data would help: "Planck data is unlikely to improve constraints on the ramp model parameters …
but will improve constraints on the step model" (Osborne, Senatore & Smith 2013). Fine detail is where a jump
would show. It is not where the predicted pattern shows.

## Sizes, strengths and numbers

- **Radius.** Any, with large disks likelier: the number per degree of radius goes as the sine of the radius, from
  0 to 90°. *(Worked out:* 1.5% of disks under 10°, 13% under 30°.)
- **Strength.** Not fixed by theory. The WMAP search of 2013 would find half of the collisions "with a
  signal-to-noise ratio of greater than 3" at ΔT/T > 6.5 × 10⁻⁵, about 177 µK, "relatively independent of the
  angular scale" (Feeney et al. 2015, of the 2013 pipeline).
- **How many.** Unknown: the 2013 search puts it at fewer than 4.0 that it could have detected, at 95%.

## The searches so far

| search | pattern fitted | radii | data | result |
|---|---|---|---|---|
| Feeney, Johnson, Mortlock & Peiris 2011 | ramp, with a jump allowed | 1° to 89° | WMAP 7-year, W band | four features of note, none favoured; no jump seen |
| McEwen, Feeney, Johnson & Peiris 2012 | ramp, no jump | 1° to 90°, multipoles to 256 | WMAP 7-year, W band | 16 candidates; no limit set |
| Feeney et al. 2013 | ramp, no jump | 2° to 90° | WMAP 7-year, W band | no candidate favoured; fewer than 4.0 collisions at 95% |
| Osborne, Senatore & Smith 2013 | ramp, and ramp with a jump, both put through the plasma's physics | every radius | WMAP 7-year, V and W bands | no signal; limits on both |

**Planck.** No search for a collision's imprint in Planck's maps was found: not in the Planck collaboration's own
papers on isotropy (2013, 2015, 2018, read for it), not among some 420 papers that cite the searches above, not
by direct search. A thesis or a conference paper outside those lists could exist. Two papers say why the gain
would be small: "there is no improvement to be gained from future temperature data, … adding polarization improves
detectability by approximately 30%" (Feeney et al. 2015), and for a pattern without a jump WMAP's limits are "the
ultimate constraints which can be obtained" from temperature (Osborne, Senatore & Smith 2013).

## Polarisation (for the follow-up of a candidate)

Light from near the edge is polarised along or across the radius, with nothing at the centre. A disk over about
12° shows two rings at the edge, about 1.3° apart, which come from the kink and are absent if the start is squared
(Czech et al. 2010; Kleban, Levi & Sigurdson 2011; Feeney et al. 2015). A small disk needs |δT/T| of about
2 × 10⁻⁴ to show in polarisation.

## What this means here

1. **The pattern the theory predicts is this project's ramp,** with its kink rounded over a degree or so, or
   gentler. Stage 3's bank holds a filter for the ramp and one for a smooth bump, and reads to multipole 256,
   which is all there is to read for either.
2. **Stage 4's fine detail is a search for something the theory does not predict:** a jump at the edge. Only the
   two sharpest of the six shapes have anything to gain from it (`docs/prereg/stage4a-look.md` §3). It is kept
   because the owner chose a family of shapes that runs from the sharpest edge to none (D1), and because a jump
   would be seen much further down if it were there.
3. **What to expect of the search for the predicted pattern:** about what WMAP's searches reached, now from
   Planck. Stage 3's bank finds half of the ramps at 145 to 233 µK from 10° to 90° at 1 false alarm in 20 over the
   whole search; the 2013 WMAP search found half at about 177 µK by its own rule. The two rules differ, so the
   numbers are of a kind and not a comparison.
4. **Two shapes the theory names are not among the six:** the ramp with its kink rounded, and the squared start.
   Before the freeze, both should be planted, to see what the frozen bank needs to find them.

## The papers

| | arXiv |
|---|---|
| Chang, Kleban & Levi 2009, *Watching worlds collide: effects on the CMB from cosmological bubble collisions* | 0810.5128 |
| Czech, Kleban, Larjo, Levi & Sigurdson 2010, *Polarizing bubble collisions* | 1006.0832 |
| Feeney, Johnson, Mortlock & Peiris 2011, *First observational tests of eternal inflation* (letter, and methods) | 1012.1995, 1012.3667 |
| Kleban 2011, *Cosmic bubble collisions* | 1107.2593 |
| Kleban, Levi & Sigurdson 2011, *Observing the multiverse with cosmic wakes* | 1109.3473 |
| Gobbetti & Kleban 2012, *Analyzing cosmic bubble collisions* | 1201.6380 |
| McEwen, Feeney, Johnson & Peiris 2012, *Optimal filters for detecting cosmic bubble collisions* | 1202.2861 |
| Feeney, Johnson, McEwen, Mortlock & Peiris 2013, *Hierarchical Bayesian detection algorithm for early-universe relics in the cosmic microwave background* | 1210.2725 |
| Osborne, Senatore & Smith 2013, *Collisions with other universes: the optimal analysis of the WMAP data*, and *Optimal analysis of azimuthal features in the CMB* | 1305.1964, 1305.1970 |
| Wainwright, Johnson, Peiris, Aguirre, Lehner & Liebling 2014a, *Simulating the universe(s): from cosmic bubble collisions to cosmological observables with numerical relativity* | 1312.1357 |
| Wainwright, Johnson, Aguirre & Peiris 2014b, *Simulating the universe(s) II* | 1407.2950 |
| Feeney, Elsner, Johnson & Peiris 2015, *Forecasting constraints from the cosmic microwave background on eternal inflation* | 1506.01716 |
| Johnson, Wainwright, Aguirre & Peiris 2016, *Simulating the universe(s) III* | 1508.03641 |
| Planck Collaboration, *Isotropy and statistics of the CMB* (2015 results XVI; 2018 results VII), read for any such search | 1506.07135, 1906.02552 |

**Not settled by this reading.** How wide the rounded edge is for a small disk: one paper says about 1°, another's
formula gives several degrees under 20°. No paper gives a multipole at which the rounded ramp's signal ends.
