#!/bin/bash
# v6: raw take -> repair sustained-note breaks -> move whole phrases onto the beat + enforce rests
# (no stretching) -> per-part checks. Every heavy step through heavy.sh.
cd /home/claude/daisy_full/build
H=/home/claude/daisy_full/heavy.sh
A=/home/claude/acestep_src/venv/bin/python
mkdir -p v6
cat > v6/parts.txt <<EOT
v1a r2_v1a/generated.wav t2/target_v1a.json 9.5
v1b r2_v1b/generated.wav t2/target_v1b.json 29.5
ca1 sx_ca/generated.wav target_ca.json 49.5
cb1 r2_cb1/generated.wav t2/target_cb.json 69.083
v2a r2_v2a/generated.wav t2/target_v2a.json 94.5
v2b r6_v2b_707/generated.wav t3/target_v2b.json 114.5
ca2 r2_ca2/generated.wav t2/target_ca.json 134.5
cb2 r4_cb_505/generated.wav t2/target_cb.json 154.083
v3a sx_v3a/generated.wav target_v3a.json 179.5
v3b r2_v3b/generated.wav t2/target_v3b.json 199.5
ca3 r3_ca3/generated.wav t2/target_ca.json 219.5
cb3 r4_cb_505/generated.wav t2/target_cb.json 239.083
EOT
: > v6/report.txt
while read p raw tj off; do
  $H $A ../repair_stutter.py $raw $tj v6/${p}_rep.wav > v6/${p}_rep.log 2>&1
  $H $A ../phrase_shift.py v6/${p}_rep.wav $tj v6/$p.wav 2>/dev/null | grep -v -i warn | sed "s/^/$p: /" >> v6/report.txt
  grep -h "repaired" v6/${p}_rep.log | sed "s/^/   $p: /" >> v6/report.txt
  $H $A ../check_word_gaps.py $raw v6/$p.wav $off 2>/dev/null | grep -v -i warn >> v6/report.txt
  $H $A ../check_pauses.py v6/$p.wav song.json $off 2>/dev/null | grep -v -i warn >> v6/report.txt
  $H $A ../timing_wide.py v6/$p.wav $tj $off 2>/dev/null | grep -v -i warn | tail -1 >> v6/report.txt
  $H $A ../find_stutters.py v6/$p.wav $tj $off 2>/dev/null | grep -v -i warn >> v6/report.txt
  $H $A ../measure_timing.py v6/$p.wav $tj 2>/dev/null | grep -v -i warn | sed "s/.*; pitch/   $p pitch/" >> v6/report.txt
done < v6/parts.txt
echo done > v6/parts.done
