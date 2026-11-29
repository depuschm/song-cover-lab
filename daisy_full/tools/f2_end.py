import sys, json, numpy as np, parselmouth
snd = parselmouth.Sound(sys.argv[1]); snd = snd.convert_to_mono() if snd.n_channels > 1 else snd
F = snd.to_formant_burg(time_step=0.01, max_number_of_formants=5, maximum_formant=5000, window_length=0.025)
P = snd.to_pitch(time_step=0.01, pitch_floor=70, pitch_ceiling=500)
notes = json.load(open(sys.argv[2]))["notes"]
def track(n):
    ts = [t for t in np.arange(n["t"] - 0.1, n["t"] + n["dur"] + 0.05, 0.01) if P.get_value_at_time(t) == P.get_value_at_time(t)]
    f = [(t, F.get_value_at_time(1, t), F.get_value_at_time(2, t)) for t in ts]
    return [x for x in f if x[1] == x[1] and x[2] == x[2]]
for want in sys.argv[3:]:
    sel = [n for n in notes if n["syl"].lower() == want.lower() and n.get("type") != 3]
    for n in sel[:4]:
        f = track(n)
        if len(f) < 6: continue
        k = len(f); q = lambda a, b: np.median([x[2] for x in f[int(a*k):max(int(b*k), int(a*k)+1)]])
        print(f"  {int(n['t']//60)}:{n['t']%60:05.2f} {n['syl']:5} {'-'.join(n['ph']):10} F2 start {q(0.1,0.3):5.0f}  middle {q(0.4,0.6):5.0f}  end {q(0.8,1.0):5.0f} Hz   F1 middle {np.median([x[1] for x in f[int(0.4*k):int(0.6*k)+1]]):4.0f}")
