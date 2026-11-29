import sys, numpy as np, parselmouth
for spec in sys.argv[1:]:
    path, off = spec.split("@"); off = float(off)
    snd = parselmouth.Sound(path); snd = snd.convert_to_mono() if snd.n_channels > 1 else snd
    F = snd.to_formant_burg(time_step=0.01, max_number_of_formants=5, maximum_formant=5000, window_length=0.025)
    P = snd.to_pitch(time_step=0.01, pitch_floor=70, pitch_ceiling=500)
    H = parselmouth.praat.call(snd, "Filter (pass Hann band)", 3000, 8000, 100).to_intensity(time_step=0.01)
    I = snd.to_intensity(time_step=0.01)
    # "to": note 42.083-42.5; its vowel = voiced frames after the t
    f1 = [F.get_value_at_time(1, t) for t in np.arange(42.12 - off, 42.48 - off, 0.01) if P.get_value_at_time(t) == P.get_value_at_time(t)]
    f1 = [x for x in f1 if x == x]
    # "sh" of "share" (note 42.5): first frame from 42.2 on where the high band carries the sound
    sh = next((t + off for t in np.arange(42.2 - off, 42.7 - off, 0.01) if H.get_value(t) > I.get_value(t) - 12 and I.get_value(t) > 40), None)
    voiced_to = len(f1) * 0.01
    print(f"  {path:30} 'to' vowel {voiced_to * 1000:.0f} ms, F1 {np.median(f1) if f1 else float('nan'):.0f} Hz (this voice: oo 304, uh 499); 'sh' starts {('%.0f ms before' % ((42.5 - sh) * 1000)) if sh else 'n/a'} the note")
