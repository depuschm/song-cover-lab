"""Check that every held note is actually held: the voice must sing through most of it.

For each note of at least 0.6 s that runs straight into the next word (no rest in the score), the
share of the note during which the voice sounds (voiced, within 20 dB of the note's own level) is
measured, measured from where the voice starts on that note. A singer ends the vowel only near the
end, for the closing consonant; when the vowel stops after half the note and hiss or silence fills
the rest ("brayk-hh ... My"), the word sounds clipped.

Fails a held note whose voiced share is under 70%, or more than 25 points under the median of all
held notes in the track.

Usage: python check_held_notes.py <vocal.wav> <song.json> [offset_s] [t_from t_to] [--all]
Exit code = number of clipped held notes.
"""
import json
import sys

import numpy as np
import parselmouth

args = [a for a in sys.argv[1:] if not a.startswith("--")]
show_all = "--all" in sys.argv
wav, song_p = args[0], args[1]
off = float(args[2]) if len(args) > 2 else 0.0
t_from = float(args[3]) if len(args) > 3 else -1
t_to = float(args[4]) if len(args) > 4 else 1e9
notes = [n for n in json.load(open(song_p))["notes"]]
snd = parselmouth.Sound(wav)
if snd.n_channels > 1:
    snd = snd.convert_to_mono()
P = snd.to_pitch(time_step=0.01, pitch_floor=60, pitch_ceiling=500)
I = snd.to_intensity(time_step=0.01)

rows = []
for i, (n, m) in enumerate(zip(notes, notes[1:])):
    if n["dur"] < 0.6 or m["t"] - (n["t"] + n["dur"]) >= 0.15 or n.get("type") == 3:
        continue
    a, b = n["t"], n["t"] + n["dur"]
    # melisma continuations belong to the same held syllable
    j = i + 1
    while j < len(notes) and notes[j].get("type") == 3:
        b = notes[j]["t"] + notes[j]["dur"]
        j += 1
    if not (t_from <= a < t_to) or a - off < 0 or b - off > snd.duration:
        continue
    ts = np.arange(a, b, 0.01)
    lv = np.array([I.get_value(t - off) for t in ts])
    vo = np.array([P.get_value_at_time(t - off) == P.get_value_at_time(t - off) for t in ts])
    if not vo.any():
        continue
    ref = np.nanpercentile(lv[vo], 80)
    sung = vo & (lv > ref - 20)
    first = int(np.argmax(sung))
    share = float(sung[first:].mean())
    # where the voice first stops for 80 ms or more after it started
    stop_at, run = None, 0
    for k in range(first, len(sung)):
        run = 0 if sung[k] else run + 1
        if run == 8:
            stop_at = ts[k - 7]
            break
    rows.append({"t": a, "syl": n["syl"], "dur": b - a, "share": share,
                 "stops": (b - stop_at) if stop_at is not None else 0.0})
med = float(np.median([r["share"] for r in rows])) if rows else 1.0
fails = [r for r in rows if r["share"] < 0.70 or r["share"] < med - 0.25]
if show_all:
    for r in sorted(rows, key=lambda r: r["share"]):
        print(f"  {int(r['t'] // 60)}:{r['t'] % 60:05.2f} '{r['syl']}' ({r['dur']:.2f} s): voice through {r['share'] * 100:.0f}%")
for r in fails:
    print(f"  HELD NOTE CLIPPED {int(r['t'] // 60)}:{r['t'] % 60:05.2f} '{r['syl']}' ({r['dur']:.2f} s): the voice sounds through "
          f"only {r['share'] * 100:.0f}% of it; the voice stops {r['stops'] * 1000:.0f} ms before the note ends (median {med * 100:.0f}%)")
print(f"{wav}: {len(rows)} held notes checked (median {med * 100:.0f}% sung), {len(fails)} clipped")
sys.exit(min(len(fails), 100))
