"""Onboard BẮT BUỘC mọi vai (Thanh 17/10 22:2x) — trang_onboard.py.

Đi đúng đường người dùng: đăng nhập web → bị dẫn vào /…/bat-dau → từng màn một bước → bước «đã kết nối»
chỉ qua khi MÁY CHỦ nhận lượt MCP thật của chính tài khoản đó → bước theo vai đo trên dữ liệu thật → xong
→ vào trang chính, đăng nhập lại không phải làm lại."""
import json
import re

import pytest

import icon_hang
import kho
import oauth
from test_chatgpt import GOC, chay, khach, goi, ung_dung  # noqa: F401  (fixture ung_dung)


@pytest.fixture
def app(ung_dung, monkeypatch):
    monkeypatch.setenv("ONBOARD", "1")
    monkeypatch.setattr(kho, "KN_GIAN_CACH", 0)
    kho._KN_GAN.clear()
    return ung_dung


def _tok(tk: dict, cn="ChatGPT", soan=False) -> str:
    """Access token y như /token cấp cho tài khoản `tk` qua client tên `cn`."""
    ai = {"mm": oauth.dau_tk(kho.doc_tk(tk["ten_dang_nhap"])), "tk": tk["ten_dang_nhap"]}
    ai |= {"gv": tk["gv"]} if tk.get("gv") else {"hv": tk["hv"]}
    m = {**ai, "cid": "x", "cn": cn, "res": oauth.resource_soan() if soan else oauth.resource()}
    return json.loads(oauth._cap(m).body)["access_token"]


async def _dn_hv(c, ten_dn, mk="matkhau1"):
    r = await c.post("/phu-huynh", data={"buoc": "tk", "ten_dn": ten_dn, "mat_khau": mk})
    assert r.status_code == 303, r.text
    return await c.get("/phu-huynh")


async def _bam(c, duong, **f):
    return await c.post(duong, data=f)


def test_phu_huynh_tu_dang_ky_tren_web_roi_vao_onboard(app):
    """Thanh 18/10 tối: phụ huynh tự đăng ký (không chờ quản trị cấp) → đăng nhập luôn → onboard phụ huynh."""
    async def f():
        async with khach(app) as c:
            r = await c.post("/phu-huynh", data={"buoc": "dang_ky", "ten": "Chị Thu", "dinh_danh": "0912 345 678",
                                                 "mat_khau": "matkhau1"})
            assert r.status_code == 303 and r.headers["location"] == "/phu-huynh"
            tk = kho.doc_tk("0912345678")
            assert tk["vai"] == "phu_huynh" and tk["sdt"] == "0912345678" and tk["sdt_xac_minh"] is False
            assert (await c.get("/phu-huynh")).headers["location"] == "/phu-huynh/bat-dau"
            assert (await c.get("/chon-khoa/bat-dau")).headers["location"] == "/phu-huynh/bat-dau"   # link cũ
            h = (await c.get("/phu-huynh/bat-dau")).text
            assert "Thêm các con" in h and "Con dùng trợ lý AI nào?" not in h      # học trong app: không bắt nối AI
            r = await c.post("/phu-huynh", data={"buoc": "dang_ky", "ten": "Người khác", "dinh_danh": "+84912345678",
                                                 "mat_khau": "matkhau2"})
            assert r.status_code == 400 and "đã có tài khoản" in r.text          # một SĐT một tài khoản
    chay(f())


