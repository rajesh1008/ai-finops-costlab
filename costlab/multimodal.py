"""Chapters 2 and 17: tokens for images, audio and video, and what a voice or screen session bills.

Token rules are the vendors' published counting rules, read 1 December 2026:
- Claude: ceil(width/28) x ceil(height/28) visual tokens; images over the tier's long-edge or token limit
  are downscaled, keeping the aspect ratio (standard tier 1,568 px and 1,568 tokens; high-resolution
  tier 2,576 px and 4,784 tokens). The search below reproduces the vendor's published examples.
- Gemini: 258 tokens for an image no larger than 384 px on both sides, otherwise 258 per 768 x 768 tile
  (the tiling here is the usual approximation); audio 32 tokens a second; video 263 a second (static).
Prices are the caller's assumptions."""
from dataclasses import dataclass
from math import ceil

CLAUDE_TIERS = {"standard": (1568, 1568), "high": (2576, 4784)}


def claude_image_tokens(width: int, height: int, tier: str = "standard") -> tuple[int, int, int]:
    """Return (tokens, processed_width, processed_height)."""
    max_long, max_tok = CLAUDE_TIERS[tier]
    long_, short = max(width, height), min(width, height)

    def tok(lg, sh):
        return ceil(lg / 28) * ceil(sh / 28)

    if long_ <= max_long and tok(long_, short) <= max_tok:
        return tok(long_, short), width, height
    for lg in range(min(long_, max_long), 0, -1):
        sh = round(lg * short / long_)
        if tok(lg, sh) <= max_tok:
            w, h = (lg, sh) if width >= height else (sh, lg)
            return tok(lg, sh), w, h
    raise ValueError("no size fits")


def gemini_image_tokens(width: int, height: int) -> int:
    if width <= 384 and height <= 384:
        return 258
    return ceil(width / 768) * ceil(height / 768) * 258


def gemini_audio_tokens(seconds: float) -> int:
    return round(32 * seconds)


def gemini_video_tokens(seconds: float) -> int:
    return round(263 * seconds)


@dataclass
class Prices:
    usd_in_per_m: float = 1.0
    usd_out_per_m: float = 5.0


def cost(p: Prices, tokens_in: int, tokens_out: int) -> float:
    return tokens_in * p.usd_in_per_m / 1e6 + tokens_out * p.usd_out_per_m / 1e6


def voice_session(p: Prices, turns: int, user_s: float, agent_s: float, system_tokens: int,
                  tokens_per_s: float = 32, keep_audio: bool = True) -> dict:
    """A spoken conversation where each turn sends the context so far. With keep_audio the earlier
    turns stay in context as audio tokens; otherwise they are replaced by a transcript at text rates
    (assumed 3 text tokens per second of speech)."""
    tin = tout = 0
    history = 0
    for _ in range(turns):
        user_tok = tokens_per_s * user_s
        agent_tok = tokens_per_s * agent_s
        tin += system_tokens + history + user_tok
        tout += agent_tok
        per_s = tokens_per_s if keep_audio else 3
        history += per_s * (user_s + agent_s)
    minutes = turns * (user_s + agent_s) / 60
    c = cost(p, round(tin), round(tout))
    return {"tokens_in": round(tin), "tokens_out": round(tout), "cost": c, "minutes": minutes,
            "per_minute": c / minutes}


def screen_run(p: Prices, steps: int, shot_tokens: int, text_in_per_step: int, out_per_step: int,
               system_tokens: int, keep_last: int | None = None) -> dict:
    """A computer-use run: one screenshot per step. Every step resends the history; keep_last drops all
    but the most recent screenshots from the history (text of earlier steps is kept)."""
    tin = tout = 0
    for k in range(1, steps + 1):
        shots_in_context = k if keep_last is None else min(k, keep_last)
        tin += system_tokens + shots_in_context * shot_tokens + k * text_in_per_step + (k - 1) * out_per_step
        tout += out_per_step
    return {"tokens_in": tin, "tokens_out": tout, "cost": cost(p, tin, tout)}


# Speech output, OCR and real-time latency (Chapter 2). Prices are placeholders passed in by the caller.
def cascade_minute(asr_per_min: float, tts_per_m_chars: float, chars_per_agent_s: float, agent_share: float,
                   llm_in: int, llm_out: int, p: "Prices") -> dict:
    """One minute of a call through speech-to-text, a text model and text-to-speech. agent_share is the
    share of the minute the agent speaks; the caller's speech is transcribed for the whole minute."""
    asr = asr_per_min
    tts = 60 * agent_share * chars_per_agent_s * tts_per_m_chars / 1e6
    llm = cost(p, llm_in, llm_out)
    return dict(asr=asr, llm=llm, tts=tts, total=asr + llm + tts)


def native_minute(tokens_per_s: float, user_share: float, agent_share: float, context_tokens: int,
                  audio_in_per_m: float, audio_out_per_m: float) -> dict:
    """One minute of a speech-to-speech model billed on audio tokens in and out."""
    tin = context_tokens + tokens_per_s * 60 * user_share
    tout = tokens_per_s * 60 * agent_share
    a_in, a_out = tin * audio_in_per_m / 1e6, tout * audio_out_per_m / 1e6
    return dict(audio_in=a_in, audio_out=a_out, total=a_in + a_out)


def first_audio_ms(stages: dict) -> float:
    """Time to first audio for a cascade: the stages run in sequence before the caller hears anything."""
    return sum(stages.values())


def ocr_vs_vision(pages: int, page_px: tuple, ocr_per_1k: float, text_tokens_per_page: int, prompt: int,
                  out: int, p: "Prices", tier: str = "standard") -> dict:
    img, _, _ = claude_image_tokens(*page_px, tier=tier)
    vision = pages * cost(p, img + prompt, out)
    ocr = pages * ocr_per_1k / 1000 + pages * cost(p, text_tokens_per_page + prompt, out)
    return dict(image_tokens=img, vision=vision, ocr=ocr)
