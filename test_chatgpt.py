"""Backend duy nhất: OAuth + MCP cho ChatGPT, mã học viên, đăng nhập admin, hai WebSocket.

Đi trọn luồng như ChatGPT đi (đăng ký client → nhập mã → đổi token → gọi tool, chọn bài
bằng tham số `lesson`)
trên chính `server.app`, và kiểm tiến độ ChatGPT ghi vào ĐÚNG kho mà /admin đọc."""
import asyncio
import base64
import hashlib
import re
import secrets
import urllib.parse

import pytest

import kho

GOC = "https://hoc.example.test"
RU = "https://chatgpt.com/connector_platform_oauth_redirect"
GT1 = {"ten": "Bản cũ", "ket": "Hết.", "nut": [{"id": "n01", "tinh_huong": "chào", "bot": "Nói: Hello.",
                                                "muc_tieu": "Hello."}]}
GT2 = {"ten": "Bản mới", "ket": "Chúc mừng!", "nut": [
    {"id": "n01", "tinh_huong": "vào quán", "bot": "Nói: A table for two, please.",
     "muc_tieu": "A table for two, please.", "chap_nhan": ["Table for two, please."],
     "loi_thuong_gap": ["Quên please."]},
    {"id": "n02", "tinh_huong": "gọi món", "bot": "Nói: The menu, please.", "muc_tieu": "The menu, please."}]}


@pytest.fixture
def ung_dung(tmp_path, monkeypatch):
    for ten, p in [("DU_LIEU", tmp_path), ("SAN_PHAM", tmp_path / "san_pham"), ("TIEN_DO", tmp_path / "tien_do"),
                   ("BAN", tmp_path / "ban"), ("NHOM", tmp_path / "nhom")]:
        monkeypatch.setattr(kho, ten, p)
    monkeypatch.setenv("DULICH_DEM", str(tmp_path / "_dem"))
    import luu_tru
    monkeypatch.setattr(luu_tru, "_TEP_DEM", tmp_path / "_dem")
    monkeypatch.setenv("BASE_URL", GOC)
    monkeypatch.setenv("ONBOARD", "0")      # cổng onboard có test riêng (test_onboard.py)
    monkeypatch.setenv("BI_MAT", "b" * 40)
    monkeypatch.setenv("ADMIN_MAT_KHAU", "mat-khau-admin")
    for k in ("DULICH_KHO", "CHO_LOCALHOST", "CHO_TEN_TU_DO"):
        monkeypatch.delenv(k, raising=False)
    kho._ghi_json(tmp_path / "_seed_kt.json", {})     # bộ test này chỉ về bài luyện nói; khoá kiến thức ở test_kien_thuc.py
    kho.ghi_sp({"ma": "EN-T", "ten": "Bài thử", "master_prompt": "Nhà hàng.", "giaotrinh": GT1})
    kho.xuat_ban("EN-T")
    sp = kho.doc_sp("EN-T")
    sp["giaotrinh"] = GT2
    kho.ghi_sp(sp)
    kho.xuat_ban("EN-T")                             # bản 2 là bản mới nhất
    kho.ghi_sp({"ma": "EN-NHAP", "ten": "Chưa xuất bản", "giaotrinh": GT2})
    kho.ghi_sp({"ma": "EN-KS", "ten": "Khách sạn", "giaotrinh": GT1})
    kho.xuat_ban("EN-KS")
    import oauth
    oauth._MA_RAM.clear()
    import server
    return server.tao_app()


def chay(coro):
    return asyncio.run(coro)


def khach(app):
    import httpx
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=GOC)


def pkce():
    v = secrets.token_urlsafe(40)
    return v, base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()


async def dang_ky(c, ru=RU):
    return await c.post("/register", json={"redirect_uris": [ru], "client_name": "ChatGPT",
                                           "token_endpoint_auth_method": "none"})


def _q(cid, chal, **them):
    return {"response_type": "code", "client_id": cid, "redirect_uri": RU, "state": "st-1",
            "code_challenge": chal, "code_challenge_method": "S256", "resource": GOC + "/mcp", "scope": "hoc", **them}


MK = "matkhau-thu"


def ma_cua(ten):
    """Người học mới → TÊN ĐĂNG NHẬP của tài khoản đăng nhập được. Từ 18/10 tối không còn vai Học viên: đây là tài khoản
    PHỤ HUYNH có đúng MỘT con cùng tên (con duy nhất ⇒ mọi tool học tự chạy trên con đó). Tên hàm giữ cho test cũ."""
    d = kho.tao_hv(ten)
    ten_dn = "hv" + d["id"][3:]
    kho.tao_tk(ten_dn, MK, "phu_huynh", ten, noi_voi=d["id"])
    kho.them_ho_so(d["id"], ten)
    return ten_dn


def ma_ph(ten):
    """Tài khoản PHỤ HUYNH mới, CHƯA có con (Thanh 18/10) → tên đăng nhập."""
    d = kho.tao_hv(ten)
    ten_dn = "ph" + d["id"][3:]
    kho.tao_tk(ten_dn, MK, "phu_huynh", ten, noi_voi=d["id"])
    return ten_dn


def hv_cua(dn):
    """Tên đăng nhập → ID NGƯỜI HỌC (con đang học của tài khoản phụ huynh; chưa có con thì ID phụ huynh)."""
    tk = kho.doc_tk(dn)
    return kho.ho_so_dang(tk["hv"]) if tk else hv_cua(dn)


def chu_cua(dn):
    """Tên đăng nhập → ID chủ tài khoản (phụ huynh)."""
    return kho.doc_tk(dn)["hv"]


async def lay_token(c, ma):
    cid = (await dang_ky(c)).json()["client_id"]
    ver, chal = pkce()
    q = _q(cid, chal)
    r = await c.get("/authorize", params=q)
    assert r.status_code == 200 and "Email hoặc số điện thoại" in r.text
    if not kho.doc_tk(ma) and (kho.hv_tu_ma(ma)[0] or kho.doc_hv(ma)):   # test đưa mã cũ / ID người học: tài khoản PHỤ HUYNH chủ
        hv = kho.hv_tu_ma(ma)[0] or ma
        hv = (kho.doc_hv(hv) or {}).get("chu") or hv
        ma = next((t["ten_dang_nhap"] for t in kho.ds_tk() if t.get("hv") == hv), None) or ma
    du = ({"buoc": "tk", "ten_dn": ma, "mat_khau": MK} if kho.doc_tk(ma) else {"buoc": "ma", "ma": ma})
    r = await c.post("/authorize", data={**q, **du})
    assert r.status_code == 302, r.text               # một màn: đúng là cấp mã uỷ quyền luôn
    tham = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))
    assert tham["iss"] == GOC and tham["state"] == "st-1"
    r = await c.post("/token", data={"grant_type": "authorization_code", "code": tham["code"], "client_id": cid,
                                     "redirect_uri": RU, "code_verifier": ver, "resource": GOC + "/mcp"})
    assert r.status_code == 200, r.text
    return r.json(), cid, tham["code"], ver


async def goi(c, tok, method, params=None):
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/json, text/event-stream"}
    if method != "initialize":
        h["MCP-Protocol-Version"] = "2025-06-18"
    return await c.post("/mcp", headers=h, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})


async def tool(c, tok, ten, args=None):
    r = await goi(c, tok, "tools/call", {"name": ten, "arguments": args or {}})
    assert r.status_code == 200, r.text
    return r.json()["result"]


# ---------------------------------------------------------------- chấm

def test_cham_khop_chuoi_nghiem():
    """`mcp_hoc.cham` (luật chấm duy nhất từ khi gỡ engine giọng nói, #153): khớp chứa hoặc ≥ 0,93 là đúng."""
    import mcp_hoc
    nut = GT2["nut"][0]
    for noi, dung in [("a table for two please", True), ("Um, table for two, please.", True),
                      ("A table for three, please.", False), ("hello", False), ("", False),
                      ("A TABLE FOR TWO, PLEASE!!", True)]:
        assert (mcp_hoc.cham(noi, nut)["ket_qua"] == "dung") == dung, noi
    g = mcp_hoc.cham("A table for three, please.", nut)
    assert g["ket_qua"] == "sai" and g["gan_dung"]


# ---------------------------------------------------------------- metadata + 401

