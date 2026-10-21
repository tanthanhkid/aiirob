"""Bịt lỗ gộp tài khoản Google/Facebook theo email (Thanh 18/10 tối «ok»).

Lỗ: đăng ký email + mật khẩu chưa có OTP (`email_xac_minh=False`), còn đăng nhập Google/FB trùng email thì GỘP vào tài khoản
có sẵn ⇒ kẻ đăng ký trước bằng email người khác (mật khẩu của hắn) dùng chung tài khoản với chủ email thật, thấy con nhau.

Sửa: trùng tài khoản CHƯA xác minh ⇒ tài khoản cũ cất sang `chua-xac-minh.<email>.<thời điểm>` (khoá, giữ dữ liệu), khoá
email nhận tài khoản MỚI cho người Google/FB xác minh; token/cookie cũ chết. Đã xác minh ⇒ vẫn gộp; giáo viên ⇒ vẫn chặn.
"""
import urllib.parse

import pytest

import dang_nhap_mxh
import kho
from test_chatgpt import MK, chay, goi, khach, lay_token, tool, ung_dung  # noqa: F401  (fixture)

EMAIL = "lan@gmail.com"


def _tc(app):
    from starlette.testclient import TestClient
    return TestClient(app, base_url="https://hoc.example.test")


def _bat_mxh(monkeypatch):
    for k in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "FACEBOOK_APP_ID", "FACEBOOK_APP_SECRET"):
        monkeypatch.setenv(k, "thu-" + k.lower())


def _google_web(tc, monkeypatch, sub, email, ten="Lan Nguyễn"):
    """Đi trọn luồng web Google (doi_code giả) → phản hồi callback."""
    monkeypatch.setattr(dang_nhap_mxh, "doi_code", lambda nha, code: {"sub": sub, "email": email, "ten": ten})
    r = tc.get("/dang-nhap/google?tiep=/phu-huynh", follow_redirects=False)
    st = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))["state"]
    return tc.get(f"/dang-nhap/google/ve?code=c&state={st}", follow_redirects=False)


def test_ke_dang_ky_truoc_roi_chu_that_google_thi_tach_han(ung_dung, monkeypatch):
    _bat_mxh(monkeypatch)
    # kẻ xấu đăng ký trước bằng email của Lan, mật khẩu của hắn, thêm con, có tiến độ, liên kết Facebook của hắn
    xau = kho.dang_ky_ph("Kẻ Xấu", EMAIL, MK)
    assert xau["email_xac_minh"] is False and xau["nguon"] == "tu_dang_ky"
    chu_x = xau["hv"]
    con_x = kho.them_ho_so(chu_x, "ConXau")["id"]
    kho.ghi_td(con_x, "EN-T", 1, False, {"nut": "n01", "nhan": "dung", "luc": "2026-10-18 10:00:00"})
    t = kho.doc_tk(EMAIL)
    t["lien_ket"] = {"facebook": "fb-xau"}
    kho._ghi_json(kho._p_tk(EMAIL), t)
    kho._ghi_json(kho._p_lien_ket("facebook", "fb-xau"), {"tk": EMAIL, "luc": kho.bay_gio()})

    async def lay():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, EMAIL))[0]
            ten = str(await tool(c, tok["access_token"], "list_learners"))
            assert "ConXau" in ten                                              # token của kẻ xấu đang chạy
            return tok
    tok_xau = chay(lay())

    with _tc(ung_dung) as tc_xau:                                               # kẻ xấu đang đăng nhập web
        assert tc_xau.post("/phu-huynh", data={"buoc": "tk", "ten_dn": EMAIL, "mat_khau": MK},
                           follow_redirects=False).status_code == 303
        assert "ConXau" in tc_xau.get("/phu-huynh").text

        # chủ thật bấm «Tiếp tục với Google»
        with _tc(ung_dung) as tc:
            r = _google_web(tc, monkeypatch, "g-lan-that", EMAIL)
            assert r.status_code == 303 and "dulich_hv" in r.headers["set-cookie"]
            moi = kho.doc_tk(EMAIL)
            assert moi["hv"] != chu_x and moi["email_xac_minh"] is True and moi["nguon"] == "google"
            assert moi["lien_ket"] == {"google": "g-lan-that"} and moi["mat_khau"] == ""
            trang = tc.get("/phu-huynh").text
            assert "ConXau" not in trang and con_x not in trang                  # chủ thật KHÔNG thấy con kẻ xấu
            assert kho.ds_ho_so(moi["hv"]) == []
            with kho.voi_ai(kho.phu_huynh(moi["hv"])):
                with pytest.raises(kho.KhongThay):
                    kho.con_cua(con_x)
                with pytest.raises(kho.KhongThay):
                    kho.doc_td(con_x, "EN-T")

        # cookie web của kẻ xấu chết
        trang = tc_xau.get("/phu-huynh").text
        assert "ConXau" not in trang

    # kẻ xấu không đăng nhập được bằng mật khẩu nữa
    assert kho.dang_nhap_tk(EMAIL, MK) is None
    # tài khoản cũ được CẤT nguyên vẹn, đang khoá
    cat = [t for t in kho.ds_tk() if t["ten_dang_nhap"].startswith(kho.TIEN_TO_CAT)]
    assert len(cat) == 1 and cat[0]["hv"] == chu_x and cat[0]["trang_thai"] == "khoa" and cat[0]["khoa_goc"] == EMAIL
    khoa_cat = cat[0]["ten_dang_nhap"]
    assert kho.dang_nhap_tk(khoa_cat, MK) is None
    assert [h["id"] for h in kho.ds_ho_so(chu_x)] == [con_x] and kho.doc_td(con_x, "EN-T")["nut_i"] == 1
    # liên kết Facebook của tài khoản cũ đi theo khoá mới (không trỏ sang tài khoản của chủ thật)
    t_fb = kho.dang_nhap_mxh("facebook", "fb-xau", None, "x")
    assert t_fb["ten_dang_nhap"] == khoa_cat and t_fb["trang_thai"] == "khoa"
    # quản trị thấy cảnh báo
    cb = [c for c in kho.ds_canh_bao() if c["ma"] == "tk_chua_xac_minh"]
    assert len(cb) == 1 and khoa_cat in cb[0]["chi_tiet"] and cb[0]["muc"] == "cao"

    async def thu():
        async with khach(ung_dung) as c:
            # token MCP cũ (đã nhớ «còn hiệu lực» trong RAM ở lượt trên) bị từ chối ngay ở cửa
            r = await goi(c, tok_xau["access_token"], "tools/list")
            assert r.status_code == 401 and 'error="invalid_token"' in r.headers["www-authenticate"]
            r = await c.post("/token", data={"grant_type": "refresh_token", "refresh_token": tok_xau["refresh_token"],
                                             "client_id": "x"})
            assert r.status_code in (400, 401)
    chay(thu())


