# Der Überzieher: English and German cover pipeline (scripts)

Everything that produced the two best versions so far (28 Nov 2026):

- **ueberzieher_v1** (English lyrics) – `home_claude/ueberzieher/build/ueberzieher_v1_{vintage,clean}.mp3`
- **ueberzieher_de_v1** (Reutter's German words, sung by an English-only model, so it has an accent) – `home_claude/ueberzieher/build_de/ueberzieher_de_v1_{vintage,clean}.mp3`

Verse 1 + refrain of Otto Reutter's couplet, 55 s: a 4-bar intro, the verse (4/4), the refrain (2/4), and the score's tutti ending. Both use the same melody, voice and band, in B-flat major at 108 bpm.

## Layout

`home_claude/` mirrors `/home/claude` in the cloud workspace. The scripts use those absolute paths, so restoring means copying `home_claude/*` back to `/home/claude/` (plus the setup below).

| Path | What |
|---|---|
| `ueberzieher/get_score.sh` | Downloads the songbook PDF from the Internet Archive, cuts out printed pages 112–117 and reads them with homr → `score/page112–117.musicxml` |
| `ueberzieher/build_song.py` | Score + lyrics → `song.json` (every sung note with syllable, time and pitch), SoulX targets `target_verse.json` and `target_refrain.json`, and `band_guide.wav` (chords only, from the score's left hand) |
| `ueberzieher/lyrics_de.py` | German syllables, one per note, spelled in English phonemes (`LYRICS_DE` = v1, the best; `LYRICS_DE2` = v2, worse) |
| `ueberzieher/run_soulx.sh` | SoulX-Singer score mode, exact pitch (no auto_shift) |
| `ueberzieher/check_vocal.py` | Per-note pitch check (pYIN), onset lag, and Whisper words (en or de) |
| `ueberzieher/check_band_vs_guide.py` | Band vs guide chords bar by bar, tempo, and beat-grid alignment |
| `ueberzieher/assemble_vocal.py` | Places the verse and refrain vocals on the song timeline |
| `acestep_work/run_band.py` | ACE-Step band from the chords guide (bpm, key and time signature via env) |
| `acestep_work/make_guide.py` | Synth helpers (`piano`, `hz`) used by build_song |
| `acestep_work/sep_vocals.py` | Demucs vocals/backing split (used to prove the band has no singing) |
| `acestep_work/mix_song.py` | Clean mix + gramophone version |
| `soulx_work/prompt.wav`, `prompt.json` | The crooner voice prompt (ElevenLabs a cappella via GlobalGPT, Demucs-cleaned) |
| `soulx_work/build_prompt_meta.py` | How `prompt.json` was made from a vocal (for new voices) |
| `ueberzieher/score/*.musicxml` | homr output of the six score pages |
| `ueberzieher/build/`, `build_de/` | song.json, targets, rendered vocals (`sx_*/generated.wav`), band guide and band (`band_s050.wav`) and the final MP3s |
| `patches/` | The two one-place fixes to ACE-Step and SoulX-Singer for CPU |

## Remix without re-rendering (seconds)

The rendered vocals and band are included, so a new mix needs no model:

```bash
P=/home/claude/acestep_src/venv/bin/python    # any Python with librosa, soundfile, scipy
cd /home/claude/ueberzieher/build              # or build_de for German
$P ../assemble_vocal.py 52.78 vocal_track.wav sx_verse/generated.wav:8.889:0.5 sx_refrain/generated.wav:32.222:0.5
$P /home/claude/acestep_work/mix_song.py vocal_track.wav 0 band_s050.wav 0 ueberzieher_v1   # German: ../build/band_s050.wav
for v in clean vintage; do ffmpeg -y -i ueberzieher_v1_$v.wav -b:a 192k ueberzieher_v1_$v.mp3; done
```

## Full rebuild

### Setup (once per fresh workspace; CPU only, 8 GB RAM)
- **Swap:** `fallocate -l 6G /home/claude/swapfile && chmod 600 /home/claude/swapfile && mkswap /home/claude/swapfile && swapon /home/claude/swapfile`. Swap disappears after a session restart; run `swapon` again.
- **Run one model at a time.** SoulX (~5.7 GB) next to anything else (Whisper, ACE-Step) gets OOM-killed (exit 137).
- **ACE-Step 1.5** (turbo) at `/home/claude/acestep_src/repo`, commit `ca1e85f`, Python 3.12 venv at `/home/claude/acestep_src/venv` (also holds demucs, faster-whisper, librosa). Apply `patches/acestep_cpu_bf16.md`.
- **SoulX-Singer** at `/home/claude/soulx_src/repo`, commit `81aeb3a`, Python 3.12 venv at `/home/claude/soulx_src/venv`, `model.pt` from `huggingface.co/Soul-AILab/SoulX-Singer`. Apply `patches/soulx_load_wav.md`.
- **OMR venv:** `python3.12 -m venv /home/claude/omr_venv && /home/claude/omr_venv/bin/pip install homr==0.7.1 onnxruntime music21 cmudict scipy numpy pillow`, then `homr --init` downloads its models. Also needs `pdftoppm` (poppler).

### Steps
```bash
cd /home/claude/ueberzieher
bash get_score.sh score                                            # ~3 min
/home/claude/omr_venv/bin/python build_song.py score build 108 -17 en   # German: build_de ... de
./run_soulx.sh $PWD/build/target_verse.json   $PWD/build/sx_verse      # ~6.5 min
./run_soulx.sh $PWD/build/target_refrain.json $PWD/build/sx_refrain    # ~6 min
A=/home/claude/acestep_src/venv/bin/python
$A check_vocal.py build/sx_verse/generated.wav build/target_verse.json en   # German: ... de
cd build && BAND_BPM=108 BAND_KEY="Bb major" BAND_TS=4 BAND_CAPTION="instrumental 1920s Berlin cabaret couplet accompaniment, lively polka-march oom-pah in 2/4 and 4/4, ragtime piano, tuba bass on the beat, banjo, clarinet and violin fills, brushed snare, warm acoustic small salon orchestra, no vocals" \
  $A /home/claude/acestep_work/run_band.py /home/claude/acestep_src/repo $PWD/band_guide.wav $PWD/band 0.5 7 && cp band/*.wav band_s050.wav   # ~5 min
$A ../check_band_vs_guide.py band_s050.wav band_guide.wav song.json
$A /home/claude/acestep_work/sep_vocals.py band_s050.wav bandcheck        # vocal ratio should be ~0.01
# then the remix commands above
```

Key numbers baked in: tempo 108 bpm; vocal shift −17 semitones (E-flat → B-flat, an octave and a fourth down, to fit the voice prompt's range); band chords +7 and bass −5 from the score; verse vocal starts at 8.889 s and refrain at 32.222 s; each SoulX target has a 0.5 s lead-in.

## How good they are (checks run on 28 Nov 2026)

| | English v1 | German v1 |
|---|---|---|
| Notes on the score's exact pitch | 123/126 | 125/126 |
| Words (Whisper) | refrain word for word; verse: "Fichte's" → "victors", "coat" → "coke" | mostly recognisable, heavy English accent |
| Band | chords follow the score (median chroma similarity 0.97 per bar), no stray vocals (ratio 0.01), intro stabs on the beat within 20 ms | same band |

## What was tried and is worse (don't repeat)
- **German v2**, phonemes "closer to German" (short a → AH1, ü/ö → IY/EY, final r dropped): Whisper understood far less ("Gain Zee Uppt…"). v1 spelling stays.
- **Native German**: ACE-Step sang the German lyrics natively (cover-nofsq 0.3, verse and refrain rendered separately, since given the whole song it only hummed the patter verse). The best take per line was kept, then converted into the crooner voice with SoulX-Singer-SVC (`model-svc.pt`, 2.8 GB) at score pitch (F0 at 50 fps from the score + the take's micro-pitch). Result: 116/120 notes on pitch, but fewer words understood (~a third), and the user heard no German pronunciation. Dropped.
- **ACE-Step for the band**: any melody line in the guide gets sung ("aah", "buh"), so the guide stays chords only.

## Rights
Reutter died in 1931; melody and lyrics are public domain. The 1975 songbook was used only as the source of the notes. The voice is generated (ElevenLabs via GlobalGPT), not a real singer.


The downloadable kit (ueberzieher_kit.zip, sent in chat on 28 Nov 2026) also holds the binary assets: voice prompt, rendered vocals, band, score MusicXML and MP3s. This doc holds all the text: the scripts are below, verbatim.

## Patch: acestep_cpu_bf16.md

```
# ACE-Step: allow bf16 on CPU (fp32 needs ~10 GB)
File: acestep/core/generation/handler/init_service_orchestrator.py (around line 101).
Replace the CPU dtype choice with:

            else:
                self.dtype = (
                    torch.bfloat16
                    if resolved_device == "xpu" or os.environ.get("ACESTEP_CPU_BF16") == "1"
                    else torch.float32
                )

run_band.py sets ACESTEP_CPU_BF16=1.
```

## Patch: soulx_load_wav.md

```
# SoulX-Singer: read audio with soundfile (torchaudio.load needs torchcodec, whose wheel wants CUDA)
File: soulxsinger/utils/audio_utils.py, function load_wav. Replace the torchaudio.load line with:

    import soundfile as sf
    data, sr = sf.read(wav_path, dtype="float32", always_2d=True)
    waveform = torch.from_numpy(data.T.copy())

Also uninstall torchcodec from the SoulX venv if it was installed.
```

## Script: home_claude/ueberzieher/get_score.sh

```bash
#!/bin/bash
# Fetch the printed score of "Der Überzieher" and read it with homr (open-source OMR).
# Source: "Otto Reutter – Alles wegen de Leut'" (Henschelverlag 1975) on the Internet Archive;
# the song (Reutter, d. 1931) is public domain. Score = printed pages 112-117 = PDF pages 62-64,
# scanned two printed pages per PDF page.
# Usage: get_score.sh <score_dir>      (needs pdftoppm and the homr venv at /home/claude/omr_venv)
set -e
out=${1:-/home/claude/ueberzieher/score}
mkdir -p "$out/dl"
cd "$out"
[ -f dl/book.pdf ] || curl -sS -L -m 280 -o dl/book.pdf \
  "https://archive.org/download/otto-reutter-alles-wegen-de-leut/Otto%20Reutter%20-%20Alles%20wegen%20de%20Leut%27.pdf"
pdftoppm -f 62 -l 64 -r 300 -png dl/book.pdf pg
/home/claude/omr_venv/bin/python - <<'EOF'
from PIL import Image
import glob
for f in sorted(glob.glob("pg-*.png")):
    n = int(f.split("-")[1].split(".")[0])
    left = 112 + (n - 62) * 2                      # PDF page 62 -> printed 112/113, 63 -> 114/115 ...
    im = Image.open(f).convert("L"); w, h = im.size
    im.crop((0, 0, w // 2, h)).save(f"page{left}.png")
    im.crop((w // 2, 0, w, h)).save(f"page{left + 1}.png")
EOF
for p in 112 113 114 115 116 117; do
  /home/claude/omr_venv/bin/homr page$p.png > homr_$p.log 2>&1
  echo "page $p: $(tail -1 homr_$p.log)"
done
ls "$out"/page*.musicxml
```

## Script: home_claude/ueberzieher/build_song.py

```python
"""Der Überzieher (Otto Reutter, public domain): build the English cover's score from the
OMR'd songbook pages (homr MusicXML), then write

  song.json          every vocal note with its syllable, absolute time and pitch
  target_verse.json  SoulX-Singer score metadata, verse  (bars 4-14)
  target_refrain.json SoulX-Singer score metadata, refrain (bars 15-31)
  band_guide.wav     chords-only piano guide (left hand of the score, oom-pah) for ACE-Step

Usage: python build_song.py <score_dir> <out_dir> [bpm] [vocal_shift] [en|de]
Bar numbers follow the printed score: bar 0 = intro pickup, 1-3 intro, 4 = stab bar with the
vocal pickup, 5-14 verse (4/4), 15-31 refrain (2/4), 32 tutti, then the song's final bar.
"""
import json
import sys

import cmudict
import numpy as np
from music21 import converter
from scipy.io import wavfile

sys.path.insert(0, "/home/claude/acestep_work")
from make_guide import SR, hz, piano  # noqa: E402

score_dir, out_dir = sys.argv[1], sys.argv[2]
BPM = float(sys.argv[3]) if len(sys.argv) > 3 else 108
SHIFT = int(sys.argv[4]) if len(sys.argv) > 4 else -17     # Eb major -> Bb major, octave+4th down
LANG = sys.argv[5] if len(sys.argv) > 5 else "en"          # "de": Reutter's original words
BEAT = 60.0 / BPM
sys.path.insert(0, "/home/claude/ueberzieher")
from lyrics_de import LYRICS_DE, LYRICS_DE2  # noqa: E402
BAND_UP, BASS_DOWN = SHIFT + 24, SHIFT + 12                 # band: chords up a 5th, bass down a 4th

# ---------------------------------------------------------------- read the OMR pages
measures = []   # {"len": quarters, "voice": [(midi|None, start, dur)], "lh": [(start, dur, [midi])]}
for page in [112, 113, 114, 115, 117]:
    s = converter.parse(f"{score_dir}/page{page}.musicxml")
    parts = [p.getElementsByClass("Measure") for p in s.parts]
    # page 117 is only used for its last bar (the song's final chords); its parts differ in length
    idx = [None] if page == 117 else range(len(parts[0]))
    for i in idx:
        if i is None:
            parts = [parts[0][-1:], parts[1][-1:], parts[2][-1:]]
            i = 0
        def events(part):
            out = []
            for el in part[i].recurse().notesAndRests:
                st, d = float(el.offset), float(el.quarterLength)
                if el.isRest:
                    out.append((None, st, d))
                elif el.isChord:
                    out.append(([n.pitch.midi for n in el.notes], st, d))
                else:
                    out.append(([el.pitch.midi], st, d))
            return out
        voice = [(None if p is None else p[0], st, d) for p, st, d in events(parts[0])]
        lh = [(st, d, p) for p, st, d in events(parts[2]) if p is not None]
        length = max(sum(d for _, _, d in events(pp)) for pp in parts[1:])
        measures.append({"page": page, "len": length, "voice": voice, "lh": lh})

# global bar numbers: pages 112-115 hold bars 0-42; the last bar of page 117 is the final bar
FINAL = measures[-1]
BARS = list(range(0, 33))                       # intro .. tutti bar 32
score = [measures[b] for b in BARS] + [FINAL]
score[0] = {"page": 112, "len": 1.0, "voice": [], "lh": []}  # pickup beat: silent in the guide
assert score[15]["len"] == 2 and score[14]["len"] == 4, (score[14]["len"], score[15]["len"])

# ---------------------------------------------------------------- English lyrics, one syllable per note
LYRICS = {
    4: "Have you",
    5: "heard the tale of Fich-te's o-ver-",
    6: "coat, the fin-est one, that he",
    7: "bought one sun-ny Sat-ur-day from",
    8: "dap-per Stern and Son? Now this",
    9: "coat was such a beau-ty, and the",
    10: "price? A tri-fling sum: for-ty-",
    11: "nine marks eigh-ty, all in all, not",
    12: "e-ven fif-ty, chum! Mis-ter",
    13: "Stern said: \"What a find! It's the",
    14: "fin-est of its kind.",
    15: "Keep your",
    16: "eyes on that",
    17: "prize, it gets",
    18: "pinched by day or",
    19: "night. When you",
    20: "call at the",
    21: "hall, hang it",
    22: "right a-gainst the",
    23: "wall; keep it",
    24: "near, keep it",
    25: "clear, and the",
    26: "o-ver-coat stays",
    27: "here; look a-",
    28: "way, and a-",
    29: "non your fine",
    30: "o-ver-coat is",
    31: "gone!\"",
}
cmu = cmudict.dict()
PRON = {"the": ["DH", "AH0"], "a": ["AH0"], "your": ["Y", "AO1", "R"], "of": ["AH1", "V"],
        "fichte's": ["F", "IH1", "K", "T", "AH0", "Z"], "and": ["AE1", "N", "D"], "to": ["T", "UW1"],
        "anon": ["AH0", "N", "AA1", "N"]}
ONSETS = {("S", "T"), ("T", "R"), ("P", "R"), ("B", "R"), ("K", "R"), ("G", "R"), ("D", "R"), ("F", "R"),
          ("P", "L"), ("B", "L"), ("K", "L"), ("G", "L"), ("F", "L"), ("S", "L"), ("S", "P"), ("S", "K")}


def word_syllables(word):
    """Split a word's ARPAbet into syllables (one vowel each), maximal legal onset."""
    w = word.lower().strip(".,;:!?\"")
    ph = PRON.get(w) or cmu[w][0]
    vow = [i for i, p in enumerate(ph) if p[-1].isdigit()]
    cuts = [0]
    for a, b in zip(vow, vow[1:]):
        cl = ph[a + 1:b]
        if len(cl) <= 1:
            cuts.append(a + 1)
        elif tuple(cl[-2:]) in ONSETS:
            cuts.append(b - 2)
        else:
            cuts.append(b - 1)
    cuts.append(len(ph))
    return [ph[c:d] for c, d in zip(cuts, cuts[1:])]


def bar_syllables(text):
    out = []
    for tok in text.split():
        parts = [p for p in tok.split("-") if p.strip(".,;:!?\"")]
        word = "".join(parts) if parts else tok
        sy = word_syllables(word)
        n = len(parts) if parts else 1
        if len(sy) != n:  # the hyphenation and the dictionary disagree: trust the dictionary count
            raise ValueError(f"{tok}: {n} written syllables, {len(sy)} in dictionary {sy}")
        for p, s in zip(parts or [tok], sy):
            out.append((p.strip(".,;:!?\""), s))
    return out


# ---------------------------------------------------------------- timeline
t0_bar, notes = [], []
t = 0.0
for b, m in enumerate(score):
    t0_bar.append(t)
    if b in LYRICS:
        sung = [v for v in m["voice"] if v[0] is not None]
        syl = {"de": LYRICS_DE, "de2": LYRICS_DE2}[LANG][b] if LANG.startswith("de") else bar_syllables(LYRICS[b])
        assert len(sung) == len(syl), (b, len(sung), len(syl), LYRICS[b])
        k = 0
        for p, st, d in m["voice"]:
            if p is None:
                continue
            notes.append({"bar": b, "beat": st, "t": t + st * BEAT, "dur": d * BEAT, "pitch": p + SHIFT,
                          "syl": syl[k][0], "ph": syl[k][1]})
            k += 1
    t += m["len"] * BEAT
total = t
# hold the very last word ("gone") for a quarter
notes[-1]["dur"] = max(notes[-1]["dur"], BEAT)
json.dump({"bpm": BPM, "shift": SHIFT, "bar_starts": t0_bar, "total": total, "notes": notes},
          open(f"{out_dir}/song.json", "w"), indent=0)
ps = [n["pitch"] for n in notes]
print(f"{len(notes)} sung notes, pitch {min(ps)}-{max(ps)} median {int(np.median(ps))}; "
      f"vocal {notes[0]['t']:.2f}-{notes[-1]['t'] + notes[-1]['dur']:.2f} s of {total:.2f} s")


# ---------------------------------------------------------------- SoulX targets
def target(name, sel, lead=0.5):
    dur, text, ph, pitch, ntype = [lead], ["<SP>"], ["<SP>"], [0], [1]
    cur = sel[0]["t"]
    for n in sel:
        gap = n["t"] - cur
        if gap > 0.02:
            dur.append(gap); text.append("<SP>"); ph.append("<SP>"); pitch.append(0); ntype.append(1)
        dur.append(n["dur"]); text.append(n["syl"].lower() or "x")
        ph.append("en_" + "-".join(n["ph"])); pitch.append(n["pitch"]); ntype.append(2)
        cur = n["t"] + n["dur"]
    dur.append(0.4); text.append("<SP>"); ph.append("<SP>"); pitch.append(0); ntype.append(1)
    ms = int(round(sum(dur) * 1000))
    meta = [{"index": f"{name}_0_{ms}", "language": "English", "time": [0, ms],
             "duration": " ".join(f"{d:.3f}" for d in dur), "text": " ".join(text),
             "phoneme": " ".join(ph), "note_pitch": " ".join(map(str, pitch)),
             "note_type": " ".join(map(str, ntype))}]
    json.dump(meta, open(f"{out_dir}/target_{name}.json", "w"), indent=1)
    print(f"target_{name}: {sum(dur):.2f} s, starts in the song at {sel[0]['t']:.3f} s (lead {lead})")
    return sel[0]["t"]


verse = [n for n in notes if n["bar"] <= 14]
refrain = [n for n in notes if n["bar"] >= 15]
starts = {"verse": target("verse", verse), "refrain": target("refrain", refrain)}
json.dump(starts, open(f"{out_dir}/vocal_starts.json", "w"))

# ---------------------------------------------------------------- band guide (left hand only)
n = int((total + 2.0) * SR)
acc = np.zeros(n)
chords = []
for b, m in enumerate(score):
    final = b == len(score) - 1
    for st, d, ps_ in m["lh"]:
        is_bass = len(set(p % 12 for p in ps_)) == 1 and max(ps_) <= 55
        shifted = [p + (BASS_DOWN if is_bass else BAND_UP) for p in ps_]
        length = d * BEAT * (0.95 if is_bass else 0.8)
        if final:
            length = max(length, 0.6)
        s = sum(piano(hz(p), length) for p in shifted) / (1 if is_bass else 2.2)
        i = int((t0_bar[b] + st * BEAT) * SR)
        acc[i:i + len(s)] += s[: max(0, n - i)]
    pcs = sorted({p % 12 for _, _, ps_ in m["lh"] for p in ps_})
    chords.append((b, [((p + SHIFT) % 12) for p in pcs]))
acc = acc / np.abs(acc).max() * 0.9
wavfile.write(f"{out_dir}/band_guide.wav", SR, (acc * 32767).astype(np.int16))
names = "C C# D Eb E F F# G Ab A Bb B".split()
print("band guide:", f"{n / SR:.1f} s;", "bar pitch classes:",
      "; ".join(f"{b}:{''.join(names[p] + ' ' for p in pc).strip()}" for b, pc in chords))
```

## Script: home_claude/ueberzieher/lyrics_de.py

```python
"""Reutter's original German words for verse 1 + refrain of "Der Überzieher" (public domain),
one syllable per score note, spelled with English (ARPAbet) phonemes because SoulX-Singer has no
German. Approximations: ü -> UW, ö -> ER, ich-Laut -> SH, ach-Laut -> K, final -er -> AH0,
German s before a vowel -> Z, w -> V, v -> F, st/sp at word start -> SH T / SH P.
"""


def bar(*sy):
    return [(t, p.split()) for t, p in sy]


LYRICS_DE = {
    4: bar(("Ken", "K EH1 N"), ("nen", "N AH0 N")),
    5: bar(("Sie", "Z IY1"), ("denn", "D EH1 N"), ("die", "D IY1"), ("Ge", "G AH0"), ("schich", "SH IH1 SH"),
           ("te", "T AH0"), ("von", "F AO1 N"), ("dem", "D EH1 M")),
    6: bar(("Ü", "UW1"), ("ber", "B AH0"), ("zie", "T S IY1"), ("her", "AH0"), ("schon", "SH OW1 N"),
           ("den", "D EY1 N"), ("sich", "Z IH1 SH")),
    7: bar(("kauf", "K AW1 F"), ("te", "T AH0"), ("der", "D EH1 R"), ("Herr", "HH EH1 R"), ("Fich", "F IH1 SH"),
           ("te", "T AH0"), ("bei", "B AY1"), ("der", "D EH1 R")),
    8: bar(("Fir", "F IH1 R"), ("ma", "M AA0"), ("Stern", "SH T EH1 R N"), ("und", "UH1 N T"), ("Sohn", "Z OW1 N"),
           ("Die", "D IY1"), ("ser", "Z AH0")),
    9: bar(("Pa", "P AA1"), ("le", "L AH0"), ("tot", "T OW1"), ("war'n", "V AA1 R N"), ("Pracht", "P R AA1 K T"),
           ("stück", "SH T UH1 K"), ("und", "UH1 N T"), ("der", "D EH1 R")),
    10: bar(("Preis", "P R AY1 S"), ("war", "V AA1 R"), ("gar", "G AA1 R"), ("nicht", "N IH1 SH T"),
            ("stark", "SH T AA1 R K"), ("neun", "N OY1 N"), ("und", "UH0 N T")),
    11: bar(("vier", "F IY1 R"), ("zig", "T S IH0 SH"), ("Mark", "M AA1 R K"), ("und", "UH1 N T"),
            ("acht", "AA1 K T"), ("zig", "T S IH0 SH"), ("nicht", "N IH1 SH T"), ("mal", "M AA1 L")),
    12: bar(("gan", "G AA1 N"), ("ze", "T S AH0"), ("fünf", "F UH1 N F"), ("zig", "T S IH0 SH"),
            ("Mark", "M AA1 R K"), ("Der", "D EH1 R"), ("Herr", "HH EH1 R")),
    13: bar(("Stern", "SH T EH1 R N"), ("sprach", "SH P R AA1 K"), ("Sein", "Z AY1 N"), ("Sie", "Z IY1"),
            ("froh", "F R OW1"), ("'sist", "S IH1 S T"), ("mein", "M AY1 N")),
    14: bar(("schön", "SH ER1 N"), ("ster", "S T AH0"), ("Pa", "P AA1"), ("le", "L AH0"), ("tot", "T OW1")),
    15: bar(("Geb'n", "G EY1 B N"), ("Sie", "Z IY1")),
    16: bar(("acht", "AA1 K T"), ("auf", "AW1 F"), ("die", "D IY1")),
    17: bar(("Pracht", "P R AA1 K T"), ("'swird", "S V IH1 R T"), ("ge", "G AH0")),
    18: bar(("stohl'n", "SH T OW1 L N"), ("bei", "B AY1"), ("Tag", "T AA1 K"), ("und", "UH1 N T")),
    19: bar(("Nacht", "N AA1 K T"), ("Sind", "Z IH1 N T"), ("Sie", "Z IY1")),
    20: bar(("mal", "M AA1 L"), ("im", "IH1 M"), ("Lo", "L OW0")),
    21: bar(("kal", "K AA1 L"), ("häng'n", "HH EH1 NG N"), ("Sie'n", "Z IY1 N")),
    22: bar(("vor", "F AO1 R"), ("sich", "Z IH1 SH"), ("auf", "AW1 F"), ("im", "IH1 M")),
    23: bar(("Saal", "Z AA1 L"), ("Schau'n", "SH AW1 N"), ("Sie'n", "Z IY1 N")),
    24: bar(("dann", "D AA1 N"), ("im", "IH1"), ("mer", "M AH0")),
    25: bar(("an", "AA1 N"), ("bleibt", "B L AY1 P T"), ("der", "D EH1 R")),
    26: bar(("Ü", "UW1"), ("ber", "B AH0"), ("zie", "T S IY1"), ("her", "AH0")),
    27: bar(("dran", "D R AA1 N"), ("seh'n", "Z EY1 N"), ("Sie", "Z IY1")),
    28: bar(("weg", "V EH1 K"), ("von", "F AO1 N"), ("dem", "D EH1 M")),
    29: bar(("Fleck", "F L EH1 K"), ("ist", "IH1 S T"), ("der", "D EH1 R")),
    30: bar(("Ü", "UW1"), ("ber", "B AH0"), ("zie", "T S IY1"), ("her", "AH0")),
    31: bar(("weg", "V EH1 K")),
}


# v2: closer to German. Short a -> AH1 (English "cup" vowel is nearer German [a] than AA),
# long/short ü -> IY1/IH1 and ö -> EY1 (unrounded, as in Berlin dialect: "Iberzieher", "scheen"),
# vocalised r after a vowel dropped (der, Herr, Mark, gar, war, vor, vier), long e in "dem".
V2 = {
    "Ü": "IY1", "stück": "SH T IH1 K", "fünf": "F IH1 N F", "schön": "SH EY1 N",
    "der": "D EH1", "Der": "D EH1", "Herr": "HH EH1", "Mark": "M AA1 K", "stark": "SH T AA1 K",
    "gar": "G AA1", "war": "V AA1", "war'n": "V AA1 N", "vor": "F AO1", "vier": "F IY1 AH0",
    "dem": "D EY1 M", "acht": "AH1 K T", "Pracht": "P R AH1 K T", "Nacht": "N AH1 K T",
    "dann": "D AH1 N", "an": "AH1 N", "gan": "G AH1 N", "ma": "M AH0",
}
LYRICS_DE2 = {b: [(t, V2[t].split() if t in V2 else p) for t, p in sy] for b, sy in LYRICS_DE.items()}
```

## Script: home_claude/ueberzieher/run_soulx.sh

```bash
#!/bin/bash
# Usage: run_soulx.sh <target.json> <save_dir>   (score mode, exact pitches: no auto_shift)
cd /home/claude/soulx_src/repo || exit 1
export PYTHONPATH=/home/claude/soulx_src/repo:$PYTHONPATH
/home/claude/soulx_src/venv/bin/python -m cli.inference --device cpu \
  --model_path pretrained_models/SoulX-Singer/model.pt --config soulxsinger/config/soulxsinger.yaml \
  --prompt_wav_path /home/claude/soulx_work/prompt.wav --prompt_metadata_path /home/claude/soulx_work/prompt.json \
  --target_metadata_path "$1" --phoneset_path soulxsinger/utils/phoneme/phone_set.json \
  --save_dir "$2" --control score --pitch_shift 0
echo "exit $?"
```

## Script: home_claude/ueberzieher/check_vocal.py

```python
"""Check a SoulX score-mode vocal against its target metadata: per-note pitch (pYIN, pitch class
and exact semitone), note-onset lag, and the words Whisper hears.
Usage: python check_vocal.py <generated.wav> <target.json> [en|de]"""
import json, sys
import numpy as np, librosa
from faster_whisper import WhisperModel
wav, tj = sys.argv[1], sys.argv[2]
lang = sys.argv[3] if len(sys.argv) > 3 else "en"
m = json.load(open(tj))[0]
dur = [float(x) for x in m["duration"].split()]; pit = [int(x) for x in m["note_pitch"].split()]
txt = m["text"].split()
y, sr = librosa.load(wav, sr=24000, mono=True)
f0, vf, _ = librosa.pyin(y, fmin=70, fmax=700, sr=sr, hop_length=240, frame_length=1920)
times = librosa.times_like(f0, sr=sr, hop_length=240)
midi = librosa.hz_to_midi(f0)
t = 0.0; ok_pc = ok_ex = n = 0; bad = []; lags = []
for d, p, w in zip(dur, pit, txt):
    if p > 0:
        sel = (times >= t + d * 0.3) & (times < t + d * 0.85) & ~np.isnan(midi)
        n += 1
        if sel.sum() >= 2:
            med = float(np.median(midi[sel]))
            if round(med) % 12 == p % 12: ok_pc += 1
            if abs(med - p) < 0.6: ok_ex += 1
            else: bad.append(f"{w}:{p}->{med:.1f}")
            # onset lag: first frame within +-0.5 st of target pitch after t-0.25
            win = (times >= t - 0.25) & (times < t + d)
            hit = np.where(win & (np.abs(midi - p) < 0.6))[0]
            if len(hit): lags.append(times[hit[0]] - t)
        else:
            bad.append(f"{w}:{p}->unvoiced")
    t += d
print(f"notes {n}: exact {ok_ex}, pitch class {ok_pc}; median onset lag {np.median(lags)*1000:.0f} ms")
print("off:", " ".join(bad))
y16 = librosa.resample(y, orig_sr=sr, target_sr=16000)
segs, _ = WhisperModel("small.en" if lang == "en" else "small", device="cpu", compute_type="int8").transcribe(y16, language=lang, word_timestamps=True)
heard = " ".join(s.text.strip() for s in segs)
print("heard:", heard)
```

## Script: home_claude/ueberzieher/check_band_vs_guide.py

```python
"""Compare a generated band with its chords-only guide, bar by bar.

Usage: python check_band_vs_guide.py <band.wav> <guide.wav> <song.json>
For each bar: chroma cosine similarity between band and guide, and whether the best-fitting
chord (24 triads + 12 dominant sevenths) is the same. Also: tempo, and onset alignment of the band
to the guide's beat grid.
"""
import json
import sys

import librosa
import numpy as np

band_p, guide_p, song_p = sys.argv[1:4]
song = json.load(open(song_p))
starts = song["bar_starts"] + [song["total"]]
SR = 22050
band, _ = librosa.load(band_p, sr=SR, mono=True)
guide, _ = librosa.load(guide_p, sr=SR, mono=True)
names = "C C# D Eb E F F# G Ab A Bb B".split()
T = []
for r in range(12):
    for kind, iv in (("", (0, 4, 7)), ("m", (0, 3, 7)), ("7", (0, 4, 7, 10))):
        v = np.zeros(12)
        v[[(r + i) % 12 for i in iv]] = 1
        T.append((names[r] + kind, v / np.linalg.norm(v)))


def chroma_bar(y, a, b):
    seg = y[int(a * SR):int(b * SR)]
    if len(seg) < SR * 0.2:
        return None
    c = librosa.feature.chroma_cqt(y=seg, sr=SR, bass_octaves=0).mean(1) if False else \
        librosa.feature.chroma_cqt(y=seg, sr=SR).mean(1)
    return c / (np.linalg.norm(c) + 1e-9)


def best(c):
    return max(T, key=lambda t: float(t[1] @ c))[0]


sims, same, rows = [], 0, []
for b in range(1, len(starts) - 1):
    cb, cg = chroma_bar(band, starts[b], starts[b + 1]), chroma_bar(guide, starts[b], starts[b + 1])
    if cb is None or cg is None:
        continue
    s = float(cb @ cg)
    sims.append(s)
    bb, bg = best(cb), best(cg)
    same += bb == bg
    rows.append(f"{b}:{bg}{'' if bb == bg else '->' + bb}({s:.2f})")
print(f"bars {len(sims)}: same chord {same}, median similarity {np.median(sims):.2f}, min {min(sims):.2f}")
print(" ".join(rows))

beat = 60.0 / song["bpm"]
tempo = librosa.beat.beat_track(y=band, sr=SR)[0]
on = librosa.onset.onset_detect(y=band, sr=SR, units="time")
grid = np.arange(0, song["total"], beat / 2)
best_shift, best_hit = 0, 0
for sh in np.arange(-0.2, 0.2001, 0.005):
    hit = np.mean([np.min(np.abs(grid - (o - sh))) < 0.06 for o in on if o < song["total"]])
    if hit > best_hit:
        best_hit, best_shift = hit, sh
print(f"band tempo {float(np.atleast_1d(tempo)[0]):.1f} bpm (score {song['bpm']}), onsets on the eighth grid "
      f"{best_hit * 100:.0f}% at shift {best_shift * 1000:+.0f} ms, length {len(band) / SR:.1f} s")
```

## Script: home_claude/ueberzieher/assemble_vocal.py

```python
"""Place SoulX vocal segments on the song timeline.

Usage: python assemble_vocal.py <song_total_s> <out.wav> <seg.wav>:<song_start_s>:<lead_s> [...]
Each segment's first note (at lead_s inside its file) lands on song_start_s. Output 44.1 kHz mono,
long enough for the whole song, silence elsewhere.
"""
import sys

import librosa
import numpy as np
import soundfile as sf

SR = 44100
total, out = float(sys.argv[1]), sys.argv[2]
track = np.zeros(int((total + 3) * SR))
for spec in sys.argv[3:]:
    path, start, lead = spec.rsplit(":", 2)
    y, _ = librosa.load(path, sr=SR, mono=True)
    i = int(round((float(start) - float(lead)) * SR))
    if i < 0:
        y, i = y[-i:], 0
    y = y[: len(track) - i]
    fade = int(0.02 * SR)
    y[:fade] *= np.linspace(0, 1, fade)
    y[-fade:] *= np.linspace(1, 0, fade)
    track[i:i + len(y)] += y
    print(f"{path}: placed at {i / SR:.3f} s ({len(y) / SR:.2f} s)")
sf.write(out, track, SR)
```

## Script: home_claude/acestep_work/run_band.py

```python
"""ACE-Step 1.5 on CPU: chords-only guide -> instrumental 1920s waltz band (no vocals).

Usage: python run_band.py <repo_dir> <guide.wav> <out_dir> <cover_strength> [seed]
Task from ACESTEP_TASK (default cover-nofsq: keeps the guide's exact harmony and timing).
"""
import os
import sys
import time

os.environ.setdefault("ACESTEP_CPU_BF16", "1")
repo, src, out_dir, strength = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 7
task = os.environ.get("ACESTEP_TASK", "cover-nofsq")
sys.path.insert(0, repo)

import torch  # noqa: E402

torch.set_num_threads(os.cpu_count() or 2)
from acestep.handler import AceStepHandler  # noqa: E402
from acestep.llm_inference import LLMHandler  # noqa: E402
from acestep.inference import GenerationParams, GenerationConfig, generate_music  # noqa: E402

t0 = time.time()
dit = AceStepHandler()
status, ok = dit.initialize_service(project_root=repo, config_path="acestep-v15-turbo", device="cpu")
print("init:", ok, f"{time.time() - t0:.0f}s", dit.dtype, flush=True)
if not ok:
    sys.exit(1)

params = GenerationParams(
    task_type=task,
    src_audio=src,
    caption=os.environ.get("BAND_CAPTION") or (
        "instrumental 1920s vintage vaudeville jazz waltz in 3/4, accompaniment for a crooner: "
        "ragtime piano oom-pah-pah, banjo strums, upright bass on beat one, soft brushed drums, "
        "gentle clarinet fills, warm acoustic small band, no vocals"
    ),
    lyrics="[instrumental]",
    instrumental=True,
    vocal_language="unknown",
    bpm=int(os.environ.get("BAND_BPM", "144")),
    keyscale=os.environ.get("BAND_KEY", "D major"),
    timesignature=os.environ.get("BAND_TS", "3"),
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
```

## Script: home_claude/acestep_work/make_guide.py

```python
"""Render a melody guide for the first half of the Daisy Bell chorus (Harry Dacre, 1892, public domain).

Notes follow the Nottingham Music Database transcription ("Daisy Daisy", K:D, M:3/4),
transposed down one octave for a male voice. Melody = sustained reed-like tone,
accompaniment = quiet waltz "oom-pah-pah" piano chords.
"""
import sys
import numpy as np
from scipy.io import wavfile

SR = 44100
BPM = 144
BEAT = 60.0 / BPM

# (midi pitch or None for rest, beats). D major, one octave below the transcription.
A3, B3, Cs4, D4, E4, Fs4, A4 = 57, 59, 61, 62, 64, 66, 69
MELODY = [
    (A4, 3), (Fs4, 3), (D4, 3), (A3, 3),          # Dai - sy, Dai - sy
    (B3, 1), (Cs4, 1), (D4, 1), (B3, 2), (D4, 1),  # give me your an - swer
    (A3, 5), (None, 1),                            # do
    (E4, 3), (A4, 3), (Fs4, 3), (D4, 3),          # I'm half cra - zy
    (B3, 1), (Cs4, 1), (D4, 1), (E4, 2), (Fs4, 1), # all for the love of
    (E4, 5), (None, 1),                            # you
]

# One chord per bar (root, chord tones as midi), from the transcription's chord symbols.
D, G, A7, Bm, E7 = (
    (38, [54, 57, 62]),
    (43, [55, 59, 62]),
    (45, [55, 61, 64]),
    (47, [54, 59, 62]),
    (40, [56, 59, 62]),
)
CHORDS = [D, D, D, D, G, G, D, D, A7, A7, D, Bm, E7, E7, A7, A7]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def reed(freq, dur):
    """Sustained, clear-pitched tone with soft attack and light vibrato."""
    t = np.arange(int(dur * SR)) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / 0.4, 0, 1)
    phase = 2 * np.pi * freq * np.cumsum(vib) / SR
    sig = sum(a * np.sin(k * phase) for k, a in [(1, 1.0), (2, 0.45), (3, 0.25), (4, 0.12), (5, 0.06)])
    env = np.minimum(1, t / 0.04) * np.minimum(1, (dur - t) / 0.08)
    return sig * np.clip(env, 0, 1)


def voice_ah(freq, dur):
    """Vowel-like 'aah' tone: harmonics weighted by 'a' formants (~730/1090/2440 Hz), vibrato."""
    t = np.arange(int(dur * SR)) / SR
    vib = 1 + 0.008 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.15) / 0.4, 0, 1)
    phase = 2 * np.pi * freq * np.cumsum(vib) / SR
    formants = [(730, 90, 1.0), (1090, 110, 0.5), (2440, 160, 0.25)]
    sig = np.zeros_like(t)
    for k in range(1, 40):
        f = k * freq
        if f > 5000:
            break
        amp = 0.15 / k + sum(g / (1 + ((f - fc) / bw) ** 2) for fc, bw, g in formants)
        sig += amp * np.sin(k * phase)
    env = np.minimum(1, t / 0.06) * np.minimum(1, (dur - t) / 0.1)
    return sig * np.clip(env, 0, 1)


def piano(freq, dur):
    t = np.arange(int(dur * SR)) / SR
    sig = sum(a * np.sin(2 * np.pi * k * freq * t) * np.exp(-t * (2.5 + k)) for k, a in [(1, 1.0), (2, 0.5), (3, 0.2)])
    env = np.minimum(1, t / 0.005) * np.minimum(1, (dur - t) / 0.03)
    return sig * np.clip(env, 0, 1)


def render(out_path, style="reed"):
    total_beats = sum(b for _, b in MELODY)
    n = int((total_beats * BEAT + 1.0) * SR)
    mel = np.zeros(n)
    acc = np.zeros(n)
    tone = voice_ah if style == "voice" else reed
    acc_level = 0.12 if style == "voice" else 0.25

    pos = 0.0
    for pitch, beats in MELODY:
        if pitch is not None:
            s = tone(hz(pitch), beats * BEAT * 0.97)
            i = int(pos * BEAT * SR)
            mel[i:i + len(s)] += s
        pos += beats

    for bar, (root, tones) in enumerate(CHORDS):
        for beat in range(3):
            start = (bar * 3 + beat) * BEAT
            i = int(start * SR)
            if beat == 0:
                s = piano(hz(root), BEAT * 0.95)
            else:
                s = sum(piano(hz(m), BEAT * 0.8) for m in tones) / 2.5
            acc[i:i + len(s)] += s

    mix = mel / np.abs(mel).max() * (1 - acc_level) + acc / np.abs(acc).max() * acc_level
    mix = mix / np.abs(mix).max() * 0.9
    wavfile.write(out_path, SR, (mix * 32767).astype(np.int16))
    print(f"wrote {out_path}: {n / SR:.1f} s, {total_beats} beats at {BPM} bpm")


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "reed")
```

## Script: home_claude/acestep_work/sep_vocals.py

```python
"""Separate vocals from a song with Demucs (htdemucs) and save vocals + accompaniment WAVs.
Usage: python sep_vocals.py <in.wav> <out_prefix>"""
import sys, torch, soundfile as sf, numpy as np, librosa
from demucs.pretrained import get_model
from demucs.apply import apply_model
inp, prefix = sys.argv[1], sys.argv[2]
model = get_model("htdemucs"); model.eval()
y, sr = librosa.load(inp, sr=model.samplerate, mono=False)
if y.ndim == 1: y = np.stack([y, y])
wav = torch.tensor(y, dtype=torch.float32)[None]
ref = wav.mean(1, keepdim=True); m, s = ref.mean(), ref.std()
with torch.no_grad():
    out = apply_model(model, (wav - m) / s, device="cpu", progress=False)[0] * s + m
names = model.sources
voc = out[names.index("vocals")].numpy().T
acc = sum(out[i] for i, n in enumerate(names) if n != "vocals").numpy().T
sf.write(prefix + "_vocals.wav", voc, model.samplerate)
sf.write(prefix + "_backing.wav", acc, model.samplerate)
rms = lambda x: float(np.sqrt((x ** 2).mean()))
print(f"vocals rms={rms(voc):.4f} backing rms={rms(acc):.4f} ratio={rms(voc)/max(rms(acc),1e-9):.2f}")
```

## Script: home_claude/acestep_work/mix_song.py

```python
"""Mix the SoulX vocal over the ACE-Step band and make a clean and a gramophone version.

Usage: python mix_song.py <vocal.wav> <vocal_lead_s> <band.wav> <band_vocal_entry_s> <out_prefix>
The vocal is shifted so its first note (at vocal_lead_s) lands on band_vocal_entry_s.
Writes <out_prefix>_clean.wav, <out_prefix>_vintage.wav (both 44.1 kHz mono) and prints levels.
"""
import sys

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
voc_path, voc_lead, band_path, entry, prefix = sys.argv[1], float(sys.argv[2]), sys.argv[3], float(sys.argv[4]), sys.argv[5]

vocal, _ = librosa.load(voc_path, sr=SR, mono=True)
band, _ = librosa.load(band_path, sr=SR, mono=True)

# place the vocal
offset = int(round((entry - voc_lead) * SR))
v = np.zeros_like(band)
v[offset:offset + len(vocal)] = vocal[: max(0, len(band) - offset)]


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x[np.abs(x) > 1e-4] ** 2)) + 1e-12)


def gain_to(x, target_db):
    return x * 10 ** ((target_db - rms_db(x)) / 20)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "highpass", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "lowpass", fs=SR, output="sos"), x)


def small_room(x, wet=0.12):
    """Short, dark reverb tail from decaying filtered noise."""
    n = int(0.6 * SR)
    rng = np.random.default_rng(1)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.12 * SR))
    ir = lp(ir, 3500)
    ir /= np.sqrt(np.sum(ir ** 2))
    return x + wet * fftconvolve(x, ir)[: len(x)]


# clean mix: vocal about 5 dB above the band, gentle room on the vocal
v = small_room(hp(v, 90))
mix = gain_to(v, -17) + gain_to(band, -22)
fade = int(1.5 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)
clean = mix / np.abs(mix).max() * 0.89

# vintage: narrow band like an acoustic gramophone, soft saturation, crackle and hiss
x = lp(hp(clean, 280, 4), 4200, 4)
x = np.tanh(2.2 * x) / np.tanh(2.2)
rng = np.random.default_rng(7)
crackle = np.zeros_like(x)
clicks = rng.random(len(x)) < 6 / SR                      # about 6 clicks per second
crackle[clicks] = rng.standard_normal(clicks.sum()) * 0.5
crackle = fftconvolve(crackle, np.exp(-np.arange(60) / 8))[: len(x)]
hiss = lp(hp(rng.standard_normal(len(x)), 2000), 6000) * 0.006
wobble = 1 + 0.015 * np.sin(2 * np.pi * 0.55 * np.arange(len(x)) / SR)   # slight turntable flutter in level
x = x * wobble + 0.08 * hp(crackle, 1500) + hiss
vintage = x / np.abs(x).max() * 0.89

sf.write(prefix + "_clean.wav", clean, SR)
sf.write(prefix + "_vintage.wav", vintage, SR)
print(f"vocal offset {offset / SR:.2f} s; length {len(band) / SR:.1f} s; "
      f"vocal {rms_db(gain_to(v, -17)):.1f} dB, band {rms_db(gain_to(band, -22)):.1f} dB")
```

## Script: home_claude/soulx_work/build_prompt_meta.py

```python
"""Build SoulX-Singer prompt metadata (score mode) from a clean a cappella vocal.

Usage: python build_prompt_meta.py <vocals.wav> <out_prefix> <max_seconds>
Writes <out_prefix>.wav (24 kHz mono, cropped at a pause) and <out_prefix>.json.
Word timing: faster-whisper word timestamps. Notes: pYIN pitch runs inside each word.
Phonemes: CMU dictionary (ARPAbet), joined per word as SoulX expects ("en_D-EY1-Z-IY0").
"""
import json
import re
import sys

import cmudict
import librosa
import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel

SR, HOP = 24000, 480          # SoulX config: 24 kHz, hop 480 -> 50 frames/s
FPS = SR / HOP

src, prefix, max_sec = sys.argv[1], sys.argv[2], float(sys.argv[3])
y, _ = librosa.load(src, sr=SR, mono=True)

# 1. words with timestamps
asr = WhisperModel("small.en", device="cpu", compute_type="int8")
y16 = librosa.resample(y, orig_sr=SR, target_sr=16000)
segs, _ = asr.transcribe(y16, beam_size=5, word_timestamps=True, condition_on_previous_text=False)
words = []
for s in segs:
    for w in s.words:
        clean = re.sub(r"[^A-Za-z']", "", w.word).lower()
        if clean:
            words.append([clean, float(w.start), float(w.end)])

# 2. crop at the last pause before max_sec
cut = max_sec
for i in range(len(words) - 1):
    gap_start, gap_end = words[i][2], words[i + 1][1]
    if gap_end <= max_sec and gap_end - gap_start > 0.15:
        cut = (gap_start + gap_end) / 2
words = [w for w in words if w[2] <= cut]
cut = min(cut, words[-1][2] + 0.3)
y = y[: int(cut * SR)]
sf.write(prefix + ".wav", y, SR)

# 3. pitch per frame
f0, voiced, _ = librosa.pyin(y, fmin=65, fmax=600, sr=SR, frame_length=2048, hop_length=HOP)
midi = np.where(voiced & ~np.isnan(f0), librosa.hz_to_midi(np.nan_to_num(f0, nan=1.0)), np.nan)

cmu = cmudict.dict()


def phon(word):
    w = {"belle": "bell"}.get(word, word)
    pr = cmu.get(w)
    if not pr:
        raise SystemExit(f"no pronunciation for {word!r}")
    return "en_" + "-".join(pr[0])


def notes_in(t0, t1):
    """Split a word span into stable-pitch notes: [(dur, midi)]."""
    a, b = int(round(t0 * FPS)), max(int(round(t1 * FPS)), int(round(t0 * FPS)) + 1)
    seg = midi[a:b]
    if np.all(np.isnan(seg)):
        near = midi[max(0, a - 10): b + 10]
        p = int(round(np.nanmedian(near))) if not np.all(np.isnan(near)) else 0
        return [(t1 - t0, p)]
    vals = np.where(np.isnan(seg), np.nan, np.round(seg))
    # fill unvoiced frames with neighbours, then smooth single-frame jitter
    idx = np.where(~np.isnan(vals))[0]
    vals = np.interp(np.arange(len(vals)), idx, vals[idx])
    vals = np.round(vals)
    runs = []
    for v in vals:
        if runs and runs[-1][1] == v:
            runs[-1][0] += 1
        else:
            runs.append([1, v])
    # merge runs shorter than 0.1 s into the previous (or next) run
    merged = []
    for n, v in runs:
        if merged and n < 0.1 * FPS:
            merged[-1][0] += n
        else:
            merged.append([n, v])
    if len(merged) > 1 and merged[0][0] < 0.1 * FPS:
        merged[1][0] += merged[0][0]
        merged = merged[1:]
    total = sum(n for n, _ in merged)
    span = t1 - t0
    return [(span * n / total, int(v)) for n, v in merged]


dur, text, ph, pitch, ntype = [], [], [], [], []
t = 0.0
for w, ws, we in words:
    if ws - t > 0.02:
        dur.append(ws - t); text.append("<SP>"); ph.append("<SP>"); pitch.append(0); ntype.append(1)
    p = phon(w)
    for k, (d, m) in enumerate(notes_in(ws, we)):
        dur.append(d); text.append(w); ph.append(p); pitch.append(m); ntype.append(2 if k == 0 else 3)
    t = we
if cut - t > 0.02:
    dur.append(cut - t); text.append("<SP>"); ph.append("<SP>"); pitch.append(0); ntype.append(1)

meta = [{
    "index": f"prompt_0_{int(cut * 1000)}",
    "language": "English",
    "time": [0, int(cut * 1000)],
    "duration": " ".join(f"{d:.2f}" for d in dur),
    "text": " ".join(text),
    "phoneme": " ".join(ph),
    "note_pitch": " ".join(str(p) for p in pitch),
    "note_type": " ".join(str(n) for n in ntype),
}]
json.dump(meta, open(prefix + ".json", "w"), indent=1)
sung = [p for p in pitch if p > 0]
print(f"prompt {cut:.2f} s, {len(words)} words, {len(dur)} notes, pitch median {np.median(sung):.0f} "
      f"(range {min(sung)}-{max(sung)})")
print(" ".join(text))
```
