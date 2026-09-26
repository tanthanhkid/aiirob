"""Test cho plugin ChatGPT: đi trọn luồng OAuth như ChatGPT đi, rồi gọi MCP bằng token nhận
được. Chạy từ gốc repo: `.venv/bin/python -m pytest -q chatgpt/`."""
import asyncio
import base64
import hashlib
import json
import os
import pathlib
import secrets
import sys
import urllib.parse

import pytest

DAY = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(DAY))
sys.path.insert(1, str(DAY.parent))

GOC = "https://hoc.example.test"
RU = "https://chatgpt.com/connector_platform_oauth_redirect"
BAI = {"xuat_luc": "x", "san_pham": [{
    "ma": "EN-T", "ten": "Bài thử", "ban_moi": 2, "master_prompt": "[Phạm vi]\nNhà hàng.",
    "ban": {
        "1": {"ten": "Bản cũ", "ket": "Hết.", "nut": [
            {"id": "n01", "bot": "Nói: Hello.", "muc_tieu": "Hello.", "chap_nhan": []},
        ]},
        "2": {"ten": "Bản mới", "ket": "Chúc mừng!", "nut": [
            {"id": "n01", "bot": "Nói: A table for two, please.", "muc_tieu": "A table for two, please.",
             "chap_nhan": ["Table for two, please."], "loi_thuong_gap": ["Quên please."]},
            {"id": "n02", "bot": "Nói: The menu, please.", "muc_tieu": "The menu, please.", "chap_nhan": []},
        ]},
    }}]}


@pytest.fixture(autouse=True)
def moi_truong(tmp_path, monkeypatch):
    p = tmp_path / "sp.json"
    p.write_text(json.dumps(BAI, ensure_ascii=False))
    monkeypatch.setenv("BASE_URL", GOC)
    monkeypatch.setenv("BI_MAT", "b" * 40)
    monkeypatch.setenv("MA_TRUY_CAP", "MA-DUNG,MA-HAI")
    monkeypatch.setenv("CHATGPT_DU_LIEU", str(p))
    monkeypatch.setenv("CHATGPT_LUU", str(tmp_path / "luu"))
    for k in ("KV_REST_API_URL", "UPSTASH_REDIS_REST_URL", "VERCEL", "CHO_LOCALHOST"):
        monkeypatch.delenv(k, raising=False)
    import luu
    luu._LUU.clear()
    yield


def chay(coro):
    return asyncio.run(coro)


def khach():
    import httpx
    import app
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app.app), base_url=GOC)


def pkce():
    v = secrets.token_urlsafe(40)
    return v, base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()


async def dang_ky(c, ru=RU):
    r = await c.post("/register", json={"redirect_uris": [ru], "client_name": "ChatGPT",
                                        "token_endpoint_auth_method": "none"})
    return r


async def lay_token(c, ten="Bé An", sp="EN-T", ma="MA-DUNG"):
    cid = (await dang_ky(c)).json()["client_id"]
    ver, chal = pkce()
    q = {"response_type": "code", "client_id": cid, "redirect_uri": RU, "state": "st-1",
         "code_challenge": chal, "code_challenge_method": "S256", "resource": GOC + "/mcp", "scope": "hoc"}
    r = await c.get("/authorize", params=q)
    assert r.status_code == 200 and "Bài thử" in r.text
    form = {**q, "ten": ten, "ma": ma, "san_pham": sp}
    r = await c.post("/authorize", data=form)
    assert r.status_code == 302, r.text
    tham = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))
    assert tham["iss"] == GOC and tham["state"] == "st-1"
    r = await c.post("/token", data={"grant_type": "authorization_code", "code": tham["code"], "client_id": cid,
                                     "redirect_uri": RU, "code_verifier": ver, "resource": GOC + "/mcp"})
    assert r.status_code == 200, r.text
    return r.json(), cid, tham["code"], ver


async def goi(c, tok, method, params=None, id_=1):
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/json, text/event-stream",
         "Content-Type": "application/json"}
    if method != "initialize":
        h["MCP-Protocol-Version"] = "2025-06-18"
    r = await c.post("/mcp", headers=h, json={"jsonrpc": "2.0", "id": id_, "method": method, "params": params or {}})
    return r


async def tool(c, tok, ten, args=None):
    r = await goi(c, tok, "tools/call", {"name": ten, "arguments": args or {}})
    assert r.status_code == 200, r.text
    return r.json()["result"]


