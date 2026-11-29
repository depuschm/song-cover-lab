"""Separate vocals from a song with Demucs (htdemucs) and save vocals + accompaniment WAVs.
Usage: python sep_vocals.py <in.wav> <out_prefix>"""
import sys, torch, soundfile as sf, numpy as np, librosa
from demucs.pretrained import get_model
from demucs.apply import apply_model
inp, prefix = sys.argv[1], sys.argv[2]
model = get_model("htdemucs"); model.eval()
y, sr = librosa.load(inp, sr=model.samplerate, mono=False)
if y.ndim == 1: y = np.stack([y, y])
wav = torch.tensor(y, dtype=torch.float32)[None]
ref = wav.mean(1, keepdim=True); m, s = ref.mean(), ref.std()
with torch.no_grad():
    out = apply_model(model, (wav - m) / s, device="cpu", progress=False)[0] * s + m
names = model.sources
voc = out[names.index("vocals")].numpy().T
acc = sum(out[i] for i, n in enumerate(names) if n != "vocals").numpy().T
sf.write(prefix + "_vocals.wav", voc, model.samplerate)
sf.write(prefix + "_backing.wav", acc, model.samplerate)
rms = lambda x: float(np.sqrt((x ** 2).mean()))
print(f"vocals rms={rms(voc):.4f} backing rms={rms(acc):.4f} ratio={rms(voc)/max(rms(acc),1e-9):.2f}")
