"""Daisy Bell (Harry Dacre, 1892; this edition 1893, public domain): the score and lyrics turned into
everything the singer and the band need. The whole song: intro, 3 x (verse + chorus), a 4-bar interlude
between and at the end; 212 bars at 144 bpm in 3/4, 265 s.

Notes: the original T. B. Harms edition, https://archive.org/details/daisybell00harr (PDF pages 3-5,
in score/daisy.pdf), read with homr into score/p-3..p-5.musicxml and checked against the scan bar by
bar; every misread is fixed below with a comment.

Writes to <out_dir> (normally build/):
  song.json            every sung note of the whole song (syllable, phonemes, time, pitch) + section starts
  segments.json        where each singer part starts on the song timeline
  target_<part>.json   the SoulX-Singer singer part (score metadata) for each of the 8 parts
                       (v1a v1b v2a v2b v3a v3b = verse halves, ca cb = chorus halves)
  band_block_guide.wav chords-only piano guide for ACE-Step: intro + verse + chorus + interlude + 4 verse
                       bars (80 bars); assemble_band.py builds the whole song's band from this block.
                       The score's stop bars are filled with soft chords (FILL_STOPS=0 turns that off)
The lyrics check (pipeline/lint_lyrics.py) runs first; the build stops if it fails.
Usage: python build_song.py <score_dir> <out_dir> [bpm] [vocal_shift] [band_shift]
       (Daisy Bell: build_song.py score build 144 -17 -5, with $OMR_PY from pipeline/env.sh)
"""
import json
import os
import sys
import subprocess  # noqa: E402
PIPE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline")
# the lyrics check runs first: a wrong syllable split or dictionary pick must never reach the singer
if subprocess.run([sys.executable, os.path.join(PIPE, "lint_lyrics.py"), __file__]).returncode:
    sys.exit("lyrics check failed: fix the errors above before building")

import cmudict
import numpy as np
from music21 import converter
from scipy.io import wavfile

sys.path.insert(0, os.path.join(PIPE, "band"))
from synth import SR, hz, piano  # noqa: E402

score_dir, out_dir = sys.argv[1], sys.argv[2]
BPM = float(sys.argv[3]) if len(sys.argv) > 3 else 144
VSHIFT = int(sys.argv[4]) if len(sys.argv) > 4 else -17     # G major -> D major, octave + 4th down
BSHIFT = int(sys.argv[5]) if len(sys.argv) > 5 else -5      # band guide: G -> D
BEAT = 60.0 / BPM
BAR = 3 * BEAT


# ------------------------------------------------------------------ read the OMR pages
def page_bars(name):
    s = converter.parse(f"{score_dir}/{name}.musicxml")
    parts = [p.getElementsByClass("Measure") for p in s.parts]
    out = []
    for i in range(len(parts[0])):
        def ev(part):
            r = []
            for el in part[i].recurse().notesAndRests:
                st, d = float(el.offset), float(el.quarterLength)
                if st >= 3:                     # OMR overflow beyond a 3/4 bar: drop
                    continue
                d = min(d, 3 - st)
                if el.isRest:
                    r.append((st, d, None))
                elif el.isChord:
                    r.append((st, d, [n.pitch.midi for n in el.notes]))
                else:
                    r.append((st, d, [el.pitch.midi]))
            return r
        voice = [(st, d, None if p is None else p[0]) for st, d, p in ev(parts[0])]
        acc = [e for e in ev(parts[2]) if e[2]] + [e for e in ev(parts[1]) if e[2] and len(e[2]) >= 2]
        out.append({"voice": voice, "acc": acc})
    return out


p3, p4, p5 = page_bars("p-3"), page_bars("p-4"), page_bars("p-5")
INTRO = p3[:8]
VERSE = p3[8:] + p4             # 32 bars
CHORUS = p5                     # 32 bars
assert len(VERSE) == 32 and len(CHORUS) == 32

