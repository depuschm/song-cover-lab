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
import subprocess  # noqa: E402
# the lyrics check runs first: a wrong syllable split or dictionary pick must never reach the singer
if subprocess.run([sys.executable, "/home/claude/daisy_full/lint_lyrics.py", __file__]).returncode:
    sys.exit("lyrics check failed: fix the errors above before building")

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
# words with several real pronunciations whose first dictionary entry was checked and is right here
PRON_OK = {"bought", "on", "gets", "or", "when", "against", "fine"}
NO_ONSET = {"NG"}   # English never starts a syllable with "ng" ("long-ing", not "lo-nging")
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
            c = a + 1
        elif tuple(cl[-2:]) in ONSETS:
            c = b - 2
        else:
            c = b - 1
        while c < b and ph[c] in NO_ONSET:
            c += 1
        cuts.append(c)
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
