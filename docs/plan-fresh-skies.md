# Plan: fresh realistic skies, and then Penrose's low-variance rings

**Written:** 2026-12-05, after the Hawking points account and the survey of Planck's fourth release (D38). A draft for
the owner's go: nothing is built until he agrees it.

## Why fresh skies are needed

- **Planck's simulated skies are used up.** Every one of FFP10's 1,000 simulated CMB skies has been looked at here
  (stage 4b and H2), and Planck's fourth release reuses them: its 600 simulations carry FFP10's CMB, with new noise and
  processing (D38). Under this project's rule a sky that has been looked at serves checks and looks, never a
  registered test.
- **This project's own skies are not realistic enough for every statistic.** They are Gaussian skies drawn from the
  lensed spectrum. For the collision search that was enough (stage 4b: Planck's skies and ours gave the same within
  0.6%), but for a statistic that reads the shape of small spots it is not: H1 and R2b found Gaussian skies and
  Planck's differ for the Hawking statistic (D30, D33).
- **The next search needs both.** Penrose's other prediction, concentric rings of low temperature variance, reads the
  variance along rings, and that depends on the lensing of the sky and on how unevenly the noise lies over it.

So the skies must be made here, as Planck made its own, from this project's own seeds, and shown to be like Planck's
before any registered use.

## The stages (each ends with the owner's go or stop)

| stage | question | what decides it |
|---|---|---|
| S0 | Build the generator: lensed skies and uneven noise, deterministic from a seed | a build, claiming nothing; its tests |
| S1 | Are its skies like Planck's? | registered predictions |
| S2 | Optional: does the lensing anomaly explain the Hawking excess? | a look, claiming nothing |
| R | Penrose's low-variance rings, on the new skies | a plan of its own, written after S1 |

### S0: the generator

1. **A lensed sky.** An unlensed sky and a lensing potential, drawn together from a seed (their correlation included)
   from CAMB's spectra, the sky then lensed by the potential with lenspyx, a public lensing code built on ducc0, much
   as Planck's FFP10 skies were made. Drawn beyond the map's own reach (to multipole about 5,000) so that lensing moves
   power correctly, then cut. Temperature and E polarisation, so that later work can use both.
2. **Two cosmologies.** FFP10's parameters (as the NPIPE paper's table gives them) for comparing with Planck's skies
   like with like; this project's model (Planck 2018's best fit, as for every earlier sky) for use.
3. **The map.** SMICA's blur and the full grid's pixels at Nside 2048, as this project's full-resolution skies are.
4. **Uneven noise.** The noise of every earlier stage has the measured spectrum but is even over the sky. The real
   map's noise is not: it follows how often Planck looked at each place. S0 builds noise whose strength varies over the
   sky as the real map's does, measured from SMICA's half-mission difference (a local spread, smoothed), with the
   measured spectrum, and keeps the even noise as an option.
5. **Tests.** The same seed gives the same bits; the mean spectrum of many skies comes back to CAMB's lensed spectrum;
   lensing's known effects show (the peaks of the spectrum smoothed, power moved to small scales); and the noise's
   strength map comes back. Each sky's time is measured.

New dependency: lenspyx (and ducc0), as an optional group, as CAMB was for polarisation.

### S1: are they like Planck's? (registered)

The generator's skies from fresh seeds, against Planck's (FFP10's realizations re-fetched, spent, which a check may use),
with predictions and bars written first:

- the power spectrum in bands, against Planck's mean;
- one-point statistics (spread, skewness, kurtosis) at several smoothings;
- stage 0's likeness check, the 28 statistics this project already uses;
- the Hawking statistic: the distribution of the marginalised A−, the two sets judged by one F (R2b's lesson);
- the noise: the strength map and spectrum against Planck's noise realizations.

If the predictions hold, the generator's skies stand in for Planck's in registered tests. If they do not, what came out
is reported, and the stage stops for the owner.

### S2, optional: the lensing anomaly and the Hawking excess

Planck's 2018 analysis found the real sky smoother than its model's lensing predicts (its lensing amplitude above
one); the fourth release's reanalysis found less. Skies made with more lensing would show whether that makes small hot
spots stronger: whether the real sky's Hawking excess (D32) is what more lensing gives. A look on the generator's skies,
claiming nothing; it compares with the real sky's number already read, and reads nothing new.

### R: Penrose's low-variance rings

In conformal cyclic cosmology, encounters of supermassive black holes in the aeon before ours would leave concentric
rings of low temperature variance on our sky. Gurzadyan and Penrose reported such rings in WMAP's maps from 2010;
replies the same year found them consistent with ordinary simulated skies, and a 2024 re-analysis of Planck found
none once a few bright spots were set aside. This project can add what it added for Hawking points: the claim's statistic built
exactly, then a frozen, preregistered test on fresh realistic skies with realistic noise, read once. Its plan is
written after S1, beginning by reading the claims and the replies exactly, as D27 did.

*Made exact 2026-12-20 (D44):* the "2024 re-analysis" above is Bodnia et al., first posted in 2022 and revised in
January 2024. The few bright or dark spots were set aside on WMAP; on Planck the common mask did the same. The rings
plan, with the reading behind it, is `docs/plan-rings.md`.

## Data and cost

All on this machine: S0's tests and S1's skies (a few hundred), and about 100 of Planck's spent realizations fetched
again for S1 (about 120 GB; the external drive has 4.4 TB free). A pod only if a later null needs thousands of skies, its
cost agreed first.

## What I recommend

S0, then S1's preregistration for his go. S2 if he wants the lensing question looked at. Then the rings plan.
