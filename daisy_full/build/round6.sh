#!/bin/bash
cd /home/claude/daisy_full/build
H=/home/claude/daisy_full/heavy.sh
for seed in 606 707; do
  $H ../seeded_soulx.sh $PWD/t3/target_v2b.json $PWD/r6_v2b_$seed $seed > r6_v2b_$seed.log 2>&1
  echo "seed $seed: exit $?" >> round6.status
done
echo done > round6.done
