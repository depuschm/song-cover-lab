#!/bin/bash
# Run memory-heavy jobs (singer, band, Demucs, Whisper, pitch analysis) one at a time on this 8 GB
# machine: wait for the shared lock, and if the kernel still kills the job for lack of memory
# (exit 137), run it again (up to 3 attempts). Turns the swap file on if it is off.
# Usage: heavy.sh <command> [args...]
LOCK=/tmp/heavy_job.lock
. "$(dirname "$0")/env.sh"
# the workspace can come back with swap off; a render without it gets killed, so turn it on first
if [ "$(awk '/SwapTotal/ {print $2}' /proc/meminfo)" = "0" ]; then
  if [ -f "$SWAPFILE" ] && swapon "$SWAPFILE" 2>/dev/null; then echo "heavy.sh: swap was off, turned on $SWAPFILE" >&2
  else echo "heavy.sh: WARNING swap is off and $SWAPFILE could not be turned on (see docs/setup.md)" >&2; fi
fi
for attempt in 1 2 3; do
  flock "$LOCK" "$@"; rc=$?
  [ $rc -ne 137 ] && exit $rc
  echo "heavy.sh: '$*' was killed for lack of memory (attempt $attempt), running it again" >&2
  sleep 5
done
exit 137
