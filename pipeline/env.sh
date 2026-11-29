# Where the models and Python environments live: the one place every pipeline script reads them from.
# Scripts source this file; set a variable before running a script to override it.
# The defaults are the cloud workspace's install paths (see docs/setup.md).
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)    # this repository
PIPE=$REPO/pipeline
HEAVY=$PIPE/heavy.sh                                       # run memory-heavy steps through this lock
PY=${PY:-/home/claude/acestep_src/venv/bin/python}         # checks, timing, band (ACE-Step venv)
OMR_PY=${OMR_PY:-/home/claude/omr_venv/bin/python}         # score reading and song builders (homr, music21)
ACESTEP_REPO=${ACESTEP_REPO:-/home/claude/acestep_src/repo}
SOULX_REPO=${SOULX_REPO:-/home/claude/soulx_src/repo}
SOULX_PY=${SOULX_PY:-/home/claude/soulx_src/venv/bin/python}
SWAPFILE=${SWAPFILE:-/home/claude/swapfile}                # 6 GB swap; heavy.sh turns it on when it is off
FACE_MODEL=${FACE_MODEL:-/home/claude/models/face_landmarker.task}   # MediaPipe face landmarks (video checks); docs/setup.md
