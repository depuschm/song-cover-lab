# SoulX-Singer: read audio with soundfile (torchaudio.load needs torchcodec, whose wheel wants CUDA)
File: soulxsinger/utils/audio_utils.py, function load_wav. Replace the torchaudio.load line with:

    import soundfile as sf
    data, sr = sf.read(wav_path, dtype="float32", always_2d=True)
    waveform = torch.from_numpy(data.T.copy())

Also uninstall torchcodec from the SoulX venv if it was installed.
