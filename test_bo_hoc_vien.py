"""Bỏ vai Học viên — chỉ Phụ huynh + hồ sơ con (Thanh 18/10 tối).

«chỉ nên là tài khoản của phụ huynh … phụ huynh đăng ký những đứa con của họ tên gì thôi, không có cần tài khoản riêng»
· «phụ huynh đăng ký bằng Google, Facebook thoải mái, hoặc số điện thoại hoặc email» · «13 học viên cũ … cứ xóa đi»
· «định vị lại là cho trẻ em từ 13 tuổi trở lên» · chọn con bằng thẻ trong ChatGPT đầu buổi.
"""
import json
import pathlib
import re
import urllib.parse

import pytest

import dang_nhap_mxh
import kho
import mcp_hoc
import oauth
import thu_tien
from test_chatgpt import GOC, MK, RU, _q, chay, dang_ky, khach, lay_token, pkce, tool, ung_dung  # noqa: F401  (fixture)

HERE = pathlib.Path(__file__).parent


def _sc(r):
    assert not r.get("isError"), r
    return r["structuredContent"]


def _tc(app):
    from starlette.testclient import TestClient
    return TestClient(app, base_url="https://hoc.example.test")


def _hv_cu_co_tai_khoan(ten, ten_dn):
    """Tài khoản HỌC VIÊN kiểu trước 18/10 tối: bản ghi học viên + tài khoản `vai = hoc_vien` (ghi thẳng, vì `tao_tk`
    không còn nhận vai này)."""
    hv = kho.tao_hv(ten)
    kho._ghi_json(kho._p_tk(ten_dn), {"ten_dang_nhap": ten_dn, "vai": "hoc_vien", "trang_thai": "hoat_dong",
                                      "tao_luc": kho.bay_gio(), "hv": hv["id"], "mat_khau": kho.bam_mat_khau(MK)})
    return hv["id"]


# ---------------------------------------------------------------- chuyển dữ liệu PROD

def test_chuyen_hoc_vien_that_thanh_phu_huynh_giu_token_va_tien_do(ung_dung):
    """Tài khoản học viên có tên đăng nhập → phụ huynh + MỘT hồ sơ con cùng tên mang toàn bộ dữ liệu cũ. ID chủ và mật khẩu
    giữ nguyên ⇒ token ChatGPT cấp TRƯỚC khi chuyển vẫn chạy, và lượt học sau đó rơi vào hồ sơ con."""
    hv = _hv_cu_co_tai_khoan("Anh Minh", "minh")
    lop = kho.tao_lop("Lớp 9A", ["EN-T"], so_cho=5)
    d = kho.doc_hv(hv)
    d["lop"], d["ngon_ngu"] = [lop["ma"]], "en"
    kho._ghi_json(kho._p_hv(hv), d)
    kho.ghi_td(hv, "EN-T", 1, False, {"nut": "n01", "nhan": "dung", "luc": "2026-10-10 10:00:00"})
    kho.ghi_khoa_chon(hv, "EN-T")
    kho.ghi_quyen(hv, [{"ma": "EN-T", "trang_thai": "hoat_dong"}])
    kho.ghi_con_tro(hv, "EN-T", 2, 1)

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, "minh"))[0]["access_token"]          # token cấp khi còn là học viên
            kq = kho.bo_hoc_vien()
            assert [x["id"] for x in kq["chuyen"]] == [hv] and kq["chuyen"][0]["tk"] == ["minh"]
            con = kq["chuyen"][0]["con"]
            assert kho.doc_tk("minh")["vai"] == "phu_huynh" and kho.la_phu_huynh(hv)
            c_ = kho.doc_hv(con)
            assert c_["chu"] == hv and c_["ten"] == "Anh Minh" and c_["lop"] == [lop["ma"]] and c_["ngon_ngu"] == "en"
            assert "lop" not in kho.doc_hv(hv)
            # dữ liệu đi theo con, chủ không còn gì
            assert kho.doc_td(con, "EN-T")["nut_i"] == 1 and kho.doc_td(con, "EN-T")["hoc_vien"] == con
            assert not kho.doc_td(hv, "EN-T").get("luot")
            assert kho.doc_khoa_chon(con) == "EN-T" and kho.doc_khoa_chon(hv) is None
            assert kho.doc_quyen(con)["quyen"][0]["ma"] == "EN-T" and kho.doc_quyen(hv)["quyen"] == []
            assert [d["id"] for d in kho.hv_cua_lop(lop["ma"])] == [con]
            oauth._MA_RAM.clear()
            ds = _sc(await tool(c, tok, "list_learners"))                   # token cũ vẫn chạy
            assert [h["id"] for h in ds["ho_so"]] == [con]
            o = _sc(await tool(c, tok, "open_course"))
            assert o["san_pham"]["ma"] == "EN-T" and o["hoc_vien"] == "Anh Minh" and o["da_hoc"]
            assert kho.bo_hoc_vien() == {"chuyen": [], "xoa": []}           # chạy lại vô hại
    chay(f())


