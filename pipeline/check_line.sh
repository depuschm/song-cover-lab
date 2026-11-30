#!/bin/bash
# Every check on one line of a part take: judge a new take line by line before it goes into takes/.
# Usage: pipeline/check_line.sh <variant_dir> <part_take.wav> <singer_part.json> <song_offset_s> <from_s> <to_s> [syllables]
#   part_take.wav   a whole part: a fresh render, or a re-rendered line put into its part with place_line.py
#   from_s, to_s    the line's window in song time (seconds); syllables: comma-separated, e.g. "on,seat",
#                   whose sounds and their strength (0-1) to list
# The take first goes through the same timing steps as in the rebuild (phrase_shift2, fix_early_word), so
# the checks judge what would end up in the song; pitch and stutters are measured on the take as sung.
# Consonant limits come from the variant's last rebuild report (<variant_dir>/vocal/report.txt), so a single take
# is held to the whole song's levels.
# Prints the problems inside the window (none = the line passes), then what the transcriber hears there.
# Compare the old take of the same line too: a fix take must leave the rest of its line as it was.
. "$(dirname "$0")/env.sh"
variant_dirs "$1" || exit 2
TAKE=$(realpath "$2"); TJ=$(realpath "$3"); OFF=$4; W0=$5; W1=$6; KEYS=$7
[ -n "$W1" ] || { sed -n 2,6p "$0"; exit 2; }
SONG=$S/build/song.json
W=$(mktemp -d /tmp/check_line.XXXX)
q() { grep -v -i warn; }
# keep the lines whose time lies in the window: song time "m:ss.ss", part time "at N.NN s",
# or (with "rel") times counted from the start of the take
win() {
  $PY -c '
import re, sys
a, b, off, rel = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), len(sys.argv) > 4
for line in sys.stdin:
    m = re.search(r"\b(\d+):(\d\d\.\d+)", line)
    if m:
        t = int(m.group(1)) * 60 + float(m.group(2)) + (off if rel else 0)
    else:
        m = re.search(r" at (\d+\.\d+) s", line)
        if not m:
            continue
        t = float(m.group(1)) + off
    if a - 0.6 <= t < b:
        print(line.rstrip())' $W0 $W1 $OFF $1
}
LIM=$(grep -o "limit -[0-9]* dB, weak median -[0-9]* dB, limit -[0-9]* dB" $V/vocal/report.txt 2>/dev/null \
      | awk '{gsub("dB,",""); print "--strong=" $2 " --weak=" $7}')
echo "=== $2, song time $W0-$W1 s${LIM:+ (consonant limits from the last rebuild: $LIM)}"
$HEAVY $PY $PIPE/timing/phrase_shift2.py $TAKE $TJ $W/ps.wav 2>/dev/null | q | grep -E "NOT FIXED|CUT" | win
$HEAVY $PY $PIPE/timing/fix_early_word.py $W/ps.wav $TJ $W/p.wav 2>/dev/null | q | grep "NOT FIXED" | win
P=$W/p.wav
# pitch and stutters on the take as sung (docs/rules.md: before any timing edit), the rest on the result
$HEAVY $PY $PIPE/checks/pitch_detail.py $TAKE $TJ $OFF 2>/dev/null | q | win
$HEAVY $PY $PIPE/checks/find_stutters.py $TAKE $TJ $OFF 2>/dev/null | q | grep "stutter " | win
$HEAVY $PY $PIPE/checks/find_early_words.py $P $SONG $OFF 2>/dev/null | q | grep EARLY | win
$HEAVY $PY $PIPE/checks/check_pauses.py $P $SONG $OFF $W0 $W1 2>/dev/null | q | grep -v "rests checked"
$HEAVY $PY $PIPE/checks/check_consonants.py $P $SONG $OFF $W0 $W1 $LIM 2>/dev/null | q | grep MISSING
$HEAVY $PY $PIPE/checks/check_held_notes.py $P $SONG $OFF $W0 $W1 2>/dev/null | q | grep CLIPPED
$HEAVY $PY $PIPE/checks/check_phonemes.py $P $SONG $OFF $W0 $W1 $LIM --json $W/ph.json 2>/dev/null | q | grep SOUND
if [ -n "$KEYS" ] && [ -f $W/ph.json ]; then
  $PY -c '
import json, sys
keys = sys.argv[2].lower().split(",")
xs = [x for x in json.load(open(sys.argv[1])) if x["syl"].lower() in keys]
print("   sounds:", ", ".join("%s %s %.2f" % (x["syl"], x["ipa"], x["presence"]) for x in xs))' $W/ph.json "$KEYS"
fi
$HEAVY $PY $PIPE/checks/words.py $P 2>/dev/null | q | win rel | sed "s/^/   heard (take time): /"
rm -rf $W