def test_metadata_va_401(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            prm = (await c.get("/.well-known/oauth-protected-resource")).json()
            assert prm["resource"] == GOC + "/mcp" and prm["authorization_servers"] == [GOC]
            m = (await c.get("/.well-known/oauth-authorization-server")).json()
            assert m["issuer"] == GOC and "S256" in m["code_challenge_methods_supported"]
            assert m["authorization_response_iss_parameter_supported"] is True
            r = await goi(c, "", "initialize")
            assert r.status_code == 401
            assert f'resource_metadata="{GOC}/.well-known/oauth-protected-resource"' in r.headers["www-authenticate"]
            r = await goi(c, "rac", "tools/list")
            assert r.status_code == 401 and 'error="invalid_token"' in r.headers["www-authenticate"]
            assert (await c.get("/healthz")).text == "ok"
            assert "<html" in (await c.get("/")).text.lower()
    chay(f())


# ---------------------------------------------------------------- OAuth

def test_redirect_la_bi_tu_choi(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            assert (await dang_ky(c, "https://evil.example/cb")).status_code == 400
            # loopback đăng ký được (Claude Code, #40); HỌC VIÊN đăng nhập qua loopback thì bị chặn (#42)
            lb = "http://localhost:6274/oauth/callback"
            cid_lb = (await dang_ky(c, lb)).json()["client_id"]
            _, chal = pkce()
            q_lb = {**_q(cid_lb, chal), "redirect_uri": lb}
            assert (await c.get("/authorize", params=q_lb)).status_code == 200
            r = await c.post("/authorize", data={**q_lb, "buoc": "tk", "ten_dn": ma_cua("Học viên loopback"), "mat_khau": MK})
            assert r.status_code == 403 and "location" not in r.headers
            cid = (await dang_ky(c)).json()["client_id"]
            _, chal = pkce()
            r = await c.get("/authorize", params={**_q(cid, chal), "redirect_uri": "https://chatgpt.com/khac"})
            assert r.status_code == 400 and "location" not in r.headers
    chay(f())


def test_loi_sau_redirect_van_co_iss(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            cid = (await dang_ky(c)).json()["client_id"]
            r = await c.get("/authorize", params={**_q(cid, "x"), "code_challenge_method": "plain", "state": "s"})
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))
            assert q["error"] == "invalid_request" and q["iss"] == GOC and q["state"] == "s"
            r = await c.get("/authorize", params={**_q(cid, "x"), "resource": "https://khac.example/mcp"})
            assert "error=invalid_target" in r.headers["location"]
    chay(f())


def test_ma_sai_va_khoa_tam(ung_dung):
    """Đường MÃ còn lại sau 18/10: mã giáo viên (10 ký tự). Mã học viên 8 ký tự bị từ chối có lời chỉ đường, không tính
    là dò mã. Mã giáo viên sai KHÁC nhau đếm đủ: tới trần là khoá cả IP."""
    async def f():
        hv = kho.tao_hv("An")                          # người cũ còn mã 8 ký tự
        gv = kho.tao_gv("Cô Lan")
        async with khach(ung_dung) as c:
            cid = (await dang_ky(c)).json()["client_id"]
            _, chal = pkce()
            q = _q(cid, chal)
            import oauth
            r = await c.post("/authorize", data={**q, "buoc": "ma", "ma": hv["ma"]})
            assert r.status_code == 400 and "Mã học viên không còn dùng" in r.text and "code=" not in r.headers.get("location", "")
            assert (await c.post("/ma/kiem", data={"ma": hv["ma"]})).status_code in (404, 405)    # bỏ hẳn
            for _ in range(oauth.SAI_MA_IP + 3):        # CÙNG một mã sai gửi nhiều lần chỉ tính một lần (#146)
                r = await c.post("/authorize", data={**q, "buoc": "ma", "ma": "ZZZZZ-ZZZZZ"})
                assert r.status_code == 400 and "không đúng" in r.text
            for i in range(oauth.SAI_MA_IP - 1):
                khac = "ZZZZZZ" + "".join("ABCDEFGHJK"[int(x)] for x in f"{i:04d}")
                r = await c.post("/authorize", data={**q, "buoc": "ma", "ma": khac})
                assert r.status_code == 400
            r = await c.post("/authorize", data={**q, "buoc": "ma", "ma": gv["ma"]})
            assert r.status_code == 429          # đúng mã cũng bị chặn khi IP đang bị khoá
    chay(f())


def test_nho_nguoi_va_kiem_ma(ung_dung):
    """Đăng nhập đúng một lần thì trình duyệt được nhớ: lần sau chỉ còn nút "Tiếp tục". Cookie giả, hay cookie của
    mật khẩu đã đổi, thì quay về form đăng nhập. /ma/kiem, /nho-ma đã gỡ cùng mã học viên (18/10)."""
    async def f():
        dn = ma_cua("Bé An")
        async with khach(ung_dung) as c:
            assert (await c.post("/nho-ma", data={"ma": "ZZZZ-ZZZZ"})).status_code in (404, 405)
            await lay_token(c, dn)                              # đặt cookie dulich_hv
            assert c.cookies.get("dulich_hv")
            cid = (await dang_ky(c)).json()["client_id"]
            _, chal = pkce()
            q = _q(cid, chal)
            r = await c.get("/authorize", params=q)
            assert "Tiếp tục với tên Bé An" in r.text and "Mã học viên" not in r.text
            r = await c.post("/authorize", data={**q, "buoc": "nho"})
            assert r.status_code == 302 and "code=" in r.headers["location"]
            # đổi mật khẩu ở /admin: cookie cũ hết giá trị
            import oauth
            kho.doi_mk_tk(dn, "matkhau-moi")
            oauth._MA_RAM.clear()
            assert "Tiếp tục với tên" not in (await c.get("/authorize", params=q)).text
            assert (await c.post("/authorize", data={**q, "buoc": "nho"})).status_code == 400
            c.cookies.set("dulich_hv", "gia.gia.gia")          # cookie tự ký bằng khoá khác: không nhận
            assert (await c.post("/authorize", data={**q, "buoc": "nho"})).status_code == 400
            r = await c.get("/v/ABCD1234", follow_redirects=False)       # trang học giọng nói đã gỡ (#153): không lộ mã
            assert r.status_code == 302 and "ABCD1234" not in r.headers["location"]
    chay(f())


def test_token_dung_lai_refresh_thu_hoi(ung_dung):
    async def f():
        ma = ma_cua("An")
        async with khach(ung_dung) as c:
            tok, cid, code, ver = await lay_token(c, ma)
            r = await c.post("/token", data={"grant_type": "authorization_code", "code": code, "client_id": cid,
                                             "redirect_uri": RU, "code_verifier": ver})
            assert r.status_code == 400 and r.json()["error"] == "invalid_grant"
            r = await c.post("/token", data={"grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
                                             "client_id": cid})
            assert r.status_code == 200
            assert (await goi(c, tok["refresh_token"], "tools/list")).status_code == 401
            # khoá mã: refresh bị từ chối, tool đòi đăng nhập lại
            kho.dat_trang_thai_hv(chu_cua(ma), "thu_hoi")
            import oauth
            oauth._MA_RAM.clear()
            r = await c.post("/token", data={"grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
                                             "client_id": cid})
            assert r.status_code == 400
            # #42: danh tính kiểm ngay ở cửa → 401 kèm thách thức, ChatGPT mở lại trang đăng nhập
            r = await goi(c, tok["access_token"], "tools/list")
            assert r.status_code == 401 and 'error="invalid_token"' in r.headers["www-authenticate"]
    chay(f())


def test_refresh_xoay_vong_va_dung_lai_thi_thu_hoi_ca_ho(ung_dung, monkeypatch):
    """L1: mỗi lần refresh cấp refresh mới. Dùng lại cái cũ trong ân hạn (ChatGPT gửi lại do
    lỗi mạng) vẫn được; quá ân hạn thì thu hồi CẢ HỌ, kể cả refresh mới nhất."""
    import oauth

    async def f():
        async with khach(ung_dung) as c:
            tok, cid, _, _ = await lay_token(c, ma_cua("Xoay Vòng"))
            a = tok["refresh_token"]

            async def doi(rt):
                return await c.post("/token", data={"grant_type": "refresh_token", "refresh_token": rt, "client_id": cid})
            r1 = await doi(a)
            b = r1.json()["refresh_token"]
            assert r1.status_code == 200 and b != a
            assert (await doi(a)).status_code == 200                  # dùng lại trong ân hạn: cho qua
            monkeypatch.setattr(oauth, "AN_HAN_REFRESH", 0)           # từ đây ân hạn hết ngay
            r2 = await doi(b)
            cc = r2.json()["refresh_token"]
            assert r2.status_code == 200
            r = await doi(b)                                           # b dùng lại quá ân hạn
            assert r.status_code == 400 and "thu hồi" in r.json()["error_description"]
            assert (await doi(cc)).status_code == 400                  # cả họ chết theo
    chay(f())


def test_token_sai_aud_bi_tu_choi(ung_dung):
    import oauth
    hv = kho.tao_hv("An")
    ai = {"hv": hv["id"], "mm": oauth.dau_ma(hv["ma"]), "cid": "x"}
    tok = oauth.ky(ai, "access", 60, aud="https://khac.example/mcp")
    assert oauth.xac_thuc_bearer("Bearer " + tok) is None
    tok = oauth.ky(ai, "access", 60, aud=GOC + "/mcp")
    assert oauth.xac_thuc_bearer("Bearer " + tok)["hv"] == hv["id"]
    tok = oauth.ky({**ai, "mm": "sai"}, "access", 60, aud=GOC + "/mcp")
    assert oauth.xac_thuc_bearer("Bearer " + tok) is None          # dấu mã sai: chặn ở cửa


# ---------------------------------------------------------------- MCP

def test_buoi_hoc_ghi_vao_kho_chung(ung_dung):
    async def f():
        ma = ma_cua("Bé An")
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await goi(c, tok, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                                 "clientInfo": {"name": "t", "version": "1"}})
            assert "start_lesson" in r.json()["result"]["instructions"]
            ten = [t["name"] for t in (await goi(c, tok, "tools/list")).json()["result"]["tools"]]
            # năm tool cũ giữ nguyên tên (kết nối đang có không hỏng) + ba tool của khoá kiến thức
            # #42: một bộ tool cho cả hai vai — đủ tool học + tool soạn (học viên gọi tool soạn thì bị từ chối)
            assert {"get_profile", "list_lessons", "start_lesson", "check_answer", "save_progress",
                    "get_step", "render_page", "submit_checkpoint", "report_content", "show_progress",
                    "who_am_i", "create_course", "save_course", "publish_course"} <= set(ten)
            p = (await tool(c, tok, "get_profile"))["structuredContent"]
            assert p["name"] == "Bé An"
            hv = hv_cua(ma)
            ds = (await tool(c, tok, "list_lessons"))["structuredContent"]["bai"]
            assert {d["ma"] for d in ds} == {"EN-T", "EN-KS"}           # bài nháp không có

            b = (await tool(c, tok, "start_lesson", {"lesson": "EN-T"}))["structuredContent"]
            # (b) khuôn buổi: `nut` là các nút của BUỔI (chào → từ mới → 2 câu mới → mở → ôn ×2 → tổng kết), vi_tri 0
            assert b["ban"] == 2 and b["vi_tri"] == 0 and "Nhà hàng" in b["master_prompt"]
            assert [x["id"] for x in b["nut"]] == ["chao", "tu-moi", "n01", "n02", "n02~mo", "n01~kiem", "n02~kiem", "tong-ket"]
            assert [x["giai_doan"] for x in b["nut"]] == ["S1", "S4", "S5", "S5", "S6", "S7", "S7", "S8"]
            assert b["buoi"] == {"so": 1, "tong": 1, "tu": 0, "den": 2, "het_khoa": True}
            k = await tool(c, tok, "check_answer", {"lesson": "EN-T", "node_id": "n01", "learner_said": "A table for three"})
            assert k["structuredContent"]["ket_qua"] == "sai" and k["structuredContent"]["loi_thuong_gap"]
            k = await tool(c, tok, "check_answer", {"lesson": "EN-T", "node_id": "n01", "learner_said": "A table for two, please"})
            assert k["structuredContent"]["nut_ke"]["id"] == "n02"
            assert (await tool(c, tok, "check_answer", {"lesson": "EN-T", "node_id": "n99", "learner_said": "x"}))["isError"]
            # bài nháp / bài không có: lỗi thường, KHÔNG đòi đăng nhập lại
            e = await tool(c, tok, "start_lesson", {"lesson": "EN-NHAP"})
            assert e["isError"] and "_meta" not in e

            luot = [{"node_id": "n01", "learner_said": "A table for three"},
                    {"node_id": "n01", "learner_said": "A table for two, please"}]
            s = (await tool(c, tok, "save_progress", {"lesson": "EN-T", "idempotency_key": "khoa-0001", "attempts": luot}))
            assert s["structuredContent"]["vi_tri_tiep"] == 1
            s = (await tool(c, tok, "save_progress", {"lesson": "EN-T", "idempotency_key": "khoa-0001", "attempts": luot}))
            assert s["structuredContent"]["trung_lap"] is True

            # tiến độ nằm trong KHO CHUNG, đúng kiểu bản web ghi → /admin thấy
            td = kho.doc_td(hv, "EN-T")
            assert td["nut_i"] == 1 and td["ban"] == 2 and len(td["luot"]) == 2
            assert {l["cach"] for l in td["luot"]} == {"chatgpt"} and td["nang_luc"]["n01"] == "da_dat"
            assert [(d["hoc_vien"], d["ten"]) for d in kho.ds_td("EN-T")] == [(hv, "Bé An")]
            import so_lieu
            assert so_lieu.hanh_trinh(hv)["hoc_vien"] == "Bé An"

            # không truyền lesson = học tiếp bài gần nhất; list_lessons xếp bài đó lên đầu
            r = (await tool(c, tok, "start_lesson"))["structuredContent"]
            assert r["san_pham"]["ma"] == "EN-T" and r["vi_tri"] == 0 and r["buoi"]["so"] == 1
            assert (await tool(c, tok, "list_lessons"))["structuredContent"]["bai"][0]["ma"] == "EN-T"
            # đổi bài giữa cuộc trò chuyện: không phải kết nối lại
            b = (await tool(c, tok, "start_lesson", {"lesson": "EN-KS"}))["structuredContent"]
            assert b["san_pham"]["ma"] == "EN-KS" and b["vi_tri"] == 0
            # chọn khoá theo TÊN (bỏ dấu, không phân biệt hoa thường, khớp chứa)
            assert (await tool(c, tok, "start_lesson", {"lesson": "khach SAN"}))["structuredContent"]["san_pham"]["ma"] == "EN-KS"
            s = await tool(c, tok, "save_progress", {"lesson": "EN-T", "idempotency_key": "khoa-0002",
                                                     "attempts": [{"node_id": "n02", "learner_said": "menu"}]})
            assert s["structuredContent"]["xong"] is False       # model khai đúng cũng vô ích: server chấm lại
            s = await tool(c, tok, "save_progress", {"lesson": "EN-T", "idempotency_key": "khoa-0003",
                                                     "attempts": [{"node_id": "n02", "learner_said": "The menu, please"}]})
            assert s["structuredContent"]["xong"] is True
            b = (await tool(c, tok, "start_lesson", {"lesson": "EN-T"}))["structuredContent"]
            assert b["da_xong_truoc_do"] is True and b["vi_tri"] == 0
    chay(f())


