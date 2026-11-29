#!/bin/bash
# Usage: run_soulx.sh <target.json> <save_dir>   (score mode, exact pitches: no auto_shift)
cd /home/claude/soulx_src/repo || exit 1
export PYTHONPATH=/home/claude/soulx_src/repo:$PYTHONPATH
/home/claude/soulx_src/venv/bin/python -m cli.inference --device cpu \
  --model_path pretrained_models/SoulX-Singer/model.pt --config soulxsinger/config/soulxsinger.yaml \
  --prompt_wav_path /home/claude/soulx_work/prompt.wav --prompt_metadata_path /home/claude/soulx_work/prompt.json \
  --target_metadata_path "$1" --phoneset_path soulxsinger/utils/phoneme/phone_set.json \
  --save_dir "$2" --control score --pitch_shift 0
echo "exit $?"