def test_xoa_nguoi_hoc_chi_co_ma_cung_du_lieu(ung_dung):
    """Bản ghi chủ không có tài khoản nào trỏ tới (chỉ có mã — học viên test cũ) → xoá hẳn cùng tiến độ, khoá chọn, quyền,
    con trỏ, chỉ mục mã, onboard và các hồ sơ con. Phụ huynh có tài khoản giữ nguyên."""
    test = kho.tao_hv("Bé GĐ")
    kho.ghi_td(test["id"], "EN-T", 1, False, {"nut": "n01", "nhan": "dung"})
    kho.ghi_khoa_chon(test["id"], "EN-T")
    kho.ghi_quyen(test["id"], [{"pham_vi": "tat_ca"}])
    kho.ghi_con_tro(test["id"], "EN-T", 2, 1)
    kho.sua_ob(f"hv:{test['id']}", xong="x")
    co_con = kho.tao_hv("Học viên thử Eng")
    con_cua_test = kho.them_ho_so(co_con["id"], "Bé Mickey")
    kho.ghi_td(con_cua_test["id"], "EN-KS", 0, False, {"nut": "n01", "nhan": "sai"})
    ph = kho.tao_tk("me.na", "matkhau1", "phu_huynh", "Mẹ Na")
    na = kho.them_ho_so(ph["hv"], "Na")
    kho.ghi_trang({"id": "tr-test", "hv": test["id"], "lesson": "EN-T", "blocks": []})
    kho.ghi_trang({"id": "tr-na", "hv": na["id"], "lesson": "EN-T", "blocks": []})
    kq = kho.bo_hoc_vien()
    assert kq["trang_xoa"] == ["tr-test"] and kho.doc_trang("tr-test") is None and kho.doc_trang("tr-na")
    assert [t["id"] for t in kho.trang_gan_day()] == ["tr-na"]
    xoa = {x["id"]: x for x in kq["xoa"]}
    assert set(xoa) == {test["id"], co_con["id"]} and kq["chuyen"] == []
    assert xoa[test["id"]]["ten"] == "Bé GĐ" and xoa[test["id"]]["tep"] >= 6
    assert [c["id"] for c in xoa[co_con["id"]]["con"]] == [con_cua_test["id"]]
    for i in (test["id"], co_con["id"], con_cua_test["id"]):
        assert kho.doc_hv(i) is None and not kho._tep_cua_hv(i)
    assert kho.hv_tu_ma(test["ma"]) == (None, "Mã học viên không đúng hoặc không còn dùng được")
    assert not kho.doc_ob(f"hv:{test['id']}")
    assert kho.doc_hv(ph["hv"]) and kho.doc_hv(na["id"])                   # phụ huynh thật giữ nguyên


def test_seed_chay_mot_lan_va_ghi_ket_qua(ung_dung):
    kho._xoa(kho.DU_LIEU / "_bo_hoc_vien.json")
    test = kho.tao_hv("Demo-33")
    hv = _hv_cu_co_tai_khoan("Lan", "lan")
    kho.seed()
    co = json.loads(kho._doc(kho.DU_LIEU / "_bo_hoc_vien.json"))
    assert [x["id"] for x in co["xoa"]] == [test["id"]] and [x["id"] for x in co["chuyen"]] == [hv]
    moi = kho.tao_hv("Người tạo sau")                                       # cờ đã có: seed sau không xoá nữa
    kho.seed()
    assert kho.doc_hv(moi["id"])


# ---------------------------------------------------------------- không còn vai Học viên

