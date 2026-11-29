#!/bin/bash
# Sing one singer part with SoulX-Singer in score mode (exact pitches from the score) and a fixed seed.
# Usage: seeded_soulx.sh <singer_part.json> <save_dir> <seed>      -> <save_dir>/generated.wav
# The same seed gives an identical take; use a different seed for every new take. Run it through
# pipeline/heavy.sh (5.7 GB of memory, about 6 minutes for a 20 s part on the CPU).
# The voice is the generated crooner prompt in voice/. Exit code = the model's real exit code.
. "$(dirname "$0")/../env.sh"
# refuse a singer part with a syllable that starts with "ng" (English never starts one so)
python3 -c "
import json, sys
m = json.load(open(sys.argv[1]))[0]
sys.exit(1 if [p for p in m['phoneme'].split() if p.startswith('en_NG')] else 0)" "$1" \
  || { echo "refused: $1 has a syllable starting with NG (see pipeline/lint_lyrics.py)"; exit 3; }
TARGET=$(realpath "$1"); OUT=$(realpath -m "$2")
cd $SOULX_REPO || exit 1
export PYTHONPATH=$SOULX_REPO:$PYTHONPATH
$SOULX_PY -c "
import sys, runpy, torch
torch.manual_seed(int(sys.argv[1])); sys.argv = ['cli.inference'] + sys.argv[2:]
runpy.run_module('cli.inference', run_name='__main__')" "$3" --device cpu \
  --model_path pretrained_models/SoulX-Singer/model.pt --config soulxsinger/config/soulxsinger.yaml \
  --prompt_wav_path $PIPE/singer/voice/prompt.wav --prompt_metadata_path $PIPE/singer/voice/prompt.json \
  --target_metadata_path "$TARGET" --phoneset_path soulxsinger/utils/phoneme/phone_set.json \
  --save_dir "$OUT" --control score --pitch_shift 0
rc=$?; echo "exit $rc"; exit $rc
