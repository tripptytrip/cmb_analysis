# Plan: Penrose's Hawking points

**Written:** 2026-12-01, on the owner's choice of the next shape search (D26). A draft for his go: nothing is built
until he agrees it.

## The claim, and the reply

- **The claim** (An, Meissner, Nurowski & Penrose 2020, MNRAS): in conformal cyclic cosmology, black holes evaporating
  in the previous aeon leave "Hawking points": on our sky, small discs of raised temperature, highest at the centre and
  falling off outward. Their statistic (§5, eq. 1): around every direction, the least-squares slope of temperature
  against angular distance, over an annulus of inner radius r1 and width ε (r1 from 0 to 0.04 rad, ε from 0.01 to
  0.04 rad); a strongly negative slope is a hot centre. The real sky's slopes are compared with those of simulated
  skies: "a 99.98% confidence level" for two annuli, (r1, ε) = (0.01, 0.02) and (0.01, 0.03) rad, on Planck's 70 GHz map,
  against 10,000 simulations. They list the strongest points' positions (their tables 2 and 5).
- **The reply** (Jow & Scott 2020, JCAP), on Planck 2018 SMICA with 1,000 Gaussian simulations: they reproduce the
  claim's numbers at its two annuli, but "after marginalization over the size of the rings, an excess is detected …
  at only an 87% confidence level"; the claim "failed to account for the 'look-elsewhere effect'". About a third of the
  signal comes from the single most significant points; there is no anomalous clustering and no E-mode signal.

## What this project can add

Neither side wrote its test down before reading the sky, and both calibrated on simulations simpler than the real sky
(the reply on Gaussian skies with a beam; the claim's simulations not fully described). This project can make the test
**preregistered and frozen before the real sky is read**, with:

1. **Both readings of the claim registered in advance:** its own two annuli, as it stated them; and the reply's
   marginalisation over all the annuli tried, with the decision rule written first.
2. **Realistic simulated skies:** this project's skies, made at full resolution and masked the way the real sky is,
   with its noise (stage 4b showed Planck's own simulated skies behave like them, and the real sky passes their
   likeness check).
3. **The checks on a candidate (D15):** whether the strongest points are the microwave background at all, in the other
   cleaned maps, the two halves and the frequency maps.
4. Optionally, **limits on Hawking discs** of a stated profile, with the frozen bank's method (a new shape).

## What has already been read, so that it is said in advance

The temperature map has been read once by the frozen bank (stage 7) and twice by looks (D19, D21). The bank's smooth
member at the smallest radii saw nothing unusual: its highest scores at 2°, 3° and 5° were passed by 647, 706 and 213 of
1,000 empty skies (D21). That statistic is not the claim's, which works at 0.6° to 4.6° on annuli, so it does not
answer the question; but it is known, and is written here before the plan is agreed.

## The stages (each ends with the owner's go or stop)

| stage | question | what decides it |
|---|---|---|
| H0 | The statistic built, in a way fast enough for thousands of skies (sums over annuli as convolutions), and checked against the published simulation numbers where they are given | a build, claiming nothing |
| H1 | A first look on simulated skies (building seeds): how the statistic behaves on our skies, at which resolution and blur; the sizes of the tests | a look, claiming nothing |
| H2 | The preregistration, and the registered reading of the real sky: the claim's two annuli, and all annuli marginalised, against fresh skies; then the checks on the strongest points | registered predictions |
| H3 | Optional: limits on Hawking discs with the bank's method | the owner's call |
| H4 | The write-up | the owner's call |

**Data.** Planck's SMICA map and 70 GHz map (the claim's) are on disk. Planck's own simulated skies were deleted on
2026-12-01 (D23); if a realism check on them is wanted, a hundred or so could be fetched again, with the owner's word.

**Cost.** H0 and H1 on this machine. The null distribution in H2 (a few thousand skies, about fifty annuli each) may
need a pod; it would be priced and agreed first.

## What I recommend

H0 and H1, then the preregistration for his go. The most likely outcome, by the reply, is that the claim's excess does
not survive the look-elsewhere effect; the value of this test is that its answer will have been fixed before the sky
was read, on realistic skies, with the strongest points checked against independent maps.

## The papers

An, Meissner, Nurowski & Penrose 2020, *Apparent evidence for Hawking points in the CMB sky*, MNRAS, arXiv 1808.01740;
Jow & Scott 2020, *Re-evaluating evidence for Hawking points in the CMB*, JCAP, arXiv 1909.09672.
