# Plan: the polarisation of the microwave background

**Written:** 2026-12-01, after the temperature search closed (D20 to D23), on the owner's word "move on to
polarisation". A draft for his go: nothing is built until he agrees it, as with the first plan (D1).

## What the theory says the polarisation is

- **E-mode only,** symmetric about the collision's direction: "the polarization is purely EE-mode" (Czech et al. 2010,
  abstract). **Radial around a cold disk, tangential around a hot one** (§I.3, §V.2.2).
- **Largest near the disk's edge,** falling to nothing at the centre and outside (§I.3); its strength is proportional
  to the temperature amplitude (§IV, eq. 14), through a factor set by scattering at decoupling (small disks) and at
  reionisation (large disks) that the paper gives only as curves. It is "accurate for collision disks larger than a few
  degrees" (§I.3).
- **What it can add to temperature, with Planck:** "adding polarization improves detectability by approximately 30%",
  for the linear part of collisions covering half the sky; polarisation alone constrains that linear part better than
  temperature only for the largest collisions, and "temperature is, however, much better for the total amplitude"
  (Feeney, Elsner, Johnson & Peiris 2015, abstract and §IV.3). They call Planck's data "the final word on bubble
  collisions in the CMB" (§VI).

So **the most a polarisation search can bring is about 30% lower limits, for large collisions,** on top of what
temperature gave (D18, D22). It is worth knowing that before the work, which is about the size of the temperature search.

## The choice that is the owner's

1. **Polarisation alone.** The polarisation maps have never been read by any method of this project, so a search of
   them is as clean as the temperature search was. By the forecast it reaches less far than temperature for most
   collisions, and may only reach collisions the temperature limits already exclude.
2. **Temperature and polarisation together.** The forecast's 30% comes from the two read jointly. The temperature map
   has been read once by the frozen search; a joint search would read it again. That is honest if it is a new search,
   frozen on its own and reported on its own, with its own false-alarm rate for the joint search; but it is no longer
   a first look at that map.

## The stages (each ends with the owner's go or stop)

| stage | question | what decides it |
|---|---|---|
| P0 | The pattern: what a collision of each shape and size does to E, from transfer functions (a standard code such as CAMB), checked against the paper's curves | the paper's two cases reproduced; a reading, claiming nothing |
| P1 | What it can add: on simulated skies, how far an E bank and a joint T+E bank reach, against the frozen temperature bank and D22's limits | a look, claiming nothing; **if it adds little, the owner may stop here** |
| P2 | Are our simulated polarised skies like the real ones (spectra, noise, the half-missions' difference), as stage 0 asked of temperature? | a registered likeness check |
| P3 | The bank, registered on fresh seeds; Planck's simulated polarised skies as stage 4b | registered predictions |
| P4 | The freeze | the owner's go |
| P5 | The real polarisation (with temperature, if the owner chose 2), once | candidates, or limits |
| P6 | The write-up | the owner's call |

**Data.** SMICA's maps already hold Q and U, and the polarisation mask is on disk; the half-mission maps hold them too.
Planck's simulated polarised skies (FFP10) would be fetched for P3, as for stage 4b, with the owner's word.

**Cost.** P0 and P1 on this machine, free. Later stages on pods, each priced and agreed first, as before.

## What I recommend

**P0 and P1 first, and then decide.** They are free, they read nothing of the real sky, and they say in numbers what
the forecast says in words: how much polarisation would add to this search's limits. The choice between 1 and 2 can
wait for P1's numbers. If they show what the forecast does (at most 30%, and only for large disks), stopping after P1
is a reasonable end: the answer would then be that Planck's temperature map had the final word, as the forecast said.

## The papers

Czech, Kleban, Larjo, Levi & Sigurdson 2010, *Polarizing bubble collisions*, arXiv 1006.0832; Feeney, Elsner, Johnson &
Peiris 2015, *Forecasting constraints from the cosmic microwave background on eternal inflation*, arXiv 1506.01716.
