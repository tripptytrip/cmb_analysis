# What the limits mean for the theory

**Written:** 2026-12-01, after the search closed (D20), on the owner's word (D22). It turns stage 7's result into the
terms the theory and the earlier searches use. It reads nothing of the real sky; its numbers come from stage 6a's
fresh empty skies (`experiments/stage8_theory.py`, `docs/data/stage8/theory.json`).

## The pattern, in the theory's terms

The earlier searches write a collision's imprint as δT/T = z0 (cos θ − cos θc)/(1 − cos θc) inside the disk's radius
θc and nothing outside, with no jump at the edge (Feeney et al. 2013, eq. 32, with z_crit = 0): **z0 is the fractional
temperature at the centre.** That is this project's ramp, and its strength in µK is z0 times the sky's mean temperature,
2.7255 K: z0 = 10⁻⁴ is 273 µK. The rounded ramp, the theory's own shape (`docs/theory-edge.md`), behaves the same here
to within a few tenths of a percent.

The theory puts collisions anywhere on the sky, hot or cold, with the number of radius θc going as sin θc: large disks
are likelier (Kleban 2011, §5.2; Feeney et al. 2013, eq. 33, from 2° to 90°). **It does not fix z0**: that depends on
the fields that tunnelled, and no model has worked it out (Kleban 2011, §4.1 and §5.3).

## How many collisions the sky can hold

Take collisions of central amplitude z0 falling on the sky at random, N of them on average, with radii by the sine law
from 2° to 90°. For one of them the frozen bank gives a candidate with chance p(z0): the share of stage 6a's 100 random
places and 1,000 fresh skies whose strength-to-find, along the pattern's sign, is at most z0 (places behind the mask
count as not found). The real sky gave no candidate, so e^(−N p) is at least 1 in 20, and **N < 3.0 / p(z0) at 95%**:

| z0 | in µK | p, ramp | N at most (95%), ramp | p, squared start | N at most, squared start |
|---|---|---|---|---|---|
| 3 × 10⁻⁵ | 82 | 0.019 | 158 | 0.014 | 211 |
| 4 × 10⁻⁵ | 109 | 0.070 | 43 | 0.050 | 60 |
| 5 × 10⁻⁵ | 136 | 0.184 | 16 | 0.135 | 22 |
| 6 × 10⁻⁵ | 164 | 0.361 | 8.3 | 0.277 | 10.8 |
| 7.5 × 10⁻⁵ | 204 | 0.621 | 4.8 | 0.535 | 5.6 |
| 10⁻⁴ | 273 | 0.844 | 3.6 | 0.804 | 3.7 |
| 1.5 × 10⁻⁴ | 409 | 0.958 | 3.1 | 0.928 | 3.2 |
| 2 × 10⁻⁴ and more | 545 | 0.97 | 3.1 | 0.94 | 3.2 |

So **the sky holds at most a few collisions as bright as z0 ≈ 10⁻⁴, and at most about 16 as bright as 5 × 10⁻⁵;**
fainter than about 4 × 10⁻⁵ the search says little. Even the brightest are not all seen, because a few small disks lie
behind the mask: p stops near 0.97.

**Against the earlier searches.** WMAP's 2013 search put the expected number of collisions within its own detection
thresholds below 4.0 at 95%, with z0 between −10⁻⁴ and 10⁻⁴ and the same sine law (Feeney et al. 2013); its 2011
search, below 1.6 at 68%, for disks of 2° to 11° (Feeney et al. 2011). Their rules differ from ours (they allow up to
three false detections at each size and weigh the candidates afterwards; ours allows one false alarm in 25 skies
over the whole search), so the numbers are of a kind, not a comparison. Planck's temperature map holds the same few
at about the same brightness, as Feeney et al. 2015 forecast: "there is no improvement to be gained from future
temperature data".

## In the theory's parameters

The expected number of collisions large enough to see is ⟨N⟩ ~ γ √Ω_k (H_f/H_i)² (Kleban 2011, eq. 19): γ the
false vacuum's decay rate per Hubble volume and time, H_f its Hubble rate, H_i the Hubble rate of the inflation inside
our bubble, Ω_k today's curvature. Since z0 is not predicted, the limit binds only the share q of collisions bright
enough: **q γ √Ω_k (H_f/H_i)² is at most about 3.6 for q the share with |z0| ≥ 10⁻⁴,** up to factors of order one in
⟨N⟩'s formula. The theory expects (H_f/H_i)² to be very large and γ small (Kleban 2011, §5.1), so the search rules out
the corner where collisions are both common and bright, and says nothing about rare ones or faint ones.

## What this does not say

- It assumes collisions are independent and fall at random, all at one z0; for a spread of amplitudes, p is that
  spread's average.
- The bound is on the mean number. A sky with none is what any mean number gives, more or less often.
- Nothing here bears on collisions too faint to see, on disks under 2°, or on observers who see a collision's light
  spread over the whole sky (Johnson et al. 2016).

## The papers

Feeney, Johnson, Mortlock & Peiris 2011, arXiv 1012.1995; Kleban 2011, arXiv 1107.2593; Feeney, Johnson, McEwen,
Mortlock & Peiris 2013, arXiv 1210.2725; Feeney, Elsner, Johnson & Peiris 2015, arXiv 1506.01716; Johnson,
Wainwright, Aguirre & Peiris 2016, arXiv 1508.03641; Freivogel, Kleban, Nicolis & Sigurdson 2009, arXiv 0901.0007.
