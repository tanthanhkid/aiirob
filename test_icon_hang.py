"""Icon hãng thật cho từng trợ lý AI (Thanh 18/10)."""
import pytest

import giao_dien as gd
import icon_hang
import kho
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


def test_chon_ai_va_buoc_dung_icon_that(app):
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
            assert "<img" not in h.split("<main")[1]                   # không ảnh minh hoạ (Thanh 18/10 08:4x)
    chay(f())


def test_gan_logo_chi_vao_chu_hien_thi():
    t = ('<html><head><title>AiiRob · ChatGPT</title></head><body><p>Học trong ChatGPT hoặc Claude, quay về ChatGPT.</p>'
         '<span class="pill">đã kết nối · Claude</span><code>claude mcp add</code><p>Mở Terminal, dùng Claude Code</p>'
         '<script>if(a<b&&"ChatGPT")x()</script><input value="ChatGPT"></body></html>')
    r = icon_hang.gan_logo(t)
    assert "<title>AiiRob · ChatGPT</title>" in r and 'id="logo-hang"' in r            # title không đụng, CSS chèn vào head
    assert r.count(icon_hang.logo_chu("ChatGPT")) == 1                                 # một lần mỗi khối
    assert icon_hang.logo_chu("Claude") in r and icon_hang.logo_chu("Claude Code") in r and icon_hang.logo_chu("Terminal") in r
    assert '<span class="pill">đã kết nối · Claude</span>' in r                         # pill đã có icon riêng
    assert '<script>if(a<b&&"ChatGPT")x()</script>' in r and 'value="ChatGPT"' in r
    assert icon_hang.gan_logo("<p>không nhắc hãng</p>") == "<p>không nhắc hãng</p>"


def test_trang_html_co_logo_va_js_cho_admin(app):
    async def f():
        async with khach(app) as c:
            for d in ("/", "/huong-dan", "/phu-huynh"):
                h = (await c.get(d)).text
                assert 'class="ic-chu"' in h and 'id="logo-hang"' in h, d
            js = await c.get("/logo-hang.js")
            assert js.status_code == 200 and "MutationObserver" in js.text
    chay(f())
