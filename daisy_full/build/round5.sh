#!/bin/bash
cd /home/claude/daisy_full/build
A=/home/claude/acestep_src/venv/bin/python
for seed in 606 707; do
  ../seeded_soulx.sh $PWD/t2/target_v2b.json $PWD/r5_v2b_$seed $seed > r5_v2b_$seed.log 2>&1
done
echo done > round5.done