def test_refresh_token_cu_bi_tu_choi(ung_dung, monkeypatch):
    """Refresh với đúng client_id (không chỉ client sai) cũng bị từ chối sau khi đổi chủ."""
    xau = kho.dang_ky_ph("Kẻ Xấu", EMAIL, MK)

    async def f():
        async with khach(ung_dung) as c:
            tok, cid, _code, _ver = await lay_token(c, EMAIL)
            kho.dang_nhap_mxh("google", "g-that", EMAIL, "Lan")
            assert kho.doc_tk(EMAIL)["hv"] != xau["hv"]
            r = await c.post("/token", data={"grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
                                             "client_id": cid})
            assert r.status_code == 400 and r.json()["error"] == "invalid_grant"
            assert (await goi(c, tok["access_token"], "tools/list")).status_code == 401
    chay(f())


def test_da_xac_minh_van_gop(ung_dung):
    t1 = kho.dang_nhap_mxh("facebook", "f-mai", "mai@gmail.com", "Mai")          # FB xác minh email trước
    assert t1["email_xac_minh"] is True
    t2 = kho.dang_nhap_mxh("google", "g-mai", "MAI@gmail.com", "Mai")
    assert t2["hv"] == t1["hv"] and t2["lien_ket"] == {"facebook": "f-mai", "google": "g-mai"}
    assert not [t for t in kho.ds_tk() if t["ten_dang_nhap"].startswith(kho.TIEN_TO_CAT)]
    assert not [c for c in kho.ds_canh_bao() if c["ma"] == "tk_chua_xac_minh"]


def test_giao_vien_van_chan(ung_dung):
    kho.tao_tk("co.lan@aiilab.vn", MK, "giao_vien", "Cô Lan")
    with pytest.raises(ValueError, match="giáo viên"):
        kho.dang_nhap_mxh("google", "555", "co.lan@aiilab.vn", "Cô Lan")
    assert kho.doc_tk("co.lan@aiilab.vn")["vai"] == "giao_vien"
    assert kho.dang_nhap_tk("co.lan@aiilab.vn", MK) is not None


def test_dang_ky_email_cua_tai_khoan_google_bao_da_co(ung_dung):
    kho.dang_nhap_mxh("google", "g1", "hoa@gmail.com", "Hoa")
    with pytest.raises(ValueError, match="đã có tài khoản"):
        kho.dang_ky_ph("Kẻ Xấu", "hoa@gmail.com", MK)
    assert kho.doc_tk("hoa@gmail.com")["email_xac_minh"] is True


