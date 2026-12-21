# Plan: the rings of conformal cyclic cosmology

**Written:** 2026-12-20, after S1 (D42, D43), as stage R of the fresh-skies plan (D39). A draft for the owner's go:
nothing is built until he agrees it. The reading behind it, paper by paper with pages: `docs/rings-reading.md`.

## The claims, and what stands against them

**Low-variance circles** (Gurzadyan & Penrose 2010 to 2013, on WMAP)
- **The statistic.** Around a centre, rings 0.5° wide at radii 2.5° to 16°. A ring is "low" if its temperature spread
  is at least 15 µK under the centre's average.
- **The count.** 352 centres have three or more such rings, 56 four or more (2013).
- **The history.**
  - First claimed at "up to 6σ", against simulated skies that three replies showed were the wrong kind: like white
    noise, not like the CMB.
  - In 2011 the claimants conceded that skies built on WMAP's measured spectrum have such circles "with about the same
    frequency".
  - Their remaining argument (2013) is circularity: the counts fall when the rings are made slightly elliptical by
    twisting the sky.

**Ring-type structures** (Meissner, Nurowski & An 2012 to 2018, on WMAP and then Planck)
- **The statistic.** The mean temperature inside a circle less the mean just outside it. It is taken over 7 radii,
  0.10 to 0.34 rad, with annuli 0.08 rad wide.
- **The claim.** At one radius, 0.14 rad (8°), the tail statistic A− of Planck's 2015 70 GHz map exceeds that of 99.7%
  of 1,000 Gaussian skies made without noise. For SMICA, SEVEM and NILC the figure is 98.9 to 99.1%. At the other radii
  it is near 50%.

**The replies**
- **Against the circles:**
  - Wehus & Eriksen, Moss, Scott & Zibin, and Hajian (2010) all reproduce the circles, and all find them ordinary
    against proper skies.
  - Bielewicz, Wandelt & Banday (2012) trace the one residual deficit at large radii to the largest scales (ℓ ≤ 7).
  - DeAbreu, Contreras & Scott (2015) count 166 such centres on Planck, "just as many … in simulations as in the real
    sky".
  - Bodnia et al. (2022, revised 2024) find the WMAP families made by a few bright or dark spots. On Planck they find
    the counts ordinary under the common mask.
- **Against the ring-type structures:** no one has rebuilt them. Fernández-Cobos et al. (2020), with another
  estimator on Planck and against Planck's own simulated skies, do not find the 8° feature.

**Today.** The claimants cite both (Meissner & Penrose 2025: [7] and [8] as "support" for CCC) and cite no reply.

## What this project can add

What it added for Hawking points (D38): the claims' statistics built exactly, and tested by registered predictions
against realistic skies, with the real sky read once.

1. **Both statistics, built exactly.**
   - The circles as Gurzadyan and Penrose's 2013 paper defines them, on DeAbreu et al.'s grid (theirs cannot be
     rebuilt from its description).
   - The ring-type structures as An et al.'s 2018 paper defines them: its centre rule, its radii, its normalisation,
     and A±.
2. **A realistic null, for the first time.** The generator's skies:
   - S1 found them like Planck's in spectrum, one-point statistics, the Hawking statistic (D43) and the noise's
     unevenness.
   - They are lensed and have uneven noise.
   - They go under the same mask and through the same pipeline as the real sky.

   Every reply's null lacked at least one of these.
3. **Both readings of each claim, registered first.** As H2 did:
   - the claims' own: three or more rings, and A− at 0.14 rad;
   - the search they made, allowed for: three or more and four or more rings; seven radii and both tails,
     marginalised.
4. **The twist argument, tested fairly.** The real and the null skies are twisted by the same procedure, and the drop
   in each is compared. That answers DeAbreu et al.'s objection that twisting changes a sky's correlations.
5. **The checks on anything flagged** (D15): the other cleaned maps, the half-missions and the frequency maps; the Cold
   Spot and bright sources set aside.

## What has already been read, said in advance

1. **The real sky's largest scales are weak.**
   - Stage 0: its spread on the coarsest map is lower than in all but about 1 in 250 empty skies (D3).
   - The stage 7 looks found its members at 60° and 90° weak (D21). Planck's own papers report the same.
   - Large rings feel this. The one residual deficit any reply found (around (105°, 37°), at radii above 10°) came
     from the largest scales (ℓ ≤ 7). A low-variance excess at large radii would be this known anomaly before it was
     anything else.
2. **The Cold Spot.**
   - The frozen bank's closest approach for its smooth members was the Cold Spot at 10° (D19). 26 of 1,000 empty skies
     came closer at that member and radius (D21).
   - Meissner and his colleagues place their main ring centres on it (2012, 2013).
   - An A− excess at 8° is what a cold disc of that size gives (inferred). So an A− excess will first be checked
     against the Cold Spot.
3. **The Hawking statistic** (H2) read annuli out to 0.08 rad, and found an excess of hot centres at p = 0.0057 (D32).
   The rings work at other scales (2.5° to 16°; 0.06 to 0.42 rad) and measure other quantities.
4. **Neither ring statistic has been computed on the real sky here.**
   - On disk: Planck 2018's cleaned maps, its 70 GHz map, and WMAP's 9-year V band.
   - Public: Planck 2015's maps and WMAP's W band, which the claims used.

## The stages (each ends with the owner's go or stop)

