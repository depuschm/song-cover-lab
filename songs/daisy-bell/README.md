# Daisy Bell

Harry Dacre's "Daisy Bell" (1892), the whole song: intro, three verses, each followed by the chorus, a
4-bar interlude between them and at the end. Sung by a generated crooner voice over a generated 1920s waltz
band, with the melody exactly as printed in the original sheet music.

**Current version: v13**, the variant [`variants/v13-crooner/`](variants/v13-crooner/recipe.json):
`variants/v13-crooner/mix/daisy_bell_v13_vintage.mp3` (old-record sound) and `daisy_bell_v13_clean.mp3`, and the
lip-synced video. Its rebuild ends in `PASS` (`variants/v13-crooner/vocal/report.txt`). v13 fixes two missing "f" sounds that v12 still had: "wife" at
1:38.75 was sung "why" (the user heard it) and chorus 3's "half" at 3:51.25 had almost none. Both lines are sung
again with the "f" written twice. The hiss check had taken the breath after "wife" for its "f"; it now counts only
real hiss for f and th. v12 is in the git history:
`git show e5cfe05:songs/daisy-bell/mix/daisy_bell_v12_vintage.mp3 > v12.mp3`.

## Source and rights

| | |
|---|---|
| Song | "Daisy Bell", words and music by Harry Dacre (Frank Dean, 1857–1922), written 1892 |
| Printed score | T. B. Harms & Co., New York, 1893: **https://archive.org/details/daisybell00harr** (Internet Archive, contributed by Public Resource, marked Public Domain Mark 1.0) |
| Pages used | PDF pages 3–5 (the music); the whole 6-page PDF is `score/daisy.pdf` |
| Rights | Public domain: Dacre died in 1922, and the Internet Archive marks this edition public domain. The score is used only as the source of the notes and words |
| Voice | Generated (`pipeline/singer/voice/`), not a real singer |

## Key numbers

- 144 bpm in 3/4 throughout; 212 bars; 265 s.
- Key: printed in G major; sung in D major (vocal −17 semitones, the melody's median near the voice's), band −5.
- Lyrics: as printed (`build_song.py`, `VERSES` and `CHORUS_TEXT`). Where the familiar version differs, the print
  wins: "On the seat" (not "upon"), "P'licemen", "belle".
- Singer parts: each verse and chorus is split into two halves of about 20 s at a rest: `v1a v1b` (verse 1),
  `ca cb` (chorus), and so on. Every part has a 0.5 s silent lead-in.

## Files

The notes and words are shared; each generation of the song is a **variant** in its own folder (see
"Variants and experiments" below).

| Path | What | Made by |
|---|---|---|
| `build_song.py` | Score + lyrics → everything below in `build/`. Holds the lyrics, pronunciation overrides (`PRON`, `PRON_OK`) and every OMR fix, with comments | written by hand |
| `score/daisy.pdf`, `score/p-3..p-5.musicxml` | The scanned edition and homr's reading of pages 3–5 | download, homr |
| `build/song.json` | Every sung note of the whole song: syllable, phonemes, start time, length, pitch; section starts | `build_song.py` |
| `build/target_<part>.json` | The singer part (SoulX-Singer score metadata) for each half verse / half chorus, as built | `build_song.py` |
| `build/segments.json` | Where each part starts on the song timeline | `build_song.py` |
| `lyrics.txt`, `lyrics/` | The words as displayed, and the timed lyrics (SRT, karaoke ASS) | `pipeline/lyrics/make_subtitles.py` |
| `assemble_band.py`, `make_band.sh` | This song's band: ACE-Step block → whole song → room, into a variant's `band/` | written by hand |

In each variant, `variants/<name>/`:

| Path | What | Made by |
|---|---|---|
| `recipe.json` | Which model and settings each step used, what the variant is based on and reuses, credits, the rebuild commands | written by hand |
| `takes/` | The 12 takes the variant uses, each with the singer part it was sung from; `parts.txt` lists them; `lines/` the lines sung again | renders, see below |
| `vocal/vocal_track.wav`, `vocal/report.txt` | The finished vocal (dry, 265 s); every timing step, every check, and the verdict | `pipeline/rebuild_vocal.sh` |
| `band/band_block.wav`, `band/band_room_final.wav` | The generated 80-bar band block (ACE-Step 1.5, seed 7) and the finished band | `make_band.sh` |
| `mix/*.mp3` | The delivered mixes | `pipeline/mix.sh` |
| `video/<pipeline>/` | The video: clips, inputs, `sources.json` (every link, task and credit) | `pipeline/video/` |
| `renders/` | Trial renders (never committed) | `pipeline/singer/seeded_soulx.sh` |

## Variants and experiments

A variant is one generation of the song. A delivered variant is frozen (v13: the tag and release
`daisy-bell-v13`): it is never edited again (the scripts
refuse to write into it unless it is rebuilt on purpose, `REBUILD_FROZEN=1`), and every new idea gets a new
folder. A new variant copies the recipe of the one it is based on, names what it changes, and runs the same
pipeline and the same gates; the steps it does not change it reuses by a relative link to the other variant's
folder (`band -> ../v13-crooner/band`), not a copy. The winner becomes the current version above.

