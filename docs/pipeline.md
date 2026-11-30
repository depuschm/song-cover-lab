# The pipeline, step by step

From a song name to a finished cover: the melody and words come from the printed score, a generated
singer sings them note for note, a generated band plays the score's chords, and every note, word and rest
is checked before anything is delivered. This page explains each step, which script runs it and which
model or tool it uses. The rules behind each step (thresholds, what failed before) are in
[`rules.md`](rules.md); installing the models is in [`setup.md`](setup.md).

![The music and video pipelines, with what can be swapped at each step](pipeline.svg)

Which models fit each step, and starting without a printed score: [Swapping models and other starting points](#swapping-models-and-other-starting-points). The files of the music pipeline in detail:

```mermaid
flowchart TD
  A["Printed score (PDF)<br/>Internet Archive"] -->|"pdftoppm 300 dpi<br/>homr (OMR)"| B["MusicXML<br/>score/p-*.musicxml"]
  B --> C["Song builder<br/>songs/&lt;song&gt;/build_song.py<br/>music21 + CMU dictionary<br/>lyrics check first"]
  C --> D["build/song.json<br/>every note of the song"]
  C --> E["build/target_*.json<br/>singer parts (~20 s each)"]
  C --> F["build/band_block_guide.wav<br/>chords-only piano guide"]
  E -->|"SoulX-Singer<br/>score mode, fixed seed"| G["takes<br/>(renders/ → best into takes/)"]
  V["Voice prompt<br/>pipeline/singer/voice/"] --> G
  G -->|"judge line by line<br/>pipeline/check_line.sh"| G
  G -->|"pipeline/rebuild_vocal.sh<br/>timing + every check + verdict"| H["vocal/vocal_track.wav<br/>vocal/report.txt"]
  F -->|"ACE-Step 1.5<br/>make_band.sh"| I["band/band_room_final.wav"]
  H --> J["pipeline/mix.sh"]
  I --> J
  J --> K["mix/&lt;song&gt;_&lt;version&gt;_{clean,vintage}.mp3"]
```

## Models and tools

| What for | Model / tool | Version | Source |
|---|---|---|---|
| Reading the printed score (OMR) | **homr** | 0.7.1 | https://github.com/liebharc/homr |
| Rendering score pages to images | pdftoppm (poppler-utils) | 24.02 | system package |
| Parsing the MusicXML | **music21** | 10.5.2 | https://github.com/cuthbertLab/music21 |
| Words → phonemes (ARPAbet) | **CMU Pronouncing Dictionary** (`cmudict` package) | 1.1.3 | https://github.com/prosegrinder/python-cmudict |
| The singer | **SoulX-Singer**, score mode (`model.pt`) | commit `81aeb3a` | code https://github.com/Soul-AILab/SoulX-Singer, weights https://huggingface.co/Soul-AILab/SoulX-Singer |
| The voice the singer imitates | An a cappella sung by **ElevenLabs Music v2** (GlobalGPT task 1276379563718804480, 28 Nov 2026, 208 credits), the first 11.7 s, cleaned | – | `pipeline/singer/voice/prompt.wav` |
| Cleaning a recording / vocal stems | **Demucs** `htdemucs` | 4.1.0 | https://github.com/facebookresearch/demucs |
| The band | **ACE-Step 1.5**, turbo (`acestep-v15-turbo` with its VAE and Qwen3-Embedding-0.6B text encoder) | commit `ca1e85f` | code https://github.com/ace-step/ACE-Step-1.5, weights https://huggingface.co/ACE-Step/Ace-Step1.5 |
| Hearing the words (checks, voice-prompt timing) | **faster-whisper** `small.en` | 1.2.1 | https://github.com/SYSTRAN/faster-whisper, model https://huggingface.co/Systran/faster-whisper-small.en |
| Hearing every sound (check) | **wav2vec2** phoneme recognizer `facebook/wav2vec2-lv-60-espeak-cv-ft`, aligned with torchaudio's `forced_align` | transformers 4.57.6, torchaudio 2.11.1 | https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft |
| Vowel resonances, pitch correction (second opinions, `fix_note_pitch.py`) | **Praat** through **parselmouth** (Burg formants, PSOLA) | 0.4.7 | https://github.com/YannickJadoul/Parselmouth |
| Pitch, levels, onsets | **librosa** (pYIN) | 1.0.1 | https://librosa.org |
| MP3 | ffmpeg | 6.1.1 | system package |

Everything runs on the CPU (8 GB RAM plus 6 GB swap). The timing steps, the room reverb and the mix are
plain signal processing in this repository (numpy, scipy, soundfile), no model.

## 1. Find the printed score

Search the Internet Archive (its search finds sheet music and songbooks), then the German National Library.
Prefer the original edition. Never use YouTube. Only public-domain songs, the user's own songs or licensed
songs.

Daisy Bell: T. B. Harms & Co., New York, 1893, **https://archive.org/details/daisybell00harr**, PDF pages 3–5.

## 2. Read the score into MusicXML (homr)

```bash
pdftoppm -r 300 -f 3 -l 5 -png score/daisy.pdf score/p      # score/p-3.png .. p-5.png, one per page
homr score/p-3.png                                          # -> score/p-3.musicxml; the same for each page
```
A scan with two pages side by side is split down the middle first. homr reads the notes and rhythm (not dynamics). It makes mistakes, so every vocal bar is compared with the
scan by eye, and each misread is fixed in the song builder with a comment (zero-length triplets, a quarter
read as a half, missing ties, notes past the bar line).

## 3. Build the song (`songs/<song>/build_song.py`)

The builder holds the lyrics and turns the MusicXML into everything the singer and the band need. It runs
`pipeline/lint_lyrics.py` first and stops when it fails. The check catches syllable splits English never
makes ("lo-nging") and words whose dictionary entries are different words ("lead" = led / leed), until
the right one is set in `PRON` or confirmed in `PRON_OK`.

- Every note gets exactly one syllable; `-` splits syllables, `_` continues a syllable on a new pitch, `~`
  is a tied note. The build stops if syllables and notes don't match bar by bar.
- Phonemes come from the CMU dictionary, with the builder's own entries for old words ("P'licemen").
- The melody is transposed so its median sits near the voice prompt's (Daisy Bell: −17 semitones).

It writes to `build/`:

| File | What |
|---|---|
| `song.json` | `bpm`, `bar` (seconds), `total` (seconds), `vshift`/`bshift` (semitones), `sections` (name, first bar `bar0`, start `t0`) and `notes`: every sung note with `sec`, `syl`, `ph` (phonemes), `t` (start, s), `dur` (s), `pitch` (MIDI, transposed), `type` (2 new syllable, 3 continuation) |
| `target_<part>.json` | A **singer part**: SoulX-Singer's score metadata for about 20 s (half a verse or chorus, split at a rest): `text`, `phoneme` (`en_D-EY1`), `note_pitch`, `note_type` (1 rest, 2 new syllable, 3 continuation), `duration`, with a 0.5 s silent lead-in |
| `segments.json` | Where each part starts on the song timeline |
| `band_block_guide.wav` | A chords-only piano guide for the band (the score's left hand plus the right hand's chords, never the melody), with stopped beats filled with soft chords |

## 4. The voice (`pipeline/singer/voice/`)

SoulX-Singer imitates a short sung example, the prompt. `prompt.wav` is a generated ElevenLabs Music v2 a cappella
(crooner, A2–A3; GlobalGPT task 1276379563718804480, 28 Nov 2026, https://static.futureshareai.com/open/audio/20261128/41683106-c943-4d10-b55e-91811aa5127f.mp3,
its first 11.7 s), cleaned with Demucs (`sep_vocals.py`). `prompt.json` holds its words, phonemes and notes,
made by `build_prompt_meta.py` (faster-whisper word times, pYIN pitch). Every song uses this voice unless
another generated or consented voice is made the same way.

## 5. Sing the parts (SoulX-Singer)

```bash
pipeline/heavy.sh pipeline/singer/seeded_soulx.sh songs/<song>/build/target_v1a.json songs/<song>/variants/<name>/renders/r1_v1a_101 101
```
Score mode sings the exact pitches and lengths of the singer part. A render of a 20 s part takes about 6
minutes and 5.7 GB of memory. The model starts from random noise, so the seed decides the take: the same
seed gives the same take, a new seed a new one. Every render is one take that has to pass the checks.

When a take has a fault:
- **Render again** with new seeds (each into its own folder under `renders/`).
- **Fix the singer part, then render** (`docs/rules.md`, "Assembly and timing"): stress a weak vowel on a
  long note, carry an ending consonant onto the next vowel-initial word, or double a sound the singer keeps
  dropping. Save the changed part as a new JSON; never edit `build/` by hand.
- **Sing one line again** in about a third of the time: `line_target.py` makes a singer part for the line
  with its context (the end of the line before, the start of the next), `place_line.py` puts the rendered
  line into the part between the rests around it.
- **Join two takes** inside a rest where both are silent: `comp_takes.py`.
- **Correct one note's pitch** (0.3–1.5 semitones), only as a last resort: `fix_note_pitch.py`.

Judge every new take line by line (each fix tends to break something else), with every check:

```bash
pipeline/check_line.sh songs/<song>/variants/<name> <take.wav> <singer_part.json> <song_offset_s> <from_s> <to_s> [syllables]
```
It runs the take through the same timing steps as the rebuild and prints only the problems inside the
line's window, plus what the transcriber hears. The chosen take goes into `takes/<part>.wav`, its singer
part into `takes/<part>.json`, and its line into `takes/parts.txt`.

## 6. Assemble the vocal and check everything (`pipeline/rebuild_vocal.sh`)

```bash
pipeline/rebuild_vocal.sh songs/<song>/variants/<name>     # about 10 minutes; exit code 0 only on PASS
```
Never stretch or re-time the inside of a phrase. Move whole phrases, make every rest silent, and never cut
into a word. Per part:

1. `timing/phrase_shift2.py`: each phrase (the notes between two rests) moves as a whole onto the beat,
   by minus its median vowel lag, at most 100 ms. A word that starts too early after a rest starts later by
   taking the same time out of the steady middle of its own first vowel (one pitch-aligned splice). Every
   rest is faded to silence.
2. `timing/fix_early_word.py`: a word that comes in more than 120 ms early after a held note: the held note
   is lengthened from its own steady vowel, the early word's vowel shortened by the same amount.

Then `singer/assemble_vocal.py` places every part on the song timeline, and `timing/enforce_rests.py` makes
every rest silent once more on the whole track, because the rest between two parts belongs to neither.

The checks then run on the whole track, since seams between parts hide faults no part shows:

| Check | Script | Uses |
|---|---|---|
| Every rest is silent | `checks/check_pauses.py` | levels |
| Every hissing consonant can be heard (s, z, sh, ch, dge, f, th) | `checks/check_consonants.py` | hiss-dominated frames |
| Every sound of the lyrics is heard | `checks/check_phonemes.py`, with `verify_vowels.py`, `verify_consonants.py` as second opinions | wav2vec2 phoneme model + Praat |
| Every word is heard as that word | `checks/check_words.py` | faster-whisper + the phoneme results |
| Held notes are sung through | `checks/check_held_notes.py` | levels |
| No word after a held note more than 120 ms early | `checks/find_early_words.py` | levels, pitch |
| Every break between words in the raw take is still there | `checks/check_word_gaps.py` | levels |

A sound or word fails only when two independent measures agree, because a recognizer alone flags normal
singing. Finally `checks/verdict.py` reads the whole report: any step that failed, any check with a
failure, and any step that printed no summary (crashed or killed) makes the verdict **FAIL**. Only a song
whose report ends in **PASS** is delivered.

Checks run by hand before delivering a new version (no automatic threshold yet):
`checks/find_stutters.py` and `checks/measure_timing.py` / `checks/pitch_detail.py` on new takes (restarts
inside a held note; every note within 0.6 semitone), `checks/timing_wide.py` (median vowel lag within
30 ms), `checks/glitch_check.py` (clicks, against the raw takes), `checks/scan_gaps.py` on the mix (no
drop-out of 120 ms or more), and listening.

## 7. The band (ACE-Step 1.5, `songs/<song>/make_band.sh`)

ACE-Step plays the chords-only guide as a band: task `cover-nofsq`, strength 0.5, seed 7, instrumental, with
the song's tempo, key and time signature and a style caption (1920s waltz band, no vocals). A melody in
the guide gets sung or hummed by the model, so the guide never has one. One block per strophe (Daisy Bell:
80 bars, about 13 minutes) is generated once and kept, and the song's own `assemble_band.py` repeats it for the
whole song, with seams on bar lines where both sides play the same chords. `band/band_room.py` adds a
1.5 s room, `band/local_room.py` a longer tail where the band stops, so stabs ring out.
`checks/check_band_vs_guide.py` compares the block's chords and beat with the guide (Daisy Bell: the same
chord in 70 of 79 bars, median similarity 0.95, 143.6 bpm for 144). The same seed gives the same performance
again, but not bit for bit (CPU arithmetic: correlation 0.9995), which is why the block is kept in git.