def test_ghim_ban_cu_khi_dang_hoc_do(ung_dung):
    async def f():
        ma = ma_cua("An")
        hv = hv_cua(ma)
        kho.ghim_ban(hv, "EN-T", 1)
        kho.ghi_td(hv, "EN-T", 0, False)
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            b = (await tool(c, tok, "start_lesson", {"lesson": "EN-T"}))["structuredContent"]
            assert b["ban"] == 1 and b["ten_bai"] == "Bản cũ"
    chay(f())


@pytest.mark.parametrize("che_do", ["legacy", "2026-07-28"])
def test_client_sdk_hai_the_he_giao_thuc(ung_dung, che_do):
    """ChatGPT có thể nói giao thức handshake (≤ 2025-11-25) hoặc bản 2026 không trạng thái —
    SDK đi hai nhánh mã khác nhau ở server, nên danh tính trong token phải tới tool ở CẢ HAI."""
    import httpx2
    from mcp import Client
    from mcp.client.streamable_http import streamable_http_client

    async def f():
        ma = ma_cua("Hai Thế Hệ")
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
        hc = httpx2.AsyncClient(transport=httpx2.ASGITransport(app=ung_dung), base_url=GOC,
                                headers={"Authorization": f"Bearer {tok}"})
        async with Client(streamable_http_client(GOC + "/mcp", http_client=hc), mode=che_do) as cl:
            p = await cl.call_tool("get_profile", {})
            assert p.structured_content["name"] == "Hai Thế Hệ"
            k = await cl.call_tool("check_answer", {"lesson": "EN-T", "node_id": "n01", "learner_said": "Table for two, please"})
            assert k.structured_content["ket_qua"] == "dung"
    chay(f())


# ---------------------------------------------------------------- web: mã học viên + admin

def test_admin_can_dang_nhap(ung_dung):
    from starlette.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect
    with TestClient(ung_dung, base_url="https://testserver") as tc:
        assert "/admin/dang-nhap" in tc.get("/admin").text
        with pytest.raises(WebSocketDisconnect) as e, tc.websocket_connect("/ws-admin") as ws:
            ws.receive_json()
        assert e.value.code == 4401
        assert tc.post("/admin/dang-nhap", data={"mk": "sai"}, follow_redirects=False).status_code == 401
        r = tc.post("/admin/dang-nhap", data={"mk": "mat-khau-admin"}, follow_redirects=False)
        assert r.status_code == 303
        assert "samesite=strict" in r.headers["set-cookie"].lower() and "httponly" in r.headers["set-cookie"].lower()
        assert "<html" in tc.get("/admin").text.lower() and "/admin/dang-nhap" not in tc.get("/admin").text
        # cookie Secure chỉ đi qua wss:// — y như trình duyệt thật trên https
        with tc.websocket_connect("wss://testserver/ws-admin") as ws:
            ws.send_json({"type": "hv_tao", "ten": "Chị Lan"})
            m = ws.receive_json()
            assert m["type"] == "hv_ds" and m["moi"]["ten"] == "Chị Lan"
            hv = m["moi"]["id"]
            # gõ gần trùng (không dấu, khác hoa thường): hỏi lại, không tạo người thứ hai
            ws.send_json({"type": "hv_tao", "ten": "chi  lan"})
            t = ws.receive_json()
            assert t["type"] == "hv_trung" and t["trung"] == [{"id": hv, "ten": "Chị Lan"}]
            ws.send_json({"type": "quyen_ghi", "hv": hv, "quyen": [{"pham_vi": "san_pham", "ma": "EN-T"}]})
            d = [x for x in ws.receive_json()["ds"] if x["id"] == hv][0]
            assert d["quyen"][0]["ma"] == "EN-T"
            ws.send_json({"type": "hv_sua", "hv": hv, "ten": "Chị Lan (lớp tối)"})
            assert [x["ten"] for x in ws.receive_json()["ds"] if x["id"] == hv] == ["Chị Lan (lớp tối)"]
            assert kho.doc_quyen(hv)["quyen"]                  # sửa tên không mất quyền
            ws.send_json({"type": "hv_trang_thai", "hv": hv, "trang_thai": "thu_hoi"})
            assert [x["trang_thai"] for x in ws.receive_json()["ds"] if x["id"] == hv] == ["thu_hoi"]
            ws.send_json({"type": "quyen_ghi", "hv": "khong-co", "quyen": []})
            assert ws.receive_json()["type"] == "loi"          # tên/ID lạ: không tạo quyền mồ côi
        # trang lạ mở WebSocket admin bằng cookie của mình: chặn theo Origin
        with pytest.raises(WebSocketDisconnect), \
                tc.websocket_connect("wss://testserver/ws-admin", headers={"origin": "https://evil.example"}) as ws:
            ws.receive_json()


