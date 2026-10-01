"""Cổng soạn bài `/mcp-soan` (#40): giáo viên soạn bằng LLM của mình, server giữ cổng, quyền, thẩm định.

Đi đúng đường ChatGPT / Claude Code đi: OAuth bằng mã giáo viên (và client loopback), khoá API,
rồi gọi tool qua JSON-RPC trên chính `server.app`."""
import copy
import json
import pathlib
import urllib.parse

import pytest

import kho
from test_chatgpt import GOC, RU, chay, dang_ky, khach, pkce, ung_dung  # noqa: F401  (fixture)

MAU = json.loads((pathlib.Path(__file__).parent / "mau_kien_thuc" / "TC-CB.json").read_text())


def _nguon(x):
    """Kịch bản mẫu → bản chỉ có tiếng Việt, như LLM vừa soạn xong."""
    import tham_dinh
    return tham_dinh._chieu_nguon(x, "vi")


KICH_BAN = _nguon(MAU["giaotrinh"])


async def token_gv(c, ma_gv, ru=RU):
    cid = (await dang_ky(c, ru)).json()["client_id"]
    ver, chal = pkce()
    q = {"response_type": "code", "client_id": cid, "redirect_uri": ru, "state": "s", "code_challenge": chal,
         "code_challenge_method": "S256", "resource": GOC + "/mcp-soan", "scope": "soan"}
    r = await c.get("/authorize", params=q)
    assert r.status_code == 200 and "Mã giáo viên" in r.text
    r = await c.post("/authorize", data={**q, "buoc": "gv", "ma": ma_gv})
    assert r.status_code == 302, r.text
    code = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))["code"]
    r = await c.post("/token", data={"grant_type": "authorization_code", "code": code, "client_id": cid,
                                     "redirect_uri": ru, "code_verifier": ver, "resource": GOC + "/mcp-soan"})
    assert r.status_code == 200, r.text
    return r.json()


async def rpc(c, tok, method, params=None, duong="/mcp-soan"):
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/json, text/event-stream",
         "MCP-Protocol-Version": "2025-06-18"}
    return await c.post(duong, headers=h, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})


async def tool(c, tok, ten, **args):
    r = await rpc(c, tok, "tools/call", {"name": ten, "arguments": args})
    assert r.status_code == 200, r.text
    kq = r.json()["result"]
    kq["chu"] = kq["content"][0]["text"] if kq.get("content") else ""
    return kq


def _bao_cao(phien_ban, ket_luan="dat"):
    import tham_dinh
    return {"version": phien_ban, "verdict": ket_luan, "summary": "Đã đọc hết ba nút.",
            "criteria": [{"id": t["id"], "dat": True, "bang_chung": f"Đã đối chiếu {t['id']} ở n01–n03 với tài liệu."}
                         for t in tham_dinh.TIEU_CHI]}


