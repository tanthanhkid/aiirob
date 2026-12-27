"""API JSON cho app di động phụ huynh `/api/m/*` (api_m.py, docs/MOBILE.md): phiên Bearer, cách ly gia đình, OAuth cho app
(PKCE + mã một lần), xoá tài khoản (Apple 5.1.1(v))."""
import base64
import hashlib
import json
import pathlib
import urllib.parse

import pytest

import dang_nhap_mxh
import kho
import oauth
from test_chatgpt import MK, ung_dung  # noqa: F401  (fixture)


def _tc(app):
    from starlette.testclient import TestClient
    return TestClient(app, base_url="https://hoc.example.test")


def _thach(v: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()


def _dk(c, ten="Chị An", dn="an@gmail.com"):
    """Tài khoản có sẵn + phiên app. Email dựng thẳng trong kho (chưa xác minh, như tài khoản cũ): API chỉ tạo email qua mã (#310)."""
    if "@" not in dn:
        r = c.post("/api/m/dang-ky", json={"ten": ten, "dinhDanh": dn, "mk": MK})
        assert r.status_code == 200, r.text
        return r.json()
    import api_m
    return api_m._phien(kho.doc_tk(kho.dang_ky_ph(ten, dn, MK)["ten_dang_nhap"]), True)


def _h(tok):
    return {"Authorization": f"Bearer {tok}"}


def _bat_mxh(monkeypatch):
    for k in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "FACEBOOK_APP_ID", "FACEBOOK_APP_SECRET"):
        monkeypatch.setenv(k, "thu-" + k.lower())


def test_cau_hinh_khong_can_dang_nhap(ung_dung, monkeypatch):
    for k in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "FACEBOOK_APP_ID", "FACEBOOK_APP_SECRET"):
        monkeypatch.delenv(k, raising=False)
    with _tc(ung_dung) as c:
        j = c.get("/api/m/cau-hinh").json()
        assert j["oauth"] == [] and j["thuTien"] is False and j["web"] == oauth.goc() and j["mcp"] == oauth.goc() + "/mcp"
        _bat_mxh(monkeypatch)
        assert c.get("/api/m/cau-hinh").json()["oauth"] == ["google", "facebook"]


def test_dang_ky_toi_them_con_gia_dinh_chon_khoa_lop(ung_dung):
    with _tc(ung_dung) as c:
        j = _dk(c)
        assert j["moi"] is True and j["ph"]["ten"] == "Chị An" and j["ph"]["tenDangNhap"] == "an@gmail.com"
        tok = j["token"]
        t = c.get("/api/m/toi", headers=_h(tok)).json()
        assert t["soCon"] == 0 and t["ketNoi"] == {"daKetNoi": False, "client": None} and t["ph"]["id"] == j["ph"]["id"]
        r = c.post("/api/m/con", json={"ten": "Na, Bin"}, headers=_h(tok))
        assert r.status_code == 200 and [x["ten"] for x in r.json()["moi"]] == ["Na", "Bin"] and r.json()["loi"] == []
        assert c.post("/api/m/con", json={"ten": "Na"}, headers=_h(tok)).status_code == 400      # trùng tên
        assert c.get("/api/m/toi", headers=_h(tok)).json()["soCon"] == 2
        g = c.get("/api/m/gia-dinh", headers=_h(tok)).json()["con"]
        assert [x["ten"] for x in g] == ["Na", "Bin"]
        na = g[0]
        assert set(na) == {"id", "ten", "avatar", "lop", "chon", "hien", "khoa", "lanCuoi", "cauHoc", "goi", "diemThuong", "dangHoc"}
        assert na["hien"] is None and na["cauHoc"] is None and na["goi"] is None and na["lop"] == []
        assert {k["ma"] for k in na["khoa"]} >= {"EN-T", "EN-KS"}
        assert set(na["khoa"][0]) == {"ma", "ten", "ngay", "soNgay", "daHoc", "xong", "lanCuoi", "ngayXong",
                                         "mon", "tuoiTu", "tuoiDen", "phutBuoi"}
        # chọn khoá
        r = c.post(f"/api/m/con/{na['id']}/khoa", json={"ma": "EN-KS"}, headers=_h(tok))
        assert r.status_code == 200 and r.json()["ok"] is True and "Khách sạn" in r.json()["bao"]
        na2 = c.get("/api/m/gia-dinh", headers=_h(tok)).json()["con"][0]
        assert na2["chon"] == "EN-KS" and na2["hien"]["ma"] == "EN-KS" and "Na" in na2["cauHoc"] and "Khách sạn" in na2["cauHoc"]
        assert c.post(f"/api/m/con/{na['id']}/khoa", json={"ma": "khong-co"}, headers=_h(tok)).status_code == 400
        # lớp: mã sai 400, mã đúng vào được
        r = c.post(f"/api/m/con/{na['id']}/lop", json={"maLop": "SAI1-SAI2"}, headers=_h(tok))
        assert r.status_code == 400 and r.json()["error"] == "ma_lop_sai" and r.json()["message"]
        lop = kho.tao_lop("Lớp thử", ["EN-T"], so_cho=5)
        r = c.post(f"/api/m/con/{na['id']}/lop", json={"maLop": lop["ma"]}, headers=_h(tok))
        assert r.status_code == 200 and r.json() == {"ok": True}
        assert c.get("/api/m/gia-dinh", headers=_h(tok)).json()["con"][0]["lop"] == [{"ma": lop["ma"], "ten": "Lớp thử"}]
        # gói + iap + đăng xuất
        gj = c.get("/api/m/goi", headers=_h(tok)).json()
        assert gj["thuTien"] is False and gj["goi"] == [] and [x["ten"] for x in gj["con"]] == ["Na", "Bin"]
        assert gj["phuThu"] == {"tuCon": 6, "giaCon": 25_000, "soConThem": 0, "tienThang": 0}
        assert gj["giaWeb"] == {"thang": 49_000, "nam": 490_000} and gj["giaApp"] == {"thang": 59_000, "nam": 590_000}
        assert gj["gd"] is None                                       # chưa thu tiền ⇒ chưa có trạng thái gói
        r = c.post("/api/m/goi/iap", json={}, headers=_h(tok))
        assert r.status_code == 503 and r.json()["error"] == "chua_bat"
        assert c.post("/api/m/dang-xuat", json={}, headers=_h(tok)).json() == {"ok": True}
        # đăng nhập lại bằng mật khẩu
        r = c.post("/api/m/dang-nhap", json={"dinhDanh": "AN@gmail.com", "mk": MK})
        assert r.status_code == 200 and r.json()["moi"] is False and r.json()["ph"]["id"] == j["ph"]["id"]
        assert c.get("/api/m/toi", headers=_h(r.json()["token"])).status_code == 200