def test_admin_tren_redis_ma_khong_dat_mat_khau_thi_dong(ung_dung, monkeypatch):
    import server
    monkeypatch.delenv("ADMIN_MAT_KHAU")
    monkeypatch.setenv("DULICH_KHO", "redis")
    assert server.admin_mo(None) is False
    monkeypatch.setenv("DULICH_KHO", "tep")
    assert server.admin_mo(None) is True           # chạy máy: như trước


# ---------------------------------------------------------------- #72: mở buổi có lời chào

def test_mo_buoi_loi_chao_theo_xung_ho():
    import ca_tinh
    import loi_day
    xh_co = {"bot": "cô", "hoc_vien": "con"}
    k, m = loi_day.mo_buoi(xh_co, True, 0, False)
    assert k == "lan_dau" and m == "Chào con! Cô là cô AiiRob nè."
    k, m = loi_day.mo_buoi(xh_co, True, 7, False)
    assert k == "hoc_tiep" and "câu 8" in m and m.startswith("Chào con")
    k, m = loi_day.mo_buoi(ca_tinh.XUNG_HO_MAC_DINH, False, 0, False)
    assert "Mình là AiiRob" in m and "cô" not in m.lower()          # «mình» thì không xưng «cô AiiRob»
    assert loi_day.mo_buoi(xh_co, True, 0, True)[0] == "hoc_lai"
    for vt in (0, 7):                                                # trẻ nhỏ: ≤ 12 từ tiếng Việt
        assert len(loi_day.mo_buoi(xh_co, True, vt, False)[1].split()) <= ca_tinh.GIOI_HAN_TRE_TU


def test_start_lesson_mo_buoi_lan_dau_va_hoc_tiep(ung_dung):
    kho.ghi_sp({**kho.doc_sp("EN-KS"), "doi_tuong": "Bé 6 tuổi", "xung_ho": {"bot": "cô", "hoc_vien": "con"}})

    async def f():
        ma = ma_cua("Bé An")
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await tool(c, tok, "start_lesson", {"lesson": "EN-KS"})
            b = r["structuredContent"]
            assert b["kieu_mo_buoi"] == "lan_dau" and b["mo_buoi"] == "Chào Bé An! Cô là cô AiiRob nè."   # góp ý Khang: gọi tên từ tài khoản, đủ tên hiển thị (#284)
            assert b["hoc_vien"] == "Bé An" and "không hỏi tên" in r["content"][0]["text"] and b["dut_ket"] == "Hôm nay con đã học được gì?"
            assert b["mo_buoi"] in r["content"][0]["text"] and b["cach_day"].startswith("0. BƯỚC 0")
            assert "trẻ nhỏ" in b["cach_day"]
            # #81: ậm ừ không phải câu trả lời + dặn không nói thông tin cá nhân (cả cach_day lẫn tóm tắt)
            assert "«dạ»" in b["cach_day"] and "KHÔNG phải câu trả lời" in b["cach_day"] and "không gọi check_answer" in b["cach_day"]
            assert "Con không cần nói địa chỉ nhà cho cô đâu nhé" in b["cach_day"] and "KHÔNG nhắc lại" in b["cach_day"]
            assert "LUẬT ƯU TIÊN" in r["content"][0]["text"] and "LUẬT AN TOÀN" in r["content"][0]["text"]
            # người lớn (EN-T, mặc định mình/bạn): chào dài hơn một chút, vẫn có tên
            b = (await tool(c, tok, "start_lesson", {"lesson": "EN-T"}))["structuredContent"]
            assert b["kieu_mo_buoi"] == "lan_dau" and "AiiRob" in b["mo_buoi"] and "trẻ nhỏ" not in b["cach_day"]
            assert "LUẬT AN TOÀN" in b["cach_day"] and "không cần nói địa chỉ nhà cho" in b["cach_day"] and "ậm ừ" not in b["cach_day"]
            await tool(c, tok, "save_progress", {"lesson": "EN-T", "idempotency_key": "khoa-mb01",
                                                 "attempts": [{"node_id": "n01", "learner_said": "A table for two, please"}]})
            r = await tool(c, tok, "start_lesson", {"lesson": "EN-T"})
            b = r["structuredContent"]
            assert b["vi_tri"] == 0 and b["kieu_mo_buoi"] == "hoc_tiep" and "câu 2" in b["mo_buoi"]
            assert "học TIẾP" in b["cach_day"] and "câu 2" in r["content"][0]["text"]
    chay(f())


# ---------------------------------------------------------------- #73: gợi ý chỗ sai + khen đa dạng

CAT = {"id": "n10", "bot": "Meo meo! Con nói: A cat.", "muc_tieu": "A cat.", "loi_thuong_gap": ["Nói «ken» thay vì cat.", "Quên chữ a."]}
MENU = {"id": "n02", "bot": "Nói: The menu, please.", "muc_tieu": "The menu, please.", "chap_nhan": ["Menu, please."],
        "loi_thuong_gap": ["Quên please.", "Đọc sai tiếng đ."]}
XH_CO = {"bot": "cô", "hoc_vien": "con"}


def test_goi_y_sai_chi_dung_chu_sai():
    import loi_day
    g = loi_day.goi_y_sai("a ken", CAT, XH_CO)
    assert g["goi_y"] == "Con nói «ken», câu đúng là «cat» — nhớ tiếng t ở cuối."
    assert g["moi_noi_lai"] == "Con nói lại câu này nhé: A cat."
    assert g["loi_khop"] == ["Nói «ken» thay vì cat."]                # khớp theo từ «cat»/«ken»; «Quên chữ a» không khớp (a không sai)
    # thiếu từ → chỉ ra từ thiếu + khớp loi_thuong_gap nhắc từ đó
    g = loi_day.goi_y_sai("the menu", MENU, XH_CO)
    assert g["goi_y"] == "Con còn thiếu «please»." and g["loi_khop"] == ["Quên please."]
    # thừa từ; không nói gì
    assert "thừa «um»" in loi_day.goi_y_sai("um the menu please", MENU, XH_CO)["goi_y"]
    assert "chưa nghe rõ" in loi_day.goi_y_sai("", MENU, XH_CO)["goi_y"]
    # xưng hô mặc định mình/bạn; tất định: gọi hai lần ra cùng chữ
    import ca_tinh
    lan_1 = loi_day.goi_y_sai("a ken", CAT, ca_tinh.XUNG_HO_MAC_DINH)
    lan_2 = loi_day.goi_y_sai("a ken", CAT, ca_tinh.XUNG_HO_MAC_DINH)
    assert lan_1 == lan_2
    assert loi_day.goi_y_sai("a ken", CAT, ca_tinh.XUNG_HO_MAC_DINH)["goi_y"].startswith("Bạn nói «ken»")


def test_khen_xoay_vong_va_ngan_cho_be():
    import ca_tinh
    import loi_day
    cac = [loi_day.khen(CAT, i, XH_CO) for i in range(8)]
    assert len(set(cac)) == 8 and all(cac[i] != cac[i + 1] for i in range(7))      # liền nhau không trùng
    assert loi_day.khen(CAT, 0, XH_CO) == "Con nói rõ chữ «cat» lắm!"
    for i in range(8):                                                # trẻ nhỏ: ≤ 12 từ tiếng Việt (chữ trong «» là tiếng Anh)
        vn = re.sub(r"«[^»]*»", "", cac[i]).split()
        assert len(vn) <= ca_tinh.GIOI_HAN_TRE_TU, cac[i]
    for i in range(8):                                                # câu gợi ý sai cũng vậy
        for noi in ("a ken", "a", "the dog"):
            g = loi_day.goi_y_sai(noi, CAT, XH_CO)
            for k in ("goi_y", "moi_noi_lai"):
                assert len(re.sub(r"«[^»]*»", "", g[k].split(":")[0]).split()) <= ca_tinh.GIOI_HAN_TRE_TU, g[k]