def test_soan_bai_tron_luong(ung_dung):
    gv = kho.tao_gv("Cô Lan")                         # mặc định: soan + dich
    gv2 = kho.tao_gv("Thầy Bình")
    hv_ma = kho.tao_hv("Học viên A")["ma"]

    async def f():
        async with khach(ung_dung) as c:
            # ---- cửa: token giáo viên, token học viên không lẫn nhau
            prm = (await c.get("/.well-known/oauth-protected-resource/mcp-soan")).json()
            assert prm["resource"] == GOC + "/mcp-soan" and prm["scopes_supported"] == ["soan"]
            r = await rpc(c, "", "tools/list")
            assert r.status_code == 401 and "oauth-protected-resource/mcp-soan" in r.headers["www-authenticate"]
            t = (await token_gv(c, gv["ma"]))["access_token"]
            assert (await rpc(c, t, "tools/list", duong="/mcp")).status_code == 401
            from test_chatgpt import lay_token
            t_hv = (await lay_token(c, hv_ma))[0]["access_token"]
            assert (await rpc(c, t_hv, "tools/list")).status_code == 401
            ten = {x["name"] for x in (await rpc(c, t, "tools/list")).json()["result"]["tools"]}
            assert {"create_course", "save_course", "review_course", "submit_review", "publish_course",
                    "start_preview", "get_step", "render_page", "start_lesson"} <= ten
            # mã sai bị đếm như dò mã
            cid = (await dang_ky(c)).json()["client_id"]
            _, chal = pkce()
            q = {"response_type": "code", "client_id": cid, "redirect_uri": RU, "code_challenge": chal,
                 "code_challenge_method": "S256", "resource": GOC + "/mcp-soan"}
            assert (await c.post("/authorize", data={**q, "buoc": "gv", "ma": "SAIMA-SAIMA"})).status_code == 400

            # ---- client loopback (Claude Code) được vào resource soạn bài
            t_lb = (await token_gv(c, gv["ma"], ru="http://localhost:33418/callback"))["access_token"]
            assert (await tool(c, t_lb, "list_courses"))["isError"] is False

            # ---- tạo + lưu qua cổng
            g = await tool(c, t, "get_authoring_guide", kind="kien_thuc", field="tai_chinh")
            assert "Soạn" in g["structuredContent"]["schema"] and g["structuredContent"]["quyen"] == ["soan", "dich"]
            k = await tool(c, t, "create_course", title="Tài chính cơ bản thử", master_prompt="Dạy ngân sách cho người mới đi làm.",
                           field="tai_chinh", source_material="Quy tắc 50/30/20 (Warren 2005).", nodes=3)
            ma = k["structuredContent"]["ma"]
            assert ma == "TAI-CHINH-CO-BAN" and kho.doc_sp(ma)["tac_gia"] == gv["id"]
            hong = copy.deepcopy(KICH_BAN)
            hong["nut"][0]["diem_kiem"][0]["dap_an"] = "zzz"
            r = await tool(c, t, "save_course", course=ma, script=hong)
            assert r["isError"] and "cổng" in r["chu"] and kho.doc_sp(ma)["giaotrinh"] is None
            r = await tool(c, t, "save_course", course=ma, script=KICH_BAN, expected_rev=0)
            assert not r["isError"], r["chu"]
            assert (await tool(c, t, "save_course", course=ma, script=KICH_BAN, expected_rev=0))["isError"]   # rev cũ
            sp = (await tool(c, t, "get_course", course=ma))["structuredContent"]
            assert sp["rev"] == 1 and '"dap_an":' in json.dumps(sp["kich_ban"], ensure_ascii=False)

            # ---- giáo viên khác không sửa được
            t2 = (await token_gv(c, gv2["ma"]))["access_token"]
            assert (await tool(c, t2, "save_course", course=ma, script=KICH_BAN))["isError"]
            assert (await tool(c, t2, "review_course", course=ma))["isError"]

            # ---- dịch: lưu được, duyệt thì cần quyền
            todo = (await tool(c, t, "get_translation_todo", course=ma, lang="en"))["structuredContent"]["chuoi"]
            assert todo
            r = await tool(c, t, "save_translation", course=ma, lang="en", strings={k: f"EN {v}" for k, v in todo.items()})
            assert not r["isError"] and r["structuredContent"]["con_thieu"] == 0, r["chu"]
            assert (await tool(c, t, "approve_language", course=ma, lang="en"))["isError"]
            # lưu lại kịch bản tiếng Việt y nguyên: bản dịch vẫn còn
            await tool(c, t, "save_course", course=ma, script=KICH_BAN)
            sp_kho = kho.doc_sp(ma)
            import kien_thuc
            assert not kien_thuc.thieu_ban_dich(sp_kho, sp_kho["giaotrinh"], "en")

            # ---- học thử trên học viên thử, khoá vẫn là NHÁP
            r = await tool(c, t, "start_preview", course=ma)
            assert not r["isError"] and "en" in r["chu"]
            r = await tool(c, t, "start_lesson", lesson=ma, lang="en")
            assert not r["isError"], r["chu"]
            b = await tool(c, t, "get_step", lesson=ma, lang="en")
            assert not b["isError"] and b["structuredContent"]["nut"]["id"] == "n01"
            # (mau_trang có "dap_an" của bài luyện TRONG trang — đó là mẫu, không phải điểm kiểm)
            assert '"dap_an":' not in json.dumps(b["structuredContent"]["nut"], ensure_ascii=False)
            dk = KICH_BAN["nut"][0]["diem_kiem"][0]
            r = await tool(c, t, "check_answer", lesson=ma, node_id="n01", checkpoint_id=dk["id"],
                           learner_said=str(dk["dap_an"]), lang="en")
            assert not r["isError"], r["chu"]
            # học viên thật không thấy khoá nháp
            r = await rpc(c, t_hv, "tools/call", {"name": "start_lesson", "arguments": {"lesson": ma}}, duong="/mcp")
            assert r.json()["result"]["isError"]

            # ---- thẩm định rồi mới xuất bản
            assert (await tool(c, t, "publish_course", course=ma))["isError"]
            goi = (await tool(c, t, "review_course", course=ma))["structuredContent"]
            assert goi["kiem_tu_dong"]["loi"] == [] and len(goi["tieu_chi"]) >= 6
            xau = _bao_cao(goi["phien_ban"])
            xau["criteria"][0]["bang_chung"] = "ổn"
            assert (await tool(c, t, "submit_review", course=ma, **xau))["isError"]          # bằng chứng chung chung
            gian = _bao_cao(goi["phien_ban"])
            gian["criteria"][1]["dat"] = False
            assert (await tool(c, t, "submit_review", course=ma, **gian))["isError"]          # 'dat' mà rớt tiêu chí bắt buộc
            assert (await tool(c, t, "submit_review", course=ma, **_bao_cao("cu123456")))["isError"]  # sai phiên bản
            r = await tool(c, t, "submit_review", course=ma, **_bao_cao(goi["phien_ban"]))
            assert not r["isError"] and r["structuredContent"]["tham_dinh"]["dat"], r["chu"]
            # không có quyền xuat_ban → vào hàng chờ
            r = await tool(c, t, "publish_course", course=ma, note="Nhờ duyệt")
            assert not r["isError"] and kho.doc_sp(ma)["trang_thai"] == kho.CHO_DUYET
            # sửa một chữ sau thẩm định: thẩm định cũ hết hiệu lực
            moi = copy.deepcopy(KICH_BAN)
            moi["nut"][0]["kien_thuc"][3]["noi_dung"] += " Đây là mốc gợi ý."
            await tool(c, t, "save_course", course=ma, script=moi)
            r = await tool(c, t, "publish_course", course=ma)
            assert r["isError"] and "sửa sau" in r["chu"]
            goi = (await tool(c, t, "review_course", course=ma))["structuredContent"]
            await tool(c, t, "submit_review", course=ma, **_bao_cao(goi["phien_ban"]))
            kho.dat_quyen_gv(gv["ma"], ["soan", "dich", "duyet_dich", "xuat_ban"])
            assert not (await tool(c, t, "approve_language", course=ma, lang="en"))["isError"]
            r = await tool(c, t, "publish_course", course=ma)
            assert not r["isError"], r["chu"]
            sp_kho = kho.doc_sp(ma)
            assert sp_kho["trang_thai"] == kho.XUAT_BAN and sp_kho["ban"] == 1 and "en" in sp_kho["ngon_ngu_ho_tro"]
            # học viên thật giờ mở được
            r = await rpc(c, t_hv, "tools/call", {"name": "start_lesson", "arguments": {"lesson": ma}}, duong="/mcp")
            assert not r.json()["result"]["isError"]

            # ---- học thử không lẫn vào số liệu thật
            import so_lieu_kt
            assert all(not h.startswith("thu-") for h in {d["hoc_vien"] for d in so_lieu_kt._td_tho(ma)})
    chay(f())


