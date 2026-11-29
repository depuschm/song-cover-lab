import sys, numpy as np, librosa
from scipy.signal import butter, sosfilt
def env(f):
    y, sr = librosa.load(f, sr=24000)
    hp = sosfilt(butter(4, 4000, "highpass", fs=sr, output="sos"), y)
    e = 20*np.log10(librosa.feature.rms(y=hp, frame_length=256, hop_length=120)[0]+1e-7)
    full = 20*np.log10(librosa.feature.rms(y=y, frame_length=480, hop_length=120)[0]+1e-7)
    return e, full
spots = [float(x) for x in sys.argv[3:]]
for name, f in (("new", sys.argv[1]), ("raw", sys.argv[2])):
    e, full = env(f)
    for s in spots:
        i0, i1 = int((s-0.30)*200), int((s+0.20)*200)
        print(f"{name} {s:.2f}  HF/full dB every 5 ms from {s-0.30:.2f}:")
        print("   " + " ".join(f"{e[i]:.0f}/{full[i]:.0f}" for i in range(i0, i1)))
