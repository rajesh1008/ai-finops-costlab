#!/usr/bin/env python3
"""Chapter 2: speech output, OCR and real-time latency. USD, invented placeholders, ASSUMED and stated here:
text model $1/$5 per million tokens; audio tokens $4 in / $16 out per million at 32 tokens a second;
speech-to-text $0.006 a minute; text-to-speech $15 per million characters at 15 characters a second; the
agent speaks 55% of a minute and the caller 45%; OCR $1.50 per 1,000 pages at 650 text tokens a page.
Writes runs/simulated/speech-ocr-2026-12-01.txt."""
import io, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from costlab.multimodal import *

buf = io.StringIO()
def p(s=""): print(s); buf.write(s + "\n")
P = Prices()
c = cascade_minute(0.006, 15.0, 15, 0.55, llm_in=6_000, llm_out=160, p=P)
n = native_minute(32, 0.45, 0.55, 6_000, 4.0, 16.0)
p("one minute of a support call (context 6,000 tokens a minute)")
p(f"cascade: speech-to-text ${c['asr']:.4f} + text model ${c['llm']:.4f} + speech ${c['tts']:.4f} = ${c['total']:.4f}")
p(f"native speech model: audio in ${n['audio_in']:.4f} + audio out ${n['audio_out']:.4f} = ${n['total']:.4f}")
p(f"speech output share: cascade {c['tts'] / c['total']:.0%}, native {n['audio_out'] / n['total']:.0%}")
p()
std = {"end of speech detected": 300, "transcript final": 150, "model first token": 450, "first audio chunk": 200}
pri = dict(std, **{"model first token": 250})
p(f"time to first audio: standard tier {first_audio_ms(std):.0f} ms; priority tier {first_audio_ms(pri):.0f} ms (target 1,000 ms)")
pr = cascade_minute(0.006, 15.0, 15, 0.55, 6_000, 160, Prices(1.75, 8.75))
p(f"priority tier at +75%: ${pr['total']:.4f} a minute (+${pr['total'] - c['total']:.4f}); on 200,000 minutes a month +${(pr['total'] - c['total']) * 200_000:,.0f}")
p()
p("1,000 scanned pages, 200-token prompt, 300 tokens out")
for px, tier in (((1275, 1650), "standard"), ((1700, 2200), "high")):
    r = ocr_vs_vision(1_000, px, 1.50, 650, 200, 300, P, tier)
    p(f"{px[0]}x{px[1]} {tier:8s}: {r['image_tokens']:,} image tokens a page; vision ${r['vision']:.2f}; OCR then text ${r['ocr']:.2f}")
(pathlib.Path(__file__).resolve().parents[1] / "runs/simulated/speech-ocr-2026-12-01.txt").write_text(buf.getvalue())
