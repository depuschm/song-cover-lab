# Models for the song-cover-lab pipeline, ranked

Research of 30 Nov 2026, local and cloud models, up to 10 per step. The live copy of this document is
https://claude.ai/artifact/MA7AnvCdWLa8EY3PcA3JN1; this file is its snapshot in the repository. How a swap is tried:
[pipeline.md, "Swapping models and other starting points"](pipeline.md#swapping-models-and-other-starting-points).

## Summary

What we use today is still at or near the top where it plugs in. MAGI-2 leads the image-to-video arena, InfiniteTalk gave the best long lip sync, and SoulX-Singer is the only singer that runs here unattended. The cheapest real gain is free: [audio.cpp](https://github.com/0xShug0/audio.cpp) runs the same SoulX model natively on the CPU. Most of the strongest new open models (YuE2, MuLaCover, VocalRender, LongCat-Video-Avatar) need a GPU this workspace lacks, and several are licensed for non-commercial use only. None sings German from a score well yet: LAION's Humaneness singer is experimental, and Synthesizer V's German is in beta.

| Step | Today | Best free swap to try | Best paid or cloud swap |
| --- | --- | --- | --- |
| Score reading | homr | copisteria as a second reader | rokot-omr-2b (non-commercial, GPU) |
| Voice | ElevenLabs Music v2 sample | SoulX-Singer-SVC, or your own voice | Mureka V9 and Lyria 3 Clip samples (exp01) |
| Singer | SoulX-Singer | SoulX-Singer in audio.cpp | Synthesizer V Studio 2 Pro ($99, desktop) |
| Band | ACE-Step 1.5 | A MIDI band with a soundfont | YuE2 or MuLaCover on a GPU; text-to-music models don't follow the chords |
| Checks | wav2vec2, faster-whisper, pYIN | HeartTranscriptor, RMVPE | – |
| Lip sync | InfiniteTalk 480p | LongCat-Video-Avatar 1.6 (GPU) | InfiniteTalk 720p |
| Band shots | MAGI-2 | LTX-2.5 (GPU) | Kling 4.0, Seedance 2.5 |
| Upscaling | none | SeedVR2 (GPU) | Render at 720p instead |

## How the ranking works

Each step gets a ranked list of up to 10 models, local and cloud, judged in this order:

1. **Does the job here.** Covers keep the printed melody, so a model must follow the given notes, chords or audio, or it ranks low however good it sounds.
2. **Quality.** Blind listening or viewing tests where they exist, otherwise reviews.
3. **Fit.** Whether the pipeline can drive it: a script here, an API (GlobalGPT or the vendor), or only a desktop editor.
4. **Cost and rights.** Free and open, credits per song, licensed voices and training data.

**Where it runs** (column "Runs" in every table):

- **Workspace**: this 8 GB CPU machine. Small models only, minutes to hours per song.
- **GPU**: a computer with an NVIDIA card, 12–24 GB or more for most open singing and video models (yours, if it has one).
- **Cloud**: GlobalGPT or the vendor's API or app, paid per use.
- **Desktop app**: Windows or macOS software with an editor; usable through exported MIDI or MusicXML and the WAV coming back.

★ marks what the pipeline uses today. Every step says what it **plugs in as**: what it takes in and what it must hand on.
Any model in that step's table can be swapped in without touching the rest.

## Singer: sings the given notes and words

**Plugs in as:** in, one singer part (notes, sounds, durations from `build/song.json`, today as `build/target_*.json`) plus the voice sample; out, one WAV per part on the beat in `takes/<part>.wav`. Then `check_line.sh` and the gate judge it like any SoulX take. A singer that reads MIDI or MusicXML plus lyrics needs only a small converter from `song.json`.

The commercial desktop singers sound best, but they need a manual round trip. SoulX-Singer is the only one here that runs unattended in the workspace. The cheapest swap to try is the same SoulX model on a faster native runtime.

| Rank | Model | Runs | Languages | Follows the notes | Cost, licence | For this pipeline |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | [Synthesizer V Studio 2 Pro](https://dreamtonics.com/?p=111) | Desktop app | EN, JA, ZH, Cantonese, ES, KO; [German only in beta](https://en.wikipedia.org/wiki/Synthesizer_V), [weak](https://gearnews.com/?p=215693) | Yes, MIDI + lyrics | [$99](https://www.pluginboutique.com/products/17506) + voices | Best control and sound. Export the part, render on your computer, put the WAV back in `takes/` |
| 2 | [ACE Studio 2](https://bedroomproducersblog.com/2025/12/18/ace-studio/) | Desktop app | EN, ZH, JA, KO, ES, IT, FR, PT | Yes, MIDI + lyrics | $398 or $528 | 140+ royalty-free voices; same manual round trip |
| 3 | ★ [SoulX-Singer](https://github.com/Soul-AILab/SoulX-Singer) | Workspace (CPU) | EN, ZH, Cantonese | Yes, score or melody | Free, Apache-2.0 | Runs every take, check and re-take unattended; copies the voice sample |
| 4 | SoulX-Singer in [audio.cpp](https://github.com/0xShug0/audio.cpp) ([GGUF, q8](https://huggingface.co/audio-cpp/SoulX-Singer-GGUF)) | Workspace (CPU), native C++ | Same | Yes; [reads SoulX's own part files](https://github.com/0xShug0/audio.cpp/blob/HEAD/docs/models/soulx_singer.md) | Free | Same model without Python, quantized; may be lighter and faster on the 8 GB machine. Output won't be bit-identical, so a new variant. Untested |
| 5 | [VocalRender](https://huggingface.co/pymaster/VocalRender) (Jul 2026) | GPU, ~9.5 GB checkpoints | Card lists Chinese | Yes, score-native | Free, Apache-2.0 | Newest open score renderer; voice from a 2–8 s sample |
| 6 | [YingMusic-Singer-Plus](https://huggingface.co/ASLP-lab/YingMusic-Singer-Plus) | Open weights; hardware not checked | ZH, EN | Copies the tune of a sung or rendered clip, no score needed | Free, CC BY 4.0 | Could re-sing a finished take with new words or another timbre while keeping its tune; 44.1 kHz |
| 7 | [Humaneness Singing Voice 0.1 Alpha](https://huggingface.co/laion/Humaneness-Singing-Voice-0.1-Alpha) (LAION, 18 Nov 2026) | GPU (4.1B) | EN, **DE**, NL, FR, ES | Score input experimental; often sings a different tune | Free, CC BY 4.0 | The only open singer with German; too loose for covers today |
| 8 | [VOCALOID 6](https://en.wikipedia.org/wiki/Vocaloid_6) (VOCALOID 7 out 11 Nov 2026) | Desktop app | JA, EN, ZH | Yes | Paid | Mature; character voices rather than a natural crooner |
| 9 | [DiffSinger](https://github.com/MoonInTheRiver/DiffSinger) in [OpenUtau](https://www.github.com/fishaudio/OpenUtau) | Desktop app (Win, macOS, Linux; also a mobile app) | Many, through community voicebanks | Yes | Free; each voicebank has its own licence | Quality depends on the voicebank; your own voice can be trained |
| 10 | [Cantai](https://www.scoringnotes.com/news/cantai-now-sings-straight-from-dorico/) | Plugin in MuseScore Studio, Dorico, Sibelius | EN, ES; [German in the works](https://forums.steinberg.net/t/cantai-expectations/965733/399) | Yes, straight from the notation | $9.99 a month or $149 lifetime | Classical voices; early reviews mixed |

Also seen on GitHub and Hugging Face, not ranked: [TCSinger 2](https://github.com/AaronZ345/TCSinger2) and StyleSinger (research code, no ready voices), [mame-singer](https://huggingface.co/kizuna-intelligence/mame-singer-oss) (weights non-commercial), TriStream-SVS-300M (an architecture release), and an [OmniVoice singing fine-tune](https://huggingface.co/ModelsLab/omnivoice-singing) (a speech model with a `[singing]` tag; it takes no notes). Full-song models (Suno, Mureka, ElevenLabs Music, Lyria) write their own melody, so they can't sing a printed one.

## Voice: the timbre the singer copies

**Plugs in as:** a clean a cappella sample of about 10–30 s at `pipeline/singer/voice/prompt.wav`; nothing else changes. A voice converter plugs in after the singer instead: in, the finished vocal; out, the same vocal in another voice. The gate then runs again on the converted vocal.

Voices must be generated, your own, or used with consent; never an imitation of a real singer. Your own recording is always an option and has the clearest rights.

The ratings come from the [Artificial Analysis vocal blind test](https://artificialanalysis.ai/music/leaderboard/vocals) (Elo, November 2026).

| Rank | Model | Kind | Runs | Quality signal | Cost | For this pipeline |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Mureka V9.5 / V9 | Sample generator | Cloud; V9 on GlobalGPT | Vocals 1101 / 1063 | Credits | Best-rated vocals on our platform; planned as exp01 (Mureka V9 + Lyria 3 Clip, about 283 credits, not approved yet) |
| 2 | [ACE Music v1](https://alphasignal.ai/news/ace-studio-s-ace-music-v1-beats-suno-to-top-ai-music-leaderboard) | Sample generator | Cloud (ACE Studio); not seen on GlobalGPT | Vocals #1, 1160 | Free tier | Top-rated singing; needs its own account |
| 3 | Suno v6 | Sample generator | Cloud (Suno) | Vocals 1144 | Subscription | Very good; separate account, no GlobalGPT route seen |
| 4 | Lyria 3.5 / Lyria 3 | Sample generator | Cloud; Lyria 3 Clip on GlobalGPT | Vocals 1050 | Credits | Second sample for exp01 |
| 5 | ★ ElevenLabs Music v2 | Sample generator | GlobalGPT | v2.5 ranks 8th, 1016 | 208 credits | Today's voice; its sample worked (chroma match 0.997) |
| 6 | SoulX-Singer-SVC | Converter | Workspace; [also in audio.cpp](https://huggingface.co/audio-cpp/SoulX-Singer-GGUF) | Same family as our singer | Free | Re-voices a finished vocal; needs no lyrics or notes ([docs](https://docsearch.algolia.com/mcp/docs/repo/soul-ailab/soulx-singer)) |
| 7 | [Seed-VC](https://github.com/Plachtaa/seed-vc) (singing model) | Converter | Workspace (slow) or GPU | [Beat RVC v2 in its own singing test](https://huggingface.co/spaces/soiz1/seed-vc3/blob/main/EVAL.md) | Free | Zero-shot from a 1–30 s reference |
| 8 | [Kits.ai](https://kits.ai/features) | Converter | Cloud, web; API on request | Licensed artist voices, your own trained voice | [$8–$40 a month](https://www.soundverse.ai/soundverse-vs-kits-ai) | Licensed voices; consent clear by design |
| 9 | [RVC](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI) / [Applio](https://github.com/IAHispano/Applio) | Converter | Workspace or desktop | Most-used open converter (39k stars) | Free | Train on about 10 minutes of your own voice |
| 10 | [HQ-SVC](https://github.com/ShawnPi233/HQ-SVC) (AAAI 2026) | Converter | GPU | Zero-shot; also voice super-resolution | Free | Research code |

Also seen, not ranked: [DDSP-SVC](https://github.com/yxlllc/DDSP-SVC) and diff-svc (trained per voice), R2-SVC (research, built on Seed-VC), MeanVC (speech only).

## Band: plays the song's chords on its tempo

**Plugs in as:** in, the song's tempo and chords (`build/band_block_guide.wav`, a chords-only piano guide, or `build/song.json` for a MIDI band); out, one band recording on that grid, `band/band_room_final.wav`. `check_band_vs_guide.py` judges any of them, so a swapped band is held to the same check.

Only a model that takes the chords (a guide, MIDI or a chord plan) can be checked against the score. The Daisy Bell study ([`studies/daisy-bell-models/`](../studies/daisy-bell-models/README.md)) measured this: Mureka V9 and ACE-Step, even ACE-Step's cover of our own recording, all sang their own tune. Text-to-music models write their own harmony, so they suit new songs better than covers.

| Rank | Model | Runs | Follows the chords | Quality signal | Cost, licence | For this pipeline |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | ★ [ACE-Step 1.5](https://github.com/ACE-Music/ACE-Step-1.5), turbo | Workspace (CPU, about 13 min) | Yes, plays over the chords-only guide | 15k GitHub stars, very active | Free | Today's band; passes `check_band_vs_guide.py` |
| 2 | MIDI band through virtual instruments ([FluidSynth](https://www.fluidsynth.org) or sfizz with a soundfont, or MuseScore with Muse Sounds) | Workspace | Exactly, note for note | Only as good as the samples | Free | Exact chords every time, but sounds less alive. Easiest free experiment |
| 3 | [YuE2-3B](https://github.com/multimodal-art-projection/YuE) (Sep 2026) | GPU, 24 GB | Yes, from a melody-and-chord ABC plan you can supply | On par with Suno v5/v6 on WildSongBench | Free, [CC BY-NC 4.0](https://huggingface.co/m-a-p/YuE2-3B) (non-commercial) | Plays our chord plan and can also sing: a whole cover in one model |
| 4 | [MuLaCover](https://github.com/HeartMuLa/MuLaCover) (HeartMuLa) | GPU (Linux, NVIDIA), or online at heartmula.com | Yes, from melody and chord MIDI | No blind-test rating yet | Free, CC BY-NC 4.0 | Cover from our MIDI, restyled by a text prompt |
| 5 | Suno v6 | Cloud | No, style prompt only | [Instrumental #1, 1148](https://artificialanalysis.ai/music/leaderboard/instrumental) (Nov) | Subscription | Best sound; the harmony is Suno's own |
| 6 | Mureka V9.5 / V9 | Cloud; V9 on GlobalGPT | No | Instrumental 1084 (V9.5, Nov) | Credits | Same limit |
| 7 | Lyria 3 Pro | Cloud (Google) | No | Instrumental 1117 (September snapshot) | Credits | Same limit |
| 8 | ElevenLabs Music v2 | GlobalGPT | No | Instrumental 8th, 1058 (September snapshot) | Credits | Same limit |
| 9 | [LaDA-Band](https://github.com/Duoluoluos/LaDA-Band) (ACM MM 2026) | GPU | Follows the dry vocal, not the chords | Research | Free | A band generated from our finished vocal; `check_band_vs_guide.py` decides if it fits |
| 10 | [HeartMuLa-oss-3B](https://github.com/HeartMuLa/heartlib), Tencent SongGeneration v2 | GPU | No | HeartMuLa says its internal 7B is close to Suno | Free | Full songs with their own melody |

Also seen, not ranked: [MPEcho](https://github.com/YatingMusic/MPEcho) (ISMIR 2026: cover songs on ACE-Step that keep melody and sounds; training code out, no ready weights found), [SegTune](https://github.com/KlingAIResearch/SegTune) (section-by-section control of a song), VersBand.

## Score reading: printed page to notes

**Plugs in as:** in, page images of the printed score (`pdftoppm`, 300 dpi); out, MusicXML in `score/`. `build_song.py` reads it, checks the lyrics first and fixes misreadings in code, with a comment for each. Any reader that writes MusicXML fits.

Our sources are old engraved editions (Daisy Bell is from 1892), so a reader that is strong on old scans matters. Two readers that disagree point straight at the misreadings.

| Rank | Model | Runs | Reads | Licence | For this pipeline |
| --- | --- | --- | --- | --- | --- |
| 1 | ★ [homr](https://github.com/liebharc/homr) 0.7.1 | Workspace (CPU) | Scans and camera pictures to MusicXML | Free | Today's reader; still active (updated 29 Nov 2026) |
| 2 | [copisteria](https://github.com/kobimusic/copisteria) (KobiMusic) | Workspace (small: 4–30M parameters) | Scans to MusicXML; built for real 1800s and 1900s editions | Apache-2.0 | A second reader for old prints; compare with homr's MusicXML |
| 3 | [rokot-omr-2b](https://huggingface.co/rokotmidi/rokot-omr-2b) v2 (Jul 2026) | GPU advised (a 2B vision model) | Lead sheets with chords and multi-verse lyrics, piano scores | CC BY-NC 4.0 | #1 on the IMSLP piano-score leaderboard; per its card, under half the error of GPT-5 and Gemini 2.5 Pro. Reads the lyrics too |
| 4 | [Audiveris](https://github.com/Audiveris/audiveris) | Desktop or workspace (Java) | Clean engravings to MusicXML | AGPL-3.0 | The mature classic (3k stars) |
| 5 | [MuseScore Studio](https://musescore.org) 4.7, by hand or with its new "Convert file to score" | Desktop app (Win, macOS, Linux) | Anything by hand; PDF, image or audio through a MuseScore.com upload (4.7.6 and later) | Free, GPL | Exact by hand. The converter uploads the file to a free MuseScore.com account; untested here |
| 6 | [SheetSage2](https://huggingface.co/m-a-p/SheetSage2) (from the YuE2 team) | GPU, or workspace through [audio.cpp](https://huggingface.co/audio-cpp/SheetSage2-GGUF) | A recording to melody and chords | Open | For starting from a recording instead of a score |
| 7 | [ROSVOT](https://github.com/RickyL-2000/ROSVOT) | Workspace (also in audio.cpp) | A sung recording to notes | MIT | For starting from your own singing |
| 8 | [Clarity-OMR](https://huggingface.co/clquwu/Clarity-OMR) | Open weights | Stave by stave | CC BY-SA 4.0 | Weak on irregular layouts, by its own benchmark |
| 9 | [oemer](https://github.com/meteo-team/oemer) | Workspace | Scans to MusicXML | Open | Older; little activity |
| 10 | General vision models (GPT-5, Gemini 2.5 Pro) | Cloud | Page pictures to notation | Paid | More than twice rokot's error on piano scores |

### Starting from a piano or Synthesia video

A Synthesia video is drawn from a MIDI file: each key lights up exactly while its note plays. So, in order of preference:

1. **Use the MIDI behind it.** Synthesia plays MIDI files, so if you made the video, the MIDI already exists.
2. **Read the keys from the picture:** [video2midi](https://github.com/svsdval/video2midi) (open source, GPL-3.0, still maintained), or [Video-To-Midi-Converter v2](https://github.com/venividiviciuss/Video-To-Midi-Converter), which filters by colour, so you can keep only the hand that plays the melody. [NoteTranscriber](https://github.com/CSGai/NoteTranscriber) records the keyboard live while the video plays on screen. All three need a screen; in this workspace a small script that reads one row of pixels above the keys would do the same (not written yet).
3. **A real piano filmed from above:** [V2N](https://github.com/yonghyunk1m/V2N) (ISMIR 2026) transcribes from the video alone.
4. **From the sound instead:** ByteDance Piano Transcription ([pianotrans](https://github.com/azuwis/pianotrans)) or [dettato](https://github.com/kobimusic/dettato) (Apache-2.0, any instruments).

Then keep the melody (the melody hand's colour, or the top line), set bars and tempo, type the words in MuseScore and export MusicXML: from there it is the "MIDI or MusicXML file" starting point. The left hand gives the chords for the band guide.

Limits: never download from YouTube, where most such videos are; only public-domain, own or licensed songs; and a video's piano arrangement is usually its maker's own work even when the tune is old, so take the public-domain melody, not the arrangement.

### Starting from a MuseScore score

A score someone already typed in skips score reading altogether, and it usually carries the words.

- **Your own**, written or fixed in MuseScore.
- **From MuseScore.com:** a free account downloads scores marked Public Domain or Original; everything else needs a paid subscription. OpenScore's volunteer transcriptions of public-domain works are CC0.

Export MusicXML in MuseScore (File, Export) into the song's `score/`; its `build_song.py` reads one file instead of OMR pages. With MuseScore installed, `mscore -o score/song.musicxml song.mscz` does the same from the command line (untested here).

Limits: a transcription is someone's typing and can be wrong, so the lyrics check, a comparison with a printed edition where one exists, and a playback listen still come first. Use only scores marked Public Domain or CC0; a CC BY score needs credit, a CC BY-NC one can't be used commercially, and one marked copyrighted not at all.

## MuseScore: where it fits

[MuseScore Studio](https://musescore.org) (free, open source; 4.7.7 of 12 Nov 2026, the last 4.x) is not a model, but it touches four steps:

| Step | What MuseScore does | Status here |
| --- | --- | --- |
| Score reading | The editor every starting point passes through: fix misreadings, set bars and tempo, type the words, export MusicXML. Since 4.7.6 (26 Oct 2026) it also converts a PDF, image or audio file into a score through a free MuseScore.com account; audio is a beta for solo arrangements | By hand today; the converter is untested here and uploads the file |
| Singer | Cantai sings straight from the notation inside MuseScore ($9.99 a month or $149 lifetime) | Manual round trip; classical voices |
| Band | Muse Sounds, its realistic instrument library (on Linux through Muse Sounds Manager, x86_64 only), could play a MIDI band far better than a plain soundfont | Not installed; rendering from the command line untested |
| Checking | Plays the score back, so a misread note is heard before anything is sung; its command line (`mscore -o`) converts between MIDI, MusicXML, PDF and audio | Not installed |

## Checks and helpers

**Plugs in as:** every check reads plain files (`song.json`, the vocal, the band) and prints a one-line summary, with failures in capitals. A new check goes into `rebuild_vocal.sh` **and** `checks/verdict.py`, or the gate won't see it. So a check's tool can change as long as the verdict still gets its line.

The gate itself is the asset here. These tools would add second opinions where a single detector can miss, as the soft-f miss showed.

| Rank | Tool | Job | Runs | For this pipeline |
| --- | --- | --- | --- | --- |
| 1 | ★ wav2vec2 phoneme recognizer + torchaudio `forced_align` | Hears every sound | Workspace | The core of the gate |
| 2 | [HeartTranscriptor](https://huggingface.co/HeartMuLa/HeartTranscriptor-oss) (HeartMuLa) | Hears sung words: Whisper tuned for lyrics | Workspace (Whisper-sized) | A second opinion on words in singing, next to faster-whisper |
| 3 | [RMVPE](https://github.com/Dream-High/RMVPE) | Singing pitch, robust to vibrato and breath | Workspace | A second opinion next to pYIN |
| 4 | ★ faster-whisper `small.en` | Hears the words | Workspace | [large-v3-turbo](https://huggingface.co/deepdml/faster-whisper-large-v3-turbo-ct2) is a heavier, more accurate drop-in |
| 5 | BS-RoFormer ([Music-Source-Separation-Training](https://github.com/ZFTurbo/Music-Source-Separation-Training)) | Separates the voice from the band | Workspace (slow) | Cleaner stems than Demucs for a voice sample or a recording |
| 6 | ★ Demucs `htdemucs` | Separation | Workspace | Today's separator |
| 7 | [ROSVOT](https://github.com/RickyL-2000/ROSVOT) | Sung notes to MIDI | Workspace; also in audio.cpp | Compare the sung notes with the score, note by note |
| 8 | [Montreal Forced Aligner](https://github.com/MontrealCorpusTools/Montreal-Forced-Aligner), [ctc-forced-aligner](https://github.com/MahmoudAshraf97/ctc-forced-aligner) | Word and sound timing | Workspace | A second timing opinion |
| 9 | ★ Praat through parselmouth; librosa pYIN | Formants, pitch correction, onsets | Workspace | Keep |
| 10 | [SongPrep-7B](https://huggingface.co/tencent/SongPrep-7B) (Tencent) | Song structure and timed lyrics | GPU (7B; a GGUF exists) | For starting from a recording |

## Lip sync: the singer sings on screen

**Plugs in as:** in, the singer picture plus the vocal for the whole song; out, one clip, `video/<pipeline>/clips/full.mp4`. `assemble_lipsync.py` fits it to the mix and `check_video.py` judges it (TALKING, MOUTH OPEN EARLY, MOUTH MOVES BEFORE THE VOICE). Joining two models' renders gave a face morph, so a model must render the whole song in one go (Daisy Bell is 267 s).

| Rank | Model | Runs | Longest clip | Cost | For this pipeline |
| --- | --- | --- | --- | --- | --- |
| 1 | ★ [InfiniteTalk](https://huggingface.co/MeiGen-AI/InfiniteTalk) | GlobalGPT; open weights | 600 s | 480p 100 credits/s, 720p 200/s | Today's one-shot; our best result yet |
| 2 | [LongCat-Video-Avatar 1.6](https://huggingface.co/meituan-longcat/LongCat-Video-Avatar-1.6) (Meituan, 13 Nov 2026) | GPU; open, MIT | Over 10 minutes | Free | Newest open model: calmer lips, stable long videos. Untested on singing |
| 3 | P-Video Avatar | GlobalGPT | 600 s | 83 credits/s, 720p or 1080p | Cheaper and sharper; built for speech |
| 4 | [StableAvatar](https://github.com/Francis-Rings/StableAvatar) (NeurIPS 2026) | GPU; open | No fixed limit | Free | End-to-end long avatar video |
| 5 | Talking Photo | GlobalGPT | 300 s | 83 credits/s | Long enough for Daisy Bell; built for speech |
| 6 | [Wan 2.2 S2V](https://huggingface.co/Wan-AI/Wan2.2-S2V-14B) | GPU; open | Not checked | Free | Audio-driven face and body; older (Aug 2025) |
| 7 | [LiveAvatar](https://github.com/Alibaba-Quark/LiveAvatar) (Alibaba, ECCV 2026) | Several big GPUs (14B) | Streams 10,000+ s | Free | Too heavy for us today |
| 8 | LatentSync 1.6 (ByteDance) | GPU, or [audio.cpp](https://huggingface.co/audio-cpp/LatentSync-1.6-GGUF) | Re-voices an existing video | Free; face-detector weights non-commercial | Fixes the mouth in an existing clip without a new render |
| 9 | MuseTalk 1.5 | GPU, or [Apple silicon](https://huggingface.co/mlx-community/MuseTalk-1.5-fp16) | Re-voices an existing video | Free | Older mouth inpainting |
| 10 | [Ampixa TalkingHead](https://huggingface.co/ampixa/talkinghead) | CPU, Apple silicon, NVIDIA; also in audio.cpp | Streams | Free, Apache-2.0 | Light enough for a CPU preview; built for speech (Nepali, English) |

Also seen, not ranked: EchoMimic, HunyuanVideo-Avatar, OmniAvatar, MultiTalk, daVinci-MagiHuman, and [ComplexSync](https://github.com/Playmate111/ComplexSync) (WACV 2027, lip sync in busy scenes).

## Band shots: short clips between the sung stretches

**Plugs in as:** in, a prompt and a still picture; out, a short clip used only as a real camera cut. `check_video.py` checks COLOR JUMP and PICTURE JUMP at every cut.

The order follows the [Artificial Analysis image-to-video arena](https://artificialanalysis.ai/video/leaderboard/image-to-video) (with audio), where MAGI-2 leads on 30 Nov 2026.

| Rank | Model | Runs | Clip | First and last frame | Cost | For this pipeline |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | ★ MAGI-2 | GlobalGPT | 4–30 s, 1080p | Yes (last frame optional) | 2,400 credits per 10 s as billed (twice the list price) | Leads image-to-video with audio |
| 2 | Kling 4.0 (Oct 2026) | GlobalGPT | 3–30 s, 720p or 1080p | Yes, plus key frames between (up to 10 pictures) | 1,800 credits listed | No audio input on GlobalGPT |
| 3 | Seedance 2.5 (31 Jul 2026) | GlobalGPT | 4–30 s, audio-guided | First only; returns its last frame to start the next clip | 1,300 credits listed | Can move to the music |
| 4 | Wan 3.0 (24 Aug 2026) | GlobalGPT | 2–30 s, up to 1080p, reference audio | First frame; no last frame listed | 1,000 credits listed | Led text-to-video in mid-November |
| 5 | MiniMax H3 | GlobalGPT, or open weights on a GPU | 4–15 s, 768p or 2K | First only | 1,300 credits listed | Leads the open-weight models for image-to-video |
| 6 | Gemini Omni Flash 1.2 (5 Nov 2026) | GlobalGPT, Google | 3–15 s, up to 4K | Yes, for clips up to 10 s | 602 credits listed | Cheapest strong option |
| 7 | LTX-2.5 (Lightricks, Jul 2026) | GPU; open, gated download | Video with sound | Not checked | Free | Newest open LTX |
| 8 | LTX-2.3 | GPU; open | Video with sound | Not checked | Free | [Leads open text-to-video with audio](https://artificialanalysis.ai/video/leaderboard/text-to-video) |
| 9 | HunyuanVideo 1.5 | GPU; open | – | Not checked | Free | ComfyUI-ready |
| 10 | Wan 2.2 | GPU; open | – | Not checked | Free | Older open Wan |

Also with first and last frame: Agnes Video 2.5 on GlobalGPT (4–12 s, 420 credits listed); Kling O1 and Wan 2.7 on GlobalGPT's website only, not through the API; and the open [Wan 2.1 FLF2V](https://huggingface.co/Wan-AI/Wan2.1-FLF2V-14B-720P) (720p, GPU). Prices are GlobalGPT's list of 30 Nov 2026.

A band shot that ends on a chosen picture lets the cut back to the singer land on a matching frame, so the COLOR JUMP and PICTURE JUMP checks stay quiet. Bridging two shots of the singer's face this way risks the face drift of the morph dead end.

## Upscaling: a sharper finished video

**Plugs in as:** in, the finished video; out, the same video at a higher resolution, with the same frames and timing. The video checks run again on it, since face restorers can change the mouth.

Rendering at 720p costs InfiniteTalk 200 credits/s, while 480p plus Topaz costs 100 + 125 = 225 credits/s. So a direct 720p render is cheaper than upscaling, and it adds real detail instead of guessing it.

| Rank | Model | Runs | Cost | For this pipeline |
| --- | --- | --- | --- | --- |
| 1 | Render at 720p directly (InfiniteTalk 720p) | GlobalGPT | 200 credits/s (Daisy Bell: about 53,400) | Real detail; cheaper than 480p plus Topaz |
| 2 | Topaz | GlobalGPT | 125 credits/s | Easiest upscale of an existing render |
| 3 | [SeedVR2](https://github.com/ByteDance-Seed/SeedVR) (ByteDance) | GPU; open, Apache-2.0 | Free | Strong open one-step restorer; [ComfyUI node](https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler) has 3k stars |
| 4 | [FlashVSR](https://github.com/OpenImagingLab/FlashVSR) (CVPR 2026), FlashVSR+ | GPU (about 17 fps at 768×1408 on an A100) | Free | Fast streaming diffusion upscaler |
| 5 | [SparkVSR](https://github.com/taco-group/SparkVSR) (ECCV 2026) | GPU | Free | Keyframe-guided: fix a few frames and it carries them through |
| 6 | LTX-2.5 spatial upscaler | GPU | Free | Fits an LTX workflow |
| 7 | Stream-DiffVSR (ECCV 2026) | GPU | Free | Low latency |
| 8 | Real-ESRGAN plus a face restorer (e.g. CodeFormer) | Workspace (slow) or GPU | Free | Old but runs on a CPU; check the mouth afterwards |
| 9 | Waifu2x-Extension-GUI | Desktop app | Free | Wraps several upscalers; 17k stars |
| 10 | RelayVSR | GPU | Free | Research |

## Suggested experiments

Each one is a new variant (`songs/daisy-bell/variants/<name>/` with its `recipe.json`) and a line in the experiment log. v13 stays frozen, and a variant is delivered only on a gate `PASS`. They are ordered free first; anything that spends credits waits for the user's yes.

| # | Experiment | Step | Cost | What it tells us |
| --- | --- | --- | --- | --- |
| 1 | SoulX-Singer through audio.cpp (q8) | Singer | Free, local | Speed and memory on the 8 GB machine; every take judged line by line against v13's |
| 2 | A MIDI band (FluidSynth and a soundfont) beside ACE-Step | Band | Free, local | `check_band_vs_guide.py` on both, then a listen: exact chords against a livelier band |
| 3 | copisteria as a second score reader | Score reading | Free, local | Every disagreement with homr's MusicXML is a misreading to check |
| 4 | HeartTranscriptor and RMVPE as second-opinion checks | Checks | Free, local | Run them on the takes v13 replaced: would they have caught "wife" and "half"? |
| 5 | SoulX-Singer-SVC re-voicing the v13 vocal | Voice (converter) | Free, local | A new timbre without re-singing; the gate runs again |
| 6 | exp01: Mureka V9 and Lyria 3 Clip voice samples | Voice | About 283 credits, needs the user's yes | A new timbre on the same notes |
| 7 | Lip sync rendered at 720p | Lip sync | About 53,400 credits, needs the user's yes | A sharper video for less than 480p plus Topaz |
| 8 | YuE2, MuLaCover, VocalRender, LongCat-Video-Avatar | Several | Needs a rented GPU or the makers' sites | The strongest new open models; several are non-commercial |

## Sources

Method: on 30 Nov 2026, each step was searched on GitHub (by stars, updated since June 2026) and through the Hugging Face model API (by likes and downloads). Then the READMEs and model cards of the candidates were read. Every model links to its own page in its table.

Rankings and prices:

- [Artificial Analysis: vocal music](https://artificialanalysis.ai/music/leaderboard/vocals) and [instrumental music](https://artificialanalysis.ai/music/leaderboard/instrumental) blind tests
- [ACE Music v1 tops the vocal board](https://alphasignal.ai/news/ace-studio-s-ace-music-v1-beats-suno-to-top-ai-music-leaderboard) (AlphaSignal)
- Artificial Analysis video arenas: [image-to-video](https://artificialanalysis.ai/video/leaderboard/image-to-video) and [text-to-video](https://artificialanalysis.ai/video/leaderboard/text-to-video)
- [Best AI video models, 13 Nov 2026](https://www.marktechpost.com/2026/11/13/best-ai-video-generation-models-2026/) (MarkTechPost)
- GlobalGPT list prices, 30 Nov 2026 (`glbgpt_list_models`); MAGI-2 as billed

What the pipeline uses today: [pipeline.md, "Models and tools"](pipeline.md#models-and-tools).
