#!/bin/bash
# Prepare a fresh CPU pod (runpod/base:1.4.1-ubuntu2404) to run this project:
#
#   bash setup_pod.sh /root/cmb/cmb.bundle BRANCH
#
# Clones the code from a git bundle pushed from this box (the pod never holds GitHub credentials), installs the same
# numerical stack as this box, runs the tests, and prints the stack and the processor it ended up on. One test is
# run apart from the rest and reported, not required: the one that checks a sky against the bits recorded on the
# project's own machine. Another kind of processor may differ in the last digits (docs/determinism.md).
set -euo pipefail
# An SSH session does not inherit the container's environment, so adopt pid 1's (RunPod's RUNPOD_* among it).
while IFS= read -r -d '' kv; do export "$kv"; done < /proc/1/environ
BUNDLE=${1:?bundle}
BRANCH=${2:?branch}
BITS=tests/test_skies.py::test_seed_1_gives_the_recorded_bits
cd /root
rm -rf cmb_analysis
git clone -q -b "$BRANCH" "$BUNDLE" cmb_analysis
cd cmb_analysis
if ! python3 -m pip --version > /dev/null 2>&1; then
    DEBIAN_FRONTEND=noninteractive apt-get -qq update
    DEBIAN_FRONTEND=noninteractive apt-get -qq install -y python3-pip > /dev/null
fi
command -v rsync > /dev/null || { DEBIAN_FRONTEND=noninteractive apt-get -qq update; DEBIAN_FRONTEND=noninteractive apt-get -qq install -y rsync > /dev/null; }
# The versions this box runs. Ubuntu 24.04 marks its Python as externally managed.
python3 -m pip install -q --break-system-packages "numpy==2.5.5" "healpy==1.20.1" "astropy==8.0.3" "scipy==1.18.1" "pytest==8.4.2"
# The fresh skies' generator (D40): lenspyx lenses them, CAMB gives their spectra; the versions this box runs.
python3 -m pip install -q --break-system-packages "lenspyx==2.0.52" "ducc0==0.42.0" "camb==1.6.1"
python3 -m pip install -q --break-system-packages --no-deps -e .
quota=$(cat /sys/fs/cgroup/cpu.max 2> /dev/null || echo "$(cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us) $(cat /sys/fs/cgroup/cpu/cpu.cfs_period_us)")
echo "code:  $(git rev-parse --short HEAD) $(git status --porcelain --untracked-files=no | wc -l) dirty"
echo "stack: $(python3 -c 'import cmb_analysis, sys, numpy, healpy, scipy, ducc0, camb; print(sys.version.split()[0], "numpy", numpy.__version__, "healpy", healpy.__version__, "scipy", scipy.__version__, "ducc0", ducc0.__version__, "camb", camb.__version__)')"
echo "cpu:   $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)  quota '$quota'  avx512f $(grep -m1 -c -w avx512f /proc/cpuinfo)  memory $(awk '/MemTotal/ {printf "%.0f GB", $2 / 1e6}' /proc/meminfo)"
tests=$(python3 -W error::RuntimeWarning -m pytest -q -rfE --deselect "$BITS" 2>&1)
echo "tests: $(echo "$tests" | tail -1)"
# Any test that failed, by name and message, so that a pod given back for its tests says why (R2a's first launch).
echo "$tests" | grep -E '^(FAILED|ERROR) ' | cut -c1-300 | sed 's/^/tests: /' | head -5 || true   # none failed: grep finds nothing
echo "bits:  $(python3 -W error::RuntimeWarning -m pytest -q -rs "$BITS" 2>&1 | tail -1)"