# fixes after checking the scan: triplet "mar-" (durations read as 0) and the accented "sweet" (read as half)
A4, B4, G4, D5, D3, D2, Fs3, A3, C4, D4 = 69, 71, 67, 74, 50, 38, 54, 57, 60, 62
CHORUS[18]["voice"] = [(0, 1 / 3, A4), (1 / 3, 1 / 3, B4), (2 / 3, 1 / 3, A4), (1, 2, G4)]
CHORUS[25]["voice"] = [(0, 1, A4), (1, 1, None), (2, 1, None)]
# verse bars 31-32 ("Bell!", rit.): the accompaniment read garbled; the scan shows a held D7
for b in (30, 31):
    VERSE[b]["acc"] = [(0, 3, [D2, D3]), (0, 3, [Fs3, A3, C4, D4])]

# ------------------------------------------------------------------ lyrics (public domain, as printed)
# "-" splits syllables; "_" = the previous syllable continues on a new pitch (melisma);
# "~" = tied note (merged into the previous one)
VERSES = [
    "There is a flow-er with-in my heart, Dai-sy, Dai-sy! Plant-ed one day by a glanc-ing dart, "
    "Plant-ed by Dai-_-sy Bell! ~ Wheth-er she loves me or loves me not, Some-times it's hard to tell; ~ "
    "Yet I am long-ing to share the lot Of beau-ti-ful Dai-sy Bell! ~",
    "We will go tan-dem as man and wife, Dai-sy, Dai-sy! Ped-ling a-way down the road of life, "
    "I and my Dai-_-sy Bell! ~ When the roads dark we can both de-spise Plice-men and lamps as well; ~ "
    "There are bright lights in the daz-zling eyes Of beau-ti-ful Dai-sy Bell! ~",
    "I will stand by you in wheel or woe, Dai-sy, Dai-sy! You'll be the belle which I'll ring, you know! "
    "Sweet lit-tle Dai-_-sy Bell! ~ You'll take the lead in each trip we take, Then, if I don't do well, ~ "
    "I will per-mit you to use the brake, My beau-ti-ful Dai-sy Bell! ~",
]
CHORUS_TEXT = ("Dai-sy, Dai-sy, give me your an-swer, do! ~ I'm half cra-zy, all for the love of you! ~ "
               "It won't be a styl-ish mar-_-_-riage, ~ I can't af-ford a car-riage, ~ "
               "But you'll look sweet On the seat Of a bi-cy-cle built for two! ~")

cmu = cmudict.dict()
PRON = {"the": ["DH", "AH0"], "a": ["AH0"], "your": ["Y", "AO1", "R"], "of": ["AH1", "V"],
        "and": ["AE1", "N", "D"], "to": ["T", "UW1"], "for": ["F", "AO1", "R"], "my": ["M", "AY1"],
        "pedling": ["P", "EH1", "D", "L", "IH0", "NG"], "plicemen": ["P", "L", "IY1", "S", "M", "AH0", "N"],
        "dazzling": ["D", "AE1", "Z", "L", "IH0", "NG"], "roads": ["R", "OW1", "D", "Z"],
        "belle": ["B", "EH1", "L"], "i'm": ["AY1", "M"], "you'll": ["Y", "UW1", "L"], "i'll": ["AY1", "L"],
        # the dictionary's first entry is the wrong word here: "take the lead" (leed), "use the brake" (yooz)
        "lead": ["L", "IY1", "D"], "use": ["Y", "UW1", "Z"],
        "sometimes": ["S", "AH1", "M", "T", "AY2", "M", "Z"]}    # SOME-times, not some-TIMES
# words with several real pronunciations whose first dictionary entry was checked and is right here
PRON_OK = {"within", "or", "am", "lot", "as", "when", "are", "permit", "carriage", "on"}
NO_ONSET = {"NG"}   # English never starts a syllable with "ng"
ONSETS = {("S", "T"), ("T", "R"), ("P", "R"), ("B", "R"), ("K", "R"), ("G", "R"), ("D", "R"), ("F", "R"),
          ("P", "L"), ("B", "L"), ("K", "L"), ("G", "L"), ("F", "L"), ("S", "L"), ("S", "P"), ("S", "K")}