def test_goi_khi_dang_thu(ung_dung, monkeypatch):
    from test_thu_tien import _bat, app_tt  # noqa: F401
    monkeypatch.setenv("SEPAY_WEBHOOK_KEY", "k")
    monkeypatch.setenv("SEPAY_SO_TK", "0123456789")
    monkeypatch.setenv("SEPAY_NGAN_HANG", "MBBank")
    _bat()
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        c.post("/api/m/con", json={"ten": "Na"}, headers=_h(tok))
        assert c.get("/api/m/cau-hinh").json()["thuTien"] is True
        gj = c.get("/api/m/goi", headers=_h(tok)).json()
        assert gj["thuTien"] is True and [g["soThang"] for g in gj["goi"]] == [1, 3, 6, 12]
        assert gj["con"][0]["conHan"] is None
        assert gj["gd"]["trangThai"] == "dung_thu" and gj["gd"]["han"] is None and gj["gd"]["conNgay"] is not None
        goi = c.get("/api/m/gia-dinh", headers=_h(tok)).json()["con"][0]["goi"]
        assert goi["trangThai"] == "dung_thu" and goi["conNgay"] is not None
        import thu_tien as tt
        chu = kho.doc_tk("an@gmail.com")["hv"]
        tt.cong_han(chu, 1, nguon="test")                             # gói gia đình ⇒ mọi con cùng hạn (app cũ đọc conHan)
        gj = c.get("/api/m/goi", headers=_h(tok)).json()
        assert gj["gd"]["trangThai"] == "hieu_luc" and gj["gd"]["han"] and gj["con"][0]["conHan"] == gj["gd"]["han"]
        assert c.get("/api/m/gia-dinh", headers=_h(tok)).json()["con"][0]["goi"]["trangThai"] == "hieu_luc"


def test_dang_nhap_sai_va_khoa(ung_dung):
    with _tc(ung_dung) as c:
        _dk(c)
        r = c.post("/api/m/dang-nhap", json={"dinhDanh": "an@gmail.com", "mk": "sai-het"})
        assert r.status_code == 401 and r.json()["error"] == "sai_dang_nhap"
        for _ in range(oauth.SAI_TOI_DA):             # cùng ngưỡng khoá theo tên đăng nhập như web
            r = c.post("/api/m/dang-nhap", json={"dinhDanh": "an@gmail.com", "mk": "sai-het"})
        assert r.status_code == 429 and r.json()["error"] == "qua_nhieu_lan"
        r = c.post("/api/m/dang-nhap", json={"dinhDanh": "an@gmail.com", "mk": MK})
        assert r.status_code == 429


