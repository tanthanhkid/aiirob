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
    from test_chatgpt import ma_cua
    hv_ma = ma_cua("Học viên A")

    async def f():
        async with khach(ung_dung) as c:
            # ---- cửa: token giáo viên, token học viên không lẫn nhau
            prm = (await c.get("/.well-known/oauth-protected-resource/mcp-soan")).json()
            assert prm["resource"] == GOC + "/mcp-soan" and prm["scopes_supported"] == ["soan"]
            r = await rpc(c, "", "tools/list")
            assert r.status_code == 401 and "oauth-protected-resource/mcp-soan" in r.headers["www-authenticate"]
            t = (await token_gv(c, gv["ma"]))["access_token"]
            # #42: cùng bộ tool ở cả hai đường; vai đọc từ token
            assert (await rpc(c, t, "tools/list", duong="/mcp")).status_code == 200
            from test_chatgpt import lay_token
            t_hv = (await lay_token(c, hv_ma))[0]["access_token"]
            r = await tool(c, t_hv, "create_course", title="Lén", master_prompt="học viên thử tạo khoá")
            assert r["isError"] and "học viên" in r["chu"] and not r.get("_meta")      # không đòi đăng nhập lại
            assert (await tool(c, t_hv, "who_am_i"))["structuredContent"]["vai"] == "phu_huynh"
            assert (await tool(c, t, "who_am_i"))["structuredContent"]["vai"] == "giao_vien"
            ten = {x["name"] for x in (await rpc(c, t, "tools/list")).json()["result"]["tools"]}
            assert {"create_course", "save_course", "review_course", "submit_review", "publish_course",
                    "start_preview", "get_step", "render_page", "start_lesson", "show_progress"} <= ten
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
    """Giáo viên chưa có quyền soạn vẫn đăng nhập được (học thử, xem lớp) nhưng tool soạn từ chối."""
    gv = kho.tao_gv("Chỉ xem lớp", quyen=[])

    async def f():
        async with khach(ung_dung) as c:
            t = (await token_gv(c, gv["ma"]))["access_token"]
            r = await tool(c, t, "create_course", title="Không quyền", master_prompt="thử tạo khi không có quyền")
            assert r["isError"] and "quyền soan" in r["chu"]
    chay(f())
    with pytest.raises(ValueError):
        kho.dat_quyen_gv(gv["ma"], ["bay_ba"])


def test_dang_nhap_tai_khoan_tu_nhan_vai(ung_dung):
    """#42: một màn đăng nhập tài khoản + mật khẩu; vai do tài khoản quyết; đổi mật khẩu là kết nối cũ chết."""
    import oauth
    kho.them_ho_so(kho.tao_tk("hocvien", "hocvien", "phu_huynh", "Phụ huynh thử")["hv"], "Con thử")
    kho.tao_tk("giaovien", "giaovien", "giao_vien", "Giáo viên thử", quyen=["soan", "dich"])

    async def dang_nhap(c, ten, mk, ru=RU):
        cid = (await dang_ky(c, ru)).json()["client_id"]
        ver, chal = pkce()
        q = {"response_type": "code", "client_id": cid, "redirect_uri": ru, "state": "s", "code_challenge": chal,
             "code_challenge_method": "S256", "resource": GOC + "/mcp", "scope": "hoc"}
        r = await c.get("/authorize", params=q)
        assert r.status_code == 200 and "Mật khẩu" in r.text
        r = await c.post("/authorize", data={**q, "buoc": "tk", "ten_dn": ten, "mat_khau": mk})
        if r.status_code != 302:
            return r, None
        code = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))["code"]
        t = await c.post("/token", data={"grant_type": "authorization_code", "code": code, "client_id": cid,
                                         "redirect_uri": ru, "code_verifier": ver, "resource": GOC + "/mcp"})
        return r, t.json()

    async def f():
        async with khach(ung_dung) as c:
            r, _ = await dang_nhap(c, "hocvien", "sai-mat-khau")
            assert r.status_code == 400 and "Sai email/số điện thoại hoặc mật khẩu" in r.text
            _, t_hv = await dang_nhap(c, "HocVien", "hocvien")          # tên đăng nhập không phân biệt hoa thường
            _, t_gv = await dang_nhap(c, "giaovien", "giaovien")
            assert (await tool(c, t_hv["access_token"], "who_am_i"))["structuredContent"]["vai"] == "phu_huynh"
            g = (await tool(c, t_gv["access_token"], "who_am_i"))["structuredContent"]
            assert g["vai"] == "giao_vien" and g["quyen"] == ["soan", "dich"]
            k = await tool(c, t_gv["access_token"], "create_course", title="Khoá của giáo viên thử",
                           master_prompt="Một khoá thử qua tài khoản mật khẩu.")
            assert not k["isError"], k["chu"]
            assert (await tool(c, t_hv["access_token"], "list_lessons"))["isError"] is False
            # học viên không được dùng client loopback
            r, _ = await dang_nhap(c, "hocvien", "hocvien", ru="http://localhost:5555/callback")
            assert r.status_code == 403
            # đổi mật khẩu: token cũ và refresh cũ chết
            kho.doi_mk_tk("hocvien", "matkhaumoi")
            oauth._MA_RAM.clear()
            assert (await rpc(c, t_hv["access_token"], "tools/list", duong="/mcp")).status_code == 401
            cid = None
            assert "matkhau" not in json.dumps(kho.ds_tk())             # danh sách không lộ băm
            # khoá tài khoản
            kho.dat_trang_thai_tk("giaovien", "khoa")
            oauth._MA_RAM.clear()
            assert (await rpc(c, t_gv["access_token"], "tools/list", duong="/mcp")).status_code == 401
            r, _ = await dang_nhap(c, "giaovien", "giaovien")
            assert r.status_code == 400
    chay(f())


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


