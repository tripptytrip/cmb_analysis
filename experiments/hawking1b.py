"""Hawking points H1, second part: Planck's own simulated skies (docs/plan-hawking.md; D30). It claims nothing, and
reads nothing of the real sky (only the masks).

    python -W error::RuntimeWarning -m experiments.hawking1b slopes [--smoke]
    python -W error::RuntimeWarning -m experiments.hawking1b look [--smoke]

`slopes`: Planck's 2018 end-to-end simulations for SMICA, realizations 0 to 99 (spent; a look may use them), at full
resolution: texture and noise together, under the common mask and under SMICA's own; and the texture alone, under the
common mask. The slopes of each at all 52 annuli about all 49,152 directions, one file per realization.

`look`: Planck's skies judged by F made from the first part's skies (D29, `experiments/hawking1.py`):
- texture and noise, common mask, by F from ours: does a Planck sky look like ours to this statistic?
- texture alone, common mask, by F from the reply's kind (ours without noise): the texture's own part;
- texture and noise, SMICA's mask, by F from the reply's kind under SMICA's mask: what the reply's calibration, made on
  skies without noise, does to a sky with Planck's noise (13% of skies with a marginalised A- of at least 8.46, if it
  held);
- and direction by direction, the spread of the slopes at (0.01, 0.02) over Planck's skies against over ours.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import os
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import hawking, manifest
from experiments import hawking1
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
SIMS = Path(os.environ.get("CMB_SIMS", "/media/michael/expansion/cmb-collisions-sims/raw"))
REALIZATIONS = (0, 99)
BATCH = 5
PAIRS = {  # what is judged: (kind of Planck sky, mask) -> the first part's kind whose F judges it
    ("texture and noise", "common"): "ours, common mask",
    ("texture alone", "common"): "reply's kind, common mask",
    ("texture and noise", "smica"): "reply's kind, SMICA's mask",
}


def settings(smoke):
    if smoke:
        return {"realizations": (0, 1), "directions every": 97, "first part": hawking1.settings(True)["out"],
                "out": ROOT / "data" / "derived" / "working" / "hawking1b-smoke"}
    return {"realizations": REALIZATIONS, "directions every": 1, "first part": hawking1.settings(False)["out"],
            "out": ROOT / "data" / "derived" / "working" / "hawking1b"}


def cmd_slopes(smoke):
    cfg = settings(smoke)
    out = cfg["out"]
    (out / "slopes").mkdir(parents=True, exist_ok=True)
    keeps = hawking1.masks()
    dirs = np.arange(0, hp.nside2npix(hawking.DIRECTION_NSIDE), cfg["directions every"])
    with np.load(cfg["first part"] / "directions.npz") as z:
        if not np.array_equal(z["dirs"], dirs):
            sys.exit("the first part's directions are not these")
    (out / "state.json").write_text(json.dumps({"state": manifest.tree_state(), "settings": {k: str(v) for k, v in cfg.items()}}) + "\n")
    todo = [i for i in range(cfg["realizations"][0], cfg["realizations"][1] + 1) if not (out / "slopes" / f"{i}.npz").exists()]
    hawking1.say(f"{len(todo)} realizations to do, {dirs.size} directions")
    for b in range(0, len(todo), BATCH):
        started = time.time()
        batch = todo[b:b + BATCH]
        n = len(batch)
        maps = np.empty((keeps["common"].size, 2 * n))              # texture and noise, then texture alone
        for i, r in enumerate(batch):
            texture = base.read_sim(SIMS / base.sim_name("cmb", r))
            both = texture + base.read_sim(SIMS / base.sim_name("noise", r))
            maps[:, i], maps[:, n + i] = both - both[keeps["common"]].mean(), texture - texture[keeps["common"]].mean()
        a = {}
        for mask, cols in (("common", slice(0, 2 * n)), ("smica", slice(0, n))):
            a[mask], _ = hawking.slopes(hawking.ring_sums(maps[:, cols], keeps[mask], dirs, chunk=256))
        del maps
        for i, r in enumerate(batch):
            tmp = out / "slopes" / f"{r}.tmp.npz"
            np.savez(tmp, **{"texture and noise, common": a["common"][:, :, i].astype(np.float32),
                             "texture alone, common": a["common"][:, :, n + i].astype(np.float32),
                             "texture and noise, smica": a["smica"][:, :, i].astype(np.float32)})
            tmp.rename(out / "slopes" / f"{r}.npz")
        hawking1.say(f"realizations {batch[0]} to {batch[-1]}: {time.time() - started:.0f} s")
    hawking1.say("slopes: done")


def judge(ref, sets, sel):
    """A+ and A- (skies, annuli) of each set of skies, with F made once per annulus from the reference skies' slopes,
    over the selected directions."""
    S = ref.shape[2]
    out = [(np.empty((x.shape[0], S)), np.empty((x.shape[0], S))) for x in sets]
    for s in range(S):
        reference = hawking.Reference([ref[:, sel, s].ravel()])
        for x, (plus, minus) in zip(sets, out):
            for i in range(x.shape[0]):
                plus[i, s], minus[i, s] = hawking.tail_statistics(*reference.tails(0, x[i, sel, s]))
    return out


def cmd_look(smoke):
    cfg = settings(smoke)
    out, first = cfg["out"], cfg["first part"]
    started, state = time.time(), manifest.tree_state()
    reals = list(range(cfg["realizations"][0], cfg["realizations"][1] + 1))
    seeds = list(range(hawking1.settings(smoke)["seeds"][0], hawking1.settings(smoke)["seeds"][1] + 1))
    with np.load(first / "directions.npz") as z:
        dirs, shares = z["dirs"], {m: z[f"masked share, {m}"] for m in ("common", "smica")}
    scales = hawking.scale_radians()
    i12 = scales.index((0.01, 0.02))

    def load(folder, keys, key):
        a = np.empty((len(keys), dirs.size, len(scales)), dtype=np.float32)
        for i, k in enumerate(keys):
            with np.load(folder / "slopes" / f"{k}.npz") as z:
                a[i] = z[key]
        return a

    result = {"what": "Hawking points H1's second part: Planck's simulated skies judged by F from the first part's; claims nothing (D30)",
              "realizations": cfg["realizations"], "first part's seeds": hawking1.settings(smoke)["seeds"], "judged": {}}
    for (sky, mask), ref_kind in PAIRS.items():
        planck, ref = load(out, reals, f"{sky}, {mask}"), load(first, seeds, ref_kind)
        rows = {}
        for rule, most in hawking1.RULES.items():
            sel = shares[mask] <= most
            (own_p, own_m), (pl_p, pl_m) = judge(ref, [ref, planck], sel)   # the reference skies by their own F; Planck's
            own, judged = hawking1.summary(own_p, own_m, scales), hawking1.summary(pl_p, pl_m, scales)
            mm_own, mm = own_m.max(axis=1), pl_m.max(axis=1)
            above = [float(np.mean(mm > np.quantile(mm_own, 0.95))), float(np.mean(mm > np.quantile(mm_own, 0.99)))]
            judged["share above the reference skies' own 95% and 99% of marginalised A-"] = above
            rows[rule] = {"the reference skies, by their own F": own, "Planck's skies": judged}
            m_own, m_pl = own["mean A+ and A- over annuli and skies (pi^2/6 = 1.645)"], judged["mean A+ and A- over annuli and skies (pi^2/6 = 1.645)"]
            hawking1.say(f"{sky}, {mask} by F from {ref_kind} | {rule}: mean A+ {m_pl[0]:.3f} (own {m_own[0]:.3f}), A- {m_pl[1]:.3f} "
                         f"(own {m_own[1]:.3f}); marginalised A- >= 8.46 in {judged['marginalised A- at least 8.46']:.3f} (own "
                         f"{own['marginalised A- at least 8.46']:.3f}); above own 95%, 99%: {above[0]:.3f}, {above[1]:.3f}")
        # direction by direction: the spread of the slopes at (0.01, 0.02), Planck's over ours
        ok = np.isfinite(planck[0, :, i12]) & np.isfinite(ref[0, :, i12]) & (shares[mask] <= 0.5)
        ratio = np.std(planck[:, ok, i12], axis=0) / np.std(ref[:, ok, i12], axis=0)
        q = (0.01, 0.1, 0.5, 0.9, 0.99)
        rows["spread of the slopes at (0.01, 0.02), Planck's over the reference's, directions with discs at most 50% masked: quantiles 0.01, 0.1, 0.5, 0.9, 0.99"] = np.quantile(ratio, q).tolist()
        hawking1.say(f"{sky}, {mask}: spread ratio at (0.01, 0.02), quantiles {np.round(np.quantile(ratio, q), 3).tolist()}")
        result["judged"][f"{sky}, {mask}, by F from {ref_kind}"] = rows
        del planck, ref
    result.update({"state": state, "seconds": round(time.time() - started, 1)})
    (out / "look.json").write_text(json.dumps(result, indent=1) + "\n")
    hawking1.say("written:", out / "look.json")


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    {"slopes": cmd_slopes, "look": cmd_look}[sys.argv[1]](smoke)
