"""Build the whole song's band from the ACE-Step block (intro + verse + chorus + interlude + 4 verse
bars = 80 bars), the way a band repeats the same accompaniment for every verse.

Usage: python assemble_band.py <band_block.wav> <song.json> <out.wav>
Song bars  0-79  <- block 0-79   (intro, verse 1, chorus 1, interlude, verse 2 bars 1-4)
Song bars 80-147 <- block 12-79  (verse 2 bars 5-32, chorus 2, interlude, verse 3 bars 1-4)
Song bars 148-211 <- block 12-75 (verse 3 bars 5-32, chorus 3, ending) + 2 s ring-out, faded
Seams sit on a bar line inside the verse (bar 4 -> 5), where both sides play the same chords;
25 ms equal-power crossfade.
"""
import json
import sys

import librosa
import numpy as np
import soundfile as sf

SR = 44100
block, _ = librosa.load(sys.argv[1], sr=SR, mono=True)
song = json.load(open(sys.argv[2]))
BAR = song["bar"]


xf = int(0.025 * SR)


def bars(a, b, extra=0.0, pre=0):
    """Bars a..b of the block, starting `pre` samples early (the crossfade overlap keeps the timeline exact)."""
    i, j = int(round(a * BAR * SR)) - pre, int(round((b * BAR + extra) * SR))
    return block[i:j].copy()


pieces = [bars(0, 80), bars(12, 80, pre=xf), bars(12, 76, extra=2.0, pre=xf)]
out = pieces[0]
for p in pieces[1:]:
    w = np.linspace(0, np.pi / 2, xf)
    # the seam: the last xf samples of `out` (just before its bar line) overlap the xf samples of p
    # just before p's bar line, so both bar lines land on the same sample
    head = p[:xf] * np.sin(w)
    out[-xf:] = out[-xf:] * np.cos(w) + head
    out = np.concatenate([out, p[xf:]])
ring = int(2.0 * SR)
out[-ring:] *= np.linspace(1, 0, ring) ** 2
expected = song["total"] + 2.0
sf.write(sys.argv[3], out, SR)
print(f"band {len(out) / SR:.2f} s (song {song['total']:.2f} s + 2 s ring-out; expected {expected:.2f})")
