"""Finding out which methods can see a round imprint in the microwave background (docs/plan.md).

Importing this package pins the numerical libraries to one thread, before numpy or healpy load. A threaded sum can
add its terms in a different order from run to run, and the same seed must give the same bits (docs/determinism.md).
Import cmb_analysis before numpy and healpy in every entry point. Parallel work is done with processes.
"""
import os

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "DUCC0_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_name] = "1"

__version__ = "0.1.0"