## 8. Mix (`pipeline/mix.sh`)

```bash
pipeline/mix.sh songs/<song>/variants/<name> v13
```
`band/mix_song.py` puts the vocal at −17 dB and the band at −22 dB and writes a clean version and a vintage
one (narrow band like an acoustic gramophone, soft saturation, crackle and hiss); ffmpeg makes the MP3s.

## 9. Video (its own pipeline: the lip-synced crooner)

Reads only the song folder's finished files (`vocal/`, `mix/`, `build/song.json`) and writes
`songs/<song>/variants/<name>/video/lipsync-crooner/`; every input, link, task and credit is in its `sources.json`.

1. **One shot (the way):** the whole dry vocal from song time 0 (`audio/vocal_full.mp3`, committed so it has a
   public link) and the closed-lips singer picture; InfiniteTalk (GlobalGPT, 480p, 100 credits/s, up to 600 s)
   lip-syncs the whole song in one render -> `clips/full.mp4` (`"one_shot"` in `sources.json`). One face, no joins;
   while the band plays alone the vocal is silent and he listens with closed lips. Daisy Bell: 267 s, 26,700 credits.
2. **Separate blocks (the older way, still supported):** verse + chorus blocks (80 s each) -> `clips/part<N>.mp4`,
   band-only parts generated between them (MAGI-2, 1080p, 2,400 credits per 10 s) -> `clips/intro.mp4` ... Every
   join between the two models morphs the face (`docs/rules.md`, dead ends): use it only with a real camera cut to
   a different shot.
