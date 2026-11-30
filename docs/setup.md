# Setup

Once per fresh workspace. Everything runs on the CPU; the workspace this was built on has 8 GB of RAM.
The install paths below are the defaults in [`pipeline/env.sh`](../pipeline/env.sh); install elsewhere and
set the variables there (or in the environment) instead.

| Variable in `env.sh` | Default | What |
|---|---|---|
| `PY` | `/home/claude/acestep_src/venv/bin/python` | Python for the checks, timing, band and mix (ACE-Step's venv) |
| `OMR_PY` | `/home/claude/omr_venv/bin/python` | Python for homr and the song builders |
| `ACESTEP_REPO` | `/home/claude/acestep_src/repo` | ACE-Step 1.5 checkout |
| `SOULX_REPO`, `SOULX_PY` | `/home/claude/soulx_src/repo`, `.../soulx_src/venv/bin/python` | SoulX-Singer checkout and its venv |

## Where every model comes from

| Model | Size | Source | How it gets there |
|---|---|---|---|
| SoulX-Singer (`model.pt`, `config.yaml`) | 2.8 GB | https://huggingface.co/Soul-AILab/SoulX-Singer | by hand, once: `cd $SOULX_REPO && $(dirname $SOULX_PY)/hf download Soul-AILab/SoulX-Singer --local-dir pretrained_models/SoulX-Singer` |
| ACE-Step 1.5: `acestep-v15-turbo`, `vae`, `Qwen3-Embedding-0.6B` (and `acestep-5Hz-lm-1.7B`) | 4.5 + 0.3 + 1.2 (+ 3.5) GB | https://huggingface.co/ACE-Step/Ace-Step1.5 | automatically on the first band run, into `$ACESTEP_REPO/checkpoints/` |
| faster-whisper `small.en` | 0.5 GB | https://huggingface.co/Systran/faster-whisper-small.en | automatically on first use, into `~/.cache/huggingface/hub/` |
| wav2vec2 phoneme model `facebook/wav2vec2-lv-60-espeak-cv-ft` | 1.2 GB | https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft | automatically on first use, into `~/.cache/huggingface/hub/` |
| homr's recognition models (ONNX) | 0.15 GB | https://github.com/liebharc/homr/releases (`onnx_checkpoints`) | `homr --init`, into homr's package folder in `$OMR_PY`'s venv |
| Demucs `htdemucs` (only to make a new voice prompt) | 0.08 GB | https://dl.fbaipublicfiles.com/demucs/ (Demucs's own source) | automatically on first use |
| MediaPipe face landmarker (video checks: is he talking?) | 3.7 MB | https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task | by hand: `curl` it to `/home/claude/models/` (`FACE_MODEL` in `env.sh`); `pip install mediapipe` into `$PY`'s venv |
| CMU Pronouncing Dictionary | 3.5 MB | https://github.com/cmusphinx/cmudict, packaged as `cmudict` on PyPI | with `pip install cmudict` |
| The voice prompt (ElevenLabs a cappella) | 0.5 MB | generated once through GlobalGPT | in this repository: `pipeline/singer/voice/` |

The code of SoulX-Singer and ACE-Step comes from their GitHub repositories at fixed commits (below). Everything
that downloads automatically needs network access to huggingface.co the first time.

## Swap

The singer needs 5.7 GB; with swap off, a render or the band can be killed for lack of memory. The workspace
can come back with swap off; `pipeline/heavy.sh` then turns the swap file (`SWAPFILE` in `env.sh`) on by itself
before the next heavy job. To create it the first time:
```bash
swapon --show || true                                    # nothing listed = swap is off
swapon /home/claude/swapfile 2>/dev/null || {            # create it if it doesn't exist (6 GB of disk)
  fallocate -l 6G /home/claude/swapfile && chmod 600 /home/claude/swapfile &&
  mkswap /home/claude/swapfile && swapon /home/claude/swapfile; }
```

## The repository

```bash
git clone https://github.com/depuschm/song-cover-lab /home/claude/song-cover-lab    # private: needs access
```
The scripts find each other relative to the repository, so it can live anywhere.

## ACE-Step 1.5 (band; its venv also runs every check)

```bash
git clone https://github.com/ace-step/ACE-Step-1.5 /home/claude/acestep_src/repo
git -C /home/claude/acestep_src/repo checkout ca1e85f
python3.12 -m venv /home/claude/acestep_src/venv     # then install the repo's requirements into it
```
Apply [`patches/acestep_cpu_bf16.md`](../patches/acestep_cpu_bf16.md) (CPU in bfloat16). The weights download
on the first run (table above).

Into the same venv, for the checks: `faster-whisper`, `transformers`, `praat-parselmouth`, `librosa`,
`soundfile`, `demucs`, `cmudict` (their models download on first use, table above). The checks read the CMU dictionary file from this venv
(`lib/python3.12/site-packages/cmudict/data/cmudict.dict`).

## SoulX-Singer (singer)

```bash
git clone https://github.com/Soul-AILab/SoulX-Singer /home/claude/soulx_src/repo
git -C /home/claude/soulx_src/repo checkout 81aeb3a
python3.12 -m venv /home/claude/soulx_src/venv       # then install the repo's requirements into it
```
Download the weights into `pretrained_models/SoulX-Singer/` (table above) and apply
[`patches/soulx_load_wav.md`](../patches/soulx_load_wav.md).

## Score reading (homr)

```bash
python3.12 -m venv /home/claude/omr_venv
/home/claude/omr_venv/bin/pip install homr==0.7.1 onnxruntime music21 cmudict scipy numpy pillow
/home/claude/omr_venv/bin/homr --init                # downloads homr's models
```
Also needed: `pdftoppm` (poppler-utils) and `ffmpeg` from the system.

## Check that it works

```bash
cd /home/claude/song-cover-lab
V=songs/daisy-bell/variants/v13-crooner; export REBUILD_FROZEN=1   # rebuilding the frozen variant must change nothing
pipeline/mix.sh $V test && rm $V/mix/daisy_bell_test_*.mp3                              # seconds
pipeline/rebuild_vocal.sh $V; git status --short $V                                     # about 10 minutes; PASS, no change
```
The rebuild must give a `vocal/vocal_track.wav` identical to the committed one (`git status` shows no change).
