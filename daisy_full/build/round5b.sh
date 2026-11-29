#!/bin/bash
# after the band: the two verse-2 takes again (the first attempt was OOM-killed)
cd /home/claude/daisy_full/build
while [ ! -f /home/claude/daisy_full/build_fill/band.done ]; do sleep 10; done
for seed in 606 707; do
  ../seeded_soulx.sh $PWD/t2/target_v2b.json $PWD/r5_v2b_$seed $seed > r5_v2b_$seed.log 2>&1
done
echo done > round5b.done
