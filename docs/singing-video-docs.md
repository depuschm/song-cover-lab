# Singing music video docs (for future skills)

As of 2026-11-28. Two living docs plus the Überzieher pipeline; open the links for the full, current versions.

- **AI Singing Music Video with GlobalGPT – Workflow:** https://claude.ai/artifact/9CUwDWBUxd8yW71BDVH4D1
  The tested GlobalGPT pipeline: eleven-music-v2 song → nano-banana-2.1 singer image → infinitetalk lip sync (song URL goes in the top-level `audio` field), with exact prompts, costs (2,466 credits for 20 s), checks, pitfalls and skill notes.
- **Correct Melodies & Better AI Singers – Research Log:** https://claude.ai/artifact/2PJzSDAT6Z148L8XPuGYYn
  Keeping the real melody of public-domain songs: options compared (Suno Cover, ACE-Step, Synth V, SoulX-Singer, Mureka, OpenUtau, Udio), melody-guide method and script, ACE-Step 1.5 on CPU setup (best: cover-nofsq at 0.4 with a voice-like guide, 18/20 notes), verification toolkit, findings, next steps (SoulX-Singer test, Synth V route).
- **Der Überzieher – English and German cover pipeline:** `claude/ueberzieher-pipeline.md` (this project)
  The current best generations (ueberzieher_v1 English, ueberzieher_de_v1 German) and every script that made them: printed score from the Internet Archive → homr OMR → build_song.py → SoulX-Singer score mode → ACE-Step chords-only band → mix. Includes setup, patches, remix commands, verification numbers and dead ends (German v2 phonemes, native German via ACE-Step + SoulX-SVC). The binary assets are in ueberzieher_kit.zip (sent in chat on 28 Nov 2026).