| stage | question | what decides it |
|---|---|---|
| R0 | Both statistics built exactly, fast enough for a thousand skies, and checked against theory and against the published numbers for simulated skies | a build, claiming nothing |
| R1 | A look on the generator's skies (building seeds): how both statistics behave on realistic skies against the claims' own kinds of null; the choices the papers leave open, fixed by stated rules; the twist; the size and time of the test | a look, claiming nothing |
| R2 | The preregistration. Then, after his go: the claims' published numbers reproduced on their own maps, and the registered reading of the real sky against fresh skies | registered predictions |
| R3 | Checks on whatever is flagged (D15), and the Cold Spot and the largest scales set aside | the owner's call |
| R4 | The account (as `docs/account-hawking.md` for Hawking points) | the owner's call |

### R0: the build

**The circles**
- **Spread.** The temperature spread σ in 28 rings [R, R + 0.5°), with R from 2.5° to 16° in steps of 0.5°. It is
  taken about each of DeAbreu et al.'s 8,064 centres: the Nside 32 grid with |b| ≥ 20°. The sums are exact pixel sums
  at Nside 512.
- **The rule.** A ring is low if its σ is at least 15 µK under the centre's average. Adjacent low rings are merged, and
  the count is of centres with at least 3, and at least 4.
- **Checks.**
  - Brute-force sums on a small map with holes.
  - The mean and scatter of a ring's variance for Gaussian skies, against Moss et al.'s formulas computed from the
    spectrum.
  - DeAbreu et al.'s distribution of counts over their Gaussian skies: about 105 to 385, peaking near 200, read off
    their figure.

**The ring-type structures**
- **The statistic.** I(γ, 0.08) for γ = 0.10 to 0.34 in steps of 0.04, about the centres An et al.'s rule picks.
  - The annulus means come from convolution in harmonic space, of the masked map and of the mask separately.
  - They are checked against pixel sums at sampled centres, to a stated tolerance.
  - Î, F_γ and A± follow An et al., using the tail code the Hawking stages use.
- **Checks.**
  - Their rule on their masks should give their 14,924 centres. This reads no sky.
  - The variance of I for Gaussian skies, against its formula from the spectrum.
  - The spread of I on skies made An et al.'s way, against their figure 3 (−85 to +58 µK at (0.14, 0.08), read off).

**The twist**
- φ′ = φ + SΘ/90, which is Gurzadyan and Penrose's 2013 formula corrected so that it matches their own table.
- The twisted map is resampled in harmonic space, the same way for every map.

**Not read in R0 or R1:** the real sky, by either statistic. D28 did the same for Hawking points: the claims' numbers
on the real sky are reproduced first thing in R2, after the preregistration is agreed.

### R1: a look on the generator's skies

A few hundred skies, on building seeds. It runs both statistics on the generator's skies, and on skies made the
claims' and the replies' ways (Gaussian, without noise, with the claims' beams). It shows how much lensing and the
uneven noise move them. Each choice the papers leave open is fixed by a stated rule before the preregistration:

- **For the circles:**
  - The mask. Gurzadyan and Penrose's cut at |b| < 20° alone lets bright sources make families (Bodnia et al.); the
    common mask covers those sources.
  - The resolution: DeAbreu et al.'s 20′ at Nside 512, so that the registered count compares with their 166.
  - Whether the centre's average includes the ring under test.
- **For the ring-type structures:**
  - Which mask decides the centres on SMICA. An et al. used the 70 GHz masks; the common mask's many small holes leave
    fewer discs under 1%.
  - The dipole, taken away over kept pixels, as for every map here.
  - σ_γ taken per map.
- **For the twist:** whether the null skies' counts fall as the claims' did.

### R2: the preregistration and the reading

Fresh seeds are claimed in the ledger, and predictions and bars are written first and agreed by the owner. Then, in
order:

1. **The claims' published numbers, reproduced on their own maps.**
   - Gurzadyan and Penrose's and DeAbreu et al.'s counts on WMAP's W band and Planck 2015's Commander map.
   - An et al.'s tables on Planck 2015's 70 GHz map and SMICA, against skies made their way.

   Any mismatch is reported before the reading.
2. **The registered reading of Planck 2018 SMICA against the fresh skies:** the circles' counts; A− at 0.14 rad and the
   marginalised A±; the twist.

## Data and cost

- **On disk:** Planck 2018's SMICA (with its half-missions), Commander, NILC and SEVEM, the 70 GHz map and the masks;
  WMAP's 9-year V band.
- **To fetch (public), for R0's centre check and R2's reproduction only:**
  - from ESA's archive: Planck 2015's 70 GHz, SMICA and Commander maps and the 70 GHz masks, a few GB, to the 8 TB
    drive;
  - from NASA's LAMBDA: WMAP's W band, about 100 MB.
- **Compute:**
  - R0 and R1 on this machine, hours of it, under the governor.
  - R2's null: about 1,000 fresh skies at two to four minutes each with the twists, so 40 to 70 core-hours. That is
    two to three days here under the governor, or a pod for an hour or two at a few dollars, its cost agreed first.

## What I recommend

R0 and R1, then the preregistration for his go, with both claims together:
- They are the two the claimants still cite, beside Hawking points, which are done.
- They share tools with the Hawking stages.
- No one has rebuilt the ring-type structures.

By the replies, the most likely outcome for the circles is that they are ordinary, as two Planck tests already found
with simpler skies. For the ring-type structures no one can say yet, which is what makes them worth the test.
