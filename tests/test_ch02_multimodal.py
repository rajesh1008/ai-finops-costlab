import pytest
from costlab.multimodal import *


@pytest.mark.parametrize("w,h,std,high", [(200, 200, 64, 64), (1000, 1000, 1296, 1296), (1092, 1092, 1521, 1521),
                                          (1920, 1080, 1560, 2691), (2000, 1500, 1564, 3888), (3840, 2160, 1560, 4784)])
def test_claude_tokens_match_vendor_table(w, h, std, high):
    assert claude_image_tokens(w, h)[0] == std
    assert claude_image_tokens(w, h, "high")[0] == high


def test_downscale_keeps_aspect_and_limits():
    t, w, h = claude_image_tokens(3840, 2160)
    assert (w, h) == (1456, 819) and t <= 1568 and max(w, h) <= 1568


def test_gemini_rules():
    assert gemini_image_tokens(384, 384) == 258
    assert gemini_image_tokens(1920, 1080) == 3 * 2 * 258
    assert gemini_audio_tokens(60) == 1920 and gemini_video_tokens(60) == 15780


def test_voice_history_kept_as_audio_costs_more_and_grows_per_minute():
    p = Prices()
    a = voice_session(p, 8, 12, 15, 1500, keep_audio=True)
    b = voice_session(p, 8, 12, 15, 1500, keep_audio=False)
    assert a["cost"] > b["cost"] and a["tokens_out"] == b["tokens_out"]
    assert voice_session(p, 20, 12, 15, 1500)["per_minute"] > a["per_minute"]


def test_screen_run_dropping_old_shots():
    p = Prices()
    full = screen_run(p, 30, 1334, 150, 120, 4000)
    last3 = screen_run(p, 30, 1334, 150, 120, 4000, keep_last=3)
    assert full["tokens_in"] - last3["tokens_in"] == 1334 * (sum(range(1, 31)) - (3 + 3 + 3 * 28 - 3))
