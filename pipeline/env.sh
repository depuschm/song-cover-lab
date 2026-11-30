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

# A song's shared notes and words live in songs/<song>/ (score/, build_song.py, build/, lyrics.txt); each
# generation of it lives in songs/<song>/variants/<name>/ (recipe.json, takes/, vocal/, band/, mix/, video/).
# variant_dirs <variant_dir> sets V (the variant) and S (its song), or explains what it expected.
variant_dirs() {
  V=$(cd "$1" 2>/dev/null && pwd) || { echo "no such folder: $1"; return 2; }
  S=$(cd "$V/../.." && pwd)
  if [ "$(basename "$(dirname "$V")")" != variants ] || [ ! -f "$S/build/song.json" ]; then
    echo "not a variant folder: $1 (expected songs/<song>/variants/<name>, next to the song's build/)"; return 2
  fi
}

# frozen_guard <dir>: refuse to write into a delivered (frozen) variant, also through a link from another
# variant; REBUILD_FROZEN=1 allows it, only to prove that a rebuild reproduces the variant bit for bit.
frozen_guard() {
  local r v=""
  r=$(realpath -m "$1")
  while [ "$r" != / ]; do
    if [ "$(basename "$(dirname "$r")")" = variants ] && [ -f "$r/recipe.json" ]; then v=$r; break; fi
    r=$(dirname "$r")
  done
  [ -n "$v" ] || return 0
  if grep -q '"status": *"[^"]*frozen' "$v/recipe.json" && [ "$REBUILD_FROZEN" != 1 ]; then
    echo "REFUSED: $1 is in the frozen variant $(basename "$v"); make a new variant (docs/rules.md), or set REBUILD_FROZEN=1 only to rebuild it bit for bit"
    return 3
  fi
}
