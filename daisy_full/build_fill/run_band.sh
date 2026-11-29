#!/bin/bash
cd /home/claude/daisy_full/build_fill
while [ ! -f /home/claude/daisy_full/build/round5.done ]; do sleep 10; done
A=/home/claude/acestep_src/venv/bin/python
mkdir -p band
BAND_BPM=144 BAND_KEY="D major" BAND_TS=3 $A /home/claude/acestep_work/run_band.py /home/claude/acestep_src/repo $PWD/band_block_guide.wav $PWD/band 0.5 7 > band.log 2>&1
cp band/*.wav band_block.wav 2>/dev/null
echo done > band.done