def test_khoa_api_va_thu_hoi(ung_dung):
    import oauth
    gv = kho.tao_gv("Cô Mai")
    khoa = oauth.cap_khoa_api(gv, "MacBook")

    async def f():
        async with khach(ung_dung) as c:
            r = await tool(c, khoa, "list_courses")
            assert r["isError"] is False
            jti = kho.doc_gv(gv["ma"])["khoa_api"][0]["jti"]
            kho.thu_hoi_khoa_api(gv["ma"], jti)
            assert (await rpc(c, khoa, "tools/list")).status_code == 401
            # khoá đúng nhưng giáo viên bị khoá
            k2 = oauth.cap_khoa_api(kho.doc_gv(gv["ma"]))
            kho.dat_trang_thai_gv(gv["ma"], "khoa")
            oauth._MA_RAM.clear()
            assert (await rpc(c, k2, "tools/list")).status_code == 401
    chay(f())


def test_quyen_gv_va_khong_quyen_soan(ung_dung):
    gv = kho.tao_gv("Chỉ xem lớp", quyen=[])

    async def f():
        async with khach(ung_dung) as c:
            cid = (await dang_ky(c)).json()["client_id"]
            _, chal = pkce()
            q = {"response_type": "code", "client_id": cid, "redirect_uri": RU, "code_challenge": chal,
                 "code_challenge_method": "S256", "resource": GOC + "/mcp-soan"}
            r = await c.post("/authorize", data={**q, "buoc": "gv", "ma": gv["ma"]})
            assert r.status_code == 403 and "quyền soạn" in r.text
    chay(f())
    with pytest.raises(ValueError):
        kho.dat_quyen_gv(gv["ma"], ["bay_ba"])


