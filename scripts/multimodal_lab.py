#!/usr/bin/env python3
"""Chapter 2: images, audio and video in the meter. Arithmetic on published counting rules; no API calls.
ASSUMED: placeholder prices $1/$5 per million for every modality (real audio and image prices differ and
must be read from the vendor page); a support ticket with two customer screenshots; a voice pilot."""
from costlab.multimodal import *

p = Prices()
print("== one image, three counting rules")
for w, h in ((1280, 800), (1920, 1080), (3840, 2160)):
    s = claude_image_tokens(w, h)
    hi = claude_image_tokens(w, h, "high")
    print(f"{w}x{h}: Claude standard {s[0]:>5,} (as {s[1]}x{s[2]}), Claude high-res {hi[0]:>5,}, Gemini {gemini_image_tokens(w, h):>5,}")

print("\n== a support ticket: 400 words of text (about 530 tokens) plus two 1920x1080 screenshots")
shot = claude_image_tokens(1920, 1080)[0]
text = 530
tin = text + 2 * shot
print(f"input {tin:,} tokens, of which images {2 * shot / tin:.0%}; at $1/M that is ${cost(p, tin, 0):.5f}")
print(f"same ticket on a high-resolution model: images {2 * claude_image_tokens(1920, 1080, 'high')[0]:,} tokens")

print("\n== a voice call: 8 turns, 12 s of caller speech and 15 s of agent speech a turn, 1,500-token system prompt")
for keep in (True, False):
    v = voice_session(p, 8, 12, 15, 1_500, keep_audio=keep)
    lab = "earlier turns kept as audio" if keep else "earlier turns kept as transcript"
    print(f"{lab:32s}: {v['tokens_in']:>7,} in, {v['tokens_out']:,} out, ${v['cost']:.4f}, ${v['per_minute']:.4f} a minute over {v['minutes']:.1f} min")
v20 = voice_session(p, 20, 12, 15, 1_500, keep_audio=True)
print(f"a 20-turn call kept as audio: ${v20['cost']:.4f}, ${v20['per_minute']:.4f} a minute over {v20['minutes']:.1f} min")

print("\n== an hour of recorded video sent for summary (Gemini static rate)")
print(f"{gemini_video_tokens(3600):,} tokens; audio track alone {gemini_audio_tokens(3600):,} tokens")