def test_khong_con_duong_hoc_vien(ung_dung):
    with pytest.raises(ValueError):
        kho.tao_tk("hv.moi", "matkhau1", "hoc_vien", "Học viên")
    assert "hoc_vien" not in kho.VAI and not hasattr(kho, "vao_lop") and not hasattr(oauth, "vao_lop_tk")
    with _tc(ung_dung) as tc:
        assert tc.get("/chon-khoa", follow_redirects=False).headers["location"] == "/phu-huynh"
        d = tc.get("/dang-nhap").text
        assert "Học viên" not in d and "Tôi tự học" not in d and "Tôi là giáo viên" in d
        assert "Vào lớp" not in tc.get("/phu-huynh").text.split("Chưa có tài khoản")[0]

    async def f():
        async with khach(ung_dung) as c:
            q = _q((await dang_ky(c)).json()["client_id"], pkce()[1])
            t = (await c.get("/authorize", params=q)).text
            assert "Học viên" not in t and "mã lớp" not in t.lower() and "Đăng ký phụ huynh" in t
            r = await c.post("/authorize", data={**q, "buoc": "lop", "ma_lop": "ABCD-EFGH", "ten": "X",
                                                 "ten_dn": "x.moi", "mat_khau": "matkhau1"})
            assert r.status_code == 400 and not kho.doc_tk("x.moi")
    chay(f())


# ---------------------------------------------------------------- đăng ký email / SĐT

def test_dang_ky_email_sdt_chong_trung_va_dang_nhap_lai(ung_dung):
    tk = kho.dang_ky_ph("Chị Lan", "  Lan.Nguyen@Gmail.COM ", "matkhau1")
    assert tk["ten_dang_nhap"] == "lan.nguyen@gmail.com" and tk["vai"] == "phu_huynh" and tk["email_xac_minh"] is False
    assert kho.la_phu_huynh(tk["hv"]) and kho.ds_ho_so(tk["hv"]) == []
    for dd in ("lan.nguyen@gmail.com", "LAN.NGUYEN@gmail.com"):
        with pytest.raises(ValueError, match="đã có tài khoản"):
            kho.dang_ky_ph("Người khác", dd, "matkhau2")
    t2 = kho.dang_ky_ph("Anh Hùng", "+84 912.345.678", "matkhau1")
    assert t2["ten_dang_nhap"] == "0912345678" and kho.doc_tk("0912345678")["sdt"] == "0912345678"
    for dd in ("0912345678", "84912345678", "0912 345 678"):
        with pytest.raises(ValueError, match="đã có tài khoản"):
            kho.dang_ky_ph("X", dd, "matkhau2")
    for ten, dd, mk, loi in (("", "a@b.vn", "matkhau1", "tên"), ("X", "khong-phai", "matkhau1", "email"),
                             ("X", "12345", "matkhau1", "email"), ("X", "c@d.vn", "123", "Mật khẩu")):
        with pytest.raises(ValueError, match=loi):
            kho.dang_ky_ph(ten, dd, mk)
    assert kho.dang_nhap_tk("+84912345678", "matkhau1")["hv"] == t2["hv"]       # đăng nhập SĐT viết kiểu nào cũng được
    assert kho.dang_nhap_tk("Lan.Nguyen@gmail.com", "matkhau1")["hv"] == tk["hv"]
    assert kho.dang_nhap_tk("0912345678", "sai-mat-khau") is None
    assert not kho.can_otp()                                                      # chưa có OTP (chỗ móc sau)


