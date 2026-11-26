"""Stage 0: are our empty skies like the real one? (docs/prereg/stage0.md)

    python -W error::RuntimeWarning -m experiments.stage0 inputs RAW_DIR     measure the real sky's statistics
    python -W error::RuntimeWarning -m experiments.stage0 time               cost of one sky, on seeds 1 to 20
    python -W error::RuntimeWarning -m experiments.stage0 rehearse           the whole run in small, on a stand-in sky
    python -W error::RuntimeWarning -m experiments.stage0 run                the registered run
    python -W error::RuntimeWarning -m experiments.stage0 diagnose           unregistered: how sharp is the check itself?
    python -W error::RuntimeWarning -m experiments.stage0 tables             unregistered: do the rule's rates hang on the table?

`inputs` reads the Planck files and writes `cmb_analysis/inputs/` (kept in the repository) and the real sky's
working maps (kept on the local disk only, under `data/derived/working/`). `run` compares the real sky with 10,000
empty skies and judges the stage; it must be made from a clean tree. `rehearse` proves the plumbing without reading
the real sky: a simulated sky (seed 999) stands in for it, on seeds below 10,000, and the results go to the local disk.

The settings below are those of run 2 (the preregistration's amendment 1). Run 1 was made by this script as it stood
at commit 16ba0ad, and its results are in `docs/data/stage0/run1/`.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import healpy as hp

from cmb_analysis import inputs, likeness, manifest, skies, working

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "data" / "derived" / "working"
OUT = ROOT / "docs" / "data" / "stage0"

SMICA = "COM_CMB_IQU-smica_2048_R3.00_full.fits"
HALVES = ("COM_CMB_IQU-smica_2048_R3.00_hm1.fits", "COM_CMB_IQU-smica_2048_R3.00_hm2.fits")
MASK = "COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits"
MISSING = "COM_Mask_CMB-HM-Misspix-Mask-Int_2048_R3.00.fits"

RUN = "run2"
SIM_SEEDS = (30_001, 40_000)
SIM_SEEDS_FULL = SIM_SEEDS[1] - SIM_SEEDS[0] + 1
STAND_INS = {"P2": (40_001, 41_000, {}), "P3": (41_001, 42_000, {"strength_factor": 1.05}),
             "P4": (42_001, 43_000, {"pixel_factor": False})}
BARS = {"P2": ("pass", 0.96), "P3": ("fail", 0.95), "P4": ("fail", 0.95)}   # the least share that must pass, or fail
RUN1_SEEDS = (10_001, 20_000)
NOISE_SKIES = 200
NOISE_LIMITS = (0.85, 1.15)


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- inputs

def column(path, name, hdu=1):
    """One column of a Planck map file, as a RING-ordered float64 array."""
    from astropy.io import fits
    with fits.open(path, memmap=False) as h:
        data = h[hdu].data[name].astype(np.float64).ravel()
    return hp.reorder(data, n2r=True)


def smooth_noise(cl):
    """Average the noise's strength over bands of width max(4, a fifth of the multipole)."""
    lmax = len(cl) - 1
    weight = 2.0 * np.arange(lmax + 1) + 1.0
    out = np.zeros(lmax + 1)
    for ell in range(2, lmax + 1):
        half = max(2, int(round(ell / 10.0)))
        lo, hi = max(2, ell - half), min(lmax, ell + half)
        out[ell] = np.sum(weight[lo:hi + 1] * cl[lo:hi + 1]) / np.sum(weight[lo:hi + 1])
    return out


