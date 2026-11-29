#!/bin/bash
# v7: raw take -> phrase moves + early-entry fix + rests (phrase_shift2) -> early words after held notes (fix_early_word) -> assemble
# -> rests enforced on the whole track (seams) -> whole-song checks. Every heavy step via heavy.sh.
cd /home/claude/daisy_full/build
H=/home/claude/daisy_full/heavy.sh
A=/home/claude/acestep_src/venv/bin/python
mkdir -p v7
: > v7/report.txt
while read p raw tj off; do
  # no stutter repair: the takes have no real breaks inside held notes, and the only one it found
  # (cb1 'riage') was the word's own ending plus the next word coming in early
  $H $A ../phrase_shift2.py $raw $tj v7/${p}_ps.wav 2>/dev/null | grep -v -i warn | sed "s/^/$p: /" >> v7/report.txt
  $H $A ../fix_early_word.py v7/${p}_ps.wav $tj v7/$p.wav 2>/dev/null | grep -v -i warn | sed "s/^/$p: /" >> v7/report.txt
done < v7/parts.txt
V() { echo v7/$1.wav; }
$H $A /home/claude/ueberzieher/assemble_vocal.py 265 v7/vocal_parts.wav $(V v1a):10.0:0.5 $(V v1b):30.0:0.5 \
  $(V ca1):50.0:0.5 $(V cb1):69.583:0.5 $(V v2a):95.0:0.5 $(V v2b):115.0:0.5 $(V ca2):135.0:0.5 \
  $(V cb2):154.583:0.5 $(V v3a):180.0:0.5 $(V v3b):200.0:0.5 $(V ca3):220.0:0.5 $(V cb3):239.583:0.5 > /dev/null
echo "== whole track: rests enforced at the seams" >> v7/report.txt
$H $A ../enforce_rests.py v7/vocal_parts.wav song.json v7/vocal_track.wav 2>/dev/null | grep -v -i warn >> v7/report.txt
echo "== whole track: pauses" >> v7/report.txt
$H $A ../check_pauses.py v7/vocal_track.wav song.json 0 2>/dev/null | grep -v -i warn >> v7/report.txt
echo "== whole track: hissing consonants audible" >> v7/report.txt
$H $A ../check_consonants.py v7/vocal_track.wav song.json 0 2>/dev/null | grep -v -i warn >> v7/report.txt
echo "== whole track: every sound heard (recognizer, with second opinions)" >> v7/report.txt
$H $A ../check_phonemes.py v7/vocal_track.wav song.json 0 --json v7/phonemes.json 2>/dev/null | grep -v -i warn >> v7/report.txt
echo "== whole track: every word heard as that word (transcriber + recognizer)" >> v7/report.txt
$H $A ../check_words.py v7/vocal_track.wav song.json ../build_daisy.py v7/phonemes.json 2>/dev/null | grep -v -i warn >> v7/report.txt
echo "== whole track: held notes held" >> v7/report.txt
$H $A ../check_held_notes.py v7/vocal_track.wav song.json 0 2>/dev/null | grep -v -i warn >> v7/report.txt
echo "== whole track: words after held notes" >> v7/report.txt
$H $A ../find_early_words.py v7/vocal_track.wav song.json 0 2>/dev/null | grep -v -i warn >> v7/report.txt
# reference: the raw takes actually used, placed exactly like the parts
RAWS=$(awk '{printf "%s:%s:0.5 ", $2, $4 + 0.5}' v7/parts.txt)
$H $A /home/claude/ueberzieher/assemble_vocal.py 265 v7/raw_track.wav $RAWS > /dev/null
echo "== whole track: breaks between words vs the raw takes" >> v7/report.txt
$H $A ../check_word_gaps.py v7/raw_track.wav v7/vocal_track.wav 0 2>/dev/null | grep -v -i warn >> v7/report.txt
echo done > v7/done
