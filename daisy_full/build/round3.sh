#!/bin/bash
# round 3: distinct seeds; waits for the running ca2 render to finish first
cd /home/claude/daisy_full/build
A=/home/claude/acestep_src/venv/bin/python
while pgrep -f "cli.inference" > /dev/null; do sleep 5; done
$A ../find_stutters.py r2_ca2/generated.wav t2/target_ca.json 134.5 2>/dev/null | grep -v -i warn > r2_ca2.stutters
echo "ca2: $(tail -1 r2_ca2.stutters)" >> round3.summary
for spec in cb2:cb:154.083:202 cb3:cb:239.083:303 ca3:ca:219.5:303; do
  IFS=: read take seg off seed <<< "$spec"
  ../seeded_soulx.sh $PWD/t2/target_$seg.json $PWD/r3_$take $seed > r3_$take.log 2>&1
  $A ../find_stutters.py r3_$take/generated.wav t2/target_$seg.json $off 2>/dev/null | grep -v -i warn > r3_$take.stutters
  echo "$take: $(tail -1 r3_$take.stutters)" >> round3.summary
done
echo done > round3.done
