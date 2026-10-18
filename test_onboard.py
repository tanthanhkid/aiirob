"""Onboard BẮT BUỘC mọi vai (Thanh 17/10 22:2x) — trang_onboard.py.

Đi đúng đường người dùng: đăng nhập web → bị dẫn vào /…/bat-dau → từng màn một bước → bước «đã kết nối»
chỉ qua khi MÁY CHỦ nhận lượt MCP thật của chính tài khoản đó → bước theo vai đo trên dữ liệu thật → xong
→ vào trang chính, đăng nhập lại không phải làm lại."""
import json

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
    r = await c.post("/chon-khoa", data={"buoc": "tk", "ten_dn": ten_dn, "mat_khau": mk})
    assert r.status_code == 303, r.text
    return await c.get("/chon-khoa")


async def _bam(c, duong, **f):
    return await c.post(duong, data=f)


def test_hoc_vien_tu_hoc_tu_dau_den_cuoi(app):
    tk = kho.tao_tk("an.hv", "matkhau1", "hoc_vien", "Bé An")

    async def f():
        async with khach(app) as c:
            r = await _dn_hv(c, "an.hv")
            assert r.status_code == 303 and r.headers["location"] == "/chon-khoa/bat-dau"
            h = (await c.get("/chon-khoa/bat-dau")).text
            assert "Ai sẽ học?" in h and "Bước 1/" in h
            # chưa kết nối mà đòi xong → bị chặn
            r = await _bam(c, "/chon-khoa/bat-dau", buoc="xong")
            assert r.status_code == 400 and "Còn bước chưa xong" in r.text
            await _bam(c, "/chon-khoa/bat-dau", buoc="ai_hoc", v="minh")
            h = (await c.get("/chon-khoa/bat-dau")).text
            assert "Bạn dùng trợ lý AI nào?" in h and 'value="chatgpt"' in h and 'value="claude"' in h
            assert "Bước 2/7" in h                                    # ai học · chọn AI · 3 màn Claude · khoá · xong
            assert 'value="claude_code"' not in h                     # học viên không thấy công cụ dòng lệnh
            r = await _bam(c, "/chon-khoa/bat-dau", buoc="cong_cu", cc="claude_code")
            assert r.status_code == 400
            await _bam(c, "/chon-khoa/bat-dau", buoc="cong_cu", cc="claude")
            h = (await c.get("/chon-khoa/bat-dau")).text
            assert "Mở Connectors" in h and "Xong, bước tiếp" in h and "Bước 3/7" in h
            await _bam(c, "/chon-khoa/bat-dau", buoc="ck_tiep")
            h = (await c.get("/chon-khoa/bat-dau")).text
            assert GOC + "/mcp" in h and 'data-chep="' + GOC + '/mcp"' in h
            await _bam(c, "/chon-khoa/bat-dau", buoc="ck_tiep")
            h = (await c.get("/chon-khoa/bat-dau")).text
            assert "Đăng nhập AiiRob" in h and "data-kiem" in h       # màn chờ máy chủ
            # bấm "đã xong" mà máy chủ chưa thấy gì → vẫn ở màn chờ
            await _bam(c, "/chon-khoa/bat-dau", buoc="kiem")
            assert (await c.get("/chon-khoa/bat-dau/kiem")).json()["ok"] is False
            assert "data-kiem" in (await c.get("/chon-khoa/bat-dau")).text
            # trợ lý AI gọi MCP bằng token của chính tài khoản → máy chủ xác nhận
            assert (await goi(c, _tok(tk, "Claude"), "tools/list")).status_code == 200
            k = (await c.get("/chon-khoa/bat-dau/kiem")).json()
            assert k == {"ok": True, "client": "Claude"}
            h = (await c.get("/chon-khoa/bat-dau")).text
            assert "Chọn khoá học" in h and f"Đã kết nối qua <b>{icon_hang.logo_chu('Claude')}</b>" in h and "Bước 6/7" in h
            r = await _bam(c, "/chon-khoa/bat-dau", buoc="xong")
            assert r.status_code == 400                               # chưa chọn khoá
            await _bam(c, "/chon-khoa/bat-dau", buoc="chon", ma="EN-T")
            assert kho.doc_khoa_chon(tk["hv"]) == "EN-T"
            h = (await c.get("/chon-khoa/bat-dau")).text
            assert "Xong!" in h and "Claude" in h and "học tiếp" in h
            r = await _bam(c, "/chon-khoa/bat-dau", buoc="xong")
            assert r.status_code == 303 and r.headers["location"] == "/chon-khoa"
            r = await c.get("/chon-khoa")
            assert r.status_code == 200 and "Chọn giáo trình" in r.text and "bat-dau?lai=1" in r.text
            assert (await c.get("/chon-khoa/bat-dau")).headers["location"] == "/chon-khoa"
        async with khach(app) as c2:                                  # trình duyệt khác: không onboard lại
            assert (await _dn_hv(c2, "an.hv")).status_code == 200
    chay(f())


