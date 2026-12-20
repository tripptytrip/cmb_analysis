# Reading: the ring claims of conformal cyclic cosmology, and the replies

**Written:** 2026-12-20, for the rings plan (`docs/plan-rings.md`, D44). Eighteen papers were read from their arXiv
texts: each for its definitions, data, null and numbers, extracted with page numbers (the 2025 review only for what
it says about rings, circles and Hawking points). The quotes
the plan leans on were checked against the texts. "p." is the PDF page. **(inferred)** marks a reading of ours, not a
statement of the paper.

Two groups claim rings. Gurzadyan and Penrose claim concentric circles of low temperature variance. Meissner,
Nurowski and An claim ring-type structures: a difference in mean temperature across a circle. Both are predictions of
conformal cyclic cosmology (CCC), in which encounters of supermassive black holes in the aeon before ours leave circles
on our sky. Their claimants cite both today. Meissner and Penrose (2025, arXiv:2503.24263, p. 1) write: "Some
impressive observational evidence for this picture is given in [6] as well as support provided by [7] and [8]". [6] is
the Hawking points paper (An, Meissner, Nurowski & Penrose 2020), which this project has already examined (D38). [7] is
An, Meissner & Nurowski, MNRAS 473 (2018) 3251. [8] is Gurzadyan & Penrose, EPJ Plus 128 (2013) 22. That paper cites
none of the replies.

## 1. Gurzadyan and Penrose: concentric low-variance circles

**2010** (arXiv:1011.3706)
- **Data.** WMAP's 7-year W band at 94 GHz, with V "very little" different, cut at |b| < 20°. The paper: "We examined
  10885 choices of centre … scanned with a given step of 1.5°" (p. 3).
- **The statistic.** Each centre gets rings 0.5° thick at increasing radii, and each ring's temperature standard
  deviation is taken. A circle is low if its "depth … is at least 15µK" below the mean (p. 4).
- **The claim.** Circles "deviating greatly from the Gaussian expectation with a significance of up to 6σ, i.e.
  probability 10⁻⁷" (p. 4), and ~10⁻⁷ⁿ for n circles about one centre.
- **The null.** "simulated Gaussian maps for the parameters of the WMAP's signal". How many maps is not stated.
- (inferred) 10⁻⁷ is about 5.2σ, not 6.

**2010b** (arXiv:1012.1486), their answer to the first replies:
- Their simulations were "a pure Gaussian sky plus the WMAP's noise" (p. 1).
- Their simulated scatter was 2.5 µK. The replies found about 5 µK, so 15 µK is about 3σ (p. 1–2).

**2011** (arXiv:1104.5675):
- **A concession.** They concede that simulations built on WMAP's observed spectrum "do possess low-variance circles
  with about the same frequency as are found in the true WMAP data" (p. 5).
- **Their new argument.** With the theoretical ΛCDM spectrum, "the low-variance circles disappear" (p. 1). On the
  sky, they count 352 centres with three or more circles of 15 µK depth, against "only 79centres" in one simulation
  (p. 7–8).

**2013** (arXiv:1302.5162; EPJ Plus 128, 22) gives the most precise definition (p. 1–2, p. 7, appendix B):
- **Map.** WMAP 7-year W, "monopole and dipole extracted".
- **Centres.** "10885 points … centres of 2D-balls of equal numbers of pixels, starting from the equator and shifted by
  1.5° in latitude b", with |b| ≥ 20°.
- **Rings.** "of annular width 0.5° and of angular radius taken in steps of 0.5° in the range 2.5° − 16°": 28 rings.
  Each ring's σ uses 1/n. Ring pixels at |b| < 20° are left out.
- **The low-variance rule.** A ring is low if "its temperature variance is found to dip by at least 15µK below the
  average variance for that particular centre". "If successive rings satisfy this criterion, they are considered as a
  single (slightly wider) ring".
- **The count.** "352 for ≥ 3 rings, 56 for ≥ 4 rings" (p. 2).
- **The sky-twist.** For rings made slightly elliptical by twisting the sky, the counts fall: with a twist of ±2 they
  drop to under a third. So, they argue, the rings' prevalence "depends on the rings being circular".
- **The radius range.** It was chosen after looking: "Having ascertained that the dips … drop away sharply when the
  angular radius increases beyond 16°" (p. 1).
- **Its own verdict:** "a preliminary indication of these CCC-predicted signals being present in the CMB, though we do
  not rule out more conventional explanations".

**What a rebuild has to choose,** because these papers leave it open:
- The 10,885-centre grid cannot be rebuilt from its description. An equal-area 1.5° grid over |b| ≥ 20° gives about
  12,000 (inferred). The replies used other grids.
- Resolution and smoothing.
- Which pixels make a ring: whether the radius is the inner edge or the middle.
- Whether "the average" includes the ring tested, and whether it averages σ or σ².
- The sky-twist as printed, φ′ = φ + SΘ (p. 7), contradicts its own table. The table is matched by φ′ = φ + SΘ/90, with
  Θ the colatitude in degrees (inferred). How the twisted map is resampled is not said.

