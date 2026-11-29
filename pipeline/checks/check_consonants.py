"""Check that every hissing consonant of the lyrics is actually audible.

For each consonant of the hissing kind (S Z SH ZH CH JH, and the softer F TH) in song.json, the strongest
frication in its place is measured: in 10 ms frames, only frames where the high band (above 3 kHz)
carries most of the sound (within 8 dB of the whole band; for F and TH within 3 dB, since a breath or the
next word's start is within 4-7 dB and passed for the missing "f" of "wife") count, as a sung vowel never does;
the loudest such frame, relative to the singing level of its note, is the consonant's strength
(none at all = missing). Its place: an ending consonant from 0.3 s before its note ends to 0.12 s
after (so a consonant sung onto the next word, "marria" + "dge-I", still counts); a leading
consonant from up to 0.3 s before the note (singers often start it early) to 0.06 s after it.

Fails a consonant weaker than the limit for its kind, relative to the median of the same kind in this
track (so a voice with less top end is judged against itself): S Z SH ZH CH JH at 11 dB under their
median, F TH at 10 dB under theirs. Tuned on Daisy Bell v6: the swallowed "dge" of "marriage" (2:37,
4:02) measured 22 dB under the singing, the weakest good one 14 dB, the median 9 dB.
Not checked: V and DH ("love", "the"), which are sung with almost no hiss even when clearly heard,
and stops, nasals and R/L, which this measure cannot see.

Usage: python check_consonants.py <vocal.wav> <song.json> [offset_s] [t_from t_to] [--all]
       [--strong=-20 --weak=-29]   fixed limits (e.g. the whole song's) to judge a single take
Exit code = number of missing consonants.
"""
import json
import sys

import librosa
import numpy as np
from scipy.signal import butter, sosfilt

args = [a for a in sys.argv[1:] if not a.startswith("--")]
show_all = "--all" in sys.argv
fixed = {a.split("=")[0][2:]: float(a.split("=")[1]) for a in sys.argv[1:] if a.startswith(("--strong=", "--weak="))}
wav, song_p = args[0], args[1]
off = float(args[2]) if len(args) > 2 else 0.0
t_from = float(args[3]) if len(args) > 3 else -1
t_to = float(args[4]) if len(args) > 4 else 1e9
notes = json.load(open(song_p))["notes"]
y, sr = librosa.load(wav, sr=None)
hop = int(0.005 * sr)
win = int(0.010 * sr)
hp = sosfilt(butter(4, 3000, "highpass", fs=sr, output="sos"), y)
full = 20 * np.log10(librosa.feature.rms(y=y, frame_length=win * 2, hop_length=hop)[0] + 1e-7)
full1 = 20 * np.log10(librosa.feature.rms(y=y, frame_length=win, hop_length=hop)[0] + 1e-7)
hf = 20 * np.log10(librosa.feature.rms(y=hp, frame_length=win, hop_length=hop)[0] + 1e-7)
fric = np.where(hf - full1 > -8, hf, -120.0)     # frication-dominated frames only
# the soft F and TH: only frames where the hiss carries nearly all of the sound (within 3 dB). A breath after
# the word or the start of the next one is noise too, 4-7 dB under the whole, and passed for the missing "f"
# of "wife" (v12, 1:38.75); a sung "f" is within 0.2-1.5 dB ("life", "half")
fric_soft = np.where(hf - full1 > -3, hf, -120.0)
t = np.arange(len(full)) * hop / sr + off

STRONG = {"S", "Z", "SH", "ZH", "CH", "JH"}
WEAK = {"F", "TH"}


def level(a, b):
    sel = (t >= a) & (t < b)
    return np.percentile(full[sel], 80) if sel.sum() else None


items = []
for i, n in enumerate(notes):
    if not (t_from <= n["t"] < t_to) or n["t"] < off or n["t"] + n["dur"] > t[-1]:
        continue
    ph = n["ph"]
    v = next((j for j, p in enumerate(ph) if p[-1].isdigit()), None)
    if v is None:
        continue
    ref = level(n["t"], n["t"] + n["dur"])
    if ref is None or ref < -60:
        continue
    lead = min(0.03 + 0.05 * v, 0.15)
    for j, p in enumerate(ph):
        if p not in STRONG and p not in WEAK:
            continue
        if j < v:      # leading consonant (singers often start it early: look back up to 0.3 s,
            #           but not into the previous note's first 50 ms)
            prev_t = notes[i - 1]["t"] if i else n["t"] - 1.0
            a, b = max(n["t"] - 0.30, prev_t + 0.05), n["t"] + 0.06
        else:          # ending consonant (may be sung onto the next word)
            end = n["t"] + n["dur"]
            a, b = end - 0.3, end + 0.12
        sel = (t >= a) & (t < b)
        if not sel.sum():
            continue
        fr = fric_soft if p in WEAK else fric
        k = np.argmax(fr[sel])
        items.append({"t": n["t"], "syl": n["syl"], "ph": p, "pos": "start" if j < v else "end",
                      "rel": max(float(fr[sel][k] - ref), -60.0), "at": float(t[sel][k])})

limits = {}
for kind, members, drop in (("strong", STRONG, 11.0), ("weak", WEAK, 10.0)):
    rels = [x["rel"] for x in items if x["ph"] in members]
    if rels:
        limits[kind] = (np.median(rels), fixed.get(kind, np.median(rels) - drop))
fails = []
for x in items:
    kind = "strong" if x["ph"] in STRONG else "weak"
    med, lim = limits[kind]
    x["lim"] = lim
    if x["rel"] < lim:
        fails.append(x)
if show_all:
    for x in sorted(items, key=lambda x: x["rel"]):
        print(f"  {int(x['t'] // 60)}:{x['t'] % 60:05.2f} '{x['syl']}' {x['ph']:>2} ({x['pos']}) {x['rel']:+6.1f} dB")
for x in fails:
    print(f"  CONSONANT MISSING {int(x['t'] // 60)}:{x['t'] % 60:05.2f} '{x['syl']}': the '{x['ph']}' at its {x['pos']} "
          f"peaks at {x['rel']:+.0f} dB (limit {x['lim']:+.0f} dB, at {int(x['at'] // 60)}:{x['at'] % 60:05.2f})")
summ = ", ".join(f"{k} median {m:+.0f} dB, limit {l:+.0f} dB" for k, (m, l) in limits.items())
print(f"{wav}: {len(items)} hissing consonants checked ({summ}); {len(fails)} missing")
sys.exit(min(len(fails), 100))
