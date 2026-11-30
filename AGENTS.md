# Instructions for AI agents

This repository makes song covers that keep the printed melody: score → singer parts → SoulX-Singer takes
→ timed and checked vocal → ACE-Step band → mix. Read in this order:
1. [`README.md`](README.md): what it is, the layout, common tasks.
2. [`docs/pipeline.md`](docs/pipeline.md): every step, its script and its model.
3. [`docs/rules.md`](docs/rules.md): the limits, the fixes and the dead ends. Follow them; don't repeat a dead end.
4. The song's page, e.g. [`songs/daisy-bell/README.md`](songs/daisy-bell/README.md): its source, its takes, its known faults.

## Ask the user first

- **Rights:** only public-domain songs (melody and words), the user's own, or licensed ones. Words published
  before 1929 may be translated; for later songs write new lyrics on the same idea. Voices: generated, the
  user's own, or with consent, never an imitation of a real singer.
- **Never download from YouTube.** Use the Internet Archive, open-access library discs, printed scores.
- **Spending credits** (GlobalGPT generations) and **publishing** anything (a public repository, a public file
  link) need the user's yes. This repository is private.
- **Never ask the user to paste a token** or password into the chat.
- **Permanent deletion** of anything that is not in git needs the user's confirmation.

## Machine rules (an 8 GB CPU workspace)

- **Swap must be on** for any render. The workspace can drop it (it happened twice on 29 Nov), so `heavy.sh`
  turns the swap file on whenever it finds swap off, and warns if it can't. Check `swapon --show` when
  something heavy behaves oddly.
- **Every Python step goes through `pipeline/heavy.sh`** while anything heavy runs: it holds a lock so only one
  heavy job runs at a time, and re-runs a job the kernel killed for lack of memory (exit 137). The pipeline
  scripts already lock each of their steps, so **never wrap `rebuild_vocal.sh`, `check_line.sh`,
  `make_band.sh` or `mix.sh` in `heavy.sh`**: the nested lock would wait forever.
- **A memory kill must never pass unnoticed.** Check the exit code of every step and that its output file
  exists before using it; a step that printed no summary line has failed.
- **Long jobs** (a render is about 6 minutes, the rebuild about 10, the band about 13) run with `nohup`, absolute
  paths and one log per job, and must finish while you are still working: a program left running after your
  reply ends is stopped a few minutes later.
- Paths: never hard-code install paths in a script; read them from `pipeline/env.sh` (source it in shell,
  or locate files relative to `__file__` in Python).

## The gate

- **A version is delivered only when `pipeline/rebuild_vocal.sh songs/<song>/variants/<name>` ends with `PASS`** (exit code 0;
  the verdict is the last section of `vocal/report.txt`). A `FAIL` means a new take or a fixed singer part,
  never a delivery with a note. Read the verdict, not your impression of the report: v11 was delivered with a
  word start cut that was printed in one part's section and missed.
- Judge every new take line by line with `pipeline/check_line.sh`, and compare it with the old take of
  the same line: a fix take must not break another word.
- After the gate, listen-level checks the gate doesn't cover yet are listed in `docs/pipeline.md` (step 6).
- Tell the user about every fault you find, including ones in versions already delivered.

## Working on a song

- **Variants:** the notes and words are shared (`songs/<song>/score/`, `build_song.py`, `build/`, lyrics); each
  generation is a variant, `songs/<song>/variants/<name>/` with `recipe.json` (each step's model and settings,
  `based_on`, what it reuses, credits). A delivered variant is frozen: never edit it; the scripts refuse to write
  into it unless `REBUILD_FROZEN=1` (only to prove a bit-identical rebuild). An experiment is a new variant: copy
  the recipe, name what changes, link the folders it keeps (`ln -s ../v13-crooner/band band`), and add a line to
  the experiment log on the song's page (date, change, credits, checks, the user's verdict, outcome).
- New renders go into the variant's `renders/<name>/` (ignored by git), one folder per take, a new seed per take.
- A take the song uses is copied into `takes/<part>.wav`, the singer part it was sung from into
  `takes/<part>.json`, and listed in `takes/parts.txt`. Record how it was made in the song's README
  ("The takes"). Commit only what the song uses.
- Never edit `build/` by hand: it is what `build_song.py` writes. Changed singer parts live in `takes/`.
- Lyrics, pronunciations and score fixes belong in `build_song.py`, with a comment for each fix.
- Deliver mixes as `mix/<song>_<version>_{clean,vintage}.mp3` via `pipeline/mix.sh`, with a new version number.

## Changing the pipeline

- Every script starts with a docstring or comment: what it does, `Usage:`, what it writes.
- Every step prints a one-line summary with counts, and failures in capitals (`NOT FIXED`, `WORD START CUT`,
  `MISSING`, `CLIPPED`, ...). A new check goes into `rebuild_vocal.sh` **and** into `checks/verdict.py`,
  or the gate won't see it.
- After a change, rebuild Daisy Bell: the vocal must stay bit-identical (`git status` shows no change to
  `vocal/vocal_track.wav`) unless the change is meant to alter it; so must the band made from the kept
  block (`make_band.sh <variant> --from-block`) and the mix, all with `REBUILD_FROZEN=1` on the frozen variant. A band generated from scratch is the same performance but
  not bit for bit (correlation 0.9995), so never commit a regenerated `band_block.wav` by accident.
- When a rule changes, update `docs/rules.md` **and** the live rules document it mirrors
  (https://claude.ai/artifact/PXzBpXbcVLhgRArPp6qwL5).
- Dropped scripts and old versions stay in git history and in the tag `archive-2026-11-29`; delete from the
  tree instead of keeping dead files around.
- Commit messages say what changed and why. Never commit secrets.