## 2. Meissner, Nurowski and An: ring-type structures

**2012** (Meissner, Nurowski & Ruszczycki, arXiv:1207.2498; Proc. R. Soc. A 469, 20130116):
- **Data.** WMAP W1 to W3, with a belt of ±0.4 rad cut.
- **The statistic.** A kernel integral across a circle, which amounts to the outer annulus's mean temperature less the
  inner annulus's, times 2πε (inferred). It is taken for ring widths ε of 0.02, 0.04 and 0.08 rad and radii 0.08 to
  0.30 rad, then summed into a tail statistic A. The null is "100 artificial maps only" (p. 2).
- **The claim.** "with confidence level 99.7%, ring-type structures" (p. 1).
- **The structures.** Two clusters of centres, one of which "correlates with the so cold 'cold spot'" (p. 2).

**2013** (An, Meissner & Nurowski, arXiv:1307.5737), on Planck's 2013 70 GHz map:
- **The statistic.** I(γ, ε) is the inner annulus's mean less the outer's, for 960 centres.
- **The result.** At ε = 0.08, the real map's tail measure exceeds "any σ calculated on 298 (out of 300) artificial
  maps" (p. 2).

**2015, published 2018** (An, Meissner & Nurowski, arXiv:1510.06537v2; MNRAS 473, 3251) gives the most precise
definition (p. 2–3).
- **Maps.** Planck 2015: the 70 GHz map, SMICA, SEVEM and NILC. Multipoles above 1500 are cut and the maps brought to
  Nside 1024.
- **Noise.** None is added: "So we have not added noise to the simulated maps nor the real map" (p. 2).
- **Centres.** The Nside 64 points whose disc of 0.42 rad overlaps the 70 GHz map's galactic and point-source masks by
  less than 1%: "14924 centers" (p. 2). Ring pixels in either mask are left out (p. 3).
- **The statistic.**
  - I(γ, ε) is the mean of the inner annulus [γ − ε, γ) less the mean of the outer [γ, γ + ε).
  - It is taken for γ = 0.10 to 0.34 rad in steps of 0.04, with ε = 0.08.
  - Each value is divided by its map's spread at that radius: Î = I/σ_γ.
  - F_γ is the average of the 1,000 simulated maps' distributions.
  - A+ and A− are the tail sums used for Hawking points, with a = 10,000 (p. 3).
- **The null.**
  - 1,000 HEALPix maps for each spectrum, at Nside 2048 and ℓmax 1500.
  - The spectrum is either the binned 70 GHz spectrum or the 2015 base plikHM TTTEEE lowTEB lensing post-BAO theory
    spectrum.
  - The beam is 13′ for 70 GHz and 5′ for the cleaned maps; there is no noise (p. 2).
- **The result.**
  - At γ = 0.14 rad (8°) and ε = 0.08, the 70 GHz map's A− ranks at 99.7% of the simulated maps with the binned
    spectrum (99.2% with the theory). SMICA, SEVEM and NILC rank at 98.9% to 99.1% (tables 1 and 2, p. 4).
  - At the other radii the ranks are near 50%.
  - A search near that cell, made afterwards, reaches 99.9% at ε = 0.06 (table 3, p. 5).
  - Twisting the rings into ellipses lowers the rank (p. 5).
  - The text describes the rank as counting the maps "higher" in one place and "lower" in others (p. 4–5). Its figures
    fit "the real map's A− exceeds that of 99.7% of the simulated maps" (inferred).
- **What the result looks like** (inferred). A− here gathers rings whose outer annulus is warmer, that is cold discs, at
  about 8°. Hawking points are hot centres at 0.03 to 0.04 rad.
- **Still to choose.**
  - Map versions and dipole handling. A dipole left in would add up to about 37 µK to I(0.14, 0.08), as large as the
    tails (inferred).
  - Whether σ_γ is taken per map, and how F is averaged and read.
  - Which way the rank counts.

## 3. The replies

**Wehus & Eriksen 2010** (arXiv:1012.1268; ApJ 733, L29)
- **Reproduction.** They reproduce GP's profiles ("The agreement between the two results is excellent").
- **Null.** 1,000 ΛCDM skies with WMAP's beam, pixel window and noise weighted by each pixel's observations, under the
  KQ85 mask.
- **Finding.** "the observed WMAP sky maps are fully consistent with the ΛCDM model as measured by these statistics"
  (p. 1).
- **On GP's 6σ point.** It "corresponds to a ∼ 3.3σ outlier compared to the typical WMAP profile". They add that it was
  "picked out … after searching through more than 10 000 points" (p. 3).

**Moss, Scott & Zibin 2010** (arXiv:1012.1305; JCAP 4, 33)
- **Reproduction.** They reproduce the profiles.
- **The variance law.** A ring's expected variance and its scatter follow from the angular correlation function (their
  eqs 2 and 5). GP's simulation looks like white noise, and "triangular annuli" give low variance as often.
