import sys, numpy as np, soundfile as sf, librosa
p, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
y, sr = sf.read(p); y = y.mean(1) if y.ndim > 1 else y
s = librosa.resample(y, orig_sr=sr, target_sr=16000)
db = 20*np.log10(librosa.feature.rms(y=s, frame_length=320, hop_length=160)[0]+1e-6)
f0, _, vp = librosa.pyin(s, fmin=60, fmax=500, sr=16000, hop_length=160, frame_length=1024)
mid = librosa.hz_to_midi(f0)
for i in range(int(a*100), int(b*100)):
    if i >= len(db): break
    print(f"{i/100:5.2f} {db[i]:5.0f} {'' if np.isnan(mid[i]) else f'{mid[i]:5.1f}'} {vp[i]:.2f}")