def test_khong_token_token_rac_va_giao_vien(ung_dung):
    gv = kho.tao_tk("co.xuan@gmail.com", MK, "giao_vien", "Cô Xuân")
    with _tc(ung_dung) as c:
        for duong in ("toi", "gia-dinh", "goi"):
            assert c.get(f"/api/m/{duong}").status_code == 401
            assert c.get(f"/api/m/{duong}", headers=_h("rac.rac.rac")).status_code == 401
        r = c.post("/api/m/con", json={"ten": "X"}, headers=_h("x"))
        assert r.status_code == 401 and r.json()["error"] == "chua_dang_nhap"
        # token loại khác (cookie nhớ) không dùng làm token app được
        _dk(c)
        tk = kho.doc_tk("an@gmail.com")
        ai = {"hv": tk["hv"], "mm": oauth.dau_tk(tk), "tk": tk["ten_dang_nhap"]}
        assert c.get("/api/m/toi", headers=_h(oauth.ky(ai, "nho", 600))).status_code == 401
        # giáo viên: đăng nhập 403, token app giả mạo cho giáo viên cũng 403
        r = c.post("/api/m/dang-nhap", json={"dinhDanh": "co.xuan@gmail.com", "mk": MK})
        assert r.status_code == 403 and r.json()["error"] == "giao_vien"
        assert "/giao-vien" in r.json()["message"]
        g = kho.doc_tk("co.xuan@gmail.com")
        tok = oauth.ky({"gv": g["gv"], "mm": oauth.dau_tk(g), "tk": g["ten_dang_nhap"]}, "app", 600)
        r = c.get("/api/m/toi", headers=_h(tok))
        assert r.status_code == 403 and r.json()["error"] == "giao_vien"
    assert gv["gv"]


def test_doi_mat_khau_thi_token_cu_het(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        assert c.get("/api/m/toi", headers=_h(tok)).status_code == 200
        kho.doi_mk_tk("an@gmail.com", "mat-khau-moi-1")
        oauth._MA_RAM.clear()                      # trong tiến trình thật hết sau NHO_MA giây
        assert c.get("/api/m/toi", headers=_h(tok)).status_code == 401


def test_cach_ly_hai_gia_dinh(ung_dung):
    with _tc(ung_dung) as c:
        ta = _dk(c, "Chị An", "an@gmail.com")["token"]
        tb = _dk(c, "Anh Bảo", "bao@gmail.com")["token"]
        c.post("/api/m/con", json={"ten": "Na"}, headers=_h(ta))
        c.post("/api/m/con", json={"ten": "Tí"}, headers=_h(tb))
        na = c.get("/api/m/gia-dinh", headers=_h(ta)).json()["con"][0]["id"]
        ti = c.get("/api/m/gia-dinh", headers=_h(tb)).json()["con"][0]["id"]
        gd_a = c.get("/api/m/gia-dinh", headers=_h(ta)).json()["con"]
        assert ti not in json.dumps(gd_a) and "Tí" not in json.dumps(gd_a)
        truoc = (kho.doc_hv(ti), kho.doc_khoa_chon(ti))
        lop = kho.tao_lop("Lớp thử", ["EN-T"], so_cho=5)
        r = c.post(f"/api/m/con/{ti}/khoa", json={"ma": "EN-T"}, headers=_h(ta))
        assert r.status_code == 404 and r.json()["error"] == "khong_thay"
        r = c.post(f"/api/m/con/{ti}/lop", json={"maLop": lop["ma"]}, headers=_h(ta))
        assert r.status_code == 404
        assert c.post("/api/m/con/hv-zzzzzz/khoa", json={"ma": "EN-T"}, headers=_h(ta)).status_code == 404   # ID bịa: cùng lỗi
        assert (kho.doc_hv(ti), kho.doc_khoa_chon(ti)) == truoc
        assert c.post(f"/api/m/con/{na}/khoa", json={"ma": "EN-T"}, headers=_h(ta)).status_code == 200
        assert c.post(f"/api/m/con/{na}/khoa", json={"ma": "EN-T"}, headers=_h(tb)).status_code == 404


def test_oauth_app_den_hop_le(ung_dung, monkeypatch):
    _bat_mxh(monkeypatch)
    v = "v" * 50
    q = lambda den, **t: urllib.parse.urlencode({"ve": "app", "den": den, "thach": _thach(v), **t})  # noqa: E731
    with _tc(ung_dung) as c:
        assert c.get("/dang-nhap/google?" + q("https://evil.example/x"), follow_redirects=False).status_code == 400
        assert c.get("/dang-nhap/google?" + q("javascript:alert(1)"), follow_redirects=False).status_code == 400
        assert c.get("/dang-nhap/google?" + urllib.parse.urlencode({"ve": "app", "den": "aiirob://x"}),
                     follow_redirects=False).status_code == 400                          # thiếu thách thức
        assert c.get("/dang-nhap/google?" + q("aiirob://dang-nhap"), follow_redirects=False).status_code == 302
        monkeypatch.setenv("VERCEL_ENV", "preview")
        assert c.get("/dang-nhap/google?" + q("exp://192.168.1.2:8081/--/dn"), follow_redirects=False).status_code == 302
        monkeypatch.setenv("VERCEL_ENV", "production")
        assert c.get("/dang-nhap/google?" + q("exp://192.168.1.2:8081/--/dn"), follow_redirects=False).status_code == 400


def _google_app(c, monkeypatch, sub, email, den, v, ten="Lan"):
    monkeypatch.setattr(dang_nhap_mxh, "doi_code", lambda nha, code: {"sub": sub, "email": email, "ten": ten})
    r = c.get("/dang-nhap/google?" + urllib.parse.urlencode({"ve": "app", "den": den, "thach": _thach(v)}),
              follow_redirects=False)
    st = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))["state"]
    return c.get(f"/dang-nhap/google/ve?code=c&state={st}", follow_redirects=False)


