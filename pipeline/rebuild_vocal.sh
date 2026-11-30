#!/bin/bash
# The whole vocal chain of one song, then every whole-song check and a pass/fail verdict.
# Usage: pipeline/rebuild_vocal.sh <variant_dir>   e.g. pipeline/rebuild_vocal.sh songs/daisy-bell/variants/v13-crooner
#
# Reads  <variant_dir>/takes/parts.txt (which take and singer part each part uses), and from the song folder
#        build/song.json (every note of the song) and build_song.py (the lyrics, for the word check).
# Writes <variant_dir>/vocal/vocal_track.wav (the finished vocal), report.txt (every step and check, verdict
#        last), phonemes.json (the speech-sound model's results); intermediate files go to vocal/work/.
# Exit code 0 only when every check passes.
#
# Per part: whole phrases onto the beat, early entries after rests, rests silent (phrase_shift2), then early
# words after held notes (fix_early_word). Then every part on the song timeline (assemble_vocal), the rests
# once more on the whole track so the seams between parts are covered (enforce_rests), and the checks.
# Every step runs through heavy.sh: one heavy job at a time, and a job killed for memory runs again.
. "$(dirname "$0")/env.sh"
variant_dirs "$1" || { echo "usage: $0 <variant_dir>"; exit 2; }
frozen_guard "$V/vocal" || exit 3
SONG=$S/build/song.json
O=$V/vocal; W=$O/work; R=$O/report.txt
mkdir -p $W && rm -f $W/done
cd $V/takes || exit 1
: > $R
q() { grep -v -i warn; }                                     # drop library warnings from the report
while read p raw tj off _; do
  $HEAVY $PY $PIPE/timing/phrase_shift2.py $raw $tj $W/${p}_ps.wav 2>/dev/null | q | sed "s/^/$p: /" >> $R
  $HEAVY $PY $PIPE/timing/fix_early_word.py $W/${p}_ps.wav $tj $W/$p.wav 2>/dev/null | q | sed "s/^/$p: /" >> $R
done < <(grep -v '^#' parts.txt)
TOTAL=$($HEAVY $PY -c "import json, sys; print(json.load(open(sys.argv[1]))['total'])" $SONG)
# each part starts on the timeline at its offset + its 0.5 s lead-in
PARTS=$(grep -v '^#' parts.txt | awk -v w=$W '{printf "%s/%s.wav:%s:0.5 ", w, $1, $4 + 0.5}')
RAWS=$(grep -v '^#' parts.txt | awk -v d=$PWD '{printf "%s/%s:%s:0.5 ", d, $2, $4 + 0.5}')
$HEAVY $PY $PIPE/singer/assemble_vocal.py $TOTAL $W/vocal_parts.wav $PARTS > /dev/null
echo "== whole track: rests enforced at the seams" >> $R
$HEAVY $PY $PIPE/timing/enforce_rests.py $W/vocal_parts.wav $SONG $O/vocal_track.wav 2>/dev/null | q >> $R
T=$O/vocal_track.wav                                         # the finished track
echo "== whole track: pauses" >> $R
$HEAVY $PY $PIPE/checks/check_pauses.py $T $SONG 0 2>/dev/null | q >> $R
echo "== whole track: hissing consonants audible" >> $R
$HEAVY $PY $PIPE/checks/check_consonants.py $T $SONG 0 2>/dev/null | q >> $R
echo "== whole track: every sound heard (recognizer, with second opinions)" >> $R
$HEAVY $PY $PIPE/checks/check_phonemes.py $T $SONG 0 --json $O/phonemes.json 2>/dev/null | q >> $R
echo "== whole track: every word heard as that word (transcriber + recognizer)" >> $R
$HEAVY $PY $PIPE/checks/check_words.py $T $SONG $S/build_song.py $O/phonemes.json 2>/dev/null | q >> $R
echo "== whole track: held notes held" >> $R
$HEAVY $PY $PIPE/checks/check_held_notes.py $T $SONG 0 2>/dev/null | q >> $R
echo "== whole track: words after held notes" >> $R
$HEAVY $PY $PIPE/checks/find_early_words.py $T $SONG 0 2>/dev/null | q >> $R
# reference for the breaks check: the raw takes, placed exactly like the parts
$HEAVY $PY $PIPE/singer/assemble_vocal.py $TOTAL $W/raw_track.wav $RAWS > /dev/null
echo "== whole track: breaks between words vs the raw takes" >> $R
$HEAVY $PY $PIPE/checks/check_word_gaps.py $W/raw_track.wav $T 0 2>/dev/null | q >> $R
NPARTS=$(grep -vc '^#' parts.txt)
$HEAVY $PY $PIPE/checks/verdict.py $R $NPARTS >> $R; rc=$?
tail -n +$(grep -n "^== verdict" $R | cut -d: -f1) $R
echo $rc > $W/done
exit $rc