def test_dang_ky_trong_luong_chatgpt_roi_them_con(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            cid = (await dang_ky(c)).json()["client_id"]
            ver, chal = pkce()
            q = _q(cid, chal)
            r = await c.post("/authorize", data={**q, "buoc": "dang_ky", "ten": "Chị Hoa", "dinh_danh": "hoa@aiilab.vn",
                                                 "mat_khau": "matkhau1"}, follow_redirects=False)
            assert r.status_code == 302 and r.headers["location"].startswith(RU) and "dulich_hv" in r.headers["set-cookie"]
            tham = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))
            tok = (await c.post("/token", data={"grant_type": "authorization_code", "code": tham["code"], "client_id": cid,
                                                "redirect_uri": RU, "code_verifier": ver,
                                                "resource": GOC + "/mcp"})).json()["access_token"]
            r = await tool(c, tok, "choose_learner")
            assert _sc(r)["tinh_trang"] == "chua_co_con" and "add_learner" in r["content"][0]["text"]
            _sc(await tool(c, tok, "add_learner", {"name": "Na, Bin"}))
            sc = _sc(await tool(c, tok, "choose_learner"))
            assert sc["tinh_trang"] == "chon" and [x["ten"] for x in sc["con"]] == ["Na", "Bin"]
            r = await c.post("/authorize", data={**q, "buoc": "dang_ky", "ten": "Trùng", "dinh_danh": "HOA@aiilab.vn",
                                                 "mat_khau": "matkhau2"})
            assert r.status_code == 400 and "đã có tài khoản" in r.text and 'value="HOA@aiilab.vn"' in r.text
    chay(f())


# ---------------------------------------------------------------- Google / Facebook

def _bat_mxh(monkeypatch):
    for k in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "FACEBOOK_APP_ID", "FACEBOOK_APP_SECRET"):
        monkeypatch.setenv(k, "thu-" + k.lower())


def test_nut_google_facebook_an_khi_thieu_env(ung_dung, monkeypatch):
    for k in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "FACEBOOK_APP_ID", "FACEBOOK_APP_SECRET"):
        monkeypatch.delenv(k, raising=False)
    with _tc(ung_dung) as tc:
        for d in ("/dang-nhap", "/phu-huynh"):
            assert "Tiếp tục với Google" not in tc.get(d).text and 'class="nut-mxh"' not in tc.get(d).text
        assert tc.get("/dang-nhap/google", follow_redirects=False).status_code == 404
        assert tc.get("/dang-nhap/facebook/ve?code=x&state=y", follow_redirects=False).status_code == 404
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "x")                                    # thiếu SECRET: vẫn ẩn
    assert dang_nhap_mxh.ds_bat() == []
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "y")
    assert dang_nhap_mxh.ds_bat() == ["google"]


def test_google_tao_moi_va_gop_theo_email(ung_dung, monkeypatch):
    _bat_mxh(monkeypatch)
    co = kho.dang_nhap_mxh("facebook", "fb-lan", "lan@gmail.com", "Chị Lan")      # đã vào bằng Facebook (email xác minh)
    nguoi = {"sub": "1234567890", "email": "lan@gmail.com", "ten": "Lan Nguyễn"}
    monkeypatch.setattr(dang_nhap_mxh, "doi_code", lambda nha, code: dict(nguoi))
    with _tc(ung_dung) as tc:
        h = tc.get("/dang-nhap").text
        assert "Tiếp tục với Google" in h and "Tiếp tục với Facebook" in h
        r = tc.get("/dang-nhap/google?tiep=/phu-huynh", follow_redirects=False)
        assert r.status_code == 302 and r.headers["location"].startswith("https://accounts.google.com/o/oauth2/v2/auth?")
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))
        assert q["redirect_uri"] == GOC + "/dang-nhap/google/ve" and q["scope"] == "openid email profile"
        assert tc.get(f"/dang-nhap/google/ve?code=c&state=gia", follow_redirects=False).status_code == 400   # state giả
        r = tc.get(f"/dang-nhap/google/ve?code=c&state={q['state']}", follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/phu-huynh" and "dulich_hv" in r.headers["set-cookie"]
        tk = kho.doc_tk("lan@gmail.com")
        assert tk["hv"] == co["hv"] and tk["lien_ket"] == {"facebook": "fb-lan", "google": "1234567890"}   # GỘP
        # (tài khoản email tự đăng ký CHƯA xác minh thì KHÔNG gộp — test_gop_tai_khoan.py)
        assert len([t for t in kho.ds_tk() if t.get("vai") == "phu_huynh"]) == 1
    # lần sau: tìm theo liên kết, kể cả khi Google đổi email
    nguoi["email"] = "lan.moi@gmail.com"
    assert kho.dang_nhap_mxh("google", "1234567890", "lan.moi@gmail.com", "Lan")["hv"] == co["hv"]
    # Facebook không cho email: tài khoản mới khoá «fb.<id>»
    t = kho.dang_nhap_mxh("facebook", "99887766", None, "Bố Tí")
    assert t["ten_dang_nhap"] == "fb.99887766" and t["vai"] == "phu_huynh" and kho.dang_nhap_tk("fb.99887766", "") is None
    # email của tài khoản giáo viên không bị chiếm bằng Google
    kho.tao_tk("co.lan@aiilab.vn", "matkhau1", "giao_vien", "Cô Lan")
    with pytest.raises(ValueError, match="giáo viên"):
        kho.dang_nhap_mxh("google", "555", "co.lan@aiilab.vn", "Cô Lan")


def test_google_trong_luong_chatgpt_quay_ve_authorize(ung_dung, monkeypatch):
    _bat_mxh(monkeypatch)
    monkeypatch.setattr(dang_nhap_mxh, "doi_code", lambda nha, code: {"sub": "42", "email": "me@gmail.com", "ten": "Mẹ"})

    async def f():
        async with khach(ung_dung) as c:
            q = _q((await dang_ky(c)).json()["client_id"], pkce()[1])
            t = (await c.get("/authorize", params=q)).text
            href = re.search(r'href="(/dang-nhap/google\?[^"]+)"', t).group(1).replace("&amp;", "&")
            tiep = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(href).query))["tiep"]
            assert tiep.startswith("/authorize?") and "code_challenge_method=S256" in tiep
            r = await c.get(href, follow_redirects=False)
            st = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))["state"]
            r = await c.get(f"/dang-nhap/google/ve?code=x&state={st}", follow_redirects=False)
            assert r.status_code == 303 and r.headers["location"] == tiep
            t = (await c.get(tiep)).text
            assert "Tiếp tục với tên Mẹ" in t                                      # về đúng màn kết nối, một bấm
    chay(f())


