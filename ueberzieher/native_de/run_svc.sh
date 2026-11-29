#!/bin/bash
# Usage: run_svc.sh <target.wav> <target_f0.npy> <save_dir>   (exact F0 given: no auto_shift)
cd /home/claude/soulx_src/repo || exit 1
export PYTHONPATH=/home/claude/soulx_src/repo:$PYTHONPATH
/home/claude/soulx_src/venv/bin/python -m cli.inference_svc --device cpu \
  --model_path pretrained_models/SoulX-Singer/model-svc.pt --config soulxsinger/config/soulxsinger.yaml \
  --prompt_wav_path /home/claude/soulx_work/prompt.wav --prompt_f0_path /home/claude/ueberzieher/native_de/prompt_f0.npy \
  --target_wav_path "$1" --target_f0_path "$2" --save_dir "$3" --pitch_shift 0
echo "exit $?"
