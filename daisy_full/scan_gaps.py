"""Scan a mix for near-silent drop-outs inside the song (>= 120 ms at 24 dB under the median level).
Usage: python scan_gaps.py <mix.wav> [start_s] [end_s]"""
import sys, librosa, numpy as np
y, sr = librosa.load(sys.argv[1], sr=16000); hop = 160
a = float(sys.argv[2]) if len(sys.argv) > 2 else 9.5; b = float(sys.argv[3]) if len(sys.argv) > 3 else len(y) / sr - 3
db = 20 * np.log10(librosa.feature.rms(y=y, frame_length=640, hop_length=hop)[0] + 1e-6); t = np.arange(len(db)) * hop / sr
ref = np.median(db[(t > a) & (t < b)]); low = (db < ref - 24) & (t > a) & (t < b)
gaps, k = [], 0
while k < len(low):
    if low[k]:
        j = k
        while j < len(low) and low[j]: j += 1
        if (j - k) * hop / sr >= 0.12: gaps.append((t[k], (j - k) * hop / sr, db[k:j].min()))
        k = j
    k += 1
print(f"{sys.argv[1]}: median {ref:.0f} dB; {len(gaps)} near-silent gap(s)" + "".join(f"\n   {int(g//60)}:{g%60:05.2f} {d*1000:.0f} ms (down to {m:.0f} dB)" for g, d, m in gaps))
