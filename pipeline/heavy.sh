#!/bin/bash
# Run memory-heavy jobs (singer, band, Demucs, Whisper, pitch analysis) one at a time on this 8 GB
# machine: wait for the shared lock, and if the kernel still kills the job for lack of memory
# (exit 137), run it again (up to 3 attempts). Usage: heavy.sh <command> [args...]
LOCK=/tmp/heavy_job.lock
for attempt in 1 2 3; do
  flock "$LOCK" "$@"; rc=$?
  [ $rc -ne 137 ] && exit $rc
  echo "heavy.sh: '$*' was killed for lack of memory (attempt $attempt), running it again" >&2
  sleep 5
done
exit 137
