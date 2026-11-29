#!/bin/bash
# Daisy Bell's band: from the chords-only guide to the finished band track, band/band_room_final.wav.
# Usage: songs/daisy-bell/make_band.sh                 generate the block with ACE-Step, then steps 2-5
#        songs/daisy-bell/make_band.sh --from-block    keep band/band_block.wav, run steps 2-5 only (seconds)
# Needs build/band_block_guide.wav and build/song.json (build_song.py writes both).
#
# 1. ACE-Step 1.5 plays one 80-bar block (intro + verse + chorus + interlude + 4 verse bars) from the guide:
#    cover-nofsq, strength 0.5, seed 7, instrumental, 144 bpm, D major, 3/4. About 13 minutes on the CPU. The same seed
#    gives the same performance, but not bit for bit (CPU arithmetic; correlation 0.9995 with the kept block).
# 2. assemble_band.py repeats the block for the whole song (seams on a bar line inside the verse).
# 3. band_room.py: a 1.5 s room on the band (wet 0.4).
# 4. local_room.py: a longer tail on the intro, the interludes and the ending, so the stabs ring out.
# 5. check_band_vs_guide.py: the block's chords and beat against the guide (printed, kept in band/work/).
. "$(dirname "$0")/../../pipeline/env.sh"
S=$(cd "$(dirname "$0")" && pwd); W=$S/band/work
mkdir -p $W
if [ "$1" != "--from-block" ]; then
  rm -rf $W/acestep
  # ACESTEP_PROJECT_ROOT: ACE-Step keeps its run-time cache (.cache/acestep) in its own folder, not here
  ACESTEP_PROJECT_ROOT=$ACESTEP_REPO BAND_BPM=144 BAND_KEY="D major" BAND_TS=3 $HEAVY $PY $PIPE/band/run_band.py $ACESTEP_REPO \
    $S/build/band_block_guide.wav $W/acestep 0.5 7 > $W/acestep.log 2>&1
  rc=$?; [ $rc -eq 0 ] && ls $W/acestep/*.wav > /dev/null 2>&1 \
    || { echo "band generation failed (exit $rc), see $W/acestep.log"; exit 1; }
  cp $W/acestep/*.wav $S/band/band_block.wav
fi
$HEAVY $PY $S/assemble_band.py $S/band/band_block.wav $S/build/song.json $W/band_full.wav || exit 1
$HEAVY $PY $PIPE/band/band_room.py $W/band_full.wav $W/band_room_1.5.wav 1.5 0.4 || exit 1
$HEAVY $PY $PIPE/band/local_room.py $W/band_room_1.5.wav $S/band/band_room_final.wav \
  7.4-10.05 92.4-95.05 177.4-180.05 262.4-266.5 || exit 1
$HEAVY $PY $PIPE/checks/check_band_vs_guide.py $S/band/band_block.wav $S/build/band_block_guide.wav \
  $S/build/song.json 2>/dev/null | grep -v -i warn | tee $W/band_check.txt
echo "written $S/band/band_room_final.wav"