def cmd_inputs(raw):
    from astropy.io import fits
    raw = Path(raw)
    started = time.time()
    LOCAL.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    nside, _ = working.PAIRS["base"]
    lmax = working.lmax_of(nside)

    say("the model's strengths and the map's blur")
    shutil.copyfile(raw / inputs.THEORY, inputs.HERE / inputs.THEORY)
    with fits.open(raw / SMICA, memmap=True) as h:
        beam = h[2].data
        table = np.column_stack([np.arange(len(beam)), beam["INT_BEAM"].astype(float), beam["POL_BEAM"].astype(float)])
    np.savetxt(inputs.HERE / "blur_smica.txt", table, fmt=["%d", "%.9e", "%.9e"],
               header="multipole INT_BEAM POL_BEAM  (the second table of " + SMICA + ")")
    factor = working.full_to_base_factor(table[:, 1])

    say("the full mask, and the share of unmasked sky behind each base pixel")
    keep_full = column(raw / MASK, "TMASK") > 0.5
    share = working.to_share(working.rebuild(working.waves(keep_full.astype(np.float64), lmax), lmax, factor, nside))
    keep_base = share >= int(np.ceil(working.KEEP_SHARE * working.SHARE_STEPS))

    say("the real sky's base map (kept on the local disk only)")
    temp = column(raw / SMICA, "I_STOKES") * 1e6
    real = working.rebuild(working.waves(working.masked(temp, keep_full), lmax), lmax, factor, nside)
    np.save(LOCAL / "real_base.npy", working.masked(real, keep_base))
    del temp, real

    say("the noise: half of the difference of the two half-mission maps")
    keep_hm = keep_full & (column(raw / MISSING, "TMASK") > 0.5)
    half = (column(raw / HALVES[0], "I_STOKES") - column(raw / HALVES[1], "I_STOKES")) * 0.5e6
    alm = working.waves(working.masked(half, keep_hm), lmax)
    noise = smooth_noise(hp.alm2cl(alm) / keep_hm.mean())
    np.savetxt(inputs.HERE / "noise_tt.txt", np.column_stack([np.arange(lmax + 1), noise]), fmt=["%d", "%.9e"],
               header="multipole N_l in uK^2  (instrument noise in the full cleaned map, from the half-mission half-difference)")
    share_hm = working.to_share(working.rebuild(working.waves(keep_hm.astype(np.float64), lmax), lmax, factor, nside))
    keep_base_hm = share_hm >= int(np.ceil(working.KEEP_SHARE * working.SHARE_STEPS))
    np.save(LOCAL / "real_halfdiff_base.npy", working.masked(working.rebuild(alm, lmax, factor, nside), keep_base_hm))

    say("the coarser working masks")
    np.savez_compressed(inputs.HERE / "masks.npz", base=share, base_hm=share_hm, **working.coarse_shares(keep_base))

    kept = {"full mask": float(keep_full.mean()), "full mask with missing pixels": float(keep_hm.mean())}
    inputs.masks.cache_clear()
    kept.update({name: float(m["keep"].mean()) for name, m in inputs.masks().items()})
    manifest.write(OUT / "inputs_manifest.json", settings={"pairs": working.PAIRS, "keep_share": working.KEEP_SHARE},
                   seeds=None, started=started, extra={"sky_kept": kept, "raw_files": [SMICA, *HALVES, MASK, MISSING, inputs.THEORY]})
    for name, value in kept.items():
        say(f"  kept by {name}: {100 * value:.2f}%")
    say("done")


# ---------------------------------------------------------------- timing

def cmd_time():
    t = time.time()
    for seed in range(1, 21):
        likeness.statistics(skies.empty_sky(seed))
    each = (time.time() - t) / 20
    total = SIM_SEEDS_FULL + sum(b - a + 1 for a, b, _ in STAND_INS.values())
    say(f"{each * 1000:.0f} ms a sky on one core; the registered run's {total:,} skies would take about {each * total / 60:.0f} minutes")


# ---------------------------------------------------------------- the registered run