# ---------------------------------------------------------------- #111: xưng hô qua MCP

GT_NOI = {"ten": "Gọi món", "ket": "Giỏi lắm!", "nut": [
    {"id": "n01", "tinh_huong": "Ở quán", "bot": "Con nói nhé: A table for two, please.",
     "muc_tieu": "A table for two, please.", "chap_nhan": ["Table for two, please."],
     "loi_thuong_gap": ["Quên please."]}]}


def test_address_create_va_update_cho_xung_ho(ung_dung):
    gv = kho.tao_gv("Cô Hoa")

    async def f():
        async with khach(ung_dung) as c:
            t = (await token_gv(c, gv["ma"]))["access_token"]
            # sai: quá dài / có số / khoá lạ / không phải object -> từ chối, không tạo khoá
            for xau in ({"bot": "cô 123", "learner": "con"}, {"bot": "x" * 30, "learner": "con"},
                        {"bot": "cô", "learner": "con", "la": "x"}, {"bot": "cô.", "learner": "con"}):
                r = await tool(c, t, "create_course", title="Khoá xấu", master_prompt="Khoá thử cho bé, câu ngắn.",
                               kind="luyen_noi", code="XAU-1", address=xau)
                assert r["isError"], xau
            assert kho.doc_sp("XAU-1") is None
            r = await tool(c, t, "create_course", title="Khoá bé", master_prompt="Khoá thử cho bé, câu ngắn.",
                           kind="luyen_noi", audience="Bé 6 tuổi", code="BE-1", address={"bot": "Cô", "learner": "con"})
            assert not r["isError"], r["chu"]
            assert kho.doc_sp("BE-1")["xung_ho"] == {"bot": "cô", "hoc_vien": "con"}
            assert not (await tool(c, t, "save_course", course="BE-1", script=GT_NOI))["isError"]
            assert not (await tool(c, t, "start_preview", course="BE-1"))["isError"]
            b = (await tool(c, t, "start_lesson", lesson="BE-1"))["structuredContent"]
            assert b["mo_buoi"].startswith("Chào ") and b["mo_buoi"].endswith("! Cô là cô AiiRob nè.")   # học thử: gọi tên giáo viên
            g = (await tool(c, t, "get_course", course="BE-1"))["structuredContent"]
            assert g["xung_ho"] == {"bot": "cô", "hoc_vien": "con"}
            # update: đổi, báo lỗi, không đụng thì giữ nguyên
            assert (await tool(c, t, "update_course_info", course="BE-1", address={"bot": "mình", "learner": "bạn 9"}))["isError"]
            assert kho.doc_sp("BE-1")["xung_ho"]["hoc_vien"] == "con"
            assert not (await tool(c, t, "update_course_info", course="BE-1", title="Khoá bé 2"))["isError"]
            assert kho.doc_sp("BE-1")["xung_ho"]["bot"] == "cô"
            r = await tool(c, t, "update_course_info", course="BE-1", address={"bot": "thầy", "learner": "em"})
            assert not r["isError"] and kho.doc_sp("BE-1")["xung_ho"] == {"bot": "thầy", "hoc_vien": "em"}
            assert "Chào Hoa! Thầy là thầy AiiRob nè." == (await tool(c, t, "start_lesson", lesson="BE-1"))["structuredContent"]["mo_buoi"]   # tên giáo viên học thử
            # hướng dẫn nhắc xưng hô
            gd = (await tool(c, t, "get_authoring_guide", kind="luyen_noi"))["structuredContent"]
            assert any("address" in x for x in gd["luu_y"])
    chay(f())


