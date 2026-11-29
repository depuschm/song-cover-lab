"""Render a melody guide for the first half of the Daisy Bell chorus (Harry Dacre, 1892, public domain).

Notes follow the Nottingham Music Database transcription ("Daisy Daisy", K:D, M:3/4),
transposed down one octave for a male voice. Melody = sustained reed-like tone,
accompaniment = quiet waltz "oom-pah-pah" piano chords.
"""
import sys
import numpy as np
from scipy.io import wavfile

SR = 44100
BPM = 144
BEAT = 60.0 / BPM

# (midi pitch or None for rest, beats). D major, one octave below the transcription.
A3, B3, Cs4, D4, E4, Fs4, A4 = 57, 59, 61, 62, 64, 66, 69
MELODY = [
    (A4, 3), (Fs4, 3), (D4, 3), (A3, 3),          # Dai - sy, Dai - sy
    (B3, 1), (Cs4, 1), (D4, 1), (B3, 2), (D4, 1),  # give me your an - swer
    (A3, 5), (None, 1),                            # do
    (E4, 3), (A4, 3), (Fs4, 3), (D4, 3),          # I'm half cra - zy
    (B3, 1), (Cs4, 1), (D4, 1), (E4, 2), (Fs4, 1), # all for the love of
    (E4, 5), (None, 1),                            # you
]

# One chord per bar (root, chord tones as midi), from the transcription's chord symbols.
D, G, A7, Bm, E7 = (
    (38, [54, 57, 62]),
    (43, [55, 59, 62]),
    (45, [55, 61, 64]),
    (47, [54, 59, 62]),
    (40, [56, 59, 62]),
)
CHORDS = [D, D, D, D, G, G, D, D, A7, A7, D, Bm, E7, E7, A7, A7]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def reed(freq, dur):
    """Sustained, clear-pitched tone with soft attack and light vibrato."""
    t = np.arange(int(dur * SR)) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / 0.4, 0, 1)
    phase = 2 * np.pi * freq * np.cumsum(vib) / SR
    sig = sum(a * np.sin(k * phase) for k, a in [(1, 1.0), (2, 0.45), (3, 0.25), (4, 0.12), (5, 0.06)])
    env = np.minimum(1, t / 0.04) * np.minimum(1, (dur - t) / 0.08)
    return sig * np.clip(env, 0, 1)


def voice_ah(freq, dur):
    """Vowel-like 'aah' tone: harmonics weighted by 'a' formants (~730/1090/2440 Hz), vibrato."""
    t = np.arange(int(dur * SR)) / SR
    vib = 1 + 0.008 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.15) / 0.4, 0, 1)
    phase = 2 * np.pi * freq * np.cumsum(vib) / SR
    formants = [(730, 90, 1.0), (1090, 110, 0.5), (2440, 160, 0.25)]
    sig = np.zeros_like(t)
    for k in range(1, 40):
        f = k * freq
        if f > 5000:
            break
        amp = 0.15 / k + sum(g / (1 + ((f - fc) / bw) ** 2) for fc, bw, g in formants)
        sig += amp * np.sin(k * phase)
    env = np.minimum(1, t / 0.06) * np.minimum(1, (dur - t) / 0.1)
    return sig * np.clip(env, 0, 1)


def piano(freq, dur):
    t = np.arange(int(dur * SR)) / SR
    sig = sum(a * np.sin(2 * np.pi * k * freq * t) * np.exp(-t * (2.5 + k)) for k, a in [(1, 1.0), (2, 0.5), (3, 0.2)])
    env = np.minimum(1, t / 0.005) * np.minimum(1, (dur - t) / 0.03)
    return sig * np.clip(env, 0, 1)


def render(out_path, style="reed"):
    total_beats = sum(b for _, b in MELODY)
    n = int((total_beats * BEAT + 1.0) * SR)
    mel = np.zeros(n)
    acc = np.zeros(n)
    tone = voice_ah if style == "voice" else reed
    acc_level = 0.12 if style == "voice" else 0.25

    pos = 0.0
    for pitch, beats in MELODY:
        if pitch is not None:
            s = tone(hz(pitch), beats * BEAT * 0.97)
            i = int(pos * BEAT * SR)
            mel[i:i + len(s)] += s
        pos += beats

    for bar, (root, tones) in enumerate(CHORDS):
        for beat in range(3):
            start = (bar * 3 + beat) * BEAT
            i = int(start * SR)
            if beat == 0:
                s = piano(hz(root), BEAT * 0.95)
            else:
                s = sum(piano(hz(m), BEAT * 0.8) for m in tones) / 2.5
            acc[i:i + len(s)] += s

    mix = mel / np.abs(mel).max() * (1 - acc_level) + acc / np.abs(acc).max() * acc_level
    mix = mix / np.abs(mix).max() * 0.9
    wavfile.write(out_path, SR, (mix * 32767).astype(np.int16))
    print(f"wrote {out_path}: {n / SR:.1f} s, {total_beats} beats at {BPM} bpm")


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "reed")