def test_oauth_app_luong_day_du_va_ma_mot_lan(ung_dung, monkeypatch):
    _bat_mxh(monkeypatch)
    v = "verifier-" + "x" * 40
    with _tc(ung_dung) as c:
        r = _google_app(c, monkeypatch, "g-1", "lan@gmail.com", "aiirob://dang-nhap", v)
        assert r.status_code == 303 and "dulich_hv" not in r.headers.get("set-cookie", "")    # KHÔNG đặt cookie phiên
        loc = urllib.parse.urlsplit(r.headers["location"])
        assert loc.scheme == "aiirob"
        q = dict(urllib.parse.parse_qsl(loc.query))
        assert q["moi"] == "1" and q["ma"]
        # verifier sai → 401 (và mã coi như đã lộ: dùng đúng verifier sau đó cũng không được)
        r = c.post("/api/m/oauth/doi", json={"ma": q["ma"], "verifier": "sai"})
        assert r.status_code == 401 and r.json()["error"] == "ma_sai"
        assert c.post("/api/m/oauth/doi", json={"ma": q["ma"], "verifier": v}).status_code == 401
        # lượt mới: đúng verifier → token dùng được; dùng lần hai bị từ chối
        r = _google_app(c, monkeypatch, "g-1", "lan@gmail.com", "aiirob://dang-nhap?a=1", v)
        loc = urllib.parse.urlsplit(r.headers["location"])
        assert loc.query.startswith("a=1&ma=")
        q = dict(urllib.parse.parse_qsl(loc.query))
        assert q["moi"] == "0"                                                  # tài khoản đã có từ lượt trước
        r = c.post("/api/m/oauth/doi", json={"ma": q["ma"], "verifier": v})
        assert r.status_code == 200 and r.json()["moi"] is False and r.json()["ph"]["tenDangNhap"] == "lan@gmail.com"
        assert c.get("/api/m/toi", headers=_h(r.json()["token"])).status_code == 200
        assert c.post("/api/m/oauth/doi", json={"ma": q["ma"], "verifier": v}).status_code == 401
        assert c.post("/api/m/oauth/doi", json={"ma": "rac", "verifier": v}).status_code == 401
        # mã hết hạn
        ma_het = oauth.ky({"hv": "x", "mm": "y", "thach": _thach(v), "moi": False}, "app_ma", -5)
        assert c.post("/api/m/oauth/doi", json={"ma": ma_het, "verifier": v}).status_code == 401


def test_oauth_app_loi_ve_app_va_moi_dung_dau(ung_dung, monkeypatch):
    _bat_mxh(monkeypatch)
    v = "v" * 50
    with _tc(ung_dung) as c:
        # người dùng từ chối ở Google → quay về app kèm ?loi=
        r = c.get("/dang-nhap/google?" + urllib.parse.urlencode({"ve": "app", "den": "aiirob://dn", "thach": _thach(v)}),
                  follow_redirects=False)
        st = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))["state"]
        r = c.get(f"/dang-nhap/google/ve?error=access_denied&state={st}", follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"].startswith("aiirob://dn?loi=")
        # tài khoản email tự đăng ký (chưa xác minh) có sẵn + Google trùng email ⇒ cất, tạo mới ⇒ moi=1
        _dk(c, "Kẻ xấu", "lan@gmail.com")
        r = _google_app(c, monkeypatch, "g-9", "lan@gmail.com", "aiirob://dn", v)
        assert dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))["moi"] == "1"


