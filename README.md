# song-cover-lab

Covers of public-domain songs with their real melody, taken from the printed score: a generated
singer (SoulX-Singer) and band (ACE-Step 1.5), timed and checked note by note, word by word. Plus the
experiments that led there.

**Current best version**
- **Daisy Bell v11** (Harry Dacre, 1892; the whole song, 3 verses + 3 choruses, 4:25):
  `daisy_full/build/daisy_full_song_v11_{vintage,clean}.mp3`

**Earlier work** stays in the history: Der Überzieher (Otto Reutter; English and German versions,
with its own builder and kit notes) is in every commit up to the tag `archive-2026-11-29`
(`git checkout archive-2026-11-29 -- ueberzieher docs/ueberzieher-pipeline.md` brings it back), and
the release `archive-2026-11-29` holds the earlier Daisy Bell versions v1–v10 and the experiment recordings.

**The rules behind every step** (finding the melody, singer, band, timing, every check and its
limits, dead ends): `docs/rules.md`, a copy of the live rules document
(https://claude.ai/artifact/PXzBpXbcVLhgRArPp6qwL5); when a rule changes, both are updated.
More background: `docs/singing-video-docs.md`.

## Use it

The scripts use absolute paths under `/home/claude` (the cloud workspace). Clone the repository and
link its folders there:

```bash
git clone https://github.com/depuschm/song-cover-lab /home/claude/song-cover-lab
bash /home/claude/song-cover-lab/setup_links.sh     # /home/claude/daisy_full -> repo/daisy_full, etc.
```
`setup_links.sh` never replaces a real folder; move an existing one away first. Every change then
happens in the repository.

## Layout

| Folder | What |
|---|---|
| `daisy_full/` | Daisy Bell: builder, singer and timing tools, all checks, the score, singer parts, the takes v11 uses, final vocal, band, mixes |
| `acestep_work/` | Band generation (`run_band.py`), guide synth, vocal/backing split, the mix (`mix_song.py`) |
| `soulx_work/` | The crooner voice prompt (generated, ElevenLabs via GlobalGPT) and how it was made |
| `patches/` | Two one-place fixes so ACE-Step and SoulX-Singer run on CPU |
| `docs/` | The rules (`rules.md`) and pipeline notes |

### Daisy Bell (`daisy_full/`)

| Path | What |
|---|---|
| `score/dl/daisy.pdf`, `score/p-3..p-5.musicxml` | The original T. B. Harms edition (Internet Archive `daisybell00harr`) and homr's reading of it |
| `build_daisy.py` | Score + lyrics → `song.json`, the singer parts, the chords-only band guide; runs the lyrics check first |
| `lint_lyrics.py` | Lyrics check: syllable splits English never makes ("lo-nging"), dictionary picks that are the wrong word ("led" for "lead") |
| `seeded_soulx.sh`, `heavy.sh` | Render a singer part with a fixed seed; the lock that runs one heavy job at a time and re-runs one killed for memory |
| `assemble_vocal.py` | Place the parts on the song timeline |
| `line_target.py`, `place_line.py` | Re-render one line (always with its surrounding notes) and put it into its part |
| `comp_takes.py` | Join two takes inside a rest |
| `phrase_shift2.py`, `fix_early_word.py`, `enforce_rests.py` | Timing: whole phrases onto the beat, early words moved without cutting, every rest silent |
| `fix_note_pitch.py` | Last resort: correct one sung note's pitch |
| `rebuild_v7.sh` | The whole vocal chain from `build/v7/parts.txt`, then every whole-song check into `build/v7/report.txt` |
| `check_*.py`, `find_*.py`, `verify_*.py`, … | The checks: pauses, word starts, hissing consonants, every sound (speech-sound model + second measure), every word (transcriber + model), held notes, early words, breaks, pitch, stutters, timing, gaps, glitches |
| `assemble_band.py`, `band_room.py`, `local_room.py` | Band from one generated block, room reverb, longer tails |
| `tools/` | Tracing helpers (level, pitch, resonances; transcript) |
| `build/` | `song.json`, singer parts (`target_*.json`, `t2`–`t5/`), `v7/parts.txt` (which take each part uses), the used takes, `v7/vocal_track.wav` + `report.txt`, final MP3s |
| `build_fill/` | The band block and the finished band |

## Remix Daisy Bell (seconds, no model)

```bash
A=/home/claude/acestep_src/venv/bin/python
cd /home/claude/daisy_full/build
$A /home/claude/acestep_work/mix_song.py v7/vocal_track.wav 0 ../build_fill/band_room_final.wav 0 daisy_full_song_v11
for v in clean vintage; do ffmpeg -y -i daisy_full_song_v11_$v.wav -b:a 192k daisy_full_song_v11_$v.mp3; done
```

## Rebuild the vocal with every check (about 10 minutes)

```bash
cd /home/claude/daisy_full/build && bash ../rebuild_v7.sh && cat v7/report.txt
```
The report must show 0 missing / flagged / clipped / lost in every section before a version is delivered.

## Experiments: new takes and lines

- Every render goes into its own folder (`build/r<N>_<part>_<seed>/`), a different seed per take.
  Render through `heavy.sh` only.
- A whole part (about 6 min a take): `../heavy.sh ../seeded_soulx.sh $PWD/<target> $PWD/r<N>_<part>_<seed> <seed>`.
- One line (2–3 min a take): `python ../line_target.py <target> <rest before|start> <rest after|end> t5/line_x.json`,
  render it, then `python ../place_line.py …` (see the script's header) and check that line.
- Judge every take line by line; join the best lines in the rests (`comp_takes.py`).
- Put the chosen files in `build/v7/parts.txt`, run `rebuild_v7.sh`, read the report.
- **Git:** trial takes are ignored (`.gitignore`: `build/r*/`, `build/sx_*/`). Commit only the takes a
  build uses, explicitly: `git add -f build/r23_v2a_x/placed.wav`. That keeps the repository small
  without Git LFS.

## Build Daisy Bell from scratch

```bash
cd /home/claude/daisy_full
/home/claude/omr_venv/bin/python build_daisy.py score build 144 -17 -5
FILL_STOPS=1 /home/claude/omr_venv/bin/python build_daisy.py score build_fill 144 -17 -5
cd build_fill && bash run_band.sh          # ACE-Step band block, ~9 min (remove its wait line first)
A=/home/claude/acestep_src/venv/bin/python
$A ../assemble_band.py band_block.wav song.json band_full.wav
$A ../band_room.py band_full.wav band_room_1.5.wav 1.5 0.4
$A ../local_room.py band_room_1.5.wav band_room_final.wav 7.4-10.05 92.4-95.05 177.4-180.05 262.4-266.5
```
Then render each part (several seeds), fill `build/v7/parts.txt` and run `rebuild_v7.sh`.
Key numbers: 144 bpm in 3/4, vocal −17 semitones (G → D), band −5; 212 bars, 265 s; 0.5 s lead-in per part.

## Setup (once per fresh workspace; CPU only, 8 GB RAM)

- **Swap:** `fallocate -l 6G /home/claude/swapfile && chmod 600 /home/claude/swapfile && mkswap /home/claude/swapfile && swapon /home/claude/swapfile`.
- **ACE-Step 1.5** (turbo) at `/home/claude/acestep_src/repo`, commit `ca1e85f`, venv `/home/claude/acestep_src/venv` (also demucs, faster-whisper, librosa). Apply `patches/acestep_cpu_bf16.md`.
- **SoulX-Singer** at `/home/claude/soulx_src/repo`, commit `81aeb3a`, venv `/home/claude/soulx_src/venv`, `model.pt` from `huggingface.co/Soul-AILab/SoulX-Singer`. Apply `patches/soulx_load_wav.md`.
- **OMR:** `python3.12 -m venv /home/claude/omr_venv && /home/claude/omr_venv/bin/pip install homr==0.7.1 onnxruntime music21 cmudict scipy numpy pillow`, then `homr --init`; needs `pdftoppm`.
- **Checks:** `pip install praat-parselmouth` in the ACE-Step venv; the speech-sound model
  `facebook/wav2vec2-lv-60-espeak-cv-ft` (1.26 GB, Hugging Face cache); faster-whisper `small.en`.
- **Memory:** the singer needs 5.7 GB; run every Python step through `heavy.sh` while it renders.

## Rights

Daisy Bell (Dacre died 1926) is public domain, melody and words; the score served only as the
source of the notes. The voice is generated, not a real singer.
This repository is private.
