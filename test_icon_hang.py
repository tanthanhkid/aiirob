"""Icon hãng thật + ảnh minh hoạ từng bước onboarding (Thanh 18/10)."""
import pytest

import giao_dien as gd
import icon_hang
import kho
import minh_hoa
from test_chatgpt import chay, khach, ung_dung  # noqa: F401  (fixture ung_dung)


def test_ma_theo_ten_client():
    assert icon_hang.ma_theo_ten("ChatGPT") == "chatgpt"
    assert icon_hang.ma_theo_ten("Claude Code") == "claude_code"       # không bị «Claude» nuốt
    assert icon_hang.ma_theo_ten("Claude") == "claude"
    assert icon_hang.ma_theo_ten("Cursor") == "khac"


def test_pill_ket_noi_co_icon_hang():
    h = gd.pill_ket_noi({"ts": 1, "client": "Claude Code"})
    assert "đã kết nối · Claude Code" in h and icon_hang.SVG["claude_code"] in h
    assert "<svg" not in gd.pill_ket_noi(None)


@pytest.fixture
def app(ung_dung, monkeypatch):
    monkeypatch.setenv("ONBOARD", "1")
    return ung_dung


def test_chon_ai_dung_icon_that_va_buoc_co_anh_khi_co(app, monkeypatch):
    kho.tao_tk("gv.icon", "matkhau1", "giao_vien", "Cô Icon")

    async def f():
        async with khach(app) as c:
            await c.post("/giao-vien", data={"ten_dn": "gv.icon", "mat_khau": "matkhau1"})
            h = (await c.get("/giao-vien/bat-dau")).text
            for k in ("chatgpt", "claude", "claude_code", "codex", "openclaw"):
                assert icon_hang.SVG[k] in h, k
            await c.post("/giao-vien/bat-dau", data={"buoc": "cong_cu", "cc": "claude_code"})
            h = (await c.get("/giao-vien/bat-dau")).text
            assert icon_hang.SVG["terminal"] in h                      # «Mở Terminal» có icon Terminal
            assert 'class="minh-hoa"' not in h                         # chưa có ảnh → không khung rỗng
            monkeypatch.setattr(minh_hoa, "CO", {"cc-1"})
            h = (await c.get("/giao-vien/bat-dau")).text
            assert 'src="/lp/mh-cc-1.webp"' in h and 'loading="lazy"' in h and 'alt="Minh hoạ Claude Code' in h
    chay(f())
