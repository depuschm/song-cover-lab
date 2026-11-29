import json, sys
import librosa, numpy as np
wav, song_p = sys.argv[1], sys.argv[2]
spots = [float(x) for x in sys.argv[3:]]
notes = json.load(open(song_p))["notes"]
y, sr = librosa.load(wav, sr=16000)
db = 20*np.log10(librosa.feature.rms(y=y, frame_length=320, hop_length=160)[0]+1e-6)
f0, _, vp = librosa.pyin(y, fmin=60, fmax=500, sr=sr, hop_length=160, frame_length=1024)
mid = librosa.hz_to_midi(f0); t = np.arange(len(db))*160/sr
for s in spots:
    near = [n for n in notes if n["t"] - 0.6 < s < n["t"] + n["dur"] + 0.6]
    print(f"--- {int(s//60)}:{s%60:05.2f}  notes: " + ", ".join(f"{n['syl']}@{n['t']%60:.2f}-{(n['t']+n['dur'])%60:.2f} p{n['pitch']} {'-'.join(n['ph'])}" for n in near))
    row = []
    for i in np.where((t >= s - 0.35) & (t < s + 0.35))[0]:
        m = '' if np.isnan(mid[i]) else f"{mid[i]:.1f}"
        row.append(f"{t[i]%60:.2f}:{db[i]:.0f}/{m}")
    for k in range(0, len(row), 7): print("   " + "  ".join(row[k:k+7]))