3. **Assembly** (`pipeline/video/assemble_lipsync.py`): everything on the song timeline at 1920x1080/30 fps, the
   mix underneath. With `clips/full.mp4` it is one scene (fading in and out); otherwise the blocks and band-only
   scenes, generated clips brought to the lip sync's sharpness and colors.
4. **Checks** (`pipeline/video/check_video.py`, run by the assembly): no talking while the band plays alone, lips
   closed until 0.2 s before the voice where a cut leads into singing (one breath allowed within one shot), no color jump and no picture jump at
   any cut. The assembly exits with FAIL otherwise.
5. **Lyrics** (`pipeline/lyrics/make_subtitles.py`): separate SRT and ASS files, so each platform gets its own
   lyric style; nothing is burnt into the video here.

**Optional edit steps**, switched on per song in `sources.json` (each one exists because a fault was seen):

| Step | Switch | What it fixes |
|---|---|---|
| Patch a spot | `patches` (`"part": "full"` in a one-shot) + `pipeline/video/patch_clip.py` | One bad moment in a singing block (a head shake): re-rendered from the clip's own frame just before it, joined back where both look most alike. 100 credits/s instead of the whole block |
| Still props | `still_props` (boxes) | Rigid props (the microphone) wobble and shimmer in generated video: pasted still from the singing frame with a soft edge |
| Closed lips | `closed_lips` + `pipeline/video/mouth_from_edit.py` | A band-only clip aimed at an open-mouth frame looks like talking: it ends on that frame with closed lips instead (only the mouth taken from an image edit, about 200 credits) |
| Closed lips in the lead-in | `closed_lips_lead_in` + `pipeline/video/close_mouth_lead_in.py` | A singing clip that starts with an open mouth before the voice: the same closed lips in its first frames (moved with the head), handed back to its own mouth over the 3 frames before the voice, so the band-only clip before it ends on exactly its first frame. Free |
| Blend into singing | `blend_into_singing_s` | A generated clip lands only near its target frame: its last 0.1 s blends into the singing clip's first frame itself, fully by its last two frames |
| Closed-lips singer picture | `singer_closed_lips.png` | Optional start picture for new singing blocks, so they start and end with closed lips |
| Color match | always on | Generated clips are graded their own way; a per-channel LUT gives them the singing clips' colors |

