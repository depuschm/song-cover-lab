import sys, numpy as np, parselmouth
snd = parselmouth.Sound(sys.argv[1]); snd = snd.convert_to_mono() if snd.n_channels > 1 else snd
F = snd.to_formant_burg(time_step=0.01, max_number_of_formants=5, maximum_formant=5000, window_length=0.025)
P = snd.to_pitch(time_step=0.01, pitch_floor=70, pitch_ceiling=500); I = snd.to_intensity(time_step=0.01)
for spec in sys.argv[2:]:
    a, b = map(float, spec.split(":")); print(f"--- {spec}  time: level / F1 F2 F3 (voiced)")
    row = []
    for t in np.arange(a, b, 0.02):
        v = P.get_value_at_time(t) == P.get_value_at_time(t)
        fs = [F.get_value_at_time(k, t) for k in (1, 2, 3)]
        row.append(f"{t%60:.2f}:{I.get_value(t):.0f}/" + ("-".join(f"{x:.0f}" for x in fs) if v and all(x == x for x in fs) else "unv"))
    for k in range(0, len(row), 6): print("   " + "  ".join(row[k:k+6]))