def test_xoa_tai_khoan(ung_dung):
    with _tc(ung_dung) as c:
        ta, tb = _dk(c, "Chị An", "an@gmail.com"), _dk(c, "Anh Bảo", "bao@gmail.com")
        ha, hb = {"Authorization": "Bearer " + ta["token"]}, {"Authorization": "Bearer " + tb["token"]}
        c.post("/api/m/con", json={"ten": "Na, Bin"}, headers=ha)
        c.post("/api/m/con", json={"ten": "Tí"}, headers=hb)
        na, bin_ = [x["id"] for x in c.get("/api/m/gia-dinh", headers=ha).json()["con"]]
        ti = c.get("/api/m/gia-dinh", headers=hb).json()["con"][0]["id"]
        lop = kho.tao_lop("Lớp thử", ["EN-T"], so_cho=1)
        assert c.post(f"/api/m/con/{na}/lop", json={"maLop": lop["ma"]}, headers=ha).status_code == 200
        import gia_su
        import hoc_app
        for hv in (na, ti):
            hoc_app.cong_diem(hv, 10, "EN-T:n01")                     # điểm thưởng + lịch sử hỏi Rob: dữ liệu của con
            gia_su._them_tin(hv, "EN-T", [{"vai": "con", "noi_dung": "Câu này nghĩa là gì?", "luc": "x", "node": "n01"}])
            kho.ghi_khoa_chon(hv, "EN-T")
            kho.ghi_td(hv, "EN-T", 1, False, {"nut": "n01", "nhan": "dung", "luc": "2026-10-18 10:00:00"})
        kho.sua_ob(f"hv:{ta['ph']['id']}", moc=1)
        chu_a = ta["ph"]["id"]
        # chưa đồng ý → 400, dữ liệu còn
        assert c.post("/api/m/xoa-tai-khoan", json={}, headers=ha).status_code == 400
        assert c.post("/api/m/xoa-tai-khoan", json={"dongY": "true"}, headers=ha).status_code == 400
        assert kho.doc_hv(na)
        truoc_b = (kho.doc_hv(ti), kho.doc_khoa_chon(ti), kho.doc_td(ti, "EN-T"), kho.doc_hv(hb_id := tb["ph"]["id"]))
        r = c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=ha)
        assert r.status_code == 200 and r.json()["ok"] is True
        # token cũ chết, đăng nhập lại không được
        oauth._MA_RAM.clear()
        assert c.get("/api/m/toi", headers=ha).status_code == 401
        assert c.post("/api/m/dang-nhap", json={"dinhDanh": "an@gmail.com", "mk": MK}).status_code == 401
        # dữ liệu A biến mất
        assert kho.doc_hv(chu_a) is None and kho.doc_hv(na) is None and kho.doc_hv(bin_) is None
        assert kho.doc_tk("an@gmail.com") is None and kho.doc_ob(f"hv:{chu_a}") == {}
        assert kho.doc_khoa_chon(na) is None
        assert kho._tep_cua_hv(na) == [] and kho._tep_cua_hv(bin_) == [] and kho._tep_cua_hv(chu_a) == []
        assert hoc_app.diem_thuong(na) == 0 and gia_su.lich_su(na, "EN-T") == []
        assert hoc_app.diem_thuong(ti) == 10 and len(gia_su.lich_su(ti, "EN-T")) == 1    # nhà B không bị đụng
        # chỗ lớp được trả lại: con nhà B vào được lớp 1 chỗ
        assert c.post(f"/api/m/con/{ti}/lop", json={"maLop": lop["ma"]}, headers=hb).status_code == 200
        # nhà B còn nguyên
        assert (kho.doc_hv(ti), kho.doc_khoa_chon(ti), kho.doc_td(ti, "EN-T"), kho.doc_hv(hb_id)) == (
            {**truoc_b[0], "lop": [lop["ma"]], "sua_luc": kho.doc_hv(ti)["sua_luc"]}, *truoc_b[1:])
        assert c.get("/api/m/toi", headers=hb).json()["soCon"] == 1
        # có thể đăng ký lại cùng email, ra tài khoản trống
        j = _dk(c, "An mới", "an@gmail.com")
        assert j["ph"]["id"] != chu_a and c.get("/api/m/toi", headers=_h(j["token"])).json()["soCon"] == 0


def test_xoa_tai_khoan_mxh_go_lien_ket(ung_dung, monkeypatch):
    _bat_mxh(monkeypatch)
    v = "v" * 50
    with _tc(ung_dung) as c:
        r = _google_app(c, monkeypatch, "g-5", "mai@gmail.com", "aiirob://dn", v)
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))
        j = c.post("/api/m/oauth/doi", json={"ma": q["ma"], "verifier": v}).json()
        assert kho._co(kho._p_lien_ket("google", "g-5"))
        r = c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=_h(j["token"]))
        assert r.status_code == 200
        assert not kho._co(kho._p_lien_ket("google", "g-5")) and kho.doc_tk("mai@gmail.com") is None


def test_khong_co_duong_va_json_hong(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        assert c.get("/api/m/khong-co", headers=_h(tok)).status_code == 404
        r = c.post("/api/m/con", content=b"{hong", headers={**_h(tok), "content-type": "application/json"})
        assert r.status_code == 400 and r.json()["error"] == "yeu_cau_sai"
        assert c.get("/api/m/dang-nhap").status_code == 401        # sai phương thức: cần đăng nhập mới tới được 404


def test_xoa_tai_khoan_xoa_ca_ai_nhan_xet_va_luot_gia_su(ung_dung):
    """Rà 5.1.1(v) 21/10: AI nhận xét tuần của con (ai_dg) + lượt AI, lượt và log token gia sư của gia đình cũng phải mất."""
    import ai_danh_gia
    import gia_su
    with _tc(ung_dung) as c:
        ta, tb = _dk(c, "Chị An", "an@gmail.com"), _dk(c, "Anh Bảo", "bao@gmail.com")
        ha, hb = _h(ta["token"]), _h(tb["token"])
        c.post("/api/m/con", json={"ten": "Na"}, headers=ha)
        c.post("/api/m/con", json={"ten": "Tí"}, headers=hb)
        na = c.get("/api/m/gia-dinh", headers=ha).json()["con"][0]["id"]
        ti = c.get("/api/m/gia-dinh", headers=hb).json()["con"][0]["id"]
        a, b = ta["ph"]["id"], tb["ph"]["id"]
        tep = lambda con, chu: [ai_danh_gia._p_dg(con, "2026-W42"), ai_danh_gia._p_luot(chu, "2026-10"),  # noqa: E731
                                gia_su._p_luot(chu), gia_su._p_log(chu, "2026-10")]
        for p in tep(na, a) + tep(ti, b):
            kho._ghi_json(p, {"n": 1})
        assert all(kho._co(p) for p in tep(na, a))
        assert c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=ha).status_code == 200
        assert [p.parent.name for p in tep(na, a) if kho._co(p)] == []
        assert all(kho._co(p) for p in tep(ti, b))                       # nhà B không bị đụng


