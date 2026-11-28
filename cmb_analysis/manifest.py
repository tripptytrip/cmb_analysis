"""Provenance: what made a result (docs/determinism.md, rule 4).

Every run that produces results writes a manifest beside its data: the commit and whether the tree was clean, the
settings and seeds, the platform and library versions, the command and the wall time.
"""
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def tree_state():
    """The commit the code is at, and whether the tree differs from it: a tracked file changed, or a file there that
    is neither tracked nor ignored. A new script that has not been committed makes the tree as unclean as an edit."""
    status = _git("status", "--porcelain")
    return {"commit": _git("rev-parse", "HEAD"), "dirty": None if status is None else bool(status)}


def write(path, *, settings, seeds, started, state=None, extra=None):
    """Write the manifest for a run that began at time `started` (from time.time()).

    `state` is the tree's state as the run found it when it began (from `tree_state()`). A run that takes long should
    pass it, so that the manifest names the code that ran and not whatever the tree holds when the run ends.
    """
    import healpy
    import numpy

    record = {
        **(state if state is not None else tree_state()),
        "settings": settings,
        "seeds": seeds,
        "command": " ".join(sys.argv),
        "python": sys.version.split()[0],
        "numpy": numpy.__version__,
        "healpy": healpy.__version__,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "wall_seconds": round(time.time() - started, 1),
        "written": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if extra:
        record.update(extra)
    Path(path).write_text(json.dumps(record, indent=1) + "\n")
    return record
