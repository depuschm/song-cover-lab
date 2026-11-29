"""Score a German take: Demucs vocal stem, Whisper (de), and the share of the lyric words heard in
order (difflib on normalised word lists). Usage: score_take.py <take.wav> <part: verse|chorus> <prefix>"""
import difflib, re, subprocess, sys
import librosa
from faster_whisper import WhisperModel
sys.path.insert(0, "/home/claude/ueberzieher/native_de")
take, part, prefix = sys.argv[1:4]
src = open("/home/claude/ueberzieher/native_de/run_vocal_de.py").read()
block = src.split("[" + part + "]")[1].split("[")[0]
norm = lambda s: re.sub(r"[^a-zäöüß ]", " ", s.lower().replace("'", "")).split()
ref = norm(block)
subprocess.run([sys.executable, "/home/claude/acestep_work/sep_vocals.py", take, prefix], check=True, capture_output=True)
v, _ = librosa.load(prefix + "_vocals.wav", sr=16000)
segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(v, language="de")
hyp = norm(" ".join(s.text for s in segs))
m = difflib.SequenceMatcher(None, ref, hyp)
hit = sum(b.size for b in m.get_matching_blocks())
print(f"{take}: {hit}/{len(ref)} lyric words heard in order ({hit / len(ref) * 100:.0f}%)")
print("  heard:", " ".join(hyp))