def test_xoa_tai_khoan_loi_kho_giua_chung_bao_loi_va_xoa_lai_duoc(ung_dung, monkeypatch):
    """Codex P1 #174: lỗi lưu trữ khi xoá (vd Redis rớt lúc xoá trang AI của con) KHÔNG được nuốt rồi báo «đã xoá» — API trả 503,
    tài khoản còn nguyên để bấm xoá lại; lần sau xoá sạch (trang AI của con cũng mất)."""
    import luu_tru
    with _tc(ung_dung) as c:
        t = _dk(c, "Chị An", "an@gmail.com")
        c.post("/api/m/con", json={"ten": "Na"}, headers=_h(t["token"]))
        na = c.get("/api/m/gia-dinh", headers=_h(t["token"])).json()["con"][0]["id"]
        trang = kho._trang_dir() / "tr-na-1.json"
        kho._ghi_json(trang, {"hv": na, "id": "tr-na-1"})
        that = kho._xoa
        lan = {"n": 0}

        def xoa_hong(p):
            if pathlib.Path(p).name == "tr-na-1.json" and lan["n"] == 0:
                lan["n"] += 1
                raise luu_tru.LoiLuu("Redis rớt")
            return that(p)
        monkeypatch.setattr(kho, "_xoa", xoa_hong)
        r = c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=_h(t["token"]))
        assert r.status_code == 503, r.text
        assert kho.doc_tk("an@gmail.com") and kho.doc_hv(t["ph"]["id"])          # chưa báo xong, tài khoản còn để xoá lại
        r = c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=_h(t["token"]))
        assert r.status_code == 200 and r.json()["ok"] is True
        assert not kho._co(trang) and kho.doc_tk("an@gmail.com") is None and kho.doc_hv(na) is None


def _hong_mot_lan(monkeypatch, dieu_kien, loi=None):
    """kho._xoa hỏng ĐÚNG một lần ở tệp thoả `dieu_kien(path)`."""
    import luu_tru
    that, lan = kho._xoa, {"n": 0}

    def xoa(p):
        if dieu_kien(pathlib.Path(p)) and lan["n"] == 0:
            lan["n"] += 1
            raise loi or luu_tru.LoiLuu("Redis rớt")
        return that(p)
    monkeypatch.setattr(kho, "_xoa", xoa)
    return lan


def test_xoa_tai_khoan_hong_o_buoc_tai_khoan_dang_nhap_van_thu_lai_duoc(ung_dung, monkeypatch):
    """Master #213 điểm 1: hỏng lúc xoá tài khoản đăng nhập ⇒ bản ghi chủ CÒN (xoá sau cùng) nên token còn hiệu lực, bấm xoá lại được."""
    with _tc(ung_dung) as c:
        t = _dk(c, "Chị An", "an@gmail.com")
        lan = _hong_mot_lan(monkeypatch, lambda p: p.parent.name == "tai_khoan")
        assert c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=_h(t["token"])).status_code == 503
        assert lan["n"] == 1 and kho.doc_hv(t["ph"]["id"])
        oauth._MA_RAM.clear()
        r = c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=_h(t["token"]))
        assert r.status_code == 200, r.text
        assert kho.doc_tk("an@gmail.com") is None and kho.doc_hv(t["ph"]["id"]) is None


def test_xoa_tai_khoan_hong_o_buoc_cuoi_quan_tri_don_duoc(ung_dung, monkeypatch):
    """Hỏng ở bước cuối (xoá bản ghi chủ, sau khi tài khoản đăng nhập đã xoá): token đã chết; /admin «Dọn xoá dở» xoá nốt bản ghi mồ côi.
    Và bản ghi chủ mất mà tài khoản còn (kiểu hỏng cũ): xoa_tk_ph làm tiếp được, không ValueError."""
    with _tc(ung_dung) as c:
        t = _dk(c, "Chị An", "an@gmail.com")
        chu = t["ph"]["id"]
        _hong_mot_lan(monkeypatch, lambda p: p.parent.name == "hoc_vien" and p.stem == kho.an_toan(chu))
        assert c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=_h(t["token"])).status_code == 503
        assert kho.doc_tk("an@gmail.com") is None and kho.doc_hv(chu)            # còn mỗi bản ghi chủ mồ côi
    assert chu in kho.don_tai_khoan_do()["xong_ban_ghi"] and kho.doc_hv(chu) is None
    with _tc(ung_dung) as c:
        t2 = _dk(c, "Anh Bảo", "bao@gmail.com")
    kho._xoa(kho._p_hv(t2["ph"]["id"]))                                          # bản ghi chủ mất trước, tài khoản còn
    assert t2["ph"]["id"] in kho.don_tai_khoan_do()["xong_tk"] and kho.doc_tk("bao@gmail.com") is None


