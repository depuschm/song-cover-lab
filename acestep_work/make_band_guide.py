"""Render a band guide for the Daisy Bell chorus (first half): waltz "oom-pah-pah" piano
with the bass note on beat 1 and no melody under the singer.

Usage: python make_band_guide.py <out.wav> [short|turnaround|turnaround_chords]
  short       2 intro bars (D, A7), chords only. Felt too abrupt: the singer came in
              before the ear expected him.
  turnaround  4 intro bars playing the song's last line ("all for the love of you") as an
              instrumental melody over E7 E7 A7 A7. ACE-Step sang that melody as a wordless
              voice ("buh", "aah") even in instrumental mode, so do not use it there.
  turnaround_chords  the same 4 bars E7 E7 A7 A7, chords only. Default.
Then the 16 chorus bars from make_guide.CHORDS (chords only) + 1 final D bar.
The vocal's first note falls on the first beat after the intro (INTRO_SECONDS).
"""
import sys

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, "/home/claude/acestep_work")
from make_guide import A7, BEAT, CHORDS, D, E7, MELODY, SR, hz, piano, reed  # noqa: E402

STYLE = sys.argv[2] if len(sys.argv) > 2 else "turnaround_chords"
if STYLE == "short":
    INTRO, INTRO_MELODY = [D, A7], []
elif STYLE == "turnaround_chords":
    INTRO, INTRO_MELODY = [E7, E7, A7, A7], []   # ACE-Step sang any guide melody as "aah"/"buh"
else:
    INTRO = [E7, E7, A7, A7]
    INTRO_MELODY = MELODY[-7:]          # B C# D | E . F# | E . . | . . rest  = "all for the love of you"
    assert sum(b for _, b in INTRO_MELODY) == 3 * len(INTRO)
ENDING = [D]
BARS = INTRO + CHORDS + ENDING
INTRO_SECONDS = len(INTRO) * 3 * BEAT


def render(out_path):
    n = int((len(BARS) * 3 * BEAT + 1.5) * SR)
    acc = np.zeros(n)
    for bar, (root, tones) in enumerate(BARS):
        last = bar == len(BARS) - 1
        for beat in range(1 if last else 3):
            i = int((bar * 3 + beat) * BEAT * SR)
            if beat == 0:
                length = 3 * BEAT if last else BEAT * 0.95
                s = piano(hz(root), length) + (sum(piano(hz(m), length) for m in tones) / 2.5 if last else 0)
            else:
                s = sum(piano(hz(m), BEAT * 0.8) for m in tones) / 2.5
            acc[i:i + len(s)] += s
    acc = acc / np.abs(acc).max()
    mel = np.zeros(n)
    pos = 0.0
    for pitch, beats in INTRO_MELODY:
        if pitch is not None:
            s = reed(hz(pitch), beats * BEAT * 0.97)
            i = int(pos * BEAT * SR)
            mel[i:i + len(s)] += s
        pos += beats
    if INTRO_MELODY:
        mel = mel / np.abs(mel).max()
    mix = acc * 0.6 + mel * 0.4
    mix = mix / np.abs(mix).max() * 0.9
    wavfile.write(out_path, SR, (mix * 32767).astype(np.int16))
    print(f"wrote {out_path} ({STYLE}): {n / SR:.1f} s, {len(BARS)} bars, vocal starts at {INTRO_SECONDS:.2f} s")


if __name__ == "__main__":
    render(sys.argv[1])
