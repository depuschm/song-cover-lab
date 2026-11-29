import sys, numpy as np, librosa
from scipy.signal import lfilter
wav, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
y, sr = librosa.load(wav, sr=16000, offset=a, duration=b - a)
f0, _, vp = librosa.pyin(y, fmin=60, fmax=500, sr=sr, hop_length=320, frame_length=1024)
mid = librosa.hz_to_midi(f0)
db = 20*np.log10(librosa.feature.rms(y=y, frame_length=640, hop_length=320)[0] + 1e-6)
hf = librosa.feature.rms(y=lfilter([1, -0.97], 1, y), frame_length=640, hop_length=320)[0]
def formants(seg):
    seg = lfilter([1, -0.63], 1, seg * np.hamming(len(seg)))
    A = librosa.lpc(seg, order=12)
    r = [z for z in np.roots(A) if np.imag(z) >= 0.01]
    f = sorted(np.angle(r) * sr / (2 * np.pi))
    bw = [-0.5 * sr / (2*np.pi) * np.log(abs(z)) for z in r]
    f = sorted(fr for fr, z in zip(np.angle(r) * sr / (2*np.pi), r) if 200 < fr < 4000 and -0.5*sr/(2*np.pi)*np.log(abs(z)) < 400)
    return f[:3]
# zero-crossing rate marks fricatives (the "dge" / "zh")
zcr = librosa.feature.zero_crossing_rate(y, frame_length=640, hop_length=320)[0]
print(" time    dB  pitch  zcr   F1   F2   F3")
for i in range(len(db)):
    t = a + i * 0.02
    seg = y[i*320:i*320+640]
    F = formants(seg) if len(seg) == 640 and db[i] > -40 else []
    m = f"{mid[i]:5.1f}" if i < len(mid) and not np.isnan(mid[i]) else "   - "
    print(f"{int(t//60)}:{t%60:05.2f} {db[i]:4.0f} {m} {zcr[i]:.2f} " + " ".join(f"{x:4.0f}" for x in F))