def test_don_xoa_do_chi_dung_ban_ghi_dang_xoa(ung_dung, monkeypatch):
    """«Dọn xoá dở» CHỈ dọn bản ghi chủ mang dấu `dang_xoa` (xoa_tk_ph đặt trước mọi bước). Bản ghi chủ không có tài khoản đăng nhập
    mà không có dấu — người học admin tạo bằng mã, phụ huynh tạo thẳng trong kho, đăng ký đang dở — không bị đụng."""
    hv_ma = kho.tao_hv("Bé Mã")["id"]                                          # admin «hv_tao»: có mã, không tài khoản
    ph = kho.tao_hv("Mẹ Lan")["id"]
    con = kho.them_ho_so(ph, "Na")["id"]
    with _tc(ung_dung) as c:
        t = _dk(c, "Chị An", "an@gmail.com")
        chu = t["ph"]["id"]
        _hong_mot_lan(monkeypatch, lambda p: p.parent.name == "tai_khoan")     # hỏng giữa chừng: tài khoản đăng nhập còn
        assert c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=_h(t["token"])).status_code == 503
        assert kho.doc_hv(chu)["dang_xoa"] and kho.doc_tk("an@gmail.com")
    r = kho.don_tai_khoan_do()
    assert r == {"xong_tk": [], "xong_ban_ghi": [chu]}
    assert kho.doc_hv(chu) is None and kho.doc_tk("an@gmail.com") is None       # đúng tài khoản đang xoá dở: xoá tới hết
    assert kho.doc_hv(hv_ma) and kho.doc_hv(ph) and kho.doc_hv(con)              # người khác còn nguyên
    assert kho.don_tai_khoan_do() == {"xong_tk": [], "xong_ban_ghi": []}


def test_don_xoa_do_chi_qua_ws_admin(ung_dung, monkeypatch):
    """Nút «Dọn xoá dở» gửi `tk_don_do` qua /ws-admin — chỉ có cookie admin mới mở được kênh này."""
    from starlette.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect
    goi = []
    monkeypatch.setattr(kho, "don_tai_khoan_do", lambda: goi.append(1) or {"xong_tk": [], "xong_ban_ghi": ["x"]})
    with TestClient(ung_dung, base_url="https://testserver") as tc:
        with pytest.raises(WebSocketDisconnect) as e, tc.websocket_connect("wss://testserver/ws-admin") as ws:
            ws.send_json({"type": "tk_don_do"})
            ws.receive_json()
        assert e.value.code == 4401 and not goi
        assert tc.post("/admin/dang-nhap", data={"mk": "mat-khau-admin"}, follow_redirects=False).status_code == 303
        with tc.websocket_connect("wss://testserver/ws-admin") as ws:
            ws.send_json({"type": "tk_don_do"})
            m = ws.receive_json()
            while m.get("type") == "dang":
                m = ws.receive_json()
        assert goi == [1] and m["type"] == "tk_ds" and "1 bản ghi" in m["text"]


def test_xoa_tai_khoan_thu_lai_khong_tra_cho_lop_hai_lan(ung_dung, monkeypatch):
    """Master #213 điểm 3: trả chỗ lớp rồi hỏng khi xoá con ⇒ thử lại KHÔNG trả chỗ lần nữa (dấu một lần / con–lớp)."""
    import luu_tru
    with _tc(ung_dung) as c:
        t = _dk(c, "Chị An", "an@gmail.com")
        c.post("/api/m/con", json={"ten": "Na"}, headers=_h(t["token"]))
        na = c.get("/api/m/gia-dinh", headers=_h(t["token"])).json()["con"][0]["id"]
        lop = kho.tao_lop("Lớp thử", ["EN-T"], so_cho=2)
        assert c.post(f"/api/m/con/{na}/lop", json={"maLop": lop["ma"]}, headers=_h(t["token"])).status_code == 200
        k = f"lop_cho:{kho.chuan_ma(lop['ma'])}"
        assert luu_tru.doc_so(k) == 1
        _hong_mot_lan(monkeypatch, lambda p: p.parent.name == "hoc_vien" and p.stem == kho.an_toan(na))
        assert c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=_h(t["token"])).status_code == 503
        assert luu_tru.doc_so(k) == 0                                           # đã trả một chỗ
        oauth._MA_RAM.clear()
        assert c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=_h(t["token"])).status_code == 200
        assert luu_tru.doc_so(k) == 0 and kho.doc_hv(na) is None                # không trả lần hai (không xuống -1)
        assert not kho._co(kho._p_lop_tra(na, lop["ma"]))                        # dấu đã dọn