def cmd_run(rehearsal=False):
    global SIM_SEEDS, STAND_INS, NOISE_SKIES
    started = time.time()
    state = manifest.tree_state()
    if state["dirty"] and not rehearsal:
        sys.exit("the tree is not clean: commit first (docs/determinism.md, rule 5)")
    out = LOCAL / "rehearsal" if rehearsal else OUT / RUN
    if not rehearsal and (out / "result.json").exists():
        sys.exit(f"{RUN} has been made already: its results are in {out}. A registered run is made once.")
    if rehearsal:
        SIM_SEEDS, NOISE_SKIES = (1_001, 1_040), 5
        STAND_INS = {"P2": (2_001, 2_004, {}), "P3": (2_005, 2_008, {"strength_factor": 1.05}), "P4": (2_009, 2_012, {"pixel_factor": False})}
    out.mkdir(parents=True, exist_ok=True)
    masks = inputs.masks()

    real_map = skies.empty_sky(999) if rehearsal else np.load(LOCAL / "real_base.npy")
    real_half = skies.empty_sky(999, sky=False, mask="base_hm") if rehearsal else np.load(LOCAL / "real_halfdiff_base.npy")
    real = likeness.statistics(real_map)
    first, last = SIM_SEEDS
    n = last - first + 1
    partial = LOCAL / f"stage0_partial_{'rehearsal' if rehearsal else state['commit'][:10]}.npy"
    sims = np.load(partial) if partial.exists() else np.full((n, len(likeness.NAMES)), np.nan)
    for i in range(n):
        if np.isfinite(sims[i, 0]):
            continue
        sims[i] = likeness.statistics(skies.empty_sky(first + i))
        if (i + 1) % 500 == 0:
            np.save(partial, sims)
            say(f"{i + 1:,} of {n:,} empty skies")
    verdict = likeness.judge(real, sims)

    predictions, kept = {}, {}
    for key, (a, b, how) in STAND_INS.items():
        values = np.array([likeness.statistics(skies.empty_sky(s, **how)) for s in range(a, b + 1)])
        passed = np.array([likeness.judge(v, sims)["passes"] for v in values])
        kept[f"{key}_statistics"], kept[f"{key}_passes"], kept[f"{key}_seeds"] = values, passed, np.arange(a, b + 1)
        which, share = BARS[key]
        count = {"pass": int(passed.sum()), "fail": int(passed.size - passed.sum())}
        least = int(np.ceil(share * passed.size - 1e-9))
        predictions[key] = {"seeds": [a, b], "how": how, **count, "must": which, "at_least": least,
                            "held": count[which] >= least}
        say(f"{key}: {count['pass']} pass, {count['fail']} fail (at least {least} must {which})")

    hm = masks["base_hm"]["keep"]
    real_noise = float(real_half[hm].std())
    sim_noise = float(np.mean([skies.empty_sky(first + i, sky=False, mask="base_hm")[hm].std() for i in range(NOISE_SKIES)]))
    ratio = real_noise / sim_noise
    noise_ok = NOISE_LIMITS[0] <= ratio <= NOISE_LIMITS[1]

    passes = bool(verdict["passes"] and noise_ok)
    result = {"passes": passes, "P1_held": passes, "statistics": verdict,
              "noise": {"real_uK": real_noise, "sim_uK": sim_noise, "ratio": ratio, "limits": NOISE_LIMITS, "ok": bool(noise_ok)},
              "predictions": predictions, "sky_kept": {name: float(m["keep"].mean()) for name, m in masks.items()}}
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    np.savez_compressed(out / "sims.npz", statistics=sims, names=np.array(likeness.NAMES), seeds=np.arange(first, last + 1))
    np.savez_compressed(out / "standins.npz", names=np.array(likeness.NAMES), **kept)
    manifest.write(out / "manifest.json", settings={"pairs": working.PAIRS, "bands": likeness.BANDS, "outside": likeness.OUTSIDE,
                                                     "bars": BARS, "run": "rehearsal" if rehearsal else RUN},
                   seeds={"empty skies": list(SIM_SEEDS), "stand-ins": {k: v[:2] for k, v in STAND_INS.items()}}, started=started,
                   state=state)
    if partial.exists():
        partial.unlink()
    if rehearsal:
        say(f"rehearsal finished: every file written. Its verdicts mean nothing, since the pass rule is set for {SIM_SEEDS_FULL:,} skies and this used {n}.")
    else:
        say("the real sky", "PASSES" if passes else "DOES NOT PASS",
            f"({verdict['outside']} outside, {verdict['beyond_all']} beyond all, noise ratio {ratio:.3f})")


# ---------------------------------------------------------------- the diagnosis after run 1 (unregistered)

def tail(count, of, rate):
    """The chance that at most `count` of `of` come up, when each does with chance `rate`."""
    from math import comb
    return float(sum(comb(of, k) * rate ** k * (1.0 - rate) ** (of - k) for k in range(count + 1)))


