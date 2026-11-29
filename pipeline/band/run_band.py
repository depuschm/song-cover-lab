"""ACE-Step 1.5 on CPU: chords-only guide -> instrumental 1920s waltz band (no vocals).

Usage: python run_band.py <repo_dir> <guide.wav> <out_dir> <cover_strength> [seed]
Task from ACESTEP_TASK (default cover-nofsq: keeps the guide's exact harmony and timing).
"""
import os
import sys
import time

os.environ.setdefault("ACESTEP_CPU_BF16", "1")
repo, src, out_dir, strength = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 7
task = os.environ.get("ACESTEP_TASK", "cover-nofsq")
sys.path.insert(0, repo)

import torch  # noqa: E402

torch.set_num_threads(os.cpu_count() or 2)
from acestep.handler import AceStepHandler  # noqa: E402
from acestep.llm_inference import LLMHandler  # noqa: E402
from acestep.inference import GenerationParams, GenerationConfig, generate_music  # noqa: E402

t0 = time.time()
dit = AceStepHandler()
status, ok = dit.initialize_service(project_root=repo, config_path="acestep-v15-turbo", device="cpu")
print("init:", ok, f"{time.time() - t0:.0f}s", dit.dtype, flush=True)
if not ok:
    sys.exit(1)

params = GenerationParams(
    task_type=task,
    src_audio=src,
    caption=os.environ.get("BAND_CAPTION") or (
        "instrumental 1920s vintage vaudeville jazz waltz in 3/4, accompaniment for a crooner: "
        "ragtime piano oom-pah-pah, banjo strums, upright bass on beat one, soft brushed drums, "
        "gentle clarinet fills, warm acoustic small band, no vocals"
    ),
    lyrics="[instrumental]",
    instrumental=True,
    vocal_language="unknown",
    bpm=int(os.environ.get("BAND_BPM", "144")),
    keyscale=os.environ.get("BAND_KEY", "D major"),
    timesignature=os.environ.get("BAND_TS", "3"),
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
