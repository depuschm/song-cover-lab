#!/bin/bash
# The scripts use absolute paths under /home/claude (daisy_full, ueberzieher, acestep_work, soulx_work).
# This links those folders to this repository, so a clone works in place and every change stays in git.
# It never replaces a real folder: move or remove it yourself first.
cd "$(dirname "$0")" || exit 1
REPO=$PWD
for d in daisy_full ueberzieher acestep_work soulx_work; do
  T=/home/claude/$d
  if [ -L "$T" ]; then ln -sfn "$REPO/$d" "$T"; echo "relinked $T -> $REPO/$d"
  elif [ -e "$T" ]; then echo "skipped $T: a real folder is there (move it away first)"
  else ln -s "$REPO/$d" "$T"; echo "linked $T -> $REPO/$d"; fi
done