def test_check_answer_sai_dung_co_goi_y(ung_dung):
    kho.ghi_sp({**kho.doc_sp("EN-KS"), "doi_tuong": "Bé 6 tuổi", "xung_ho": {"bot": "cô", "hoc_vien": "con"},
                "giaotrinh": GT2, "trang_thai": kho.XUAT_BAN})

    async def f():
        ma = ma_cua("Bé An")
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await tool(c, tok, "check_answer", {"lesson": "EN-KS", "node_id": "n01", "learner_said": "A table for"})
            k = r["structuredContent"]
            assert k["ket_qua"] == "sai" and k["goi_y"] == "Con còn thiếu «two please»."
            assert k["moi_noi_lai"] == "Con nói lại câu này nhé: A table for two, please."
            assert k["loi_khop"] == ["Quên please."] and k["khen"] == ""
            assert k["goi_y"] in r["content"][0]["text"] and k["moi_noi_lai"] in r["content"][0]["text"]
            d1 = await tool(c, tok, "check_answer", {"lesson": "EN-KS", "node_id": "n01", "learner_said": "A table for two, please"})
            d2 = await tool(c, tok, "check_answer", {"lesson": "EN-KS", "node_id": "n02", "learner_said": "The menu, please"})
            k1, k2 = d1["structuredContent"], d2["structuredContent"]
            assert k1["ket_qua"] == k2["ket_qua"] == "dung" and k1["khen"] and k1["khen"] != k2["khen"]
            assert k1["goi_y"] == "" and k1["moi_noi_lai"] == "" and k1["khen"] in d1["content"][0]["text"]
    chay(f())


# ---------------------------------------------------------------- #74: bớt vòng gọi tool hỏng

def test_check_answer_nhan_answer_lam_bi_danh(ung_dung):
    async def f():
        ma = ma_cua("Bé An")
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            a = await tool(c, tok, "check_answer", {"lesson": "EN-T", "node_id": "n01", "answer": "A table for two, please"})
            b = await tool(c, tok, "check_answer", {"lesson": "EN-T", "node_id": "n01", "learner_said": "A table for two, please"})
            assert not a["isError"] and a["structuredContent"] == b["structuredContent"]
            assert a["structuredContent"]["ket_qua"] == "dung"
            # learner_said thắng khi có cả hai; thiếu cả hai thì lỗi thường nói rõ cần gì
            c2 = await tool(c, tok, "check_answer", {"lesson": "EN-T", "node_id": "n01", "learner_said": "x", "answer": "A table for two, please"})
            assert c2["structuredContent"]["ket_qua"] == "sai"
            e = await tool(c, tok, "check_answer", {"lesson": "EN-T", "node_id": "n01"})
            assert e["isError"] and "learner_said" in e["content"][0]["text"] and "_meta" not in e
            ts = {t["name"]: t for t in (await goi(c, tok, "tools/list")).json()["result"]["tools"]}
            sch = ts["check_answer"]["inputSchema"]
            assert "answer" in sch["properties"] and "learner_said" not in sch.get("required", [])
            assert "idempotency_key" not in ts["save_progress"]["inputSchema"].get("required", [])
    chay(f())


def test_save_progress_attempts_nhan_answer_va_khoa_thua(ung_dung):
    async def f():
        ma = ma_cua("Bé An")
        hv = hv_cua(ma)
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            # đúng cái ChatGPT thật gửi (#77): answer + result thừa
            a = await tool(c, tok, "save_progress", {"lesson": "EN-T", "attempts": [
                {"node_id": "n01", "answer": "A table for two, please", "result": "dung"}]})
            assert not a["isError"] and a["structuredContent"]["so_luot_moi"] == 1
            td = kho.doc_td(hv, "EN-T")
            assert td["luot"][0]["nguoi"] == "A table for two, please" and td["luot"][0]["nhan"] == "dung"
            # gửi lại bằng learner_said: cùng nội dung => cùng khoá tự sinh => trùng lặp, không lưu đôi
            b = await tool(c, tok, "save_progress", {"lesson": "EN-T", "attempts": [
                {"node_id": "n01", "learner_said": "A table for two, please"}]})
            assert b["structuredContent"]["trung_lap"] is True and len(kho.doc_td(hv, "EN-T")["luot"]) == 1
            # learner_said thắng khi có cả hai (chấm lại ra sai)
            w = await tool(c, tok, "save_progress", {"lesson": "EN-T", "attempts": [
                {"node_id": "n01", "learner_said": "A table for three", "answer": "A table for two, please"}]})
            assert not w["isError"] and kho.doc_td(hv, "EN-T")["luot"][-1]["nhan"] == "sai"
            # thiếu cả hai: lỗi
            e = await tool(c, tok, "save_progress", {"lesson": "EN-T", "attempts": [{"node_id": "n01", "result": "dung"}]})
            assert e["isError"]
            # schema phát ra: có answer, không bắt buộc learner_said, không cấm khoá thừa
            ts = {t["name"]: t for t in (await goi(c, tok, "tools/list")).json()["result"]["tools"]}
            sch = ts["save_progress"]["inputSchema"]
            item = sch["$defs"]["LuotNoi"]
            assert "answer" in item["properties"] and "learner_said" in item["properties"]
            assert item["required"] == ["node_id"]
            assert item.get("additionalProperties") is not False
    chay(f())


def test_save_progress_khong_khoa_server_tu_sinh_va_chong_luu_doi(ung_dung):
    async def f():
        ma = ma_cua("Bé An")
        hv = hv_cua(ma)
        luot = [{"node_id": "n01", "learner_said": "A table for three"},
                {"node_id": "n01", "learner_said": "A table for two, please"}]
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            s1 = await tool(c, tok, "save_progress", {"lesson": "EN-T", "attempts": luot})
            assert not s1["isError"] and s1["structuredContent"]["trung_lap"] is False
            s2 = await tool(c, tok, "save_progress", {"lesson": "EN-T", "attempts": luot})       # ChatGPT thử lại y nguyên
            assert s2["structuredContent"]["trung_lap"] is True and len(kho.doc_td(hv, "EN-T")["luot"]) == 2
            # nội dung khác thì lưu bình thường
            s3 = await tool(c, tok, "save_progress", {"lesson": "EN-T", "attempts": [luot[1], luot[1]]})
            assert s3["structuredContent"]["trung_lap"] is False and len(kho.doc_td(hv, "EN-T")["luot"]) == 4
            # có khoá thì vẫn theo khoá
            k = {"lesson": "EN-T", "idempotency_key": "khoa-0074", "attempts": luot[:1]}
            assert (await tool(c, tok, "save_progress", k))["structuredContent"]["trung_lap"] is False
            assert (await tool(c, tok, "save_progress", k))["structuredContent"]["trung_lap"] is True
    chay(f())


def test_khoa_tu_sinh_het_o_thoi_gian_thi_luu_lai(monkeypatch):
    import time

    import mcp_hoc
    l = [mcp_hoc.LuotNoi(node_id="n01", learner_said="x")]
    t0 = 1_000_000.0
    monkeypatch.setattr(time, "time", lambda: t0)
    k1 = mcp_hoc.khoa_tu_noi_dung("EN-T", l, None)
    assert k1 == mcp_hoc.khoa_tu_noi_dung("EN-T", l, [])
    monkeypatch.setattr(time, "time", lambda: t0 + 2 * mcp_hoc.KHOA_TU_SINH_GIAY)
    assert mcp_hoc.khoa_tu_noi_dung("EN-T", l, None) != k1
    assert mcp_hoc.khoa_tu_noi_dung("EN-KS", l, None) != mcp_hoc.khoa_tu_noi_dung("EN-T", l, None)


def test_start_lesson_khong_lesson_chon_bai_xuat_ban_moi_nhat_va_bao_bai_khac(ung_dung):
    async def f():
        ma = ma_cua("Bé An")
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await tool(c, tok, "start_lesson")                       # học viên mới, chưa học bài nào
            b = r["structuredContent"]
            assert not r["isError"] and b["san_pham"]["ma"] in {"EN-T", "EN-KS"}
            assert {x["ma"] for x in b["bai_khac"]} == ({"EN-T", "EN-KS"} - {b["san_pham"]["ma"]})
    chay(f())