## Swapping models and other starting points

Up to 10 ranked candidates per step, local and cloud, with what each plugs in as: [models.md](models.md) (research of 30 Nov 2026).

Every swap is tried as a new **variant** of the song, `songs/<song>/variants/<name>/`, next to the delivered one: its
`recipe.json` names the variant it is based on and what it changes, the steps it keeps are linked from that
variant, and a line in the experiment log on the song's page records the result. A delivered variant is frozen.

Each step hands the next one a plain file, and the checks judge those files, not the models. So a step can
change its model as long as it delivers the same file, and the swapped model is held to the same gates:

`MusicXML / MIDI` → `build/song.json` → `takes/*.wav` → `vocal/vocal_track.wav` + band → `mix/*.mp3` → video `.mp4`

| Step | What it must deliver | Now | Other options to try | Effort |
|---|---|---|---|---|
| Reading the notes | MusicXML (notes + lyrics) | homr, from the printed score | Another score reader, MuseScore by hand, a MIDI file | Easy |
| The voice | An 11 s a cappella sample | Generated by ElevenLabs | Another generated voice, or your own (never an imitation of a real singer) | Easiest: a new sample, nothing else changes |
| The singer | One vocal recording per part, on the beat | SoulX-Singer (local, free) | Another singing synthesizer that takes notes + lyrics; or SoulX plus a voice converter for a different timbre | Medium: needs a small converter for its input format |
| The band | A band recording on the song's tempo and chords | ACE-Step 1.5 playing a chords-only guide (local, free) | A MIDI band through virtual instruments (exact, free); text-to-music models such as ElevenLabs Music, Lyria 3 or Mureka background music (follow a style prompt, not the printed chords) | Medium; `check_band_vs_guide.py` judges any of them |
| The mix | Clean or vintage | Fixed levels and filters | Any other style (modern room, radio, ...) | Easy |
| Singer picture | One image | Nano Banana | Any image model | Easy |
| Lip sync | Picture + vocal → one clip | InfiniteTalk 480p | InfiniteTalk 720p (200 credits/s), P-Video Avatar 720/1080p (83 credits/s, up to 600 s), Talking Photo 720/1080p (83 credits/s, up to 300 s) | Easy: assembly and checks work on any clip |
| Band shots | Short clips, only as real camera cuts | MAGI-2 | Kling, Seedance, Veo, Wan, ... | Easy |

