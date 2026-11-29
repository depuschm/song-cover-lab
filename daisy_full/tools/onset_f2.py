import sys, json, numpy as np, parselmouth
snd = parselmouth.Sound(sys.argv[1]); snd = snd.convert_to_mono() if snd.n_channels > 1 else snd
F = snd.to_formant_burg(time_step=0.01, max_number_of_formants=5, maximum_formant=5000, window_length=0.025)
I = snd.to_intensity(time_step=0.01)
hf = parselmouth.praat.call(snd, "Filter (pass Hann band)", 3000, 8000, 100).to_intensity(time_step=0.01)
for spec in sys.argv[2:]:
    a, b = map(float, spec.split(":"))
    row = []
    for t in np.arange(a, b, 0.02):
        f2 = F.get_value_at_time(2, t); db = I.get_value(t); h = hf.get_value(t)
        row.append(f"{t%60:.2f}:{db:.0f}/{h:.0f}/{f2:.0f}" if f2 == f2 else f"{t%60:.2f}:{db:.0f}/{h:.0f}/-")
    print(f"--- {spec}  (time:level dB/high-band dB/F2 Hz)")
    for k in range(0, len(row), 8): print("   " + "  ".join(row[k:k+8]))