def cmd_diagnose():
    """How often does the pass rule fail a sky drawn from the model, and a sky made too strong?

    Run 1's prediction P3 missed by one sky (94 of 100 too-strong skies failed, 95 were predicted). This measures the
    rule's two rates with far more skies than the 100 the prediction used. It is not a registered run and claims
    nothing: it reads run 1's table of spent skies and makes new skies on building seeds only (1 to 2,000).
    """
    started = time.time()
    state = manifest.tree_state()
    run1 = OUT / "run1"
    table = np.load(run1 / "sims.npz")["statistics"]
    first = json.loads((run1 / "result.json").read_text())
    real = np.array([row["real"] for row in first["statistics"]["rows"]])
    n = len(table)
    bands = np.array([name.startswith("band") for name in likeness.NAMES])
    spreads = np.array([name.startswith("spread") for name in likeness.NAMES])

    # One more statistic, tried here only: all eight bands together. Each band's strength over the table's average,
    # weighted by how sharply the table knows that band, then averaged.
    mean, sd = table[:, bands].mean(axis=0), table[:, bands].std(axis=0)
    weight = (mean / sd) ** 2
    together = lambda rows: (rows[:, bands] / mean) @ weight / weight.sum()
    together_table = together(table)

    def verdicts(rows):
        """For each sky: does it fail the rule of §7 as registered, and with `together` as a 29th statistic?"""
        plain, more = 0, 0
        extra = together(rows)
        for row, value in zip(rows, extra):
            v = likeness.judge(row, table)
            below, above = int(np.sum(together_table < value)), int(np.sum(together_table > value))
            beyond = v["beyond_all"] + (min(below, above) == 0)
            outside = v["outside"] + (0 < min(below, above) < likeness.OUTSIDE)
            plain += not v["passes"]
            more += not (beyond == 0 and outside <= 1)
        return {"skies": len(rows), "fail": int(plain), "fail_with_29th": int(more)}

    say("the rule on the table's own skies, each judged against the others")
    out = {"table": {"seeds": list(RUN1_SEEDS), "model skies": verdicts(table)}}
    for excess in (0.02, 0.03, 0.05):
        scaled = table.copy()
        scaled[:, bands] *= 1.0 + excess                 # a sky stronger in squared strength by this much:
        scaled[:, spreads] *= np.sqrt(1.0 + excess)      # its bands scale by it, its spreads by its root
        out["table"][f"made {round(100 * excess)}% too strong by scaling"] = verdicts(scaled)
        say(f"  {round(100 * excess)}% too strong:", out["table"][f"made {round(100 * excess)}% too strong by scaling"])

    say("directly, on building seeds: 1,000 model skies and 1,000 made 5% too strong")
    model = np.array([likeness.statistics(skies.empty_sky(seed)) for seed in range(1, 1_001)])
    strong = np.array([likeness.statistics(skies.empty_sky(seed, strength_factor=1.05)) for seed in range(1_001, 2_001)])
    out["direct"] = {"model skies": {"seeds": [1, 1_000], **verdicts(model)},
                     "5% too strong": {"seeds": [1_001, 2_000], **verdicts(strong)}}
    say("  model skies:", out["direct"]["model skies"])
    say("  5% too strong:", out["direct"]["5% too strong"])

    # What those rates say about predictions made on 100 skies, and on 1,000. The rates pool both measurements.
    pool = lambda a, b: (a["fail"] + b["fail"]) / (a["skies"] + b["skies"])
    wolf = pool(out["table"]["model skies"], out["direct"]["model skies"])
    teeth = pool(out["table"]["made 5% too strong by scaling"], out["direct"]["5% too strong"])
    out["rates"] = {"a model sky fails": wolf, "a sky 5% too strong fails": teeth}
    out["chances"] = {
        "P2 misses on 100 (95 or fewer pass)": tail(95, 100, 1.0 - wolf),
        "P3 misses on 100 (94 or fewer fail)": tail(94, 100, teeth),
        "P2 misses on 1,000 (959 or fewer pass)": tail(959, 1000, 1.0 - wolf),
        "P3 misses on 1,000 (949 or fewer fail)": tail(949, 1000, teeth),
    }
    value = float(together(real[None, :])[0])
    out["all bands together"] = {
        "weights": [float(w) for w in weight / weight.sum()], "table_mean": float(together_table.mean()),
        "table_sd": float(together_table.std()), "real": value,
        "real_below": int(np.sum(together_table < value)), "real_above": int(np.sum(together_table > value))}
    for key in ("rates", "chances", "all bands together"):
        say(key, json.dumps(out[key]))

    (OUT / "diagnosis1.json").write_text(json.dumps(out, indent=1) + "\n")
    manifest.write(OUT / "diagnosis1_manifest.json", settings={"outside": likeness.OUTSIDE, "registered": False},
                   seeds={"table (spent)": list(RUN1_SEEDS), "model skies": [1, 1_000], "5% too strong": [1_001, 2_000]},
                   started=started, state=state)
    say("done")