# ---------------------------------------------------------------- đồng bộ với bản web

def test_cham_va_an_toan_trung_ban_goc():
    """cham.chuan / cong_cu.an_toan là BẢN CHÉP; lệch là chấm khác trang web, khoá tiến độ khác."""
    import cham
    import cong_cu
    import engine
    import kho
    for s in ["A table for two, please!", "It’s  OK?", "", "Can I have — the bill"]:
        assert cham.chuan(s) == engine.chuan(s)
    for s in ["Bé An", "Bê Ăn", "an", "", "  x y  ", "a" * 60]:
        assert cong_cu.an_toan(s) == kho.an_toan(s)


def test_cham():
    import cham
    nut = BAI["san_pham"][0]["ban"]["2"]["nut"][0]
    assert cham.cham("a table for two please", nut)["ket_qua"] == "dung"
    assert cham.cham("Um, table for two, please.", nut)["ket_qua"] == "dung"          # chứa câu chấp nhận
    g = cham.cham("A table for three, please.", nut)
    assert g["ket_qua"] == "sai" and g["gan_dung"]                                   # khác từ khoá là sai
    assert cham.cham("hello", nut) == {"ket_qua": "sai", "diem": cham.cham("hello", nut)["diem"], "gan_dung": False}


# ---------------------------------------------------------------- metadata + 401

def test_metadata_va_401():
    async def f():
        async with khach() as c:
            prm = (await c.get("/.well-known/oauth-protected-resource")).json()
            assert prm["resource"] == GOC + "/mcp" and prm["authorization_servers"] == [GOC]
            m = (await c.get("/.well-known/oauth-authorization-server")).json()
            assert m["issuer"] == GOC and "S256" in m["code_challenge_methods_supported"]
            assert m["authorization_response_iss_parameter_supported"] is True
            r = await goi(c, "", "initialize")
            assert r.status_code == 401
            assert 'resource_metadata="https://hoc.example.test/.well-known/oauth-protected-resource"' \
                in r.headers["www-authenticate"]
            r = await goi(c, "rac", "tools/list")
            assert r.status_code == 401 and 'error="invalid_token"' in r.headers["www-authenticate"]
    chay(f())


# ---------------------------------------------------------------- OAuth

def test_redirect_la_bi_tu_choi():
    async def f():
        async with khach() as c:
            assert (await dang_ky(c, "https://evil.example/cb")).status_code == 400
            assert (await dang_ky(c, "http://localhost:6274/oauth/callback")).status_code == 400
            cid = (await dang_ky(c)).json()["client_id"]
            _, chal = pkce()
            # redirect_uri khác lúc đăng ký: phải hiện trang lỗi, KHÔNG redirect đi đâu cả
            r = await c.get("/authorize", params={"response_type": "code", "client_id": cid,
                                                  "redirect_uri": "https://chatgpt.com/khac", "code_challenge": chal,
                                                  "code_challenge_method": "S256"})
            assert r.status_code == 400 and "location" not in r.headers
    chay(f())


def test_loi_sau_redirect_van_co_iss():
    async def f():
        async with khach() as c:
            cid = (await dang_ky(c)).json()["client_id"]
            r = await c.get("/authorize", params={"response_type": "code", "client_id": cid, "redirect_uri": RU,
                                                  "state": "s", "code_challenge_method": "plain", "code_challenge": "x"})
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))
            assert q["error"] == "invalid_request" and q["iss"] == GOC and q["state"] == "s"
            r = await c.get("/authorize", params={"response_type": "code", "client_id": cid, "redirect_uri": RU,
                                                  "code_challenge_method": "S256", "code_challenge": "x",
                                                  "resource": "https://khac.example/mcp"})
            assert "error=invalid_target" in r.headers["location"]
    chay(f())


def test_ma_sai_va_khoa_tam():
    async def f():
        async with khach() as c:
            cid = (await dang_ky(c)).json()["client_id"]
            _, chal = pkce()
            q = {"response_type": "code", "client_id": cid, "redirect_uri": RU, "code_challenge": chal,
                 "code_challenge_method": "S256"}
            for _ in range(5):
                r = await c.post("/authorize", data={**q, "ten": "Dò", "ma": "sai", "san_pham": "EN-T"})
                assert r.status_code == 400 and "Chưa vào được" in r.text
            r = await c.post("/authorize", data={**q, "ten": "Dò", "ma": "MA-DUNG", "san_pham": "EN-T"})
            assert r.status_code == 429          # đúng mã cũng bị chặn khi đang khoá
            r = await c.post("/authorize", data={**q, "ten": "Khác", "ma": "MA-HAI", "san_pham": "EN-T"})
            assert r.status_code == 429          # cùng IP
    chay(f())


