#!/bin/bash
cd /home/claude/daisy_full/build
A=/home/claude/acestep_src/venv/bin/python
for seed in 404 505; do
  ../seeded_soulx.sh $PWD/t2/target_cb.json $PWD/r4_cb_$seed $seed > r4_cb_$seed.log 2>&1
  $A ../find_stutters.py r4_cb_$seed/generated.wav t2/target_cb.json 154.083 2>/dev/null | grep -v -i warn > r4_cb_$seed.stutters
done
echo done > round4.done