def test_os_error_khi_xoa_tai_khoan_ra_503(ung_dung, monkeypatch):
    """Master #213 điểm 2: OSError (đĩa) từng ra 500 — nay 503 + thử lại được như LoiLuu."""
    with _tc(ung_dung) as c:
        t = _dk(c, "Chị An", "an@gmail.com")
        _hong_mot_lan(monkeypatch, lambda p: p.parent.name == "tai_khoan", OSError("đĩa đầy"))
        r = c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=_h(t["token"]))
        assert r.status_code == 503 and r.json()["error"] == "kho_loi"
        oauth._MA_RAM.clear()
        assert c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=_h(t["token"])).status_code == 200


@pytest.mark.parametrize("ten,dn,ra", [
    ("8524_Trần Thị Kim Nghi", "", "Nghi"), ("Mẹ Lan", "", "Lan"), ("Nghi", "nghi@gmail.com", "Nghi"), ("Nguyễn Văn An (học thử)", "", "An"),
    ("  12_  ", "", ""), ("8524", "", ""), ("", "", ""), ("Phụ huynh", "", ""), ("nghi.tran@gmail.com", "", ""),
    ("nguyenvan1990", "nguyenvan1990@gmail.com", ""), ("nghi", "nghi@gmail.com", ""),   # phần trước @ máy tự đặt (#293, Google)
])
def test_ten_goi_phu_huynh(ten, dn, ra):
    import loi_day
    assert loi_day.ten_goi_ph(ten, dn) == ra


def test_ph_tra_ten_goi_giu_ten_day_du(ung_dung):
    with _tc(ung_dung) as c:
        j = _dk(c, ten="8524_Trần Thị Kim Nghi")
        assert j["ph"]["tenGoi"] == "Nghi" and j["ph"]["ten"] == "8524_Trần Thị Kim Nghi"
        assert c.get("/api/m/toi", headers=_h(j["token"])).json()["ph"] == j["ph"]


def test_sua_ho_so_con(ung_dung):
    """#284: đổi tên + hình đại diện; trùng tên cùng nhà, hình lạ, con nhà khác đều bị chặn và không ghi gì."""
    with _tc(ung_dung) as c:
        h = _h(_dk(c)["token"])
        na, bin_ = [x["id"] for x in c.post("/api/m/con", json={"ten": "Na, Bin"}, headers=h).json()["moi"]]
        c.post(f"/api/m/con/{na}/khoa", json={"ma": "EN-KS"}, headers=h)
        sua = lambda i, b, hh=h: c.post(f"/api/m/con/{i}/ho-so", json=b, headers=hh)  # noqa: E731
        con = lambda i: next(x for x in c.get("/api/m/gia-dinh", headers=h).json()["con"] if x["id"] == i)  # noqa: E731
        assert con(na)["avatar"] == ""
        r = sua(na, {"ten": "  Bé   Na ", "avatar": "🐰"})
        assert r.status_code == 200 and r.json() == {"ok": True, "con": {"id": na, "ten": "Bé Na", "avatar": "🐰"}}
        assert (con(na)["ten"], con(na)["avatar"], con(na)["chon"]) == ("Bé Na", "🐰", "EN-KS")    # khoá đang học giữ nguyên
        assert sua(na, {"ten": "Na"}).json()["con"] == {"id": na, "ten": "Na", "avatar": "🐰"}      # chỉ đổi tên ⇒ hình giữ
        assert sua(na, {"ten": "na"}).status_code == 200                                            # trùng tên của chính mình
        for b in ({"ten": "bìn"}, {"ten": "   "}, {"avatar": "<script>"}, {"avatar": "🐶"}, {"ten": 5}, {"avatar": None}, {}):
            r = sua(na, b)
            assert r.status_code == 400 and r.json()["message"], b
        assert "Đã có hồ sơ" in sua(na, {"ten": "BIN", "avatar": "⭐"}).json()["message"]
        assert (con(na)["ten"], con(na)["avatar"]) == ("na", "🐰")                                  # lỗi thì không ghi nửa vời
        assert len(sua(na, {"ten": "a" * 80}).json()["con"]["ten"]) == 60
        assert sua(na, {"avatar": ""}).json()["con"]["avatar"] == ""
        h2 = _h(_dk(c, ten="Nhà khác", dn="khac@gmail.com")["token"])
        assert sua(bin_, {"ten": "X"}, h2).status_code == 404 and con(bin_)["ten"] == "Bin"


@pytest.mark.parametrize("ten,goi", [("Na bé bỏng", "Na bé bỏng"), ("Bé Na", "Bé Na"), ("Nguyễn Văn An", "Nguyễn Văn An"), ("  Na   bé  ", "Na bé"), ("Lan (học thử)", "Lan"),
                                     ("(Na)", "Na"), ("", ""), ("   ", ""), (None, "")])
def test_rob_goi_con_bang_dung_ten_hien_thi(ten, goi):
    import loi_day
    assert loi_day.ten_goi(ten) == goi