def test_token_pkce_dung_lai_refresh():
    async def f():
        async with khach() as c:
            tok, cid, code, ver = await lay_token(c)
            # đổi lại cùng mã: bị từ chối
            r = await c.post("/token", data={"grant_type": "authorization_code", "code": code, "client_id": cid,
                                             "redirect_uri": RU, "code_verifier": ver})
            assert r.status_code == 400 and r.json()["error"] == "invalid_grant"
            # PKCE sai
            t2, cid2, _, _ = await lay_token(c, ten="Người 2")
            r = await c.post("/token", data={"grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
                                             "client_id": cid2})
            assert r.status_code == 400          # refresh của client khác
            r = await c.post("/token", data={"grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
                                             "client_id": cid})
            assert r.status_code == 200 and r.json()["access_token"]
            # refresh token không dùng làm access token được
            assert (await goi(c, tok["refresh_token"], "tools/list")).status_code == 401
    chay(f())


def test_pkce_sai():
    async def f():
        async with khach() as c:
            cid = (await dang_ky(c)).json()["client_id"]
            _, chal = pkce()
            q = {"response_type": "code", "client_id": cid, "redirect_uri": RU, "code_challenge": chal,
                 "code_challenge_method": "S256"}
            r = await c.post("/authorize", data={**q, "ten": "An", "ma": "MA-DUNG", "san_pham": "EN-T"})
            code = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))["code"]
            r = await c.post("/token", data={"grant_type": "authorization_code", "code": code, "client_id": cid,
                                             "redirect_uri": RU, "code_verifier": "khac-han-" * 6})
            assert r.status_code == 400 and "PKCE" in r.json()["error_description"]
    chay(f())


def test_token_sai_aud_bi_tu_choi():
    import oauth
    tok = oauth.ky({"hv": "An", "sp": "EN-T", "cid": "x"}, "access", 60, aud="https://khac.example/mcp")
    assert oauth.xac_thuc_bearer("Bearer " + tok) is None
    tok = oauth.ky({"hv": "An", "sp": "EN-T", "cid": "x"}, "access", 60, aud=GOC + "/mcp")
    assert oauth.xac_thuc_bearer("Bearer " + tok)["hv"] == "An"


# ---------------------------------------------------------------- MCP

def test_buoi_hoc_tron_ven():
    async def f():
        async with khach() as c:
            tok = (await lay_token(c))[0]["access_token"]
            r = await goi(c, tok, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                                 "clientInfo": {"name": "t", "version": "1"}})
            assert r.status_code == 200 and "start_lesson" in r.json()["result"]["instructions"]
            ten = [t["name"] for t in (await goi(c, tok, "tools/list")).json()["result"]["tools"]]
            assert ten == ["get_profile", "start_lesson", "check_answer", "save_progress"]

            p = (await tool(c, tok, "get_profile"))["structuredContent"]
            assert p["id"].startswith("hv_") and p["name"] == "Bé An" and "Bài thử" in p["nickname"]

            b = (await tool(c, tok, "start_lesson"))["structuredContent"]
            assert b["ban"] == 2 and b["vi_tri"] == 0 and len(b["nut"]) == 2
            assert "Nhà hàng" in b["master_prompt"] and "check_answer" in b["cach_day"]

            k = (await tool(c, tok, "check_answer", {"node_id": "n01", "learner_said": "A table for three"}))
            assert k["structuredContent"]["ket_qua"] == "sai" and k["structuredContent"]["loi_thuong_gap"]
            k = (await tool(c, tok, "check_answer", {"node_id": "n01", "learner_said": "A table for two, please"}))
            assert k["structuredContent"]["ket_qua"] == "dung" and k["structuredContent"]["nut_ke"]["id"] == "n02"
            e = await tool(c, tok, "check_answer", {"node_id": "n99", "learner_said": "x"})
            assert e["isError"] is True

            luot = [{"node_id": "n01", "learner_said": "A table for three"},
                    {"node_id": "n01", "learner_said": "A table for two, please"}]
            s = (await tool(c, tok, "save_progress", {"idempotency_key": "khoa-0001", "attempts": luot}))
            assert s["structuredContent"]["da_dat"] == ["n01"] and s["structuredContent"]["vi_tri_tiep"] == 1
            s = (await tool(c, tok, "save_progress", {"idempotency_key": "khoa-0001", "attempts": luot}))
            assert s["structuredContent"]["trung_lap"] is True and s["structuredContent"]["so_luot_moi"] == 0

            # mở lại: học tiếp từ câu 2
            b = (await tool(c, tok, "start_lesson"))["structuredContent"]
            assert b["vi_tri"] == 1 and b["da_dat"] == ["n01"]

            # model khai "đúng" cho câu sai: server chấm lại, không tin
            s = (await tool(c, tok, "save_progress", {"idempotency_key": "khoa-0002",
                                                      "attempts": [{"node_id": "n02", "learner_said": "menu"}]}))
            assert s["structuredContent"]["xong"] is False
            s = (await tool(c, tok, "save_progress", {"idempotency_key": "khoa-0003",
                                                      "attempts": [{"node_id": "n02", "learner_said": "The menu, please"}]}))
            assert s["structuredContent"]["xong"] is True
            b = (await tool(c, tok, "start_lesson"))["structuredContent"]
            assert b["da_xong_truoc_do"] is True and b["vi_tri"] == 0
    chay(f())


