"""ACE-Step 1.5 (turbo, CPU) for the Daisy Bell model study: the study's words and style, with vocals.

Usage: python gen_acestep.py <repo_dir> <out_dir> <task> [src_audio] [cover_strength]
  task text2music: ACE-Step writes the whole song itself from the words and the style (82 s)
  task cover:      ACE-Step re-performs <src_audio> (our v13 excerpt) with the words, keeping its structure
Reads the words and the style from inputs.json next to this script; writes one WAV into <out_dir>.
Seed 7, 144 bpm, D major, 3/4.
"""
import json
import os
import sys
import time

os.environ.setdefault("ACESTEP_CPU_BF16", "1")
repo, out_dir, task = sys.argv[1], sys.argv[2], sys.argv[3]
src = sys.argv[4] if len(sys.argv) > 4 else None
strength = float(sys.argv[5]) if len(sys.argv) > 5 else 0.6
inp = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "inputs.json")))
sys.path.insert(0, repo)
import torch  # noqa: E402

torch.set_num_threads(os.cpu_count() or 2)
from acestep.handler import AceStepHandler  # noqa: E402
from acestep.llm_inference import LLMHandler  # noqa: E402
from acestep.inference import GenerationParams, GenerationConfig, generate_music  # noqa: E402

t0 = time.time()
dit = AceStepHandler()
status, ok = dit.initialize_service(project_root=repo, config_path="acestep-v15-turbo", device="cpu")
print("init:", ok, f"{time.time() - t0:.0f}s", flush=True)
if not ok:
    sys.exit(1)
kw = dict(task_type=task, caption=inp["style"] + ", vocals in English", lyrics=inp["lyrics"],
          instrumental=False, vocal_language="en", bpm=144, keyscale="D major", timesignature="3",
          thinking=False, seed=7)
if task == "text2music":
    kw["duration"] = 82.0
else:
    kw["src_audio"] = src
    kw["audio_cover_strength"] = strength
params = GenerationParams(**kw)
config = GenerationConfig(batch_size=1, use_random_seed=False, seeds=[7], audio_format="wav")
t1 = time.time()
result = generate_music(dit, LLMHandler(), params, config, save_dir=out_dir)
print("generate:", f"{time.time() - t1:.0f}s", flush=True)
if not result.success:
    print("ERROR", result.error, flush=True)
    sys.exit(1)
for a in result.audios:
    print("OUTPUT", a["path"], flush=True)