def test_tiep_khong_chuyen_huong_mo():
    for x in ("https://evil.example", "//evil.example", "/\\evil", "/admin", "", None):
        assert dang_nhap_mxh.tiep_an_toan(x) == "/phu-huynh"
    assert dang_nhap_mxh.tiep_an_toan("/authorize?client_id=a") == "/authorize?client_id=a"


# ---------------------------------------------------------------- chọn con đầu buổi (widget)

def test_choose_learner_mot_con_vao_thang_hai_con_hien_the(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            from test_chatgpt import ma_cua, ma_ph
            dn = ma_cua("Na")                                                       # một con
            tok = (await lay_token(c, dn))[0]["access_token"]
            r = await tool(c, tok, "choose_learner")
            sc = _sc(r)
            assert sc["tinh_trang"] == "mot_con" and sc["da_chon"] and "KHÔNG hỏi lại ai học" in r["content"][0]["text"]
            ph = ma_ph("Mẹ Bống")
            tok = (await lay_token(c, ph))[0]["access_token"]
            chu = kho.doc_tk(ph)["hv"]
            kho.them_ho_so(chu, "Bống")
            kho.them_ho_so(chu, "Tí")
            kho.chon_ho_so(chu, kho.ds_ho_so(chu)[1]["id"])
            r = await tool(c, tok, "choose_learner")
            sc = _sc(r)
            assert sc["tinh_trang"] == "chon" and sc["phu_huynh"] == "Mẹ Bống"
            assert [(x["ten"], x["chu_cai"], x["dang_hoc"]) for x in sc["con"]] == [("Bống", "B", False), ("Tí", "T", True)]
            t = r["content"][0]["text"]
            assert "CHỜ" in t and "Hôm nay ai học: Bống hay Tí?" in t and "switch_learner" in t   # dự phòng bằng chữ
            # widget gọi switch_learner(name=<id>) — khớp theo ID
            _sc(await tool(c, tok, "switch_learner", {"name": sc["con"][0]["id"]}))
            assert kho.ho_so_dang(chu) == sc["con"][0]["id"]
            lst = (await __import__("test_chatgpt").goi(c, tok, "tools/list")).json()["result"]["tools"]
            t = next(x for x in lst if x["name"] == "choose_learner")
            assert t["_meta"]["openai/outputTemplate"] == mcp_hoc.CHON_URI and "Start of an AiiRob study session" in t["description"] and "EVERY conversation" not in t["description"]
            res = (await __import__("test_chatgpt").goi(c, tok, "resources/read", {"uri": mcp_hoc.CHON_URI})).json()
            assert "switch_learner" in res["result"]["contents"][0]["text"]
    chay(f())


def test_widget_chon_con_dung_giao_thuc_va_khong_goi_mang():
    h = (HERE / "widget" / "chon_con.html").read_text("utf-8")
    assert '"ui/initialize"' in h and '"tools/call"' in h and '"ui/message"' in h and "sendFollowUpMessage" in h
    assert 'goiTool("switch_learner", { name: c.id })' in h and 'goiTool("add_learner"' in h
    assert "fetch(" not in h and "XMLHttpRequest" not in h and ".innerHTML" not in h
    assert "min-height: 76px" in h                                                # thẻ to, dễ bấm trên điện thoại
    vc = json.loads((HERE / "vercel.json").read_text())
    assert "widget/chon_con.html" in vc["functions"]["api/index.py"]["includeFiles"]
    assert "choose_learner" in mcp_hoc.HUONG_DAN and mcp_hoc.HUONG_DAN.startswith("MỞ ĐẦU BUỔI HỌC VỚI AIIROB")
    sk = (HERE / "chatgpt" / "plugin" / "skills" / "hoc-theo-khoa" / "SKILL.md").read_text("utf-8")
    assert "choose_learner" in sk and "Con là" in sk


# ---------------------------------------------------------------- định vị 13+

CAM = ("8 tuổi", "8–15", "8-15", "8–12", "8–10", "dưới 13", "trẻ nhỏ", "6 tuổi", "Bé 6")
TEP_HIEN = ["gioi_thieu.html", "trang_oauth.py", "trang_phu_huynh.py", "trang_onboard.py", "trang_huong_dan.py",
            "trang_phu.py", "trang_thanh_toan.py", "trang_chon_khoa.py", "giao_dien.py", "mcp_hoc.py", "mcp_soan.py",
            "goi_y.py", "admin.html", "README.md", "widget/chon_con.html", "chatgpt/plugin/plugin.json",
            "chatgpt/plugin/skills/hoc-theo-khoa/SKILL.md", "chatgpt/plugin/skills/soan-khoa/SKILL.md",
            "gia_su.py", "ai_danh_gia.py", "docs/HOC-TRONG-APP.md"]


def test_khong_cho_nao_ghi_doi_tuong_duoi_13():
    gap = [(f, x) for f in TEP_HIEN for x in CAM
           if re.search(r"(?<![\d–-])" + re.escape(x), (HERE / f).read_text("utf-8"))]          # «18 tuổi» không tính
    assert gap == []


def _chu_hien(html: str) -> str:
    html = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S)
    return re.sub(r"<[^>]+>", " ", html)