def test_phu_huynh_them_cac_con_roi_chon_khoa_tung_con(app):
    """Onboard phụ huynh (Thanh 20/10: học ngay trong app là đường chính): thêm các con (nhiều tên một lần) → chọn khoá
    cho TỪNG con, mỗi con một màn → xong, học trong app; ChatGPT/Claude là tuỳ chọn phụ. Không cần lượt MCP nào.
    Phụ huynh không có khoá của riêng mình."""
    tk = kho.tao_tk("me.na", "matkhau1", "phu_huynh", "Mẹ Na")

    async def f():
        async with khach(app) as c:
            r = await c.post("/phu-huynh", data={"buoc": "tk", "ten_dn": "me.na", "mat_khau": "matkhau1"})
            assert r.status_code == 303
            r = await c.get("/phu-huynh")
            assert r.status_code == 303 and r.headers["location"] == "/phu-huynh/bat-dau"
            # link cũ onboard học viên → onboard phụ huynh
            assert (await c.get("/chon-khoa/bat-dau")).headers["location"] == "/phu-huynh/bat-dau"
            h = (await c.get("/phu-huynh/bat-dau")).text
            assert "Thêm các con" in h and "Na, Bin" in h and "Bước 1/" in h
            assert "Con dùng trợ lý AI nào?" not in h and "Ai sẽ học?" not in h and "Kết nối trợ lý AI" not in h
            assert (await _bam(c, "/phu-huynh/bat-dau", buoc="xong")).status_code == 400   # chưa có con
            await _bam(c, "/phu-huynh/bat-dau", buoc="them_con", ten="Bé Na, Bin")
            con = kho.ds_ho_so(tk["hv"])
            assert [x["ten"] for x in con] == ["Bé Na", "Bin"]
            h = (await c.get("/phu-huynh/bat-dau")).text
            assert "Chọn khoá cho Bé Na" in h and "Con thứ 1/2" in h
            await _bam(c, "/phu-huynh/bat-dau", buoc="chon", ma="EN-KS", hv=con[0]["id"])
            h = (await c.get("/phu-huynh/bat-dau")).text
            assert "Chọn khoá cho Bin" in h and "Con thứ 2/2" in h
            assert (await _bam(c, "/phu-huynh/bat-dau", buoc="chon", ma="EN-T", hv=tk["hv"])).status_code == 400  # không phải con
            await _bam(c, "/phu-huynh/bat-dau", buoc="chon", ma="EN-T", hv=con[1]["id"])
            assert kho.doc_khoa_chon(con[0]["id"]) == "EN-KS" and kho.doc_khoa_chon(con[1]["id"]) == "EN-T"
            assert not kho.doc_khoa_chon(tk["hv"])
            h = (await c.get("/phu-huynh/bat-dau")).text
            assert "Xong! Các con học ngay trong app" in h and "tab <b>Học</b>" in h and "Bé Na, Bin" in h
            # ChatGPT/Claude còn đó nhưng là tuỳ chọn phụ, nằm SAU nút chính. So trên chữ đã bỏ thẻ: tên hãng được
            # bọc icon (<span class="ic-chu">…ChatGPT</span>) nên chuỗi thô không có trong HTML.
            chu = re.sub(r"<[^>]+>", "", h)
            assert "Học cùng ChatGPT/Claude (tuỳ chọn)" in chu
            assert 'href="/phu-huynh/bat-dau?lai=1"' in h
            assert chu.index("Vào trang phụ huynh") < chu.index("Học cùng ChatGPT/Claude")
            assert "hôm nay Bé Na học khoá «Khách sạn»" in h and "hôm nay Bin học khoá «Bài thử»" in h
            assert (await c.get("/phu-huynh/bat-dau/kiem")).json()["ok"] is False   # chưa từng nối MCP — vẫn xong được
            r = await _bam(c, "/phu-huynh/bat-dau", buoc="xong")
            assert r.status_code == 303 and r.headers["location"] == "/phu-huynh"
            h = (await c.get("/phu-huynh")).text
            assert "Chép câu học cho Bé Na" in h and "Chép câu học cho Bin" in h
    chay(f())


def test_giao_vien_ket_noi_claude_code_tao_khoa_nhap(app):
    tk = kho.tao_tk("co.lan", "matkhau1", "giao_vien", "Cô Lan")

    async def f():
        async with khach(app) as c:
            r = await c.post("/giao-vien", data={"ten_dn": "co.lan", "mat_khau": "matkhau1"})
            assert r.status_code == 303
            r = await c.get("/giao-vien")
            assert r.headers["location"] == "/giao-vien/bat-dau"
            h = (await c.get("/giao-vien/bat-dau")).text
            for cc in ("chatgpt", "claude", "claude_code", "codex", "openclaw", "khac"):
                assert f'value="{cc}"' in h
            await _bam(c, "/giao-vien/bat-dau", buoc="cong_cu", cc="claude_code")
            h = (await c.get("/giao-vien/bat-dau")).text
            assert "claude mcp add --transport http aiirob " + GOC + "/mcp-soan" in h
            await _bam(c, "/giao-vien/bat-dau", buoc="ck_tiep")
            assert (await c.get("/giao-vien/bat-dau/kiem")).json()["ok"] is False
            tok = _tok(tk, "Claude Code", soan=True)
            h2 = {"Authorization": f"Bearer {tok}", "Accept": "application/json, text/event-stream",
                  "MCP-Protocol-Version": "2025-06-18"}
            await c.post("/mcp-soan", headers=h2, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
            assert (await c.get("/giao-vien/bat-dau/kiem")).json() == {"ok": True, "client": "Claude Code"}
            h = (await c.get("/giao-vien/bat-dau")).text
            assert "Tạo khoá học nháp đầu tiên" in h and "data-kiem" in h
            assert (await _bam(c, "/giao-vien/bat-dau", buoc="xong")).status_code == 400
            r = await c.post("/mcp-soan", headers=h2, json={"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
                "name": "create_course", "arguments": {"title": "Khoá thử của tôi",
                                                       "master_prompt": "Chào hỏi tiếng Anh cơ bản cho người mới."}}})
            assert r.status_code == 200 and not r.json()["result"]["isError"], r.text
            assert (await c.get("/giao-vien/bat-dau/kiem")).json()["ok"] is True
            h = (await c.get("/giao-vien/bat-dau")).text
            assert "Chào mừng thầy cô" in h and "Khoá thử của tôi" in h
            assert (await _bam(c, "/giao-vien/bat-dau", buoc="xong")).headers["location"] == "/giao-vien"
            assert (await c.get("/giao-vien")).status_code == 200
    chay(f())


