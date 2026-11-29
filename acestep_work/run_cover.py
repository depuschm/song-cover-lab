"""Run an ACE-Step 1.5 cover on CPU: melody guide + lyrics -> vintage crooner song.

Usage: python run_cover.py <repo_dir> <src_audio> <out_dir> <cover_strength> [seed]
"""
import os
import sys
import time

os.environ.setdefault("ACESTEP_CPU_BF16", "1")

repo, src, out_dir, strength = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
task = os.environ.get("ACESTEP_TASK", "cover")
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 42
sys.path.insert(0, repo)

import torch  # noqa: E402

torch.set_num_threads(os.cpu_count() or 2)

from acestep.handler import AceStepHandler  # noqa: E402
from acestep.llm_inference import LLMHandler  # noqa: E402
from acestep.inference import GenerationParams, GenerationConfig, generate_music  # noqa: E402

t0 = time.time()
dit = AceStepHandler()
status, ok = dit.initialize_service(project_root=repo, config_path="acestep-v15-turbo", device="cpu")
print("init:", ok, status, f"{time.time() - t0:.0f}s", flush=True)
if not ok:
    sys.exit(1)
print("dtype:", dit.dtype, flush=True)

params = GenerationParams(
    task_type=task,
    src_audio=src,
    caption=(
        "1920s vintage vaudeville jazz waltz in 3/4, warm expressive male crooner lead vocal "
        "singing the melody, ragtime piano, banjo, upright bass, soft brushed drums, "
        "old gramophone recording with light vinyl crackle"
    ),
    lyrics=(
        "[chorus]\n"
        "Daisy, Daisy, give me your answer, do\n"
        "I'm half crazy, all for the love of you"
    ),
    vocal_language="en",
    bpm=144,
    keyscale="D major",
    timesignature="3",
    audio_cover_strength=strength,
    thinking=False,
    seed=seed,
)
config = GenerationConfig(batch_size=1, use_random_seed=False, seeds=[seed], audio_format="wav")

t1 = time.time()
result = generate_music(dit, LLMHandler(), params, config, save_dir=out_dir)
print("generate:", f"{time.time() - t1:.0f}s", flush=True)
if result.success:
    for a in result.audios:
        print("OUTPUT", a["path"], flush=True)
else:
    print("ERROR", result.error, flush=True)
    sys.exit(1)