def test_trang_noi_13_tuoi_va_phu_huynh_khong_con_be(ung_dung):
    with _tc(ung_dung) as tc:
        trang = {d: _chu_hien(tc.get(d).text) for d in ("/", "/dang-nhap", "/phu-huynh", "/huong-dan", "/quyen-rieng-tu",
                                                         "/dieu-khoan")}
    for d, t in trang.items():
        assert not re.search(r"(?<![\wÀ-ỹ])[Bb]é(?![\wÀ-ỹ])", t), d
        assert "học viên" not in t.lower() or d == "/huong-dan", d
    assert "từ 13 tuổi" in trang["/"] and "từ 13 tuổi" in trang["/dang-nhap"]
    dk = trang["/dieu-khoan"]
    assert "phụ huynh hoặc người lớn" in dk and "từ 13 tuổi" in dk
    assert "email hoặc số điện thoại" in trang["/quyen-rieng-tu"] and "Google" in trang["/quyen-rieng-tu"]


# ---------------------------------------------------------------- SePay: gói theo con, phụ huynh trả

def test_goi_gia_dinh_theo_phu_huynh(ung_dung):
    tk = kho.dang_ky_ph("Chị Mai", "mai@gmail.com", "matkhau1")
    kho.them_ho_so(tk["hv"], "Na")
    kho.them_ho_so(tk["hv"], "Bin")
    assert [h["ten"] for h in thu_tien.nguoi_hoc_cua(tk["hv"])] == ["Na", "Bin"]
    assert [x["ten"] for x in thu_tien.bang_nguoi_hoc()] == ["Chị Mai"]             # gói theo PHỤ HUYNH, mỗi nhà một hàng