# ---------------------------------------------------------------- the two tables compared (unregistered)

def cmd_tables():
    """How much do the pass rule's rates depend on which 10,000 empty skies it is given as its yardstick?

    The rule's limits are the extremes of the table (the 14th lowest and highest value of each statistic, and the
    lowest and highest of all), and those differ from table to table. This judges each run's skies against the other
    run's table, and run 2's stand-ins against run 1's table. Not a registered run: every sky here is spent, and no
    new sky is made.
    """
    started = time.time()
    state = manifest.tree_state()
    table = {k: np.load(OUT / k / "sims.npz")["statistics"] for k in ("run1", "run2")}
    stand = np.load(OUT / "run2" / "standins.npz")
    bands = np.array([name.startswith("band") for name in likeness.NAMES])
    spreads = np.array([name.startswith("spread") for name in likeness.NAMES])
    fails = lambda rows, yard: int(sum(not likeness.judge(row, yard)["passes"] for row in rows))

    def strong(rows):
        scaled = rows.copy()
        scaled[:, bands] *= 1.05
        scaled[:, spreads] *= np.sqrt(1.05)
        return scaled

    out = {"skies in each table": {k: len(v) for k, v in table.items()}, "model skies that fail": {}, "skies made 5% too strong by scaling that fail": {}}
    for skies_of in ("run1", "run2"):
        for yard in ("run1", "run2"):
            key = f"{skies_of}'s skies against {yard}'s table"
            out["model skies that fail"][key] = fails(table[skies_of], table[yard])
            out["skies made 5% too strong by scaling that fail"][key] = fails(strong(table[skies_of]), table[yard])
            say(key, out["model skies that fail"][key], out["skies made 5% too strong by scaling that fail"][key])
    out["run 2's stand-ins that fail"] = {
        key: {"of": int(len(stand[f"{key}_statistics"])), "against run2's table (as run)": fails(stand[f"{key}_statistics"], table["run2"]),
              "against run1's table": fails(stand[f"{key}_statistics"], table["run1"])} for key in STAND_INS}
    say(json.dumps(out["run 2's stand-ins that fail"]))

    # Where the limits sit in each table, in spreads from the average of both tables together.
    both = np.concatenate(list(table.values()))
    mean, sd = both.mean(axis=0), both.std(axis=0)
    limits = {}
    for k, name in enumerate(likeness.NAMES):
        limits[name] = {}
        for run, t in table.items():
            col = np.sort(t[:, k])
            at = lambda v: round(float((v - mean[k]) / sd[k]), 3)
            limits[name][run] = {"lowest": at(col[0]), "low limit": at(col[likeness.OUTSIDE - 1]),
                                 "high limit": at(col[-likeness.OUTSIDE]), "highest": at(col[-1])}
    out["limits, in spreads from the average"] = limits

    # The real sky among all 20,000 empty skies.
    real = [row["real"] for row in json.loads((OUT / "run2" / "result.json").read_text())["statistics"]["rows"]]
    out["the real sky among both tables"] = {name: {"below": int(np.sum(both[:, k] < real[k])), "above": int(np.sum(both[:, k] > real[k]))}
                                             for k, name in enumerate(likeness.NAMES)}
    (OUT / "tables_compared.json").write_text(json.dumps(out, indent=1) + "\n")
    manifest.write(OUT / "tables_compared_manifest.json", settings={"outside": likeness.OUTSIDE, "registered": False},
                   seeds={"run1's table (spent)": list(RUN1_SEEDS), "run2's table (spent)": list(SIM_SEEDS),
                          "run2's stand-ins (spent)": {k: v[:2] for k, v in STAND_INS.items()}}, started=started, state=state)
    say("done")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "inputs":
        cmd_inputs(sys.argv[2])
    elif command == "time":
        cmd_time()
    elif command == "rehearse":
        cmd_run(rehearsal=True)
    elif command == "run":
        cmd_run()
    elif command == "diagnose":
        cmd_diagnose()
    elif command == "tables":
        cmd_tables()
    else:
        sys.exit(__doc__)