def test_tien_do_theo_nguoi_theo_token():
    async def f():
        async with khach() as c:
            a = (await lay_token(c, ten="An"))[0]["access_token"]
            b = (await lay_token(c, ten="Bình"))[0]["access_token"]
            await tool(c, a, "save_progress", {"idempotency_key": "k-an-0001",
                                               "attempts": [{"node_id": "n01", "learner_said": "A table for two, please"}]})
            assert (await tool(c, b, "start_lesson"))["structuredContent"]["vi_tri"] == 0
            assert (await tool(c, a, "start_lesson"))["structuredContent"]["vi_tri"] == 1
    chay(f())


def test_ghim_ban_cu_khi_dang_hoc_do():
    async def f():
        import luu
        await luu.luu().ghi("td:An:EN-T", {"ban": 1, "xong": False, "da_dat": [], "luot": [], "khoa": []})
        async with khach() as c:
            tok = (await lay_token(c, ten="An"))[0]["access_token"]
            b = (await tool(c, tok, "start_lesson"))["structuredContent"]
            assert b["ban"] == 1 and b["ten_bai"] == "Bản cũ"
    chay(f())


def test_san_pham_bi_go_thi_doi_dang_nhap_lai(monkeypatch, tmp_path):
    async def f():
        async with khach() as c:
            tok = (await lay_token(c))[0]["access_token"]
            p = tmp_path / "rong.json"
            p.write_text(json.dumps({"san_pham": []}))
            monkeypatch.setenv("CHATGPT_DU_LIEU", str(p))
            r = await tool(c, tok, "start_lesson")
            assert r["isError"] is True and "insufficient_scope" in r["_meta"]["mcp/www_authenticate"][0]
    chay(f())


def test_vercel_thieu_redis_thi_no(monkeypatch):
    import luu
    monkeypatch.setenv("VERCEL", "1")
    luu._LUU.clear()
    with pytest.raises(luu.LoiLuu):
        luu.luu()


@pytest.mark.parametrize("che_do", ["legacy", "2026-07-28"])
def test_client_sdk_hai_the_he_giao_thuc(che_do):
    """ChatGPT có thể nói giao thức handshake (≤ 2025-11-25) hoặc bản 2026 không trạng thái —
    SDK đi hai nhánh mã khác nhau ở server, nên danh tính trong token phải tới tool ở CẢ HAI."""
    import httpx2
    from mcp import Client
    from mcp.client.streamable_http import streamable_http_client
    import app

    async def f():
        async with khach() as c:
            tok = (await lay_token(c, ten="Hai Thế Hệ"))[0]["access_token"]
        hc = httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app.app), base_url=GOC,
                                headers={"Authorization": f"Bearer {tok}"})
        async with Client(streamable_http_client(GOC + "/mcp", http_client=hc), mode=che_do) as cl:
            ten = [t.name for t in (await cl.list_tools()).tools]
            assert "start_lesson" in ten
            p = await cl.call_tool("get_profile", {})
            assert p.structured_content["name"] == "Hai Thế Hệ"
            k = await cl.call_tool("check_answer", {"node_id": "n01", "learner_said": "Table for two, please"})
            assert k.structured_content["ket_qua"] == "dung"
    chay(f())