def test_ket_noi_lai_doi_luot_mcp_moi(app):
    tk = kho.tao_tk("binh.ph", "matkhau1", "phu_huynh", "Mẹ Bình")
    kho.them_ho_so(tk["hv"], "Bình")
    kho.sua_ob(f"hv:{tk['hv']}", xong="x", cong_cu="chatgpt", ket_noi={"ts": 1, "luc": "cũ", "client": "ChatGPT"})

    async def f():
        async with khach(app) as c:
            assert (await _dn_hv(c, "binh.ph")).status_code == 200
            h = (await c.get("/phu-huynh/bat-dau?lai=1")).text
            assert "Con dùng trợ lý AI nào?" in h
            assert (await c.get("/phu-huynh")).status_code == 200             # đang kết nối lại vẫn dùng web được
            await _bam(c, "/phu-huynh/bat-dau", buoc="cong_cu", cc="claude")
            await _bam(c, "/phu-huynh/bat-dau", buoc="ck_tiep")
            await _bam(c, "/phu-huynh/bat-dau", buoc="ck_tiep")
            assert (await c.get("/phu-huynh/bat-dau/kiem")).json()["ok"] is False  # lần nối cũ không tính
            await goi(c, _tok(tk, "Claude"), "tools/list")
            h = (await c.get("/phu-huynh/bat-dau")).text
            assert "Đã kết nối lại" in h and "Claude" in h
            assert (await _bam(c, "/phu-huynh/bat-dau", buoc="het_lai")).headers["location"] == "/phu-huynh"
            assert not kho.doc_ob(f"hv:{tk['hv']}").get("lai")
    chay(f())


def test_quan_tri_tao_tk_dau_tien(app):
    async def f():
        async with khach(app) as c:
            await c.post("/admin/dang-nhap", data={"mk": "mat-khau-admin"})
            r = await c.get("/admin")
            assert r.headers["location"] == "/admin/bat-dau"
            assert "Tạo tài khoản giáo viên đầu tiên" in (await c.get("/admin/bat-dau")).text
            assert (await _bam(c, "/admin/bat-dau", buoc="xong")).status_code == 400
            r = await _bam(c, "/admin/bat-dau", buoc="tao_tk", vai="giao_vien", ten="Cô Hoa", ten_dn="co.hoa", mat_khau="matkhau1")
            assert "Đã tạo <b>co.hoa</b>" in r.text and "Gửi đường vào" in r.text and "hoc_vien" not in r.text
            for d in ("/dang-nhap", "/giao-vien"):                                       # phụ huynh tự đăng ký
                assert GOC + d in r.text
            assert GOC + "/chon-khoa" not in r.text
            assert (await _bam(c, "/admin/bat-dau", buoc="xong")).headers["location"] == "/admin"
            assert (await c.get("/admin")).status_code == 200
    chay(f())


def test_onboard_tat_bang_env(app, monkeypatch):
    monkeypatch.setenv("ONBOARD", "0")
    kho.tao_tk("tat.ph", "matkhau1", "phu_huynh", "Tắt")

    async def f():
        async with khach(app) as c:
            assert (await _dn_hv(c, "tat.ph")).status_code == 200
    chay(f())


# ---------------------------------------------------------------- OAuth: Claude web + Claude Code CIMD

def test_redirect_claude_va_loopback_bo_qua_cong():
    assert oauth.redirect_duoc_phep("https://claude.ai/api/mcp/auth_callback")
    assert oauth.redirect_duoc_phep("https://claude.com/api/mcp/auth_callback")
    assert not oauth.redirect_duoc_phep("https://claude.ai/khac")
    assert not oauth.redirect_duoc_phep("https://evil.example/api/mcp/auth_callback")
    ds = ["http://localhost/callback", "http://127.0.0.1/callback"]
    assert oauth.khop_redirect("http://localhost:53122/callback", ds)
    assert oauth.khop_redirect("http://127.0.0.1:8/callback", ds)
    assert not oauth.khop_redirect("http://localhost:53122/khac", ds)
    assert not oauth.khop_redirect("https://localhost/callback", ds)
    assert not oauth.khop_redirect("https://chatgpt.com/x", ["https://chatgpt.com/y"])
    assert "claude.ai" in oauth.CIMD_HOST


def test_dcr_claude_web_dang_ky_duoc(app):
    async def f():
        async with khach(app) as c:
            r = await c.post("/register", json={"redirect_uris": ["https://claude.ai/api/mcp/auth_callback"],
                                                "client_name": "Claude", "token_endpoint_auth_method": "none"})
            assert r.status_code == 201, r.text
            r = await c.post("/register", json={"redirect_uris": ["https://la.example/cb"], "client_name": "x"})
            assert r.status_code == 400
    chay(f())
