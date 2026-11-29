#!/bin/bash
# Usage: seeded_soulx.sh <target.json> <save_dir> <seed>   SoulX score mode with a fixed random seed
# refuse a singer part with a syllable that starts with "ng" (English never starts one so)
python3 -c "
import json, sys
m = json.load(open(sys.argv[1]))[0]
sys.exit(1 if [p for p in m['phoneme'].split() if p.startswith('en_NG')] else 0)" "$1" \
  || { echo "refused: $1 has a syllable starting with NG (see lint_lyrics.py)"; exit 3; }
cd /home/claude/soulx_src/repo || exit 1
export PYTHONPATH=/home/claude/soulx_src/repo:$PYTHONPATH
/home/claude/soulx_src/venv/bin/python -c "
import sys, runpy, torch
torch.manual_seed(int(sys.argv[1])); sys.argv = ['cli.inference'] + sys.argv[2:]
runpy.run_module('cli.inference', run_name='__main__')" "$3" --device cpu \
  --model_path pretrained_models/SoulX-Singer/model.pt --config soulxsinger/config/soulxsinger.yaml \
  --prompt_wav_path /home/claude/soulx_work/prompt.wav --prompt_metadata_path /home/claude/soulx_work/prompt.json \
  --target_metadata_path "$1" --phoneset_path soulxsinger/utils/phoneme/phone_set.json \
  --save_dir "$2" --control score --pitch_shift 0
rc=$?; echo "exit $rc"; exit $rc