def word_syllables(w):
    ph = PRON.get(w) or cmu[w][0]
    vow = [i for i, p in enumerate(ph) if p[-1].isdigit()]
    cuts = [0]
    for a, b in zip(vow, vow[1:]):
        cl = ph[a + 1:b]
        c = a + 1 if len(cl) <= 1 else (b - 2 if tuple(cl[-2:]) in ONSETS else b - 1)
        while c < b and ph[c] in NO_ONSET:      # "long-ing", never "lo-nging"
            c += 1
        cuts.append(c)
    cuts.append(len(ph))
    return [ph[c:d] for c, d in zip(cuts, cuts[1:])]


def tokens(text):
    """-> list of (kind, syllable_text, phonemes): kind 'syl', 'mel' (melisma) or 'tie'."""
    out = []
    for tok in text.split():
        if tok == "~":
            out.append(("tie", "", []))
            continue
        parts = [p.strip(".,;:!?\"") for p in tok.split("-")]
        word = "".join(p for p in parts if p != "_").lower()
        syl = word_syllables(word)
        real = [p for p in parts if p != "_"]
        if len(syl) != len(real):
            raise ValueError(f"{tok}: {len(real)} written syllables, {len(syl)} in dictionary {syl}")
        k = 0
        for p in parts:
            if p == "_":
                out.append(("mel", out[-1][1], out[-1][2]))
            else:
                out.append(("syl", p, syl[k]))
                k += 1
    return out


# ------------------------------------------------------------------ song layout
LAYOUT = [("intro", INTRO, None)]
for v in range(3):
    LAYOUT += [(f"verse{v + 1}", VERSE, VERSES[v]), (f"chorus{v + 1}", CHORUS, CHORUS_TEXT)]
    LAYOUT += [("interlude" if v < 2 else "ending", INTRO[4:8], None)]

notes, sections, t = [], [], 0.0
for name, bars, text in LAYOUT:
    sections.append({"name": name, "bar0": int(round(t / BAR)), "t0": t})
    if text:
        sung = [(t + bi * BAR + st * BEAT, d * BEAT, p) for bi, bar in enumerate(bars)
                for st, d, p in bar["voice"] if p is not None]
        toks = tokens(text)
        assert len(toks) == len(sung), (name, len(toks), len(sung))
        for (tt, d, p), (kind, s, ph) in zip(sung, toks):
            if kind == "tie":
                assert notes[-1]["pitch"] == p + VSHIFT, (name, tt, "tie across different pitches")
                notes[-1]["dur"] = tt + d - notes[-1]["t"]
            else:
                notes.append({"sec": name, "t": tt, "dur": d, "pitch": p + VSHIFT, "syl": s, "ph": ph,
                              "type": 3 if kind == "mel" else 2})
    t += len(bars) * BAR
TOTAL = t
json.dump({"bpm": BPM, "vshift": VSHIFT, "bshift": BSHIFT, "bar": BAR, "total": TOTAL,
           "sections": sections, "notes": notes}, open(f"{out_dir}/song.json", "w"), indent=0)
ps = [n["pitch"] for n in notes]
print(f"{len(notes)} sung notes, pitch {min(ps)}-{max(ps)} median {int(np.median(ps))}; "
      f"song {TOTAL:.1f} s, {int(round(TOTAL / BAR))} bars")
print("sections:", " ".join(f"{s['name']}@{s['bar0']}" for s in sections))


