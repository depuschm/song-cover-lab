# song-cover-lab

Covers of public-domain songs that keep the **real melody**: the notes and words come from the printed
sheet music, a generated singer sings them note for note, a generated band plays the score's chords, and
every note, word and rest is checked automatically before a version is delivered.

**Current result:** Daisy Bell (Harry Dacre, 1892), the whole song, 4:25:
[`songs/daisy-bell/mix/daisy_bell_v13_vintage.mp3`](songs/daisy-bell/mix/daisy_bell_v13_vintage.mp3)
(and `_clean.mp3`); every check passes. The lip-synced video is rebuilt from
[`songs/daisy-bell/video/lipsync-crooner/`](songs/daisy-bell/video/lipsync-crooner/sources.json) (every link, task and credit). More on the [song's page](songs/daisy-bell/README.md).

## How it works

![The music and video pipelines, with what can be swapped at each step](docs/pipeline.svg)

Every step hands the next a plain file, so its model can be swapped; the checks judge the files, not the models. Which models fit each step, and starting from MIDI, a recording or only lyrics: [docs/pipeline.md, "Swapping models"](docs/pipeline.md#swapping-models-and-other-starting-points).

| Step | What happens | Script | Model / tool |
|---|---|---|---|
| 1. Score | Find the original printed edition (Daisy Bell: https://archive.org/details/daisybell00harr) | – | Internet Archive |
| 2. Read it | Pages → MusicXML, every bar checked against the scan | `pdftoppm`, `homr` | homr 0.7.1 (optical music recognition) |
| 3. Build | Notes + lyrics → every note of the song, the singer parts, a chords-only band guide; lyrics checked first | `songs/<song>/build_song.py`, `pipeline/lint_lyrics.py` | music21, CMU Pronouncing Dictionary |
| 4. Sing | Each ~20 s part sung in score mode with a fixed seed; the best take per line kept | `pipeline/singer/` | SoulX-Singer, voice prompt from ElevenLabs |
| 5. Vocal | Whole phrases onto the beat, every rest silent, no word cut; then every check and a PASS/FAIL verdict | `pipeline/rebuild_vocal.sh` | faster-whisper, wav2vec2 phoneme model, Praat |
| 6. Band | The chords-only guide played as a 1920s waltz band, repeated for every verse, room reverb | `songs/<song>/make_band.sh` | ACE-Step 1.5 |
| 7. Mix | Vocal over band, clean and vintage MP3 | `pipeline/mix.sh` | ffmpeg |
| 8. Video | The singer picture lip-synced to the whole vocal in one take, the clean mix underneath; no talking while the band plays, no jumps | `pipeline/video/assemble_lipsync.py`, `check_video.py` | InfiniteTalk (GlobalGPT), MediaPipe face landmarks |
| 9. Lyrics | Timed lyrics as SRT and karaoke ASS, added per platform | `pipeline/lyrics/make_subtitles.py` | – |

**[`docs/pipeline.md`](docs/pipeline.md)** explains every step, which model does what (with versions and
links) and how to add a song. **[`docs/rules.md`](docs/rules.md)** holds the rules behind each step: limits,
fixes, and the dead ends not to repeat. **[`docs/setup.md`](docs/setup.md)** covers installing, and where every model downloads from.
AI agents: start with **[`AGENTS.md`](AGENTS.md)**.

## Layout

```
pipeline/                 the tools, for any song
  env.sh                  where the models and Python environments are (the only place with install paths)
  heavy.sh                runs one memory-heavy job at a time; re-runs a job killed for lack of memory
  lint_lyrics.py          lyrics check, before anything is sung
  singer/                 SoulX-Singer render, one line again, join takes, place parts, pitch fix; voice/ = the voice prompt
  timing/                 phrases onto the beat, early words, rests
  checks/                 every check, and verdict.py (the PASS/FAIL gate)
  band/                   ACE-Step band, guide piano, room, mix
  rebuild_vocal.sh        takes → finished vocal + every check + verdict
  check_line.sh           every check on one line of a new take
  mix.sh                  vocal + band → MP3s
songs/daisy-bell/         one song: everything that is specific to it
  build_song.py           lyrics, pronunciations, score fixes; writes build/
  score/                  the scanned edition (PDF) and its MusicXML
  build/                  song.json (every note), singer parts, band guide: made by build_song.py
  takes/                  the takes the song uses, the singer part each was sung from, parts.txt
  vocal/                  vocal_track.wav and report.txt (made by rebuild_vocal.sh)
  band/                   the generated band block and the finished band (made by make_band.sh)
  mix/                    the delivered MP3s
docs/                     pipeline.md, rules.md, setup.md
patches/                  two small fixes so ACE-Step and SoulX-Singer run on the CPU
```

## Common tasks

Run from the repository root, after [setup](docs/setup.md):

```bash
pipeline/mix.sh songs/daisy-bell v13             # remix from the finished vocal and band (seconds)
pipeline/rebuild_vocal.sh songs/daisy-bell       # rebuild the vocal, run every check (about 10 minutes)
less songs/daisy-bell/vocal/report.txt           # ... the verdict is at the end; only PASS is delivered
```

**Make a new take** (a part or one line that fails a check):
```bash
. pipeline/env.sh; S=songs/daisy-bell
$HEAVY $PIPE/singer/seeded_soulx.sh $S/takes/cb3.json $S/renders/r23_cb3_5151 5151    # a new seed per take
pipeline/check_line.sh $S $S/renders/r23_cb3_5151/generated.wav $S/takes/cb3.json 239.083 251.5 255.5 on,seat
```
Keep the best take for each line (join takes in a rest with `pipeline/singer/comp_takes.py`), copy it to
`takes/cb3.wav` (and its singer part to `takes/cb3.json` if that changed), run `rebuild_vocal.sh`, and mix
when the verdict is PASS. `renders/` is never committed; `takes/` is.

## History

Earlier work is kept in git: the tag **`archive-2026-11-29`** holds Der Überzieher (Otto Reutter; English and
German versions, with its builder) and every script dropped since (`git checkout archive-2026-11-29` to look
at it). The release of the same name describes the earlier mixes (Daisy Bell v1–v10, experiment recordings),
which belong there as a zip, not in the git history.

## Rights

Only public-domain songs (melody and words), the user's own songs, or licensed ones. Voices are generated,
the user's own, or used with consent; never an imitation of a real singer. No material from YouTube.
Daisy Bell is public domain: Dacre died in 1922. The voice is generated.
