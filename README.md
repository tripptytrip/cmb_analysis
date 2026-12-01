# cmb_analysis

Finding out which methods can see a round imprint in the microwave background.

Some theories of the early universe say ours could have collided with another. A collision would leave a faint round
mark on the microwave background: a disk, anywhere on the sky, of any size. This project builds simulated skies where
the truth is known, runs many detection methods on them at many sizes to learn what works, freezes the best
combination, and only then runs it once on the real sky, the Planck satellite's 2018 maps.

- `docs/plan.md`: the plan and its stages
- `docs/decisions.md`: the decisions log (D1, D2, ...)
- `docs/prereg/`: a preregistration before every build and run
- `docs/determinism.md`: what is claimed about reproducibility, and the rules
- `docs/seeds.md`: which seeds have been used for what, so registered runs always get fresh ones
- `cmb_analysis/`: the package. `inputs/` holds the measured statistics of the real sky that the simulated skies are
  built from; `skies.py` makes an empty sky from a seed; `shapes.py` the round patterns that are looked for;
  `floor.py` the best any method could do for one; `harness.py` plants patterns and measures how strong one must be
  for a method to find it
- `experiments/`: one script per stage; results land in `docs/data/`
- `scripts/`: fetching the Planck files, reducing them, and building the explorer page
- `explorer/`: the source of the page for looking at the data

**Status (2026-12-01):** the plan is agreed (D1). Stage 0 has passed (D2, D3): simulated empty skies agree with
the real sky on 28 statistics, as far as the check can see, which is about 5% in strength. The first run missed one
of the check's own tests by one sky; the miss was diagnosed, the preregistration amended and the run repeated once
on fresh seeds, and both runs are on record. The owner accepted it and gave the go for stage 1 (the harness, the
baseline and the ceiling). Stage 1 has passed too (D4, D5): on the one case that can be worked out beforehand, the
harness measures what the floor predicts, to within 0.6% on a whole sky and 4% with the mask. The owner accepted
it. Stage 2, the first look at the methods, is done (D6): it claims nothing, and proposed what stage 3 registers.
The owner agreed, and stage 3, the registered test of what the look found, has passed (D7, D8): on fresh seeds all
seven predictions hold. One bank of five matched filters goes forward as the detection method: it needs at most 7%
more than a filter told the shape. Asking methods to agree does not find more. The owner accepted it and gave
the go for stage 4, fine detail, which is in hand on branch `stage4`. It opened with a reading of the theory
(`docs/theory-edge.md`): a collision's imprint is predicted to have no jump at its edge, so fine detail is a
search for what the theory does not predict. A first look (D9, which claims nothing) found that a finer map left
uncut can be read to multipole 1024, and that a bank with two filters reading that far finds sharp disks at a
little over half the strength, at no cost to the other shapes. The registered test of that has passed (D10): all
seven predictions hold on fresh seeds. The bank goes forward as six filters on one finer map, two of them reading
to multipole 1024. The owner accepted it and gave the go for stage 4b: realistic skies at this setting (Planck's
own simulated skies, skies masked at full resolution, and a likeness check of our finer skies against the real
sky), on branch `stage4b`. A first look (D11, which claims nothing) found that Planck's skies behave like ours for
the bank, and the registered test of that has passed (D12): on fresh seeds and 240 of Planck's simulated skies all
seven predictions hold. Our skies calibrate the bank for realistic skies, the short way of masking them stands, no
filter needs adding for the shapes the theory names, and the real sky is like our skies at the finer map as far as
the check can see (it fails every sky made 5% too strong). The owner accepted it, left stage 5 (the learned
detector) out, and gave the go for stage 6, the freeze, which is in hand on branch `stage6` in three parts (D13).
Its first part has passed (D14): the bank's spreads and thresholds are frozen on fresh skies made the way the real
sky is processed, and on 1,000 more fresh skies the frozen bank gives a false alarm in 4.0% of them and finds every
kind of pattern at the strengths D14 tabulates, half of them and 95% of them. Its second part has set the checks
on a candidate (D15, D16): the other cleaned maps, the two halves, the frequency maps, WMAP and the mask, each
passing a true pattern 99 times in 100; the band check, looked at first, turned out unable to tell a pattern from
a chance fluctuation, and is kept as a report on each candidate. The owner accepted it and gave the go for the
third part, the freeze itself, which is written down (`docs/freeze.md`, D17): everything stage 7 does with the
real sky, once, every number in it, tested on a stand-in. The owner accepted it, and stage 7 read the real sky
once (D18): **no candidate.** No member of the frozen bank reached its threshold anywhere. So no round pattern of
these shapes and sizes, of either sign, at a place not hidden, is as strong as the strengths D18 tabulates (found
95 times in 100): for the shape the theory predicts, about 200 to 430 µK depending on size; for a sharp-edged disk
24 to 123 µK. The owner accepted it. A look afterwards (D19) found the real sky came no closer to a threshold
than an ordinary empty sky. Stage 8 is the account of the whole search (`docs/account.md`, D20); a second look corrected the first (D21). The
owner accepted the account, and the search is closed as planned.

## Setting up

```
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/python -m pytest -q
```

The Planck files (15 GB) are not in the repository. `scripts/download_planck.sh RAW_DIR` fetches them and writes a
list with sizes and checksums. Here they sit on a second disk, linked as `data/`.

## The real sky is kept at arm's length

No method is tuned on the real sky (docs/plan.md, rule 1). The repository holds the real sky's mask and its measured
statistics, never its map. The map is read only by the explorer, by the measurement of those statistics, by stage 0's
likeness check, and at the last stage.

## Licence

Copyright 2026 PolyLabs Research.

- **Code** is under the [Apache License 2.0](LICENSE): `cmb_analysis/`, `experiments/`, `scripts/`, `cloud/`, `tests/`
  and the explorer page's source in `explorer/`.
- **Everything else** is under [Creative Commons Attribution 4.0](LICENSE-CC-BY-4.0): the plan, the decisions log, the
  preregistrations, the freeze, the account and every result and record in `docs/`. Credit "PolyLabs Research,
  cmb_analysis" with a link to this repository.
- **The Planck and WMAP data** the project reads are not in the repository (`data/` is kept on another disk); ESA's and
  NASA's own terms apply to them.