# ---------------------------------------------------------------- #112: thẩm định khoá luyện nói

def test_tham_dinh_khoa_luyen_noi_co_bo_tieu_chi_rieng(ung_dung):
    import tham_dinh
    gv = kho.tao_gv("Cô Thảo")
    dai = "Con nghe cô nói nhé, rất là dài dòng " + "và dài thêm nữa " * 12 + "A table for two, please."

    async def f():
        async with khach(ung_dung) as c:
            t = (await token_gv(c, gv["ma"]))["access_token"]
            await tool(c, t, "create_course", title="Nói cho bé", master_prompt="Khoá thử cho bé, câu ngắn.",
                       kind="luyen_noi", audience="Bé 6 tuổi", code="NOI-1")
            assert not (await tool(c, t, "save_course", course="NOI-1", script=GT_NOI))["isError"]
            goi = (await tool(c, t, "review_course", course="NOI-1"))["structuredContent"]
            ids = [x["id"] for x in goi["tieu_chi"]]
            assert ids == [x["id"] for x in tham_dinh.TIEU_CHI_NOI] and goi["kieu"] == "luyen_noi"
            assert not {"dap_an_dung", "mo_phong", "dung_nguon"} & set(ids)
            assert "điểm kiểm" in goi["cach_tham_dinh"] and goi["kiem_tu_dong"]["loi"] == []
            # bé mà chưa đặt xưng hô → cảnh báo
            assert any("xung_ho" in w for w in goi["kiem_tu_dong"]["canh_bao"])
            gd = (await tool(c, t, "get_authoring_guide", kind="luyen_noi"))["structuredContent"]
            assert [x["id"] for x in gd["tieu_chi_tham_dinh"]] == ids
            # nộp bộ tiêu chí của khoá kiến thức → thiếu / lạ
            r = await tool(c, t, "submit_review", course="NOI-1", **_bao_cao(goi["phien_ban"]))
            assert r["isError"] and "thiếu tiêu chí" in r["chu"] and "tiêu chí không có" in r["chu"]
            bc = {"version": goi["phien_ban"], "verdict": "dat", "summary": "Đã đọc nút n01.",
                  "criteria": [{"id": i, "dat": True, "bang_chung": f"Đã kiểm {i} ở n01, ổn."} for i in ids]}
            rot = {**bc, "criteria": [{**x, "dat": x["id"] != "chap_nhan_hop_ly"} for x in bc["criteria"]]}
            r = await tool(c, t, "submit_review", course="NOI-1", **rot)
            assert r["isError"] and "chap_nhan_hop_ly" in r["chu"]            # bắt buộc mà rớt
            r = await tool(c, t, "submit_review", course="NOI-1", **bc)
            assert not r["isError"] and r["structuredContent"]["tham_dinh"]["dat"] is True, r["chu"]
            # lời bot quá dài cho bé: chỉ cảnh báo, không chặn
            gt = copy.deepcopy(GT_NOI)
            gt["nut"][0]["bot"] = dai
            gt["nut"][0]["chap_nhan"], gt["nut"][0]["loi_thuong_gap"] = [], []
            await tool(c, t, "save_course", course="NOI-1", script=gt)
            loi, canh = tham_dinh.kiem_tu_dong(kho.doc_sp("NOI-1"))
            assert loi == [] and any("lời bot" in w and "dài" in w for w in canh)
            assert any("chap_nhan" in w for w in canh) and any("loi_thuong_gap" in w for w in canh)
            # lỗi cổng (bot không chứa câu mẫu) chặn
            gt["nut"][0]["bot"] = "Con nói đi nhé."
            sp = kho.doc_sp("NOI-1"); sp["giaotrinh"] = gt
            assert tham_dinh.kiem_tu_dong(sp)[0]
    chay(f())


def test_tham_dinh_khoa_kien_thuc_giu_nguyen():
    import tham_dinh
    sp = {"ma": "X", "kieu": "kien_thuc", "giaotrinh": MAU["giaotrinh"], "ngon_ngu_nguon": "vi"}
    assert tham_dinh.tieu_chi_cua(sp) is tham_dinh.TIEU_CHI
    assert {"dap_an_dung", "mo_phong", "dung_nguon"} <= {x["id"] for x in tham_dinh.TIEU_CHI}
    assert len([x for x in tham_dinh.TIEU_CHI if x["bat_buoc"]]) == 6