# ------------------------------------------------------------------ SoulX segments (each half a section)
def target(seg, sel, lead=0.5):
    dur, text, ph, pitch, ntype = [lead], ["<SP>"], ["<SP>"], [0], [1]
    cur = sel[0]["t"]
    for n in sel:
        if n["t"] - cur > 0.02:
            dur.append(n["t"] - cur); text.append("<SP>"); ph.append("<SP>"); pitch.append(0); ntype.append(1)
        dur.append(n["dur"]); text.append(n["syl"].lower().replace("'", "") or "x")
        ph.append("en_" + "-".join(n["ph"])); pitch.append(n["pitch"]); ntype.append(n["type"])
        cur = n["t"] + n["dur"]
    dur.append(0.4); text.append("<SP>"); ph.append("<SP>"); pitch.append(0); ntype.append(1)
    ms = int(round(sum(dur) * 1000))
    json.dump([{"index": f"{seg}_0_{ms}", "language": "English", "time": [0, ms],
                "duration": " ".join(f"{d:.3f}" for d in dur), "text": " ".join(text),
                "phoneme": " ".join(ph), "note_pitch": " ".join(map(str, pitch)),
                "note_type": " ".join(map(str, ntype))}], open(f"{out_dir}/target_{seg}.json", "w"), indent=1)
    return {"seg": seg, "start": sel[0]["t"], "lead": lead, "seconds": round(sum(dur), 2), "notes": len(sel)}


segs = []
for name, key in [("verse1", "v1"), ("verse2", "v2"), ("verse3", "v3"), ("chorus1", "c")]:
    sec = next(s for s in sections if s["name"] == name)
    half = sec["t0"] + 16 * BAR - 0.5          # split at bar 17 (chorus: "It" is a pickup into bar 17)
    sel = [n for n in notes if n["sec"] == name]
    segs.append(target(key + "a", [n for n in sel if n["t"] < half]))
    segs.append(target(key + "b", [n for n in sel if n["t"] >= half]))
# the chorus is sung once and placed three times: its offset inside each chorus section
c1 = next(s for s in sections if s["name"] == "chorus1")["t0"]
json.dump({"segments": segs, "chorus_t0": [s["t0"] for s in sections if s["name"].startswith("chorus")],
           "chorus1_t0": c1}, open(f"{out_dir}/segments.json", "w"), indent=1)
for s in segs:
    print(f"  {s['seg']}: {s['notes']} notes, {s['seconds']} s, starts at {s['start']:.3f} s")

# ------------------------------------------------------------------ band block guide (chords only)
BLOCK = INTRO + VERSE + CHORUS + INTRO[4:8] + VERSE[:4]
# FILL_STOPS (on unless FILL_STOPS=0): where the score stops the band (a stab, then silence until the next bar), keep the
# chord sounding softly on the remaining beats. The generated band otherwise falls to digital silence
# there, which sounds like an edit. Filled beats are marked "soft" (rendered at half level).
nfill = 0
if os.environ.get("FILL_STOPS", "1") == "1":
    new_block = []
    for bar in BLOCK:
        acc = [(st, d, ps_, 1.0) for st, d, ps_ in bar["acc"]]
        if acc:
            last_end = max(st + d for st, d, _, _ in acc)
            chord = max(acc, key=lambda e: len(e[2]))[2]
            upper = [p for p in chord if p >= 52] or chord
            for b in range(int(np.ceil(last_end - 1e-6)), 3):
                acc.append((b, 0.9, upper, 0.5))
                nfill += 1
        new_block.append(dict(bar, acc=acc))
    BLOCK = new_block
else:
    BLOCK = [dict(bar, acc=[(st, d, ps_, 1.0) for st, d, ps_ in bar["acc"]]) for bar in BLOCK]
n = int((len(BLOCK) * BAR + 1.5) * SR)
acc = np.zeros(n)
for bi, bar in enumerate(BLOCK):
    for st, d, ps_, vel in bar["acc"]:
        is_bass = min(ps_) < 52 and len(set(p % 12 for p in ps_)) == 1
        length = d * BEAT * (0.95 if is_bass else 0.8)
        s = vel * sum(piano(hz(p + BSHIFT), length) for p in ps_) / (1 if is_bass else 2.4)
        i = int((bi * BAR + st * BEAT) * SR)
        acc[i:i + len(s)] += s[: max(0, n - i)]
acc = acc / np.abs(acc).max() * 0.9
wavfile.write(f"{out_dir}/band_block_guide.wav", SR, (acc * 32767).astype(np.int16))
print(f"band block guide: {len(BLOCK)} bars, {n / SR:.1f} s; {nfill} stopped beats filled")
