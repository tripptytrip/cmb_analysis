# Penrose's Hawking points in the Planck sky: the account

**Written:** 2026-12-05, at the end of the Hawking points work. It tells that work as one story. The decisions log
(`docs/decisions.md`, D27 to D37) holds every step as it was taken, and every result is in `docs/data/hawking/` as it
came out.

## The question

In Penrose's conformal cyclic cosmology, black holes evaporating in the aeon before ours would leave "Hawking points"
on our sky: small discs, never more than 0.08 radians across, whose temperature rises towards the centre. A 2020 paper
(An, Meissner, Nurowski and Penrose) measured, around every direction, the slope of temperature against distance over
rings of many sizes, and put the excess at 99.98% at two ring sizes in Planck's 70 GHz map. A reply the same year (Jow
and Scott) found the same at those two, but 87% once all 52 ring sizes tried were allowed for.

We asked a narrower question than either: **with every choice fixed before the real sky is read, and simulated skies
made as the real sky is as the comparison, is the real sky unusual for this statistic?**

## Rebuilding the statistic (H0 and H1)

- **H0 (D28).** The statistic was rebuilt exactly, as pixel sums over sixteen rings, each annulus a run of rings, and
  checked against brute-force sums to one part in 10⁹.
- **H1 (D29).** On 200 simulated skies, the reply's published numbers for its own simulated skies did not come back
  under any reading of its method (0 to 3% of skies reach its 8.46, where it reported 13%). Read as written, its rule
  for where to look keeps directions whose rings the mask cuts, and every sky's strongest points were there: a test of
  the mask's edges. Neither paper's numbers can be carried to another set of choices.
- **H1, second part (D30).** Planck's own simulated skies and ours differ for this statistic. D30 read that as Planck's
  having the heavier tail; that reading was withdrawn (D33): judged by an F made from the other kind, either kind looks
  heavier.

## The registered test (H2)

The preregistration (`docs/prereg/hawking-h2.md`), agreed on 3 December with one threshold at 0.05, fixed everything:
SMICA's 2018 map at full resolution; the common mask; the 22,002 directions whose 0.08 rad disc is at least 99% kept,
an annulus counting only where 90% of it is kept; the null, Planck's never-used texture realizations 300 to 999 with
this project's noise; the reply's marginalised A− as the primary test, the claim's two annuli beside it.

- **Amendment 1 (D31).** ESA's archive refused realization 970, so the null was the other 699, before anything was
  judged.
- **H2a.** The null's check held: the mean of A+ and A− 1.6450 and 1.6451, against 1.60 to 1.69.
- **The freeze** (`docs/freeze-hawking.md`): the code at 84bf1a7, and the null's digest.
- **H2b, the real sky, read once on 4 December (D32).** The marginalised A− is 11.34; 3 of the 699 simulated skies
  reach it: **p = 0.0057, an excess** by the rule agreed. At the claim's own two annuli the real sky is beyond all 699
  (p = 0.0014, the floor). Cold-centred discs are ordinary (p = 0.097). The strongest spots are the two both papers
  named, and they are the same in Planck's other cleaned maps, in both halves of the mission and at 70, 143 and 217 GHz.

## After the test (looks, D33, D34, D36)

None of these can move the registered result; they ask how far it goes.

- **Not two spots.** With the strongest one to five spots taken from every sky alike, p stays at 0.0029 to 0.0071.
  Taken from the real sky alone, as the reply did, it rises to 0.24 by the fifth; that comparison is unfair.
- **Not the noise.** Planck's own noise and this project's give the same.
- **Not one null.** Against other simulated skies the real sky's p is 0.015 (Gaussian skies) and 0.020 (Planck's
  realizations 0 to 99); pooled as the real sky is judged, 4 of 799.
- **Not SMICA's processing, nor the resolution.** At the claim's 14′, SMICA and Planck's 70 GHz map (the claim's own)
  are both beyond all 200 simulated skies.
- **Not a broader sky.** In the bulk the real sky's slopes are like the simulations'.
- **Ordinary spots, a little stronger (H3).** The ten strongest spots have the shape, size (about 3.3° across) and
  central temperature of ordinary hot spots; at every rank the real sky's is a little stronger than the simulations'.
- **Polarisation cannot tell.** The radial polarisation an ordinary spot of this strength carries is 0.1 to 0.9 µK
  per ring, against about 1.3 µK of noise per ring in Planck's polarisation map; the look closed without a reading.

## What it means

The real sky is unusual for this statistic: an excess of small hot-centred discs, at about 2 to 2.5σ depending on the
simulated skies used, on the hot side only, held through every check tried. That is stronger than the reply's 87% and
weaker than the claim's 99.98%.

It is not evidence that Hawking points exist. Three readings stay open:

- **Chance**, and likelier than the p alone suggests (D35): the statistic was built by people who had already seen this
  sky, and no later test of it on the same sky can undo that choice.
- **Something the simulations lack** at half a degree to two degrees: they are a lensed Gaussian sky through the
  mission's processing, and anything the real sky has beyond that would show here.
- **Something physical.**

What Planck's data can settle here, they have. Another statistic on the same sky does not escape the first choice;
Planck's polarisation is too noisy; and every one of Planck's 2018 simulated skies is now spent. A further answer needs
either an independent sky (a much quieter polarisation map) or a prediction made in advance and tested on fresh
simulated skies: Penrose's other prediction, concentric rings of low variance, is one.

## What went wrong on the way, and was mended in the open

- H1's first start used the common mask where the reply used SMICA's own; it was stopped within a minute, before
  anything was made, and the reply's mask added (D29).
- A summary of mine in D29 put two percentages at the wrong direction count; corrected minutes later (D29).
- D30's reading that Planck's skies have the heavier tail was withdrawn after R2b (D33).
- H2a's null was started once before its script was finished and committed, and stopped before anything was made (D31).
- Realization 970 could not be had, by amendment before anything was judged (D31).
- H2b's result file wrote one key twice, so the marginalised p was overwritten by the claim's; the run's log and a
  recount from the committed files give 0.0057 (D32).
- The caveat that the statistic was built after its authors had seen this sky should have been in the preregistration;
  it was written down after the result (D35).

## Cost

Nothing but this machine. Planck's simulated skies used here (899 files, 506 GB) were fetched from ESA's archive and
deleted after (D37); the 699 the registered null used are listed with their SHA-256 in
`docs/data/hawking/h2/planck-sources.tsv`.

## Where things are

`docs/plan-hawking.md` (the plan), `docs/prereg/hawking-h2.md` (the preregistration, with its amendment),
`docs/freeze-hawking.md`, `docs/decisions.md` (D27 to D37), `docs/data/hawking/` (`h1`, `h1b`, `h2`, `looks`, `h3`,
`pol`: every result as it came out), `cmb_analysis/hawking.py` and `experiments/hawking*.py` (the code), and the
Microwave background page of polylabs-research.net.
