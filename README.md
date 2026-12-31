# Searching the cosmic microwave background

**Could we tell a faint circular imprint from the patterns that appear by chance in the oldest light we can see?**

A collision between two expanding bubbles in the early universe could have left a warmer or cooler disk on the sky. To find out what we could see, we first hid disks in simulated skies. We fixed the search rules before applying them to the Planck 2018 map. **No disk crossed the detection threshold.**

![A simulated microwave sky with the masked regions dark. The two enlargements show the same patch before and after adding a warm, gradually fading imprint with a radius of 15 degrees.](docs/figures/simulated-sky.png)

Look at the patch on the right. Its small hot and cold flecks are the same in both views. In the lower view we added a smooth rise in temperature towards the centre. The patch spans 50° and the added signal has a strength of 207 microkelvin (µK). Both views use the same colour scale. The dark gaps mark parts of the sky excluded from this illustration.

[Read the disk search](docs/account.md) · [Explore the hot-spot test](#how-unusual-are-the-hot-spots) · [See the plan for rings](docs/plan-rings.md) · [Run the code](#setting-up)

## What could have escaped the search?

A sharp edge is easier to spot than a gradual rise. At a radius of 20°, our search found a sharp disk 95 times in 100 at **41 µK**. A rounded ramp, the shape predicted by the collision model, needed **204 µK** for the same chance of detection.

![Simulated strengths for 95% detection at eleven radii from 2 to 90 degrees. The sharp disk falls from 123 to 24 microkelvin. The rounded ramp falls from 428 to 204 at 20 degrees, then rises to 332.](docs/figures/detection-limits.png)

These are estimates for a single imprint, averaged over the positions the mask leaves visible. The dots mark the eleven radii tested. The lines guide the eye. A weaker signal could escape detection, and the model does not specify how strong a collision would be.

[All eight shapes and 88 measurements](docs/account.md#the-result) · [Frozen search rules](docs/freeze.md) · [Recorded results](docs/data/stage7/run1/result.json)

## How unusual are the hot spots?

A separate study asked whether temperatures drop unusually steeply around small hot spots. For each sky we took the highest score across **52 ring sizes**. The Planck sky scored 11.34. Only **3 of 699** comparison skies from Planck simulations scored as high.

![A histogram of the highest hot-spot score on each simulated sky. Most scores cluster near 4. The real sky is at 11.34, with three simulations further to the right.](docs/figures/hot-spots.png)

Each bar counts simulated skies. Including the observed sky gives a rank of 4 in 700, or *p* ≈ 0.0057. This excess does **not** establish that Hawking points exist. The original statistic was devised after its authors had seen this sky. Chance and differences between simulated and real skies remain possible explanations.

[What the test means](docs/account-hawking.md#what-it-means) · [Registered test](docs/freeze-hawking.md) · [Original run log](docs/data/hawking/h2/read.log)

<details>
<summary>How to reproduce the three figures</summary>

After [setting up the project](#setting-up), install the Lato font family and run the following from the repository root.

```sh
uv pip install --python .venv/bin/python pillow
OMP_NUM_THREADS=1 .venv/bin/python -m scripts.readme_figures
```

The published PNGs use Pillow 10.2.0 and FreeType 2.13.2. Other versions can draw the lettering slightly differently.

The [figure script](scripts/readme_figures.py) uses [demonstration seed 42](docs/seeds.md) and the project’s base mask. It adds the rounded ramp directly to the displayed patch to illustrate the shape. The measurement chart uses the saved detection limits. The histogram takes the maximum of each row of the archived [H2 comparison scores](docs/data/hawking/h2/null-statistics.npz). No raw sky map is required.

[Decision D32](docs/decisions.md) explains why the run log and the saved scores matter here. Two tests shared a field name in the JSON output. The surviving *p* value there belongs to the two-ring comparison. The histogram and rank above use all 52 ring sizes.

</details>

## Research record

The [ring study](docs/plan-rings.md) asks a third question about patterns around common centres. Its [R2 protocol](docs/prereg/r2.md) sets out the comparison before the real sky is read.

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

<details>
<summary>How the original disk search progressed, through 1 December 2026</summary>

The plan is agreed (D1). Stage 0 has passed (D2, D3): simulated empty skies agree with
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

</details>

## Setting up

The test suite generates its own lensed skies. The `skies` extra installs CAMB, lenspyx and ducc0 for those tests. You can run the tests and recreate the figures without downloading the Planck maps.

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev,skies]"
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
