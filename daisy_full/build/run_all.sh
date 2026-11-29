#!/bin/bash
# band first (one model at a time), then the 8 SoulX segments
cd /home/claude/daisy_full/build
A=/home/claude/acestep_src/venv/bin/python
mkdir -p band
BAND_BPM=144 BAND_KEY="D major" BAND_TS=3 $A /home/claude/acestep_work/run_band.py /home/claude/acestep_src/repo $PWD/band_block_guide.wav $PWD/band 0.5 7 > band.log 2>&1
cp band/*.wav band_block.wav 2>/dev/null
for s in ca cb v1a v1b v2a v2b v3a v3b; do
  /home/claude/ueberzieher/run_soulx.sh $PWD/target_$s.json $PWD/sx_$s > sx_$s.log 2>&1
done
echo done > all.done
