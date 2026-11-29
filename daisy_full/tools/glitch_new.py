import sys, json, numpy as np, librosa
from scipy.signal import butter, sosfilt
def frames(f):
    y, sr = librosa.load(f, sr=24000)
    hp = sosfilt(butter(4, 4000, "highpass", fs=sr, output="sos"), y)
    e = librosa.feature.rms(y=hp, frame_length=256, hop_length=64)[0]
    med = np.array([np.median(e[max(0, i - 40):i + 40]) for i in range(len(e))])
    return np.where((e > 6 * med) & (e > 0.01 * e.max()))[0] * 64 / 24000
new, raw = frames(sys.argv[1]), frames(sys.argv[2])
notes = json.load(open(sys.argv[3]))["notes"]
ev = [x for x in new if not np.any(np.abs(raw - x) < 0.15)]
groups = []
for x in ev:
    if groups and x - groups[-1][-1] < 0.05: groups[-1].append(x)
    else: groups.append([x])
for g in groups:
    x = g[0]
    n = min(notes, key=lambda n: min(abs(n["t"] - x), abs(n["t"] + n["dur"] - x)))
    rel = "start" if abs(n["t"] - x) < abs(n["t"] + n["dur"] - x) else "end"
    d = (x - n["t"]) if rel == "start" else (x - n["t"] - n["dur"])
    print(f"  {int(x//60)}:{x%60:05.2f} ({len(g)} frames)  {d*1000:+.0f} ms from the {rel} of '{n['syl']}'")
print(f"{len(groups)} glitch events in the new track with none within 150 ms in the raw track")
