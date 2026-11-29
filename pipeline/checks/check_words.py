"""Check that every lyric word is heard as that word.

The transcriber (faster-whisper small.en, with word times) listens to the vocal; each lyric word is
compared with the words it hears at that time; a word heard differently or not at all is listened to
again on its own (the stretch around it, 2 s each side), since a long transcription sometimes drops
or shifts words. Words that sound the same count as the same
("brake"/"break", "belle"/"bell", "do"/"due"). A word fails only when two measures agree: the
transcriber hears a different word AND the speech-sound recognizer (check_phonemes.py's saved
results) also misses one of that word's sounds (strongest under 0.3). The transcriber alone guesses
from context and stumbles on old words ("P'licemen"); the recognizer alone skips a sung "l". Together
they caught "You'll" sung as "You", "built" as "bill" and "longing" as "lolling in".

The lyric words come from a song builder with VERSES and CHORUS_TEXT (songs/<song>/build_song.py),
in the order of song.json's sections.

Usage: python check_words.py <vocal.wav> <song.json> <builder.py> <phonemes.json> [--all]
Exit code = number of words that fail.
"""
import json
import re
import sys

import librosa
from faster_whisper import WhisperModel

wav, song_p, builder, ph_json = sys.argv[1:5]
show_all = "--all" in sys.argv
song = json.load(open(song_p))
src = open(builder).read()
ns = {}
exec(src[src.index("VERSES = ["):src.index("cmu = cmudict")], ns)
CMU = "/home/claude/acestep_src/venv/lib/python3.12/site-packages/cmudict/data/cmudict.dict"
cmu = {}
for line in open(CMU, encoding="latin-1"):
    w, *ph = line.split("#")[0].split()
    cmu.setdefault(re.sub(r"\(\d+\)$", "", w), []).append(tuple(p.rstrip("012") for p in ph))


def norm(w):
    return re.sub(r"[^a-z']", "", w.lower().replace("-", "").replace("_", "")).strip("'")


EXTRA = {"plicemen": "policemen", "pedling": "pedaling"}   # old spellings: compare as the full word


def sounds_same(a, b):
    a, b = EXTRA.get(a, a), EXTRA.get(b, b)
    if a == b:
        return True
    return bool(set(cmu.get(a, [])) & set(cmu.get(b, [])))


# lyric words with their note spans
notes = [n for n in song["notes"] if n.get("type") != 3]
order = []
for s in song["sections"]:
    if s["name"].startswith("verse"):
        order.append(ns["VERSES"][int(s["name"][5:]) - 1])
    elif s["name"].startswith("chorus"):
        order.append(ns["CHORUS_TEXT"])
words, k = [], 0
for text in order:
    for tok in text.split():
        if tok == "~":
            continue
        n_syl = len([p for p in tok.split("-") if p != "_"])
        span = notes[k:k + n_syl]
        k += n_syl
        words.append({"word": norm(tok), "shown": tok.replace("-_", "").replace("-", "").replace("_", "").strip(",;!?."),
                      "t0": span[0]["t"], "t1": span[-1]["t"] + span[-1]["dur"], "note_ts": [round(n["t"], 3) for n in span]})
assert k == len(notes), (k, len(notes))

# what the transcriber hears
audio, _ = librosa.load(wav, sr=16000)
wm = WhisperModel("small.en", device="cpu", compute_type="int8")
segs, _ = wm.transcribe(audio, beam_size=5, word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
heard = [(w.start, w.end, norm(w.word)) for s in segs for w in (s.words or []) if norm(w.word)]

ph = json.load(open(ph_json))
by_note = {}
for x in ph:
    by_note.setdefault(round(x["note_t"], 3), []).append(x)

def listen_again(t0, t1):
    """Transcribe only the stretch around one word (2 s each side): a second, separate reading."""
    a = max(0, int((t0 - 2.0) * 16000)); b = min(len(audio), int((t1 + 2.0) * 16000))
    sg, _ = wm.transcribe(audio[a:b], beam_size=5, word_timestamps=True, vad_filter=False,
                          condition_on_previous_text=False)
    return [(w.start + a / 16000, w.end + a / 16000, norm(w.word)) for x in sg for w in (x.words or []) if norm(w.word)]


fails, notes_ = [], []
for w in words:
    near = [h for h in heard if h[0] < w["t1"] + 0.15 and h[1] > w["t0"] - 0.15]
    if any(sounds_same(w["word"], h[2]) for h in near):
        continue
    again = [h for h in listen_again(w["t0"], w["t1"]) if h[0] < w["t1"] + 0.25 and h[1] > w["t0"] - 0.25]
    if any(sounds_same(w["word"], h[2]) for h in again):
        continue            # the first reading dropped or misplaced it; heard right on its own
    if not again:
        notes_.append(f"{int(w['t0'] // 60)}:{w['t0'] % 60:05.2f} '{w['shown']}': the transcriber hears nothing there, twice")
        continue
    near = again
    got = " ".join(h[2] for h in near)
    sounds = [x for t in w["note_ts"] for x in by_note.get(t, [])]
    weak = [x for x in sounds if x["presence"] < 0.3]
    line = f"{int(w['t0'] // 60)}:{w['t0'] % 60:05.2f} '{w['shown']}' heard as '{got}'"
    if weak:
        fails.append(line + "; the recognizer also misses " + ", ".join(f"'{x['ipa']}' ({x['presence']:.2f})" for x in weak))
    else:
        notes_.append(line + "; every sound of it is heard, so this is the transcriber guessing")
if show_all:
    for n in notes_:
        print("  note " + n)
for f in fails:
    print("  WORD " + f)
print(f"{wav}: {len(words)} lyric words checked, {len(fails)} failing by two measures, {len(notes_)} transcriber-only differences")
sys.exit(min(len(fails), 100))
