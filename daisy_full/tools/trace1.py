import sys, numpy as np, soundfile as sf
p, off, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
x, sr = sf.read(p, always_2d=True); x = x.mean(1)
line = []
for t in np.arange(a, b, 0.01):
    i = int((t - off) * sr); seg = x[i:i + int(0.01 * sr)]
    d = 20*np.log10(np.sqrt((seg**2).mean())+1e-9) if len(seg) else -99
    line.append(f"{t:.2f}:{d:4.0f}")
for k in range(0, len(line), 10): print("  ".join(line[k:k+10]))