def test_khong_email_va_sdt_khong_dung(ung_dung):
    sdt = kho.dang_ky_ph("Bố Tí", "0912 345 678", MK)                            # SĐT chưa xác minh: không liên quan
    t = kho.dang_nhap_mxh("facebook", "99887766", None, "Bố Tí")                  # FB không cho email: khoá fb.<id>
    assert t["ten_dang_nhap"] == "fb.99887766" and t["hv"] != sdt["hv"]
    assert kho.dang_nhap_tk("0912345678", MK)["hv"] == sdt["hv"]
    assert kho.dang_nhap_mxh("facebook", "99887766", None, "Bố Tí")["hv"] == t["hv"]   # lần sau: theo liên kết


def test_ke_dang_ky_chen_vao_khe_vua_cat_khong_duoc_gop(ung_dung, monkeypatch):
    """Kẻ xấu đăng ký lại đúng lúc khoá email vừa trống: lượt Google đó báo thử lại (KHÔNG gộp, không đánh dấu xác minh
    tài khoản của hắn); lượt sau cất tiếp tài khoản đó và chủ thật nhận khoá email."""
    kho.dang_ky_ph("Kẻ Xấu", EMAIL, MK)
    chen = []

    def chen_vao(ten_dn):
        if not chen:
            chen.append(kho.dang_ky_ph("Kẻ Xấu 2", EMAIL, MK + "2"))
    monkeypatch.setattr(kho, "NGHE_DOI_TK", kho.NGHE_DOI_TK + [chen_vao])
    with pytest.raises(ValueError, match="thử lại"):
        kho.dang_nhap_mxh("google", "g-that", EMAIL, "Lan")
    t = kho.doc_tk(EMAIL)
    assert t["hv"] == chen[0]["hv"] and t["email_xac_minh"] is False and "lien_ket" not in t
    t = kho.dang_nhap_mxh("google", "g-that", EMAIL, "Lan")
    assert t["email_xac_minh"] is True and t["hv"] != chen[0]["hv"] and kho.dang_nhap_tk(EMAIL, MK + "2") is None
    assert len([x for x in kho.ds_tk() if x["ten_dang_nhap"].startswith(kho.TIEN_TO_CAT)]) == 2


def test_cat_tai_khoan_song_song_khong_xoa_tai_khoan_da_xac_minh_vua_tao(ung_dung):
    """Codex P1 #171: hai lượt đăng nhập Google cùng email tới song song. Lượt 1 cất tài khoản chưa xác minh và tạo tài khoản ĐÃ xác minh
    ở khoá email; lượt 2 (cầm bản chụp cũ) không được xoá tài khoản vừa tạo đó."""
    xau = kho.dang_ky_ph("Kẻ Xấu", EMAIL, MK)
    cu = kho.doc_tk(EMAIL)
    moi1 = kho.cat_tk_chua_xac_minh(EMAIL, cu, "lượt 1")
    kho.tao_tk(EMAIL, None, "phu_huynh", "Lan", them={"nguon": "google", "email_xac_minh": True})
    hv_that = kho.doc_tk(EMAIL)["hv"]
    assert hv_that != xau["hv"]
    moi2 = kho.cat_tk_chua_xac_minh(EMAIL, cu, "lượt 2")            # lượt song song, bản chụp cũ
    assert moi2 == moi1
    t = kho.doc_tk(EMAIL)
    assert t and t["hv"] == hv_that and t["email_xac_minh"] is True
    assert kho.doc_tk(moi1)["hv"] == xau["hv"]                     # bản cất vẫn còn (khoá, giữ dữ liệu)


def test_cat_tai_khoan_do_dang_lan_sau_lam_tiep(ung_dung, monkeypatch):
    """Codex #213: bản cất đã ghi nhưng chết trước khi gỡ khoá email ⇒ mọi lần sau từng return sớm, chủ email thật kẹt mãi «có lượt đăng ký
    khác». Nay khoá email vẫn đúng bản chưa xác minh đó thì làm tiếp."""
    import luu_tru
    kho.dang_ky_ph("Kẻ Xấu", EMAIL, MK)
    cu = kho.doc_tk(EMAIL)
    that, lan = kho._xoa, {"n": 0}

    def xoa(p):
        if p == kho._p_tk(EMAIL) and lan["n"] == 0:
            lan["n"] += 1
            raise luu_tru.LoiLuu("Redis rớt")
        return that(p)
    monkeypatch.setattr(kho, "_xoa", xoa)
    with pytest.raises(luu_tru.LoiLuu):
        kho.cat_tk_chua_xac_minh(EMAIL, cu, "lượt 1")
    assert kho.doc_tk(EMAIL)                                         # cất dở: khoá email còn
    moi = kho.cat_tk_chua_xac_minh(EMAIL, cu, "lượt 2")
    assert kho.doc_tk(EMAIL) is None and kho.doc_tk(moi)["hv"] == cu["hv"]
