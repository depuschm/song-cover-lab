#!/bin/bash
# round 2: new takes (stressed long vowels, fixed seeds), each checked for stutters right after rendering
cd /home/claude/daisy_full/build
A=/home/claude/acestep_src/venv/bin/python
for spec in v1a:v1a:9.5 v1b:v1b:29.5 v2a:v2a:94.5 v2b:v2b:114.5 v3b:v3b:199.5 cb1:cb:69.083 cb2:cb:154.083 cb3:cb:239.083 ca2:ca:134.5 ca3:ca:219.5; do
  take=${spec%%:*}; rest=${spec#*:}; seg=${rest%%:*}; off=${rest##*:}
  ../seeded_soulx.sh $PWD/t2/target_$seg.json $PWD/r2_$take 101 > r2_$take.log 2>&1
  $A ../find_stutters.py r2_$take/generated.wav t2/target_$seg.json $off 2>/dev/null | grep -v -i warn > r2_$take.stutters
  echo "$take: $(tail -1 r2_$take.stutters)" >> round2.summary
done
echo done > round2.done
