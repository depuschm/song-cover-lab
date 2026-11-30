# Daisy Bell, model by model: does a model keep the printed melody?

A small study of 30 Nov 2026. The best music models we can reach sang the same piece: Daisy Bell, verse 1
and the chorus, about 80 s. Each got the same words and the same style. They are measured the same way
against our pipeline's v13. The question behind it: people make convincing AI songs in minutes, so is our
slow route still needed for covers that keep the printed melody?

## Result

| Model | How it was made | Length | Words right | Melody within 1 semitone | Within ½ semitone | Median deviation | Cost | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **v13, our pipeline** (baseline) | SoulX-Singer sings the score, ACE-Step band from the chords, checked and mixed | 82 s (excerpt) | **98%** | **97%** | **90%** | **0.1** | 208 credits (voice sample) | about 1.5 h of local renders and checks, plus fix rounds |
| Mureka V9 song | GlobalGPT, words + style prompt naming "the traditional 1892 melody" | 170 s | 93% | 65% | 54% | 0.4 | 150 credits | about 1 min |
| ACE-Step 1.5, own song | local, text to music with the words and style | 82 s | 72% | 65% | 51% | 0.5 | free | 4.5 min |
| ACE-Step 1.5, cover of v13 | local, re-performs our v13 excerpt with the words, strength 0.6 | 82 s | 87% | 64% | 50% | 0.55 | free | 7 min |
| ACE-Step 1.5, cover of v13 | the same, strength 0.9 | 82 s | 82% | 68% | 56% | 0.4 | free | 7 min |
| Lyria 3 Pro | GlobalGPT, words + style | – | – | – | – | – | 0 (refused) | – |

**How to read the melody columns:** an unrelated tune scores about 60–70% "within 1 semitone" here. To
measure that floor, the printed melody played backwards was matched against each recording the same way
(61–70% per recording, in `results/`). Only v13 clears that floor; every other model sits on it. "Within ½
semitone" and the median deviation show the same split.

**Your rating by ear:** to fill in after listening to `audio/`.

## What it shows

1. **Only our pipeline sings the printed melody.** Every full-song model wrote its own tune, even when the
   prompt asked for "the traditional 1892 melody" of a famous public-domain song. Mureka sang the words
   well, to a tune of its own.
2. **A cover mode is no shortcut either.** ACE-Step's cover of our own v13 recording kept its length and
   most of the words, but not the melody, even at strength 0.9.
3. **The words are good everywhere except ACE-Step's own song** (72%: "glancing dog", a repeated line).
   Mureka (93%) comes close to v13 (98%).
4. **Lyria 3 Pro refused twice** through GlobalGPT ("provider's safety policy"), with and without the song's
   title, apparently because the words are an existing song. No credits were charged. Lyria is not an option
   for covers of known songs.
5. **Speed and cost:** a full-song model is done in a minute for 150 credits. v13 took hours of local work
   and several fix rounds. That is the price of an exact melody and every word checked.

**For the pipeline:** keep the score route for covers. The melody can only be guaranteed by a singer that
reads notes. The full-song models are the better choice for new songs, where the melody is free; the
Windows Down test showed how far our route is from a polished pop record. What may close the sound gap on
covers: a better singer that still reads notes (Synthesizer V or ACE Studio), and a real mixing step. See
`docs/models.md`.

## How it was done

- **The same input for every model:** `inputs.json`, with the words of verse 1 and the chorus as in
  `songs/daisy-bell/build_song.py` and one style description (1920s crooner, waltz in 3/4, small band).
  Mureka and Lyria got them as words + style prompt; ACE-Step as lyrics + caption (`gen_acestep.py`, seed 7,
  144 bpm, D major, 3/4).
- **The baseline:** `songs/daisy-bell/variants/v13-crooner/mix/daisy_bell_v13_clean.mp3`, 9.0–91.0 s.
- **The measure** (`measure.py`, one script for every recording):
  1. Demucs separates the voice from the band.
  2. faster-whisper transcribes the voice. The reference words are aligned to the transcription, and the
     song may start late or run on. Word accuracy = 1 − edits / reference words.
  3. The pitch of the voice (pYIN) inside the sung span is lined up with the printed melody (the score's
     notes for verse 1 and the chorus, from `songs/daisy-bell/build/song.json`) by band-limited DTW, in any
     key and tempo, with octave jumps folded.
- **Not measured:** how good it sounds. Listen to `audio/`.

## Files

| File | What |
| --- | --- |
| `audio/v13_baseline_clean.mp3` | Our v13, verse 1 + chorus (clean mix) |
| `audio/mureka_v9.mp3` | Mureka V9 song, GlobalGPT task 1279643862377628672, the whole 170 s it made |
| `audio/acestep_text2music.mp3` | ACE-Step 1.5, its own song from the words |
| `audio/acestep_cover_of_v13.mp3` | ACE-Step 1.5 cover of the v13 excerpt, strength 0.6 |
| `audio/acestep_cover_of_v13_strength09.mp3` | The same at strength 0.9 |
| `results/*.json` | Every measurement, with what the transcriber heard |
| `inputs.json`, `measure.py`, `gen_acestep.py` | The inputs and the scripts |

Rerun a measurement: `. pipeline/env.sh; $HEAVY $PY studies/daisy-bell-models/measure.py <audio> "<name>" <out.json>`.
