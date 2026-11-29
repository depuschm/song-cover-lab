#!/bin/bash
# Rebuild every vocal part from its raw take: repair sustained-note breaks -> align vowels to the beat
# (or shift the part if aligning would cost pitch) -> check. No entry splices any more.
# Every memory-heavy step runs through heavy.sh (one at a time, re-run if killed).
# Usage: rebuild_parts.sh <v2b_take.wav>
cd /home/claude/daisy_full/build
H=/home/claude/daisy_full/heavy.sh
A=/home/claude/acestep_src/venv/bin/python
V2B=${1:-r2_v2b/generated.wav}
V2BT=${2:-t2/target_v2b.json}
mkdir -p v4
# part  raw take  target  song offset of the file
cat > v4/parts.txt <<EOT
v1a r2_v1a/generated.wav t2/target_v1a.json 9.5
v1b r2_v1b/generated.wav t2/target_v1b.json 29.5
ca1 sx_ca/generated.wav target_ca.json 49.5
cb1 r2_cb1/generated.wav t2/target_cb.json 69.083
v2a r2_v2a/generated.wav t2/target_v2a.json 94.5
v2b $V2B $V2BT 114.5
ca2 r2_ca2/generated.wav t2/target_ca.json 134.5
cb2 r4_cb_505/generated.wav t2/target_cb.json 154.083
v3a sx_v3a/generated.wav target_v3a.json 179.5
v3b r2_v3b/generated.wav t2/target_v3b.json 199.5
ca3 r3_ca3/generated.wav t2/target_ca.json 219.5
cb3 r4_cb_505/generated.wav t2/target_cb.json 239.083
EOT
: > v4/report.txt
while read p raw tj off; do
  $H $A ../repair_stutter.py $raw $tj v4/${p}_rep.wav > v4/${p}_rep.log 2>&1
  $H $A ../align_vowels.py v4/${p}_rep.wav $tj v4/${p}_ali.wav > v4/${p}_ali.log 2>&1
  $H $A ../choose_alignment.py v4/${p}_rep.wav v4/${p}_ali.wav $tj v4/$p.wav 2>/dev/null | grep -v -i warn >> v4/report.txt
  grep -h "repaired" v4/${p}_rep.log | sed "s/^/   $p: /" >> v4/report.txt
  $H $A ../timing_wide.py v4/$p.wav $tj $off 2>/dev/null | grep -v -i warn >> v4/report.txt
  $H $A ../find_stutters.py v4/$p.wav $tj $off 2>/dev/null | grep -v -i warn >> v4/report.txt
done < v4/parts.txt
echo done > v4/parts.done