def test_cha_me_them_be_roi_chon_khoa_cho_be(app):
    tk = kho.tao_tk("me.na", "matkhau1", "hoc_vien", "Mẹ Na")

    async def f():
        async with khach(app) as c:
            await _dn_hv(c, "me.na")
            await _bam(c, "/chon-khoa/bat-dau", buoc="ai_hoc", v="con")
            await _bam(c, "/chon-khoa/bat-dau", buoc="cong_cu", cc="chatgpt")
            await goi(c, _tok(tk), "tools/list")
            await _bam(c, "/chon-khoa/bat-dau", buoc="ck_tiep")
            await _bam(c, "/chon-khoa/bat-dau", buoc="ck_tiep")
            h = (await c.get("/chon-khoa/bat-dau")).text
            assert "Thêm bé đầu tiên" in h
            await _bam(c, "/chon-khoa/bat-dau", buoc="them_con", ten="Bé Na")
            con = [x for x in kho.ds_ho_so(tk["hv"]) if x["id"] != tk["hv"]]
            assert [x["ten"] for x in con] == ["Bé Na"]
            h = (await c.get("/chon-khoa/bat-dau")).text
            assert "Chọn khoá học cho Bé Na" in h
            await _bam(c, "/chon-khoa/bat-dau", buoc="chon", ma="EN-KS")
            assert kho.doc_khoa_chon(con[0]["id"]) == "EN-KS" and not kho.doc_khoa_chon(tk["hv"])
            h = (await c.get("/chon-khoa/bat-dau")).text
            assert "hôm nay Bé Na học" in h
            assert (await _bam(c, "/chon-khoa/bat-dau", buoc="xong")).status_code == 303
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
    tk = kho.tao_tk("binh.hv", "matkhau1", "hoc_vien", "Bình")
    kho.sua_ob(f"hv:{tk['hv']}", xong="x", ai_hoc="minh", cong_cu="chatgpt",
               ket_noi={"ts": 1, "luc": "cũ", "client": "ChatGPT"})

    async def f():
        async with khach(app) as c:
            assert (await _dn_hv(c, "binh.hv")).status_code == 200
            h = (await c.get("/chon-khoa/bat-dau?lai=1")).text
            assert "Bạn dùng trợ lý AI nào?" in h
            assert (await c.get("/chon-khoa")).status_code == 200             # đang kết nối lại vẫn dùng web được
            await _bam(c, "/chon-khoa/bat-dau", buoc="cong_cu", cc="claude")
            await _bam(c, "/chon-khoa/bat-dau", buoc="ck_tiep")
            await _bam(c, "/chon-khoa/bat-dau", buoc="ck_tiep")
            assert (await c.get("/chon-khoa/bat-dau/kiem")).json()["ok"] is False  # lần nối cũ không tính
            await goi(c, _tok(tk, "Claude"), "tools/list")
            h = (await c.get("/chon-khoa/bat-dau")).text
            assert "Đã kết nối lại" in h and "Claude" in h
            assert (await _bam(c, "/chon-khoa/bat-dau", buoc="het_lai")).headers["location"] == "/chon-khoa"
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
            assert "Đã tạo <b>co.hoa</b>" in r.text and "Tạo tài khoản học viên đầu tiên" in r.text
            r = await _bam(c, "/admin/bat-dau", buoc="tao_tk", vai="hoc_vien", ten="Bé Bo", ten_dn="be.bo", mat_khau="matkhau1")
            assert "Gửi đường vào" in r.text and GOC + "/chon-khoa" in r.text
            assert (await _bam(c, "/admin/bat-dau", buoc="xong")).headers["location"] == "/admin"
            assert (await c.get("/admin")).status_code == 200
    chay(f())


def test_onboard_tat_bang_env(app, monkeypatch):
    monkeypatch.setenv("ONBOARD", "0")
    kho.tao_tk("tat.hv", "matkhau1", "hoc_vien", "Tắt")

    async def f():
        async with khach(app) as c:
            assert (await _dn_hv(c, "tat.hv")).status_code == 200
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