Prices are GlobalGPT's list prices on 30 Nov 2026 and change; the billing is what counts (MAGI-2 was charged
twice its list price). A whole-song lip sync of Daisy Bell is 267 s: about 22,200 credits with P-Video Avatar,
26,700 with InfiniteTalk at 480p.

What stays fixed is `build/song.json`: every note with its syllable, sounds and time. The checks, the timing
steps, the lyric files and the video checks read it. The one tight link to SoulX-Singer is its singer-part
format (`build/target_*.json`), so a different singer needs a small converter from `song.json`.

**Other starting points than the printed score:**

| Start from | How | Trade-off |
|---|---|---|
| A MIDI or MusicXML file | A public-domain file, or a melody typed into MuseScore (your own songs); the song build reads it instead of homr's output | None: the rest of the pipeline is identical |
| A recording | A public-domain disc (Internet Archive) or you singing or humming: Demucs separates the voice, pitch tracking turns it into notes | Less exact than a score: the notes need cleaning up before the song build |
| A piano or Synthesia video | Best: the MIDI file the video was made from (Synthesia plays MIDI files). Otherwise the keys are read from the picture (video2midi, Video-To-Midi-Converter) or the sound (piano transcription); keep the melody hand, then bars and words in MuseScore. Details: [models.md](models.md#starting-from-a-piano-or-synthesia-video) | Never from YouTube; the video is usually its maker's own piano arrangement, so take only the public-domain melody |
| A MuseScore score (.mscz or MusicXML) | Your own, or a public-domain one from MuseScore.com (a free account downloads scores marked Public Domain or Original; OpenScore's transcriptions are CC0). Export MusicXML in MuseScore into the song's `score/`; its `build_song.py` reads one file instead of OMR pages. Details: [models.md](models.md#starting-from-a-musescore-score) | No score reading needed and the words are usually in it, but a transcription can hold mistakes: the lyrics check and a listen still come first. Only scores marked Public Domain or CC0 (CC BY needs credit, NC rules out commercial use) |
| Lyrics and a style only | Your own songs: a full-song model (Mureka song, ElevenLabs Music, Lyria 3) writes melody and band | The melody is the model's, not a printed one (new songs, not covers); without notes there is no `song.json`, so most checks can't run unless the result is transcribed back |
| A mix of routes | A full-song model's band under a SoulX vocal, or a generated vocal through a voice converter | Each part is held to the checks that fit it |

Rights stay the same for every route: public-domain songs, your own or licensed ones; generated voices, your
own or with consent. Cheapest experiments first: a new voice sample and a MIDI band cost nothing; a different
lip-sync model can be tried on one 20 s verse (about 1,700 credits with P-Video Avatar) before a whole song.

## Adding a new song

1. Check the rights (public domain, the user's own, or licensed) and find the printed score (step 1).
2. `songs/<new-song>/score/`: the PDF and homr's MusicXML (step 2).
3. `songs/<new-song>/build_song.py`: copy Daisy Bell's and change the lyrics, the score fixes, the parts
   and the band block. Keep the names `VERSES`, `CHORUS_TEXT`, `PRON`, `PRON_OK`, `word_syllables`: the
   lyrics check and the word check read them.
4. Render the parts into `renders/`, choose takes into `takes/` with `parts.txt`, run
   `pipeline/rebuild_vocal.sh songs/<new-song>/variants/<name>` until the verdict is PASS.
5. The band: a `make_band.sh` and `assemble_band.py` for the song's form; then `pipeline/mix.sh`.

## Background

- Research log (options compared: Suno, ACE-Step, Synthesizer V, SoulX-Singer, Mureka, Udio; why score mode):
  https://claude.ai/artifact/2PJzSDAT6Z148L8XPuGYYn
- The first singing-video test with GlobalGPT (song → singer image → lip sync), where step 9 started:
  https://claude.ai/artifact/9CUwDWBUxd8yW71BDVH4D1
- Earlier work: Der Überzieher (Otto Reutter, English and German) and every dropped script are in the tag
  `archive-2026-11-29` (`git checkout archive-2026-11-29`); the release of the same name is for the earlier
  mixes (Daisy Bell v1–v10) as a zip.