def test_giu_ban_dich_khi_luu_lai():
    import mcp_soan
    cu = {"nut": [{"id": "n01", "ten": {"vi": "A", "en": "A-en"}, "thuat_ngu": [{"goc": "lãi", "dich": {"en": "interest"}}],
                   "diem_kiem": [{"id": "C1", "de": {"vi": "Đề", "en": "Q"}}]}]}
    moi = {"nut": [{"id": "n01", "ten": "A", "thuat_ngu": [{"goc": "lãi", "dich": {}}],
                    "diem_kiem": [{"id": "C1", "de": "Đề MỚI"}]}]}
    kq = mcp_soan.giu_ban_dich(moi, cu, "vi")
    assert kq["nut"][0]["ten"] == {"vi": "A", "en": "A-en"}                  # không đổi: giữ bản dịch
    assert kq["nut"][0]["diem_kiem"][0]["de"] == "Đề MỚI"                   # đổi: bỏ bản dịch cũ
    assert kq["nut"][0]["thuat_ngu"][0]["dich"] == {"en": "interest"}


def test_phien_ban_bo_qua_ban_dich():
    import tham_dinh
    a = {"ngon_ngu_nguon": "vi", "giaotrinh": {"nut": [{"id": "n01", "ten": "A", "thuat_ngu": [{"goc": "x", "dich": {}}]}]}}
    b = {"ngon_ngu_nguon": "vi", "giaotrinh": {"nut": [{"id": "n01", "ten": {"vi": "A", "en": "A"},
                                                         "thuat_ngu": [{"goc": "x", "dich": {"en": "y"}}]}]}}
    assert tham_dinh.phien_ban(a) == tham_dinh.phien_ban(b)
    c = copy.deepcopy(a)
    c["giaotrinh"]["nut"][0]["ten"] = "B"
    assert tham_dinh.phien_ban(a) != tham_dinh.phien_ban(c)


def test_khoa_la_bi_chan():
    import mcp_soan
    gt = copy.deepcopy(KICH_BAN)
    assert mcp_soan.khoa_la(gt) == []                                       # kịch bản mẫu sạch
    gt["nut"][0]["diem_kiem"][0]["giải_thich"] = "vì sao"
    loi = mcp_soan.khoa_la(gt)
    assert len(loi) == 1 and "giai_thich" in loi[0]


def test_tinh_so_don_vi_co_he_so():
    import cham_kt
    dk = {"loai": "tinh_so", "dap_an": 115, "sai_so": 0.5, "don_vi": {"vi": "triệu đồng", "en": "million VND"}}
    for noi in ("115", "115 million", "115 triệu", "115.000.000", "khoảng 115 tr"):
        assert cham_kt.cham(dk, cham_kt.hieu(dk, noi, "en", "vi")[0])["dung"], noi
    assert not cham_kt.cham(dk, cham_kt.hieu(dk, "116 million", "en", "vi")[0])["dung"]
    assert not cham_kt.cham({"loai": "tinh_so", "dap_an": 115, "don_vi": "đồng"}, 115e6)["dung"]
