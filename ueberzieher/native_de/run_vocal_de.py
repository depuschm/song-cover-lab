"""ACE-Step 1.5 on CPU: melody guide + German lyrics -> a German-sung take (native pronunciation).
Its voice is not kept: SoulX voice conversion re-sings it later in the target voice, at score pitch.

Usage: python run_vocal_de.py <repo_dir> <guide.wav> <out_dir> <cover_strength> [seed]
Task from ACESTEP_TASK (default cover-nofsq: follows the guide's pitch and timing closely).
"""
import os
import sys
import time

os.environ.setdefault("ACESTEP_CPU_BF16", "1")
repo, src, out_dir, strength = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 11
task = os.environ.get("ACESTEP_TASK", "cover-nofsq")
sys.path.insert(0, repo)

import torch  # noqa: E402

torch.set_num_threads(os.cpu_count() or 2)
from acestep.handler import AceStepHandler  # noqa: E402
from acestep.llm_inference import LLMHandler  # noqa: E402
from acestep.inference import GenerationParams, GenerationConfig, generate_music  # noqa: E402

LYRICS_FULL = """[intro]

[verse]
Kennen Sie denn die Geschichte von dem Überzieher schon,
den sich kaufte der Herr Fichte bei der Firma Stern und Sohn?
Dieser Paletot war'n Prachtstück, und der Preis war gar nicht stark:
neunundvierzig Mark und achtzig, nicht mal ganze fünfzig Mark.
Der Herr Stern sprach: "Sein Sie froh, 's ist mein schönster Paletot.

[chorus]
Geb'n Sie acht auf die Pracht, 's wird gestohl'n bei Tag und Nacht.
Sind Sie mal im Lokal, häng'n Sie'n vor sich auf im Saal.
Schau'n Sie'n dann immer an, bleibt der Überzieher dran;
seh'n Sie weg von dem Fleck, ist der Überzieher weg."

[outro]
"""
PART = os.environ.get("VOCAL_PART", "full")       # full | verse | chorus
if PART == "full":
    LYRICS = LYRICS_FULL
else:
    blocks = {b.split("]")[0]: "[" + b.strip() for b in LYRICS_FULL.split("[") if b.strip()}
    LYRICS = blocks[PART] + "\n"
print("lyrics:", LYRICS.replace("\n", " | "), flush=True)

t0 = time.time()
dit = AceStepHandler()
status, ok = dit.initialize_service(project_root=repo, config_path="acestep-v15-turbo", device="cpu")
print("init:", ok, f"{time.time() - t0:.0f}s", dit.dtype, flush=True)
if not ok:
    sys.exit(1)
params = GenerationParams(
    task_type=task,
    src_audio=src,
    caption=os.environ.get("VOCAL_CAPTION") or (
        "1920s Berlin cabaret couplet, solo male baritone singer, clear crisp German diction, "
        "fast humorous patter singing, lead vocal on the melody, light piano accompaniment"
    ),
    lyrics=LYRICS,
    vocal_language="de",
    bpm=108,
    keyscale="Bb major",
    timesignature="4",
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
