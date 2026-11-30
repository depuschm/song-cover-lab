# Rules for Recreating Songs with Their Real Melody

> Copy of the live rules document (29 Nov 2026): https://claude.ai/artifact/PXzBpXbcVLhgRArPp6qwL5. When a rule changes, both are updated. Script paths are relative to the repository; scripts named only in "Dead ends" are in the tag `archive-2026-11-29`.

2026-11-29 · Dietmar Puschmann

## Goal and rights

The pipeline turns a song name into a finished cover: the real melody from the printed score, original or new lyrics, a generated singer and band, every part checked, then mixed. It was built on Daisy Bell (1892) and Otto Reutter's Der Überzieher.

- **Songs:** only public-domain songs (melody and words), the user's own songs, or licensed ones. Reutter died in 1931 and Dacre in 1922, so both are free in Germany.
- **Lyrics:** words published before 1929 may be translated. For later songs, write new lyrics on the same idea instead of translating line by line.
- **Voices:** generated, the user's own, or used with consent. Never imitate a real singer.
- **Sources:** never download from YouTube (its terms forbid it, and the workspace can't reach it). Use the Internet Archive, the German National Library's open-access discs and printed scores.
- **Approvals:** spending GlobalGPT credits and publishing anything (for example a public file drop for lip sync) need the user's yes first.

## Finding the melody

Take the melody from a printed score whenever one exists; it beats any transcription of an old recording.

1. **Search** the Internet Archive first (its search API finds sheet music and songbooks), then the German National Library catalogue. From the library, only digitized discs marked Open Access or Public Domain download; the others are reading-room only.
2. **Prefer the original edition.** Daisy Bell: T. B. Harms 1893 (https://archive.org/details/daisybell00harr, PDF pages 3–5). Der Überzieher: the 1975 songbook *Alles wegen de Leut'*, printed pages 112–117.
3. **Read it with homr:** render the pages at 300 dpi, split two-page scans down the middle, run homr, then parse the MusicXML with music21.
4. **Check every vocal bar against the scan by eye** before using it. Typical misreads: triplets with zero length, a quarter read as a half, missing ties, notes past the bar line, garbled accompaniment in slowing bars. Fix each one in the build script, with a comment.
5. **Use the printed lyrics.** Where the familiar version differs (Daisy Bell prints "On the seat", people sing "upon the seat"), follow the print unless the user asks for the familiar one.
6. **No score at all:** take the melody from a recording (Demucs vocal stem, then pYIN). This is a fallback only; it is less exact.

## From score to notes and lyrics

Every note gets exactly one syllable, and the build stops if syllables and notes don't match bar by bar.

- **Lyric markers:** `-` splits syllables, `_` continues the previous syllable on a new pitch (melisma), `~` is a tied note (merged into the one before).
- **Never two syllables on one note.** The singer squeezes a two-note word into its first note when the second note is marked as a continuation ("answer" came out wrong that way).
- **Phonemes:** CMU dictionary (ARPAbet), written `en_` + phonemes joined by `-`, split into syllables by the longest legal onset. Add your own entries for words the dictionary lacks (Fichte's, P'licemen, pedling, dazzling) and use weak forms for the, a, of, your.
- **Long notes on weak vowels:** on notes of 0.6 s or longer, mark the vowel stressed (IY0 → IY1). A weak vowel stretched over a long note makes the model break off and restart.
- **Carry consonants forward:** when a long note ends in a consonant cluster and the next word starts with a vowel, move the cluster onto the next note ("lamps as" → "lam" + "psas"). Otherwise the model sings "-ps" early and fills the rest of the note with a stray vowel.
- **Translations keep rhymes and stresses:** stressed syllables on strong beats, rhymes where the original rhymes (Reutter's acht / Pracht / Nacht became eyes / prize / night).
- **German with SoulX** only works through English phonemes, so it keeps an accent. The best spelling found: ü → UW, ich sound → SH, ach sound → K, final -er → AH0.

## Key, range, tempo and structure

Transpose so the melody's median note sits near the voice prompt's median, and keep the band in the same key.

- **Range:** the crooner prompt spans A2–A3 (median E3). Daisy Bell: G major down 17 semitones to D major. Der Überzieher: E-flat down 17 to B-flat. The lowest note (A2) is the most fragile one; check it first.
- **Tempo:** one tempo for the whole song keeps the band and voice locked. Daisy Bell 144 bpm (3/4), Der Überzieher 108 bpm.
- **Intros:** use the score's own intro, chords only. A 4- or 8-bar intro that ends right before the entry works; 2 bars felt like an unexpected entry.
- **Strophic songs:** intro, then verse and chorus three times, a 4-bar interlude between (the intro's last bars) and the same bars as the ending. Daisy Bell runs 212 bars, 4:25.
- **Short syllables at a fast tempo:** SoulX drops short consonants when a syllable gets an eighth note at 118 bpm (0.25 s). Measured on Windows Down, an original dance-pop test (30 Nov 2026, female voice, not in git). The first takes failed 44 sounds and 6 words: word-final n, m and ng, an h after a consonant ("up high"), a final v running into the next word ("alive" heard as "a little"), and the r of "Road". The bridge, in quarter notes, passed in every take. Five rounds brought it to about 25, but never to PASS. Put consonant-heavy syllables on notes of at least about 0.4 s, or choose a slower tempo, and check the score's shortest syllables before rendering.

## The singer (SoulX-Singer)

Sing in score mode with the exact pitches, about 20 s per render, and treat every render as one take that has to pass the checks.

- **Settings:** score mode, `pitch_shift 0`, no auto-shift. Each target lists duration, text, phonemes, pitch and note type (1 rest, 2 new syllable, 3 continuation), with a 0.5 s silent lead-in and a 0.4 s tail.
- **Segment size:** half a verse or half a chorus (16 bars, about 20 s), split at a rest. One render takes about 6 minutes on the CPU and 5.7 GB of memory.
- **Voice:** the crooner prompt (`pipeline/singer/voice/prompt.wav` + `prompt.json`), made from a Demucs-cleaned ElevenLabs a cappella with `build_prompt_meta.py`.
- **Seeds:** the model starts from random noise. Always render through `seeded_soulx.sh`, with a different seed for every take; the same seed gives an identical take.
- **Takes:** render each chorus separately rather than pasting one three times, so a flaw can't repeat. Re-render any part that fails a check and keep the cleanest take.
- **Known weak spots:** the lowest note (A2) at the end of "Dai-sy", and the long tied "-riage" that breaks in almost every take. Repair such a break by stretching the vowel sung just before it, only on notes of 0.6 s or more whose syllable ends in a vowel or voiced sound.
- **Never splice the first note** to fix an early entry; that splice left a 0.2 s break.
- **What helped with dropped sounds at a fast tempo** (Windows Down): doubling the dropped sound in the singer part ("live" L-AY1-V-V, "-ing" IH0-NG-NG) brought "alive" and "Racing" through. Giving "-ing" and "home" a quarter note in the score fixed most of them. New seeds alone did not: the same spots failed in every take.
- **A voice sample from a full-song model:** Mureka V9 asked for "a cappella" still added a band, and its unaccompanied opening was scat ("doo-doo"). The prompt came from the Demucs-separated first sung phrase (7.3 s). Its word times came from a transcription of the whole file, because a transcription of the short cut lost the last line.

## The band (ACE-Step)

Generate the band from a chords-only guide built from the score's accompaniment, and never let it fall silent.

- **Guide:** the score's left hand plus the right hand's chords (never the melody), rendered as plain piano, transposed to the song's key. Any melody line in the guide gets sung or hummed by ACE-Step ("aah", "buh"), even in instrumental mode.
- **Settings:** task `cover-nofsq`, strength 0.5, seed 7, `instrumental=True`, bpm, key and time signature of the song, and a caption for the style (1920s waltz band, no vocals). At 0.35 the chords drift into wrong minor chords; at 0.7 it just copies the guide.
- **Fill the stop bars:** where the score stops the band (a stab, then silence), keep the chord sounding softly on the remaining beats (`FILL_STOPS=1`). Otherwise the band drops to digital silence, which sounds like an edit.
- **One block per strophe:** generate intro + verse + chorus + interlude + 4 verse bars once (80 bars, about 13 minutes), then build the whole song from it. Keep the generated block: the same seed plays the same band again, but not bit for bit (correlation 0.9995). Seams sit on a bar line inside the verse, where both sides play the same chords.
- **Room:** a 1.5 s room reverb on the band (wet 0.4) plus a longer 2.6 s tail on the intro, interludes and ending, so stabs ring out instead of stopping dead.

## Assembly and timing

The principle: never stretch or re-time the inside of a phrase. Move whole phrases, and make every rest of the score silent without cutting into a word.

- **Parts.** Render each part (about 8 bars, 20 s) with a 0.5 s lead-in and place it on the song timeline by that lead (`assemble_vocal.py`).
- **Phrases move as a whole.** A phrase is the notes between two rests of at least 0.15 s. Each phrase is cut at the middle of the rests around it and moved by minus its median vowel lag, at most 100 ms either way, with 10 ms fades at the cuts (`phrase_shift2.py`).
- **A word after a rest may start at most its lead-in early:** 30 ms plus 50 ms per leading consonant, at most 150 ms before the note. If it starts earlier, its start is moved later by taking the same amount out of the steady middle of its own first vowel: one splice, aligned to the pitch period, placed where both sides match best, with a 30 ms crossfade. At most 300 ms, and at most 35% of the note. Nothing after the splice moves.
- **A word after a held note** (no rest in the score) may come in up to 120 ms early, as singers naturally do. Beyond that, the held note is lengthened by repeating a piece of its own steady vowel, and the early word's vowel is shortened by the same amount (`fix_early_word.py`). The singer's own break moves along unchanged. If the vowels are too short or a splice matches below 0.8, render a new take instead.
- **Rests.** Fade out 60–120 ms after the written end of the note, stay silent until 30 ms before the next word's lead-in, then fade in over 30 ms. Do this per part, and then once more on the whole assembled track (`enforce_rests.py`), because the rest between two parts belongs to neither part.
- **A rest gate must never cut a word's start.** Every gate reports any word start it cuts by more than 20 ms. Fix those by moving the word as above, never by gating harder.
- **Stutter repair** (stretching the vowel over a break inside a held note) is only for a break followed by the same vowel continuing. Never use it over the syllable's ending consonant or the next word: it once erased the "-dge" of "marriage" and the start of "I".
- **Not allowed:** time-stretching whole takes onto the beat, nudging word fragments, splices across the start of a word.
- **Fix the score target before the audio.** When the singer ends a held note early and jumps into a vowel-initial word ("marriage, I"), carry the held note's ending consonant onto that word in the target ("marria" + "dge-I"), as with "lamps as well", and render again. New seeds alone repeated the fault; the carried consonant put "I" on its beat.
- **Takes can be joined only inside a rest** (`comp_takes.py`), where both takes are silent. That keeps a good phrase when another phrase of the same take has a wrong note.
- **Breath is not part of a word.** Before a word that starts with a vowel ("It", "I"), unvoiced noise in its lead-in is a breath. The rest gate stays closed until the voice itself starts (15 ms fade-in); otherwise it opens in the middle of the breath and leaves a snippet of hiss starting abruptly out of the silence (`enforce_rests.py`).
- **A swallowed consonant means a new take.** When the consonant check fails, render the part again from the corrected target and keep the take that passes every check; never boost the consonant afterwards.
- **Check the score data's words.** The pronunciation dictionary's first entry can be the wrong word for the song: "lead" came out as "led", "use" as the noun "yoos". List every lyric word with more than one dictionary entry and set the right one in `PRON`.
- **A rare good phrase is kept by joining takes.** The singer usually melts the "t" of "built" into the "f" of "for" (only 2 of 9 takes kept it). Take that phrase from a take that has it, joined in the rest before it; a cut where the rest gate silences the track anyway is safe even over a breath (`comp_takes.py`).
- **Check the lyrics before anything is rendered** (`lint_lyrics.py`; both builders run it first and refuse to build when it fails). It stops a syllable that starts with "ng" or with an illegal cluster ("lo-nging" must be "long-ing"), and any word whose dictionary entries are different words ("led"/"leed", "yoos"/"yooz", "PERmit"/"perMIT") until the right one is set in `PRON` or confirmed in `PRON_OK`. It also lists ending consonants before vowel-initial words as candidates to carry over. The render wrapper refuses any singer part with a syllable starting with "ng".
- **A fix take must leave the rest of its line as it was.** Compare every sound of the line with the old take, not only the sound being fixed: the first "longing" take fixed the word but sang "to" as "tuh" and a "sh" 16 dB weaker.
- **A take is judged line by line.** Each new take fixed one word and broke another ("trip" held but "You'll" became "You"; "brake" held but "do" came early). Keep the best take for each line between two rests and join them in the rests.
- **Re-render one line, not the whole part** (`line_target.py`, then `place_line.py`): about a third of the time. Give the line its context: the end of the line before (with its rest) and the rest after it plus the first notes of the next line are rendered too and thrown away. Without them the singer treats the line's end as the song's end and sings its last consonant late, into the silence, where the rest gate removes it ("despise" lost its "z", "life" its "f").
- **A sound the singer drops in every take can be doubled in the singer's part.** Four takes of "road's" sang "rose"; written R-OW-D-D-Z the "d" came out clear. "or woe" sang "oh oh" in six takes; with AO-R-R and W-W-OW both the "r" and the "w" came back. Try new seeds first; double only the sound that keeps going missing.
- **Correcting one note's pitch** (`fix_note_pitch.py`, Praat PSOLA on that note only, 30 ms ramps, crossfaded back) is the last resort: only when no take sings the line right otherwise (seven takes of "wheel or woe" each put "will" or "by" 0.7-1.1 semitones off), only for 0.3-1.5 semitones, and followed by every check.

## The video

The whole song is one lip-sync render: one face, no joins. While the band plays alone he listens with closed lips; every band-only stretch, voice start and cut is checked.

- **One shot, not joined blocks:** different video models draw the face differently (shading, cheeks, brows). A MAGI-2 intro joined to the lip sync in the same framing morphed his face at the cut (the user: "looks pretty bad"), and a hard cut would jump. So InfiniteTalk renders the whole song in one go (it takes up to 600 s) from the closed-lips singer picture and the full dry vocal, silent where the band plays alone. A separately generated band clip is only used as a real camera cut to a different shot (a wide shot of the band, say), never in the singer's framing.
- **Lip sync:** InfiniteTalk at 480p on the whole song (formerly blocks of verse + chorus, about 80 s each), the dry vocal at a public link, the singer image invented (never a real person). Keep the prompt that lets him be expressive; a fault in one spot is fixed with a new seed, not a calmer instruction.
- **A spot is patched, not the whole block:** the patch renders from the old clip's own frame just before the fault, so its start is seamless, and it joins back where both clips look most alike.
- **No still pictures:** the intro, interludes and ending move: in the one-shot he listens, smiles and sways while the band plays; a separate band shot is generated video (MAGI-2).
- **He never talks while the band plays alone; acting natural is fine:** lips closed or still, a closed-mouth smile, blinking, swaying, a breath before he sings. The prompt says so, and `check_video.py` fails a band-only part when the lips open and close like words (2 cycles within 2.5 s) or stay apart through most of it while moving. The first intro, lips apart all 9.5 s, read as talking.
- **Band-only clips start and end on closed lips:** a clip aimed at an open-mouth frame drifts toward it and looks like talking, whatever the prompt says (the second intro, told "lips closed", talked from 0:06). If the singing clip starts with an open mouth, the band-only clip ends on that frame with closed lips (only the mouth taken from an image edit, `mouth_from_edit.py`).
- **The last frame before a cut is the first frame after it, and the lips stay closed until the voice:** blending the closed-lips intro into the open-mouth singing frame in 0.1 s looked like a snap: the mouth opened at the cut, 0.43 s before "There". Now the singing clip's silent lead-in gets the same closed lips (`close_mouth_lead_in.py`, moved with the head, handed back to the clip's own mouth over the 3 frames before the voice), so both clips meet on one frame. That fixed the mouth, not the face: the blend between the two models' faces still read as a morph (see the one-shot rule). `check_video.py` fails lips apart earlier than 0.2 s before the voice at a cut (MOUTH OPEN EARLY); within one continuous shot one breath before the voice is natural (the one-shot parts his lips once, 0.6 s before "There"), more than one opening fails (MOUTH MOVES BEFORE THE VOICE) and a cut where the picture changes over 3 times more than between neighbouring frames (PICTURE JUMP).
- **Rigid props stay still:** generated video makes the microphone wobble and its mesh shimmer (the user saw it flicker at 0:05-0:07); the still microphone from the singing frame is pasted over it with a soft edge (`still_props`).
- **No color jump at a cut:** a generated clip is graded its own way (the first intro jumped by Delta E 3.0 into the singing). Every generated clip gets the singing clips' colors (a per-channel LUT from the frames that meet at the cut), and `check_video.py` fails any cut over Delta E 2.5 or brightness 2.0.
- **Same sharpness:** generated clips come at 1080p, the lip sync at 480p; the generated ones are brought down to the lip sync's detail so the cut doesn't jump in sharpness.
- **Prices from the billing, not the list:** MAGI-2 charges by length (10 s at 1080p = 2,400 credits, though the list says 1,200).
- **Every link, task and credit** goes into the song's `video/<pipeline>/sources.json`, and every downloaded clip into git (result links expire after 30 days).

## Checks before delivery

Every check runs on the whole assembled track, not only on each part, since seams between parts hide faults that no part shows. A failed check means fixing the part or rendering a new take, never delivering with a note.

| Check | Passes when | Script |
| --- | --- | --- |
| Pitch | Every note within 0.6 semitone of the score, measured on the take before any timing edit (the edits move notes but never change pitch, and a window at score time misreads a short note that has moved) | `measure_timing.py`, `pitch_detail.py` |
| Stutters | No restart on the same pitch inside a held note (gap of 40 ms or more, 15 dB drop, same pitch within 0.5 st). Known false flags on early next-syllable glides ("it", "if", "won't", "I") are cleared by tracing the level every 10 ms | `find_stutters.py` |
| Pauses | Every rest of 0.15 s or more is at least 70% quiet (25 dB under the singing level) between 80 ms after the rest starts and the next word's lead-in | `check_pauses.py` |
| Word starts | No word start cut by a rest gate by more than 20 ms, in any part and on the whole track | `phrase_shift2.py`, `enforce_rests.py` |
| Breaks between words | Every silence of 40 ms or more in the raw take is still there, within 160 ms | `check_word_gaps.py` |
| Words after held notes | None starts more than 120 ms before its lead-in | `find_early_words.py` |
| Timing | Median vowel lag within 30 ms; 90% of notes within 150 ms | `timing_wide.py` |
| Splices | Every splice matches at 0.8 or better | reported by the fixing scripts |
| Silences in the mix | No near-silent gap of 120 ms or more (24 dB under the median) | `scan_gaps.py` |
| Band | Chords follow the guide | `check_band_vs_guide.py` |
| Glitches | High-frequency glitch frames at most 5% above the raw takes, none at an edit; trace every new event, since the detector also counts a rest gate fading a quiet tail into digital silence | `glitch_check.py` |
| Consonants | Every hissing consonant (s, z, sh, zh, ch, dge, and the softer f, th) can be heard: its loudest hiss-dominated frame is at most 11 dB (f, th: 10 dB) under the song's median for its kind. Hiss-dominated means the high band within 8 dB of the whole sound, for the soft f and th within 3 dB: a breath after the word or the next word's start is noise 4-7 dB under the whole and passed for the missing "f" of "wife" (v12, 1:38.75). An ending consonant counts up to 0.12 s after its note, so one sung onto the next word still counts. Voiced v and th ("love", "the") and stops are not measured | check_consonants.py |
| Every sound | A speech-sound recognizer (wav2vec2-lv-60-espeak-cv-ft) lines up every sound of the lyrics and reports any it cannot hear, and vowels it hears as another vowel. A flag fails the song only when a second, independent measure agrees: the hiss check for s, z, sh, ch, dge, f, th; the voice's own vowel resonances plus the glide test (an "I" rises 400-560 Hz, a plain vowel does not) for vowels; the upward jump of the second resonance for "y", its dip for "w", a level dip of 6 dB for v, th and the rest; for a word-final stop, the same word in the same line sung elsewhere. Normal singing is not flagged: opened held vowels, sung final l and r, unreleased final stops. Everything else is listed as a note | check_phonemes.py, verify_vowels.py, verify_consonants.py |
| Held notes | Every note of 0.6 s or more that runs into the next word is sung through at least 70% of its length (and not 25 points under the song's median, about 95%). Caught "brake" (62%) and "trip" (52%), sung as clipped "brayk-hh" and "trip-" with hiss or silence filling the note | check_held_notes.py |
| Words | Every lyric word is heard as that word: the transcriber (with word times) hears a different word AND the speech-sound recognizer misses one of its sounds = fail. Words that sound the same count as the same (brake/break). Caught "You'll" sung as "You", "built" as "bill" and "longing" as "lolling in"; the transcriber alone guesses from context, the recognizer alone skips a sung "l". A word heard differently or not at all is listened to again on its own (2 s around it) before it can fail, since a long transcription sometimes drops words | check_words.py |

At every spot that was edited, trace the voice level every 10 ms before and after the edit and compare it with the raw take.

**The verdict decides, not a reading of the report.** `pipeline/rebuild_vocal.sh` ends with `verdict.py`, which reads every line of the report: any step or check that failed, in any part or on the whole track, and any step that printed no summary (crashed or killed), makes it FAIL. Only PASS is delivered. v11 went out with "on" (4:12.50) cut by 80 ms: the fault was printed in its part's section, while the whole-track line said 0 cut. Pitch, stutters, timing, glitches and gaps in the mix are still checked by hand (`docs/pipeline.md`, step 6); a new check goes into the rebuild and into `verdict.py`.

## Machine and reliability rules

- **A delivered variant is frozen; an experiment is a new variant.** Each generation of a song lives in
  `songs/<song>/variants/<name>/` with a `recipe.json` (each step's model and settings, what it is based on and
  reuses, credits). The scripts refuse to write into a frozen variant unless `REBUILD_FROZEN=1`, which is only
  for proving a bit-identical rebuild; a variant that reuses another's folder by a link can't overwrite it by
  accident. Every experiment gets a line in the song's experiment log, with the user's verdict.
- **One heavy job at a time.** Every model run and every analysis goes through `heavy.sh`, which takes a lock. The singer needs about 5.7 GB of the 7 GB, so nothing else heavy may run beside it.
- **A memory kill must never pass unnoticed.** A kill shows as exit code 137. `heavy.sh` re-runs the job up to three times, and every wrapper passes on the real exit code. Check the exit code of every step before using its output.
- **A distinct seed for every take** (`seeded_soulx.sh`). The same seed gives an identical take.
- **Background jobs** use absolute paths, `nohup` and one log per job. A program left running after a reply ends is stopped a few minutes later, so a render must finish within the turn, or be checked and re-run.
- **Disk.** The volume is about 90% full. Delete the models and intermediate audio of dropped experiments; keep the scripts, the best takes and the delivered mixes.
- **Python and models.** Every script reads the install paths from `pipeline/env.sh`: `$PY` (ACE-Step's venv; the system Python lacks `soundfile`) for checks, timing and band, `$OMR_PY` for the score reader and the song builders.
- **Swap.** The workspace can drop the 6 GB swap file; `heavy.sh` turns it back on before every heavy job and warns if it can't. Without swap a render can be killed.
- **Downloads.** Retry a cut-off download with a time limit, and test an archive before unpacking it.
- **Even a small Python step goes through ****heavy.sh**** while the singer renders.** A 300 MB model lookup run beside a render caused a memory kill (the guard re-ran it).

## Dead ends

Tried, measured or heard, and worse than the current method. Do not repeat them. The scripts named here are no longer in the tree; they are in the tag `archive-2026-11-29`.

| Tried | What went wrong |
| --- | --- |
| Time-stretching takes onto the beat (WSOLA, `align_vowels.py`) | Smears the breaks between words, so the singer runs straight into the next word |
| Nudging word fragments separately (`nudge_words.py`) | Pieces inside one word drift apart and open gaps ("sy") |
| Splices across the start of a word (`fix_entry`) | Left a 0.2 s hole at "You'll" |
| Rest gates alone | Silently cut off the start of early words, up to 150 ms of "Daisy" |
| Stutter repair over an ending consonant or the next word | Erased the "-dge" of "marriage" and the start of "I" |
| The same seed for several takes | Identical takes |
| Silent stop bars in the band | Digital silence, heard as a cut; fill them with soft chords (`FILL_STOPS`) |
| The melody inside the band guide; band strength 0.35 or 0.7 | Band too loose or too stiff; use chords only, strength 0.5 |
| Native German through voice conversion; German phoneme set v2 | Did not sound German; German v1 stays the best |
| YouTube recordings as a source | Not allowed; use public-domain printed scores or open-access discs |
| Restricted DNB discs | Return 403; only open-access or public-domain-marked discs download |
| Judging consonants by their high-band level alone | A sung vowel has energy above 3 kHz too, so a missing "dge" still passed; only frames where the hiss dominates the sound count |
| Counting noise within 8 dB of the whole sound as a soft "f" | The breath after "wife" passed for its "f": v12 was delivered singing "why" (the user heard it). The recognizer had flagged it, and the hiss check overruled it; f and th now need the hiss within 3 dB |
| A speech recognizer alone on sung audio | 77 of 816 sounds flagged, nearly all normal singing; it needs singing rules and a second measure |
| Simple LPC formant picking on the singing voice | Implausible values (an "oo" at 2000 Hz); use Praat's Burg tracker |
| A closure-or-burst test for final stops | Looked in the wrong place when the model placed the missing sound early, and read the end of an "f" as a burst |
| A band-only clip from another video model (MAGI-2) joined to the lip sync in the same framing, blended over 0.1 s | Each model draws the face its own way; the blend morphs one face into the other ("looks pretty bad"), a hard cut jumps. Render the whole song in one lip sync, or cut to a different shot |
| Doubling the t of "to-" after "home" (Windows Down) | Heard as "until the night" |
| Doubling the m of "home" before "to-night" | Heard as "homes in the night" |
| A 60 ms gap or a 16th rest before "high" after "up" | The h stayed missing in all of about 12 chorus takes |
| New seeds alone for sounds dropped at a fast tempo | The same spots failed in every take; change the singer part or the rhythm |

## Scripts

| Script | What it does |
| --- | --- |
| `songs/<song>/build_song.py` | Score and lyrics to every note (`build/song.json`), the singer parts and the band guide; runs the lyrics check first |
| `pipeline/lint_lyrics.py` | Checks the lyrics, syllable splits and dictionary picks of a song builder before rendering; exit code 1 on any error |
| `pipeline/singer/seeded_soulx.sh` | Sing a singer part with a fixed seed; real exit code; refuses a syllable starting with "ng" |
| `pipeline/heavy.sh` | Lock so only one heavy job runs; re-runs a job killed for lack of memory |
| `pipeline/singer/line_target.py`, `place_line.py` | Singer part for one line with its context; put the rendered line into its part between the rests around it |
| `pipeline/singer/comp_takes.py` | Joins two takes of a part inside a rest, refusing if either take is not silent there |
| `pipeline/singer/fix_note_pitch.py` | Last-resort pitch correction of one sung note (0.3-1.5 semitones) |
| `pipeline/singer/assemble_vocal.py` | Place the parts on the song timeline |
| `pipeline/timing/phrase_shift2.py` | Move whole phrases onto the beat, fix early entries after rests, enforce rests per part |
| `pipeline/timing/fix_early_word.py` | Fix a word that comes in more than 120 ms early after a held note |
| `pipeline/timing/enforce_rests.py` | Enforce every rest on the whole track, including the seams between parts |
| `pipeline/timing/repair_stutter.py` | Stutter repair; only after a same-vowel check (see Assembly and timing) |
| `pipeline/rebuild_vocal.sh` | The whole vocal chain for all parts of a song, every whole-song check, and the verdict |
| `pipeline/check_line.sh` | Every check on one line of a new take, after the same timing steps |
| `pipeline/checks/verdict.py` | PASS or FAIL from the whole rebuild report |
| `pipeline/checks/check_pauses.py`, `check_word_gaps.py`, `find_early_words.py`, `find_stutters.py`, `timing_wide.py`, `measure_timing.py`, `pitch_detail.py`, `scan_gaps.py`, `glitch_check.py`, `check_band_vs_guide.py` | The checks in the table above |
| `pipeline/checks/check_consonants.py` | Flags hissing consonants that are missing or too weak; with --strong= and --weak= it judges a single take against the whole song's limits |
| `pipeline/checks/check_phonemes.py` | Every sound of the lyrics, with the second opinions; --json saves the model's results, --from-json re-judges them without the 7-minute model pass |
| `pipeline/checks/verify_vowels.py`, `verify_consonants.py` | The second opinions from the sound itself (Praat): vowel resonances and glide; y, w and level dips |
| `pipeline/checks/check_held_notes.py`, `check_words.py` | The held-note and word checks in the table above |
| `songs/<song>/assemble_band.py`, `make_band.sh`; `pipeline/band/band_room.py`, `local_room.py` | Band from the reused block, room reverb, longer tails in intro, interludes and ending |
| `pipeline/band/mix_song.py`, `pipeline/mix.sh` | Mix vocal and band (vocal −17 dB, band −22 dB), clean and vintage versions |
| `pipeline/video/assemble_lipsync.py`, `check_video.py`, `close_mouth_lead_in.py` | Lip-sync and generated clips on the song timeline, colors matched, mix underneath; the video checks (talking, lips closed until the voice, color and picture at cuts) |
| `pipeline/lyrics/make_subtitles.py` | Timed lyrics as separate files: SRT captions and word-by-word ASS karaoke |
