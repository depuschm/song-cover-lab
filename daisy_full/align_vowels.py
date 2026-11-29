"""Put every sung vowel on its beat ("vocal align"): find where each note's vowel reaches its pitch,
then time-warp the take (WSOLA, pitch unchanged) so that point lands on the score's note onset.
Consonants stay just before the beat, as a singer places them.

Usage: python align_vowels.py <in.wav> <target.json> <out.wav> [offset_ms]
offset_ms: where the vowel should land relative to the note onset (default +15 ms).
Notes whose start can't be seen (same pitch as a tied/legato previous note) get no anchor;
the warp between anchors is limited to 0.65-1.5x speed.
"""
import json
import sys

import librosa
import numpy as np
import pytsmod as tsm
import soundfile as sf

src, tj, out = sys.argv[1:4]
OFFSET = float(sys.argv[4]) / 1000 if len(sys.argv) > 4 else 0.015
m = json.load(open(tj))[0]
dur = [float(x) for x in m["duration"].split()]
pit = [int(x) for x in m["note_pitch"].split()]
y, SR = sf.read(src, dtype="float64")
if y.ndim > 1:
    y = y.mean(1)
y16 = librosa.resample(y, orig_sr=SR, target_sr=16000)
hop = 80
f0, _, vp = librosa.pyin(y16, fmin=70, fmax=500, sr=16000, hop_length=hop, frame_length=1024)
mid = librosa.hz_to_midi(f0)
t = np.arange(len(mid)) * hop / 16000

anchors = [(0.0, 0.0)]
start, prev_p, prev_end = 0.0, 0, -1.0
for d, p in zip(dur, pit):
    if p > 0:
        same_legato = p == prev_p and abs(prev_end - start) < 0.02
        if not same_legato:
            # stable arrival: the pitch must stay within 0.6 semitones for 40 ms (not a slide passing through)
            on = (np.abs(mid - p) < 0.6) & (vp > 0.3)
            stable = np.array([on[i:i + 8].all() for i in range(len(on))])
            after_prev = anchors[-1][0] + 0.08
            w = np.where((t >= max(start - 0.15, after_prev)) & (t < start + min(d, 0.35)) & stable)[0]
            if len(w) and abs(t[w[0]] - start - OFFSET) <= 0.2:
                anchors.append((t[w[0]], start + OFFSET))
        prev_p, prev_end = p, start + d
    else:
        prev_p = 0
    start += d
end = len(y) / SR
anchors.append((end, end))

# keep anchors monotonic and the local speed within limits
kept = [anchors[0]]
for s_, g_ in anchors[1:]:
    ps, pg = kept[-1]
    if s_ <= ps + 0.03 or g_ <= pg + 0.03:
        continue
    ratio = (g_ - pg) / (s_ - ps)
    if (s_, g_) != (end, end) and not 0.65 <= ratio <= 1.5:
        # too fast a correction: move this vowel only as far as the speed limit allows, keep the anchor
        g_ = pg + (s_ - ps) * min(max(ratio, 0.65), 1.5)
    kept.append((s_, g_))
shifts = [g_ - s_ for s_, g_ in kept[1:-1]]
anc = np.array([[int(s_ * SR) for s_, _ in kept], [int(g_ * SR) for _, g_ in kept]])
yo = tsm.wsola(y, anc)
yo = librosa.util.fix_length(yo, size=len(y))
sf.write(out, yo.astype(np.float32), SR)
print(f"{len(kept) - 2} vowels moved: median shift {np.median(shifts) * 1000:+.0f} ms, "
      f"largest {max(shifts, key=abs) * 1000:+.0f} ms; written {out}")