def test_hoc_thu_start_lesson_khong_lesson_khong_can_list_lessons(ung_dung):
    """Giáo viên học thử (ChatGPT lượt 1 phải gọi start_lesson ×2 + list_lessons): một lần là đủ."""
    from test_soan_mcp import rpc, token_gv
    gv = kho.tao_gv("Cô Lan")
    kho.ghi_sp({"ma": "EN-GV-NHAP", "ten": "Nháp mới nhất", "tac_gia": gv["id"], "giaotrinh": GT2})   # nháp sửa SAU cùng

    async def f():
        async with khach(ung_dung) as c:
            t = (await token_gv(c, gv["ma"]))["access_token"]

            async def sl(**a):
                r = (await rpc(c, t, "tools/call", {"name": "start_lesson", "arguments": a}, duong="/mcp-soan")).json()["result"]
                return r
            r = await sl()
            b = r["structuredContent"]
            assert not r["isError"] and b["san_pham"]["ma"] in {"EN-T", "EN-KS"}        # bài xuất bản trước nháp
            assert "EN-GV-NHAP" in {x["ma"] for x in b["bai_khac"]}
            assert b["mo_buoi"] and b["kieu_mo_buoi"] == "lan_dau"
            # đã học thử bài nào thì học tiếp bài đó, kể cả nháp
            hv = kho.hv_thu_cua_gv(gv)["id"]
            kho.ghi_loat(hv, "EN-GV-NHAP", 10 ** 7 + 1, [{"luc": kho.bay_gio(), "nut": "n01", "nhan": "dung", "nguoi": "x",
                                                         "ban": 10 ** 7 + 1, "cach": "chatgpt", "giong": 1.0}], 1, False)
            assert (await sl())["structuredContent"]["san_pham"]["ma"] == "EN-GV-NHAP"
    chay(f())


# ---------------------------------------------------------------- #79: check_answer không node_id; mẫu khen không từ chuyên môn

def test_mau_khen_va_goi_y_khong_tu_chuyen_mon():
    import loi_day
    cam = ("phát âm", "âm cuối", "ngữ pháp", "chuẩn")
    mau = list(loi_day._KHEN) + [loi_day.goi_y_sai(n, CAT, XH_CO)[k] for n in ("a ken", "a", "the dog", "")
                                 for k in ("goi_y", "moi_noi_lai")]
    mau += [loi_day.khen(CAT, i, XH_CO) for i in range(8)]
    for m in mau:
        assert not any(t in m.lower() for t in cam), m


def test_check_answer_khong_node_id_dung_nut_hien_tai(ung_dung):
    async def f():
        ma = ma_cua("Bé An")
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await tool(c, tok, "check_answer", {"lesson": "EN-T", "answer": "A table for two, please"})
            assert not r["isError"] and r["structuredContent"]["node_id"] == "n01" and r["structuredContent"]["ket_qua"] == "dung"
            s = (await tool(c, tok, "start_lesson", {"lesson": "EN-T"}))["structuredContent"]
            assert s["vi_tri"] == 0 and s["buoi"]["so"] == 1     # #85: con trỏ phiên (đã đúng n01 chưa lưu) vẫn trong buổi 1
            # học tới câu 2 thì nút hiện tại là n02 — cùng chỗ start_lesson báo
            hv = hv_cua(ma)
            ban = s["ban"]
            kho.ghi_loat(hv, "EN-T", ban, [{"luc": kho.bay_gio(), "nut": "n01", "nhan": "dung", "nguoi": "x",
                                             "ban": ban, "cach": "chatgpt", "giong": 1.0}], 1, False)
            s = (await tool(c, tok, "start_lesson", {"lesson": "EN-T"}))["structuredContent"]
            r = await tool(c, tok, "check_answer", {"lesson": "EN-T", "learner_said": "The menu, please"})
            k = r["structuredContent"]
            assert k["node_id"] == "n02" and k["ket_qua"] == "dung"     # câu MỚI kế tiếp, cùng chỗ nut_i đã lưu báo
            ts = {t["name"]: t for t in (await goi(c, tok, "tools/list")).json()["result"]["tools"]}
            assert "node_id" not in ts["check_answer"]["inputSchema"].get("required", [])
    chay(f())


def test_check_answer_khong_node_id_hoc_thu(ung_dung):
    from test_soan_mcp import rpc, token_gv
    gv = kho.tao_gv("Cô Lan")
    kho.ghi_sp({"ma": "EN-GV-NHAP", "ten": "Nháp", "tac_gia": gv["id"], "giaotrinh": GT2})

    async def f():
        async with khach(ung_dung) as c:
            t = (await token_gv(c, gv["ma"]))["access_token"]

            async def goi_tool(ten, **a):
                return (await rpc(c, t, "tools/call", {"name": ten, "arguments": a}, duong="/mcp-soan")).json()["result"]
            s = (await goi_tool("start_lesson", lesson="EN-GV-NHAP"))["structuredContent"]
            r = await goi_tool("check_answer", lesson="EN-GV-NHAP", answer="A table for two, please")
            assert s["nut"][0]["id"] == "chao"
            assert not r["isError"] and r["structuredContent"]["node_id"] == "n01"
            assert r["structuredContent"]["ket_qua"] == "dung"
    chay(f())


# ---------------------------------------------------------------- lưu định kỳ (#83)

GT5 = {"ten": "Năm câu", "ket": "Xong!", "nut": [
    {"id": f"m{i}", "tinh_huong": "x", "bot": f"Nói: Word number {w}.", "muc_tieu": f"Word number {w}."}
    for i, w in enumerate(["one", "two", "three", "four", "five"], 1)]}
_CAU = ["Word number one", "Word number two", "Word number three", "Word number four", "Word number five"]


def test_check_answer_bao_luu_ngay_moi_3_cau_va_cuoi_buoi(ung_dung):
    kho.ghi_sp({"ma": "EN-5", "ten": "Năm câu", "giaotrinh": GT5})
    kho.xuat_ban("EN-5")

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Bé Na")))[0]["access_token"]

            async def ca(i):
                r = await tool(c, tok, "check_answer", {"lesson": "EN-5", "node_id": f"m{i + 1}", "learner_said": _CAU[i]})
                assert not r["isError"] and r["structuredContent"]["ket_qua"] == "dung"
                return r
            await tool(c, tok, "start_lesson", {"lesson": "EN-5"})
            r1, r2 = await ca(0), await ca(1)
            assert not r1["structuredContent"]["luu_ngay"] and not r2["structuredContent"]["luu_ngay"]
            assert "save_progress" not in r2["content"][0]["text"]
            r3 = await ca(2)                       # 3 câu mới đạt chưa lưu ⇒ lưu ngay, câu 1 đến câu 3
            assert r3["structuredContent"]["luu_ngay"] is True
            assert "từ câu 1 đến câu 3" in r3["content"][0]["text"] and "save_progress" in r3["content"][0]["text"]
            sai = await tool(c, tok, "check_answer", {"lesson": "EN-5", "node_id": "m4", "learner_said": "banana"})
            assert sai["structuredContent"]["ket_qua"] == "sai" and not sai["structuredContent"]["luu_ngay"]
            luot = [{"node_id": f"m{i + 1}", "learner_said": _CAU[i]} for i in range(3)]
            s = (await tool(c, tok, "save_progress", {"lesson": "EN-5", "attempts": luot}))["structuredContent"]
            assert s["da_luu"] and s["vi_tri_tiep"] == 3
            # câu MỚI cuối của BUỔI 1 (m4; câu 5 thuộc buổi 2) ⇒ báo lưu, nhưng dặn làm tiếp S7/S8 rồi mới lưu
            r4 = await ca(3)
            assert r4["structuredContent"]["luu_ngay"] is True and not r4["structuredContent"]["het_bai"]
            assert "S7/S8" in r4["content"][0]["text"] and "từ câu 4 đến câu 4" in r4["content"][0]["text"]
            assert r4["structuredContent"]["node_id_ke"] == "m4~mo"
            ts = (await tool(c, tok, "start_lesson", {"lesson": "EN-5"}))["structuredContent"]
            assert "luu_ngay" in ts["cach_day"]
            assert "KỂ CẢ lượt sai" in ts["cach_day"] and "KỂ CẢ lượt sai" in r3["content"][0]["text"]  # #87
            mo_ta = {t["name"]: t for t in (await goi(c, tok, "tools/list")).json()["result"]["tools"]}
            assert "INCLUDING wrong ones" in mo_ta["save_progress"]["description"]
            assert "wrong ones" in mo_ta["save_progress"]["inputSchema"]["properties"]["attempts"]["description"]
            assert "wrong ones" in mo_ta["check_answer"]["outputSchema"]["properties"]["luu_ngay"]["description"]
    chay(f())


def test_check_answer_luu_ngay_hoc_thu(ung_dung):
    from test_soan_mcp import rpc, token_gv
    gv = kho.tao_gv("Cô Lan")
    kho.ghi_sp({"ma": "EN-GV-5", "ten": "Nháp", "tac_gia": gv["id"], "giaotrinh": GT5})

    async def f():
        async with khach(ung_dung) as c:
            t = (await token_gv(c, gv["ma"]))["access_token"]

            async def goi_tool(ten, **a):
                return (await rpc(c, t, "tools/call", {"name": ten, "arguments": a}, duong="/mcp-soan")).json()["result"]
            await goi_tool("start_lesson", lesson="EN-GV-5")
            kq = [(await goi_tool("check_answer", lesson="EN-GV-5", node_id=f"m{i + 1}", learner_said=_CAU[i]))["structuredContent"]["luu_ngay"]
                  for i in range(3)]
            assert kq == [False, False, True]
    chay(f())


# ---------------------------------------------------------------- #85: không node_id, không save → vẫn chấm đúng nút (con trỏ phiên)

