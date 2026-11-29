"""Count short high-frequency bursts (clicks/glitches) in a vocal: frames whose 4 kHz+ energy jumps
over 6x the local median. Usage: python glitch_check.py <wav> [<wav> ...]"""
import sys, numpy as np, librosa
from scipy.signal import butter, sosfilt
for f in sys.argv[1:]:
    y, sr = librosa.load(f, sr=24000)
    hp = sosfilt(butter(4, 4000, "highpass", fs=sr, output="sos"), y)
    e = librosa.feature.rms(y=hp, frame_length=256, hop_length=64)[0]
    med = np.array([np.median(e[max(0, i - 40):i + 40]) for i in range(len(e))])
    print(f"{f}: {int(np.sum((e > 6 * med) & (e > 0.01 * e.max())))} glitch frames")
