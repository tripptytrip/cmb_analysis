#!/bin/bash
# H2a: the directions, then the null skies as Planck's textures arrive (docs/prereg/hawking-h2.md).
set -eu -o pipefail
R=/home/michael/Documents/dev/cmb-collisions
cd "$R"
[ -z "$(git status --porcelain)" ] || { echo "the tree is not clean: stopping"; exit 1; }
echo "$(date -u +%H:%M:%S) H2a starts at $(git rev-parse --short HEAD)"
.venv/bin/python -W error::RuntimeWarning -m experiments.hawking2 directions
.venv/bin/python -W error::RuntimeWarning -m experiments.hawking2 null
echo "$(date -u +%H:%M:%S) null done"