def _chuoi_khong_node_id(goi_tool, ma_bai):
    """3 câu đúng liên tiếp KHÔNG node_id, KHÔNG save; trả về các kết quả."""
    return [goi_tool("check_answer", lesson=ma_bai, learner_said=_CAU[i]) for i in range(3)]


def test_khong_node_id_khong_save_cham_dung_nut_lan_luot(ung_dung):
    kho.ghi_sp({"ma": "EN-5", "ten": "Năm câu", "giaotrinh": GT5})
    kho.xuat_ban("EN-5")

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Bé Na")))[0]["access_token"]

            async def ca(**a):
                r = await tool(c, tok, "check_answer", {"lesson": "EN-5", **a})
                assert not r["isError"]
                return r
            s = await tool(c, tok, "start_lesson", {"lesson": "EN-5"})
            assert "node_id=chao" in s["content"][0]["text"]          # nút đầu của buổi là S1
            r1 = await ca(learner_said=_CAU[0])
            r2 = await ca(learner_said=_CAU[1])
            sai = await ca(learner_said="banana")          # sai: không nhích, lượt sau vẫn node m3
            assert sai["structuredContent"]["node_id"] == "m3" and sai["structuredContent"]["ket_qua"] == "sai"
            assert sai["structuredContent"]["node_id_ke"] == "m3" and "node_id=m3" in sai["content"][0]["text"]
            r3 = await ca(learner_said=_CAU[2])
            ids = [r["structuredContent"]["node_id"] for r in (r1, r2, r3)]
            assert ids == ["m1", "m2", "m3"] and all(r["structuredContent"]["ket_qua"] == "dung" for r in (r1, r2, r3))
            assert [r["structuredContent"]["node_id_ke"] for r in (r1, r2, r3)] == ["m2", "m3", "m4"]
            assert "node_id=m2" in r1["content"][0]["text"]
            assert [r["structuredContent"]["luu_ngay"] for r in (r1, r2, r3)] == [False, False, True]
            assert "từ câu 1 đến câu 3" in r3["content"][0]["text"]
            hv = hv_cua(ma_cua("Bé Na"))
            assert kho.doc_td(hv, "EN-5")["nut_i"] == 0        # chưa lưu gì
            # start_lesson giữa chừng: vẫn buổi 1 (câu đạt chưa lưu không đẩy sang buổi sau)
            s = (await tool(c, tok, "start_lesson", {"lesson": "EN-5"}))
            assert s["structuredContent"]["buoi"]["so"] == 1
            luot = [{"node_id": f"m{i + 1}", "learner_said": _CAU[i]} for i in range(3)]
            sv = (await tool(c, tok, "save_progress", {"lesson": "EN-5", "attempts": luot}))["structuredContent"]
            assert sv["da_luu"] and sv["vi_tri_tiep"] == 3
            r4 = await ca(learner_said=_CAU[3])            # sau khi lưu vẫn đúng nút (câu mới cuối của buổi)
            assert r4["structuredContent"]["node_id"] == "m4" and r4["structuredContent"]["luu_ngay"]
            # đã qua hết câu mới: bỏ node_id thì nút ngay sau câu mới cuối (S6)
            r = await ca(learner_said="Word number four")
            assert r["structuredContent"]["node_id"] == "m4~mo"
            for nid, noi in [("m1~kiem", "Word number one"), ("m4~kiem", "Word number four")]:
                r = await ca(node_id=nid, learner_said=noi)
                assert r["structuredContent"]["ket_qua"] == "dung" and not r["structuredContent"]["luu_ngay"]
            r = await ca(node_id="tong-ket", learner_said="See you next time!")      # S8: hết buổi 1
            assert r["structuredContent"]["het_bai"] and r["structuredContent"]["luu_ngay"] and not r["structuredContent"]["het_khoa"]
            assert r["structuredContent"]["node_id_ke"] == "" and "HẾT BUỔI 1/2" in r["content"][0]["text"]
            sv = (await tool(c, tok, "save_progress", {"lesson": "EN-5", "attempts": [
                {"node_id": "m4", "learner_said": _CAU[3]}, {"node_id": "m4~kiem", "learner_said": "Word number four"},
                {"node_id": "tong-ket", "learner_said": "See you next time!"}]}))["structuredContent"]
            assert sv["vi_tri_tiep"] == 4 and sv["xong"] is False and sv["so_luot_moi"] == 2    # tổng hợp bị bỏ
            s = (await tool(c, tok, "start_lesson", {"lesson": "EN-5"}))["structuredContent"]    # buổi 2/2
            assert s["buoi"] == {"so": 2, "tong": 2, "tu": 4, "den": 5, "het_khoa": True}
            assert [x["id"] for x in s["nut"]] == ["chao", "m4~goi_nho", "tu-moi", "m5", "m5~mo", "m5~kiem", "tong-ket"]
            r5 = await ca(learner_said=_CAU[4])            # bỏ node_id: câu mới kế tiếp
            assert r5["structuredContent"]["node_id"] == "m5" and r5["structuredContent"]["node_id_ke"] == "m5~mo"
            assert r5["structuredContent"]["luu_ngay"] and "S7/S8" in r5["content"][0]["text"]
            sv = (await tool(c, tok, "save_progress", {"lesson": "EN-5", "attempts": [
                {"node_id": "m5", "learner_said": _CAU[4]}]}))["structuredContent"]
            assert sv["xong"]
            r = await ca(learner_said=_CAU[0])             # bài đã xong → học lại từ đầu, con trỏ cũ không dính
            assert r["structuredContent"]["node_id"] == "m1"
    chay(f())


def test_con_tro_het_han_va_khac_ban(ung_dung):
    import time
    hv = "hv-ct"
    kho.ghi_con_tro(hv, "EN-5", 1, 3)
    assert kho.doc_con_tro(hv, "EN-5", 1) == 3 and kho.doc_con_tro(hv, "EN-5", 2) == 0
    kho._ghi_json(kho._p_con_tro(hv, "EN-5"), {"i": 3, "ban": 1,
                  "luc": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - 13 * 3600))})
    assert kho.doc_con_tro(hv, "EN-5", 1) == 0


def test_khong_node_id_khong_save_hoc_thu(ung_dung):
    from test_soan_mcp import rpc, token_gv
    gv = kho.tao_gv("Cô Lan")
    kho.ghi_sp({"ma": "EN-GV-5", "ten": "Nháp", "tac_gia": gv["id"], "giaotrinh": GT5})

    async def f():
        async with khach(ung_dung) as c:
            t = (await token_gv(c, gv["ma"]))["access_token"]

            async def goi_tool(ten, **a):
                return (await rpc(c, t, "tools/call", {"name": ten, "arguments": a}, duong="/mcp-soan")).json()["result"]
            await goi_tool("start_lesson", lesson="EN-GV-5")
            rs = [(await goi_tool("check_answer", lesson="EN-GV-5", answer=_CAU[i])) for i in range(3)]
            sc = [r["structuredContent"] for r in rs]
            assert [x["node_id"] for x in sc] == ["m1", "m2", "m3"] and [x["luu_ngay"] for x in sc] == [False, False, True]
            assert [x["node_id_ke"] for x in sc] == ["m2", "m3", "m4"]
            assert "từ câu 1 đến câu 3" in rs[2]["content"][0]["text"]
            sv = (await goi_tool("save_progress", lesson="EN-GV-5", attempts=[
                {"node_id": f"m{i + 1}", "learner_said": _CAU[i]} for i in range(3)]))["structuredContent"]
            assert sv["vi_tri_tiep"] == 3
            r = (await goi_tool("check_answer", lesson="EN-GV-5", answer=_CAU[3]))["structuredContent"]
            assert r["node_id"] == "m4" and r["luu_ngay"]        # câu mới cuối của buổi 1
    chay(f())


# ---------------------------------------------------------------- #94: viết hoa xưng hô + gợi ý hiện nguyên văn

def test_khen_khong_viet_hoa_xung_ho_giua_cau():
    import loi_day
    for xh in (XH_CO, {"bot": "mình", "hoc_vien": "bạn"}):
        for i in range(len(loi_day._KHEN)):
            k = loi_day.khen(CAT, i, xh)
            assert not re.search(r"(?<=[^.!?\s])\s+(Con|Bạn|Cô|Mình)\b", k), k    # giữa câu: không hoa
            assert not re.search(r",\s*[A-ZÀ-Ỹ]", k), k
    assert loi_day.khen(CAT, 1, XH_CO) == "Hay quá, con nói cả câu luôn!"
    assert loi_day.khen(CAT, 0, XH_CO).startswith("Con ")


def test_goi_y_sai_hien_nguyen_van_muc_tieu():
    import loi_day
    fine = {"id": "n1", "muc_tieu": "I'm fine.", "chap_nhan": ["I am fine."], "loi_thuong_gap": []}
    g = loi_day.goi_y_sai("phai", fine, XH_CO)["goi_y"]
    assert "«I'm fine»" in g and "i am fine" not in g and "I am fine" not in g, g
    six = {"id": "n2", "muc_tieu": "Six.", "loi_thuong_gap": []}
    g = loi_day.goi_y_sai("sick", six, XH_CO)["goi_y"]
    assert "«Six»" in g and "«six»" not in g, g
    g = loi_day.goi_y_sai("i am fin", fine, XH_CO)["goi_y"]
    assert "«fine»" in g and "«I'm" not in g, g