- **Conclusion.** "Gurzadyan & Penrose have not found evidence for pre-Big Bang phenomena, but have simply
  re-discovered that the CMB contains structure" (p. 1). They estimate no significance, by design.

**Hajian 2010** (arXiv:1012.1656; ApJ 740, 52)
- **Null.** 200 skies with WMAP's uneven noise.
- **Finding.** "all low-variance circles of Gurzadyan and Penrose fall below 3σ" (p. 2).
- **Noise.** "Two of the three groups" of GP's circles lie near the ecliptic poles, where WMAP's noise is lowest (p. 1).

**Eriksen & Wehus 2011** (arXiv:1105.1081), a comment on GP 2011:
- **On GP's simulations.** "The culprit was simply that Gurzadyan and Penrose's simulations were based on an
  inappropriate power spectrum" (p. 1).
- **On the spectrum used.** The replies' simulations used the theoretical ΛCDM spectrum, not WMAP's measured one.
- **On GP 2011's own skies.** GP 2011's "ΛCDM" skies have too little variance (p. 2).

**Bielewicz, Wandelt & Banday 2012** (arXiv:1207.6905)
- **Search.** Rings from 0° to 90° over the whole sky.
- **Finding.** Around (105°, 37°) the variance at radii above 10° is low, at about 95%. The cause is the multipoles up
  to ℓ = 7: "yet another manifestation of the well-known anomalous CMB distribution on large angular scales" (p. 1).
- **Clustering.** Low-variance rings cluster on the sky, which CCC does not predict.

**DeAbreu, Contreras & Scott 2015** (arXiv:1508.05158; JCAP)
- **Rebuild.** They rebuild GP 2013's count on Nside 32 centres, smoothed to 20′, with a ±20° cut and no point-source
  mask.
- **Counts.** 228 on WMAP W, and 166 on Planck's 2015 Commander map (p. 3).
- **Against 1,000 Gaussian skies:** "we see just as many directions in simulations as in the real sky" (p. 4). Noise in
  those skies is not mentioned.
- **The twist.** It changes the sky's correlations, "Thus, this is not a fair comparison" (p. 7).

**Fernández-Cobos, Marcos-Caballero & Martínez-González 2020** (arXiv:2004.14435; MNRAS 499, 1300)
- **Method.** Radial derivatives on Planck 2018 SEVEM, against 999 of Planck's FFP10 simulated skies. This is not
  An, Meissner and Nurowski's statistic.
- **Finding.** "no strong evidence of the kind of circular patterns expected from CCC is found in the Planck data for
  either the small or the large scales" (p. 1).
- **On the 8° feature.** An, Meissner and Nurowski's 8° feature "does not seem to be found in the present analysis"
  (p. 8).

**Bodnia, Isenbaev, Colburn, Swearngin & Bouwmeester** (arXiv:2208.06021; first posted August 2022, v3 25 January
2024)
- **Method.** GP 2013's criterion, applied at 500,000 centres.
- **On WMAP.** A few bright or dark spots of a few pixels produce the families: "After removing those spots from the
  data, no statistically significant low-variance circles can be found" (p. 1).
- **On Planck 2018 Commander.** With the common mask, the counts lie "reasonably well within the distributions obtained
  by the simulations". With only the Galactic plane cut they lie far above (p. 8).
- **Their simulations.** Gaussian skies; a beam and noise are not mentioned (inferred).
- (inferred, from the positions their figures print, not yet checked against a catalogue) Several of their spots lie
  near bright radio sources and in the Large Magellanic Cloud, which Planck's common mask covers.

(Lopez et al. 2021, arXiv:2105.03990, tests Hawking points only. Tod 2011, arXiv:1107.1421, derives that CCC circles
cannot exceed about 15° to 21° in radius.)

## 4. What no one has done

1. **No realistic null.** Neither claim's statistic has been read on Planck against skies made as Planck's are: lensed,
   with Planck's uneven noise, under the same mask, through the same pipeline. DeAbreu et al.'s and Bodnia et al.'s
   skies were Gaussian, apparently without noise. An, Meissner and Nurowski's had no noise. Fernández-Cobos et al. used
   realistic skies but another statistic.
2. **The 2018 statistic is unrebuilt.** No one has rebuilt An, Meissner and Nurowski's 2018 statistic. Its headline (A−
   at γ = 0.14, 99.7%) stands unexamined in its own form.
3. **Nothing written down first.** No test was set down before the sky was read. GP's radius range was chosen after
   looking (2013, p. 1), and the 2018 cell was searched for afterwards (its table 3).
4. **No fair twist test.** The twist argument has not been tested fairly: no one has twisted simulated skies the same
   way as the real one.

## 5. The fresh-skies plan's one line, made exact

`docs/plan-fresh-skies.md` said: "a 2024 re-analysis of Planck found none once a few bright spots were set aside". The
exact version: Bodnia et al. (first posted 2022, revised January 2024) found that on WMAP, setting a few bright or dark
spots aside left no significant circles. On Planck it was the common mask that did so, since it covers most of those
spots.
