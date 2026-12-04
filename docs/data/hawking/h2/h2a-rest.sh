#!/bin/bash
# H2a after amendment 1: the last null skies, then the check of the null (N1).
set -eu -o pipefail
R=/home/michael/Documents/dev/cmb-collisions
cd "$R"
[ -z "$(git status --porcelain)" ] || { echo "the tree is not clean: stopping"; exit 1; }
echo "$(date -u +%H:%M:%S) H2a resumes at $(git rev-parse --short HEAD)"
.venv/bin/python -W error::RuntimeWarning -m experiments.hawking2 null
echo "$(date -u +%H:%M:%S) null done; the check starts at $(git rev-parse --short HEAD)"
.venv/bin/python -W error::RuntimeWarning -m experiments.hawking2 check
echo "$(date -u +%H:%M:%S) check done"