# ---------------------------------------------------------------- con trỏ phiên bị xoá ở mọi đường đặt lại (#114)

def test_start_preview_reset_xoa_con_tro_phien(ung_dung):
    """Chuỗi trên production: check_answer đẩy con trỏ → start_preview(reset) → start_lesson/check_answer về n01."""
    from test_soan_mcp import rpc, token_gv
    gv = kho.tao_gv("Cô Lan")
    kho.ghi_sp({"ma": "EN-GV-NHAP", "ten": "Nháp", "tac_gia": gv["id"], "giaotrinh": GT2})

    async def f():
        async with khach(ung_dung) as c:
            t = (await token_gv(c, gv["ma"]))["access_token"]

            async def goi_tool(ten, **a):
                return (await rpc(c, t, "tools/call", {"name": ten, "arguments": a}, duong="/mcp-soan")).json()["result"]
            await goi_tool("start_lesson", lesson="EN-GV-NHAP")
            r = await goi_tool("check_answer", lesson="EN-GV-NHAP", answer="A table for two, please")
            assert r["structuredContent"]["ket_qua"] == "dung"
            r = await goi_tool("check_answer", lesson="EN-GV-NHAP", answer="x")
            assert r["structuredContent"]["node_id"] == "n02"    # con trỏ đang sống: câu mới kế tiếp
            assert not (await goi_tool("start_preview", course="EN-GV-NHAP"))["isError"]
            r = await goi_tool("check_answer", lesson="EN-GV-NHAP", answer="A table for two, please")
            assert r["structuredContent"]["node_id"] == "n01"    # đặt lại: về câu đầu
            # reset=false thì giữ nguyên chỗ học
            assert not (await goi_tool("start_preview", course="EN-GV-NHAP", reset=False))["isError"]
            r = await goi_tool("check_answer", lesson="EN-GV-NHAP", answer="x")
            assert r["structuredContent"]["node_id"] == "n02"
    chay(f())


def test_xoa_con_tro_va_xoa_sp_don_con_tro(ung_dung):
    ban = kho.doc_sp("EN-T")["ban"]
    kho.ghi_con_tro("hv1", "EN-T", ban, 1)
    kho.ghi_con_tro("hv2", "EN-T", ban, 1)
    kho.ghi_con_tro("hv1", "EN-KS", 1, 1)
    assert kho.xoa_con_tro("hv1", "EN-T") and kho.doc_con_tro("hv1", "EN-T", ban) == 0
    assert kho.doc_con_tro("hv2", "EN-T", ban) == 1
    kho.xoa_sp("EN-T")                                           # xoá khoá: con trỏ của mọi học viên đi theo
    assert kho.doc_con_tro("hv2", "EN-T", ban) == 0
    assert kho.doc_con_tro("hv1", "EN-KS", 1) == 1               # khoá khác còn nguyên


def test_con_tro_khac_ban_khong_tinh(ung_dung):
    kho.ghi_con_tro("hv1", "EN-T", 1, 1)
    assert kho.doc_con_tro("hv1", "EN-T", 1) == 1 and kho.doc_con_tro("hv1", "EN-T", 2) == 0


def test_gioi_thieu_landing(ung_dung):
    """Landing page /gioi-thieu: 200, dùng tokens.css, chỉ gọi Google Fonts ngoài trang."""
    import re
    from starlette.testclient import TestClient
    with TestClient(ung_dung) as tc:
        r = tc.get("/gioi-thieu")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert "AiiRob" in r.text and "/tokens.css" in r.text and 'id="bat-dau"' in r.text
    assert "history.replaceState" in r.text               # link cũ /#ma=…: bỏ mã khỏi thanh địa chỉ
    with TestClient(ung_dung) as tc:
        assert tc.get("/").text == r.text
        hoc = tc.get("/hoc", follow_redirects=False)
        assert tc.get("/v/ABCD1234", follow_redirects=False).status_code == 302
    assert hoc.status_code == 302 and "WebSocket" not in hoc.text
    ngoai = set(re.findall(r'(?:src|href)="(https?://[^/"]+)', r.text))
    assert ngoai <= {"https://fonts.googleapis.com", "https://fonts.gstatic.com"}, ngoai


def test_landing_anh_video(ung_dung):
    """Mọi ảnh/video landing trỏ tới /lp/… đều có tệp thật; route /lp chặn tên lạ và đuôi lạ."""
    import re
    from pathlib import Path
    from starlette.testclient import TestClient
    goc = Path(__file__).parent
    html = (goc / "gioi_thieu.html").read_text()
    tep = set(re.findall(r'(?:src|poster|content)="(?:https://aiirob\.aiilab\.vn)?/lp/([^"]+)"', html))
    assert tep, "landing không còn ảnh nào"
    with TestClient(ung_dung) as tc:
        for t in sorted(tep):
            r = tc.get("/lp/" + t)
            assert r.status_code == 200, t
            assert r.headers["content-type"].split(";")[0] in {"image/webp", "image/jpeg", "image/png", "video/mp4", "image/svg+xml"}, t
        assert tc.get("/lp/khong-co.webp").status_code == 404
        assert tc.get("/lp/..%2Fserver.py").status_code == 404
        assert tc.get("/lp/server.py").status_code == 404
    # video đầu trang ~1 phút (#141) nặng 3,7 MB; ảnh vẫn nhỏ hơn nhiều
    lon = [t for t in tep if (goc / "lp" / t).stat().st_size > 5_000_000]
    assert not lon, f"tệp quá nặng cho landing: {lon}"


def test_goi_y_sai_giu_chu_co_dau_cua_hoc_vien():
    """#237: câu học viên có dấu tiếng Việt không bị cắt thành «h c kh c c kh ng»."""
    import loi_day
    nut = {"id": "b1", "muc_tieu": "I work for a logistics company.", "chap_nhan": []}
    g = loi_day.goi_y_sai("học khác được không", nut, XH_CO)["goi_y"]
    assert g == "Con nói chưa giống câu mẫu «I work for a logistics company» — nghe rồi nói theo nhé."
    assert "học" not in g                                   # không nhắc lại câu tự do của học viên (an toàn thông tin)
    fine = {"muc_tieu": "I'm fine, thanks."}
    assert "«thank»" in loi_day.goi_y_sai("I am fine,thank", fine, XH_CO)["goi_y"]      # dính dấu phẩy: chỉ đúng từ sai
    assert "«I am very very»" in loi_day.goi_y_sai("I am very very fine thanks", fine, XH_CO)["goi_y"]
    import unicodedata
    assert "«I là»" in loi_day.goi_y_sai(unicodedata.normalize("NFD", "I là fine thanks"), fine, XH_CO)["goi_y"]
    # có từ trùng → vẫn chỉ đúng chữ sai, chữ học viên giữ nguyên văn (dấu, hoa thường)
    g = loi_day.goi_y_sai("I work for a logistics côngty", nut, XH_CO)["goi_y"]
    assert "«côngty»" in g and "«company»" in g
    g = loi_day.goi_y_sai("Ich arbeite für eine Firma", {"muc_tieu": "Ich arbeite für eine Spedition."}, XH_CO)["goi_y"]
    assert g.startswith("Con nói «Firma», câu đúng là «Spedition»")


def test_cham_cjk_khong_khop_giua_chu():
    """#237: chuan giữ chữ Nhật — câu mẫu ngắn không được coi là đúng khi chỉ là một phần của từ khác."""
    import mcp_hoc
    assert mcp_hoc.cham("はいしゃです", {"muc_tieu": "はい"})["ket_qua"] == "sai"
    assert mcp_hoc.cham("はい。", {"muc_tieu": "はい"})["ket_qua"] == "dung"
    assert mcp_hoc.cham("こんにちは", {"muc_tieu": "こんにちは。"})["ket_qua"] == "dung"
    assert mcp_hoc.cham("oh a cat please", {"muc_tieu": "A cat."})["ket_qua"] == "dung"
    assert mcp_hoc.cham("Well, ‘I’m fine’ thank you", {"muc_tieu": "I'm fine"})["ket_qua"] == "dung"
    assert mcp_hoc.cham("ありがとうございます", {"muc_tieu": "ありがとう"})["ket_qua"] == "dung"
    assert mcp_hoc.cham("สวัสดีครับ", {"muc_tieu": "สวัสดี"})["ket_qua"] == "dung"
    assert mcp_hoc.cham("３時です", {"muc_tieu": "3時です"})["ket_qua"] == "dung"        # chữ số toàn khổ (NFKC)
    import loi_day
    assert "nhớ tiếng" not in loi_day.goi_y_sai("Je suis cafe", {"muc_tieu": "Je suis café"}, XH_CO)["goi_y"]


def test_goi_y_sai_an_chu_so_cua_hoc_vien():
    import loi_day
    g = loi_day.goi_y_sai("I live at 12 Le Loi street", {"muc_tieu": "I live in Hanoi."}, XH_CO)["goi_y"]
    assert "12" not in g and "…" in g