| Variant | Date | Based on | Changed (step: before → after) | Credits | Checks | Verdict | Outcome |
|---|---|---|---|---|---|---|---|
| `v13-crooner` | 29–30 Nov 2026 | – | the first variant: printed score, SoulX-Singer, ACE-Step, InfiniteTalk one-shot video | 42,400 (video, with its tries) | vocal PASS, video PASS | "the best overall result yet" | delivered, frozen |

## The takes

A take is one render of a singer part by SoulX-Singer. Each part of v13 (`variants/v13-crooner/takes/`) uses the best take, sometimes joined
from two takes inside a rest (`comp_takes.py`) or with one line sung again (`line_target.py` + `place_line.py`).
The singer part a take was sung from is kept next to it, because the timing steps read its phonemes.
Where it differs from `build/target_<part>.json`, it carries one of the fixes from `docs/rules.md`:

- **stressed long vowel:** a weak vowel on a long note marked stressed ("Dai-**sy**" Z-IY1, "mar-**riage**" R-IH1-JH),
  so the singer doesn't break off and restart;
- **carried consonant:** the ending consonant of a held note moved onto the next, vowel-initial word ("lam" + "psas",
  "marria" + "dge-I", "i" + "f-I"), so the next word comes in on its beat;
- **doubled sound:** a sound the singer dropped in every take written twice ("road's" R-OW-D-D-Z,
  "or woe" AO-R-R W-W-OW, "wife" W-AY1-F-F, "half" HH-AE1-F-F).

| Part | Take | Singer part (vs `build/`) |
|---|---|---|
| v1a | seed 101 | "Daisy" stressed |
| v1b | two takes joined in a rest | "long-ing" split as in `build/`; "sometimes" with the dictionary's stress (the builder now sets AH1/AY2) |
| ca1 | the first render, made without a fixed seed | as built |
| cb1, cb2 | each two takes joined in a rest | "-riage" stressed, "dge" carried onto "I" |
| cb3 | two takes joined in a rest, then the line "On the seat" sung again (`lines/cb3_onseat.json`, seed 5404; seeds 5101, 5202, 5303 sang a weak or missing "n") | "-riage" stressed, "dge" carried onto "I" |
| v2a | seed-101 take with the line "pedling away … I and" sung again (`takes/lines/v2a_pedling.json`, seed 3737), and since v13 the line "We will go tandem as man and wife" with a doubled "f" (`lines/v2a_wife_ff.json`, seed 5501: v12 sang "why", f 0.02 -> 0.59) | "Daisy" stressed, "wife" W-AY1-F-F |
| v2b | seed-707 take with the line "When the road's dark … P'licemen" sung again with a doubled "d" (`lines/v2b_roads_dd.json`, seed 4242) | "ps" of "lamps" carried onto "as" |
| ca2 | seed 101 | "Daisy" stressed |
| ca3 | seed 303, and since v13 the line "I'm half crazy" with a doubled "f" (`lines/ca3_half_ff.json`, seed 5601: f 0.04 -> 0.64) | "Daisy" stressed, "half" HH-AE1-F-F |
| v3a | the first render with the line "I will stand by you in wheel or woe" sung again with doubled "r" and "w" (`lines/v3a_woe_rrww.json`, seed 4646), then one note's pitch corrected (`fix_note_pitch.py`) | as built |
| v3b | two takes joined in a rest | "f" of "if" carried onto "I" |

The takes these were made from are not kept (only what the song uses is committed); the same singer part with
the same seed gives an identical take again (`pipeline/singer/seeded_soulx.sh`).

## The video (lip-synced crooner)

`variants/v13-crooner/video/lipsync-crooner/`: the v13 clean mix under one InfiniteTalk lip sync of the whole song (480p, 267 s,
26,700 credits, 29 Nov; synced to the v12 vocal, which differs only in the two fixed lines), from the closed-lips singer picture (`singer_closed_lips.png`, an invented person) and
the full dry vocal (`audio/vocal_full.mp3`). One face and no joins: he listens with closed lips while the band
plays alone. Every link, task and credit is in `sources.json`; the clip is `clips/full.mp4`.

Tried before and not used: part 1 as its own block with MAGI-2 intros. The intro's face is drawn by another
model, and every join morphed it. Part 1 stays (`clips/part1.mp4` with its audio and input frames); the intro clip and the audio for parts 2 and 3
are in git at `cfa3207`, the tasks in `sources.json` (`earlier_tries`).

## Commands (from the repository root)

```bash
V=songs/daisy-bell/variants/v13-crooner                                  # the variant to work on
pipeline/mix.sh $V v13                                                    # remix (seconds)
pipeline/rebuild_vocal.sh $V                                              # vocal + every check + verdict (about 10 minutes)
songs/daisy-bell/make_band.sh $V --from-block                             # band from the kept block (seconds)
songs/daisy-bell/make_band.sh $V                                          # band from scratch with ACE-Step (about 13 minutes)
. pipeline/env.sh; $PY pipeline/video/assemble_lipsync.py $V $V/video/lipsync-crooner $V/mix/daisy_bell_v13_clean.mp3 out.mp4   # the video + its checks (about 5 minutes)
. pipeline/env.sh; cd songs/daisy-bell && $OMR_PY build_song.py score build 144 -17 -5   # build/ from the score (shared)
```
v13-crooner is frozen: these rebuild it only with `REBUILD_FROZEN=1` set, and must reproduce it bit for bit.
New takes: see "Make a new take" in the main README.
