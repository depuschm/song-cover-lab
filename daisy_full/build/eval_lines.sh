#!/bin/bash
# Place each line take into its part and run every check on that line.
cd /home/claude/daisy_full/build
H=/home/claude/daisy_full/heavy.sh
A=/home/claude/acestep_src/venv/bin/python
# name part target offset rest_before rest_after shift window_from window_to key-words
while read name part tj off ra rb shift w0 w1 keys; do
  for take in r*_${name}_[0-9]*/generated.wav; do
    d=$(dirname $take); out=$d/placed.wav
    $H $A ../place_line.py $part $take $tj $ra $rb $shift $out > /dev/null 2>&1 || { echo "=== $d: could not place"; continue; }
    echo "=== $d"
    $H $A /home/claude/daisy_full/tools/pitch_detail.py $out $tj $off 2>/dev/null | grep -v -i warn | awk -v a=$w0 -v b=$w1 '{split($2,t,":"); s=t[1]*60+t[2]; if (s>=a && s<b) print}'
    $H $A ../find_stutters.py $out $tj $off 2>/dev/null | grep -v -i warn | grep "stutter " | awk -v a=$w0 -v b=$w1 '{split($2,t,":"); s=t[1]*60+t[2]; if (s>=a && s<b) print}'
    $H $A ../find_early_words.py $out song.json $off 2>/dev/null | grep -v -i warn | grep EARLY | awk -v a=$w0 -v b=$w1 '{split($3,t,":"); s=t[1]*60+t[2]; if (s>=a && s<b) print}'
    $H $A ../check_consonants.py $out song.json $off $w0 $w1 --strong=-20 --weak=-29 2>/dev/null | grep -v -i warn | grep MISSING
    $H $A ../check_held_notes.py $out song.json $off $w0 $w1 2>/dev/null | grep -v -i warn | grep CLIPPED
    $H $A ../check_phonemes.py $out song.json $off $w0 $w1 --strong=-20 --weak=-29 --json $d/ph.json 2>/dev/null | grep -v -i warn | grep SOUND
    python3 -c "
import json, sys
keys = '$keys'.split(',')
xs = [x for x in json.load(open('$d/ph.json')) if x['syl'].lower() in keys]
print('   sounds:', ', '.join(f\"{x['syl']} {x['ipa']} {x['presence']:.2f}\" for x in xs))"
    $H $A /home/claude/daisy_full/tools/words.py $out 2>&1 | grep -v -i warn | awk -v a=$(python3 -c "print($w0-$off-0.6)") -v b=$(python3 -c "print($w1-$off)") '{split($1,t,":"); s=t[1]*60+t[2]; if (s>=a && s<b) print "   heard: " $0}'
  done
done <<EOT
v2a_pedling r2_v2a/generated.wav t2/target_v2a.json 94.5 1 2 7.502 104.9 109.6 ped,ling,road
v2b_roads r6_v2b_707/generated.wav t3/target_v2b.json 114.5 start 0 0 114.9 119.6 roads,dark,when
v3a_woe sx_v3a/generated.wav target_v3a.json 179.5 start 0 0 179.9 184.6 wheel,or,woe
EOT
