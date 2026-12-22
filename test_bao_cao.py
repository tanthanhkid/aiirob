"""#285 Báo cáo học tập tuần (`bao_cao.py`, GET /api/m/con/:id/bao-cao): biên tuần giờ VN, cộng nhiều khoá, trạng thái từng buổi, chỉ đọc."""
import datetime as dt

import pytest

import bao_cao
import kho
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)
from test_noi_chuyen import GT, _App, _env, aiigrow  # noqa: F401  (fixture)

VN = dt.timezone(dt.timedelta(hours=7))
T4 = dt.datetime(2026, 12, 23, 9, 0, tzinfo=VN)


def _tk(buoi, luc, **k):
    return {"id": f"tk{buoi}{luc[8:10]}{luc[11:13]}", "buoi": buoi, "ban": k.pop("ban", 1), "lan": 0, "tong": 2, "chuDe": "x", "luc": luc, "giay": 600, "diem": 40, "soMuc": 4,
            "soXong": 3, "nhanXet": "Na học tốt.", **k}


def _ghi(hv, ma, *ds, **k):
    kho._ghi_json(kho._p_td(hv, ma), {**kho.doc_td(hv, ma), "noi_chuyen_xong": list(ds), **k})


def _bc(a, tok=None):
    return a.c.get(f"/api/m/con/{a.id}/bao-cao", headers=_h(tok or a.tok))


@pytest.mark.parametrize("luc,tu", [
    (dt.datetime(2026, 12, 20, 23, 30, tzinfo=VN), "2026-12-14"), (dt.datetime(2026, 12, 21, 0, 30, tzinfo=VN), "2026-12-21"),
    (dt.datetime(2026, 12, 20, 17, 30, tzinfo=dt.timezone.utc), "2026-12-21")])
def test_tuan_gio_viet_nam(luc, tu):
    assert bao_cao.tuan_nay(luc)[0] == tu


@pytest.mark.parametrize("x,nhan", [((0, 0, 0), None), ((4, 4, 1), "Rất tự tin"), ((4, 4, 2), "Tự tin"), ((3, 4, 1), "Tự tin"), ((6, 10, 9), "Tự tin"), ((1, 4, 3), "Cần luyện thêm")])
def test_muc_tu_tin(x, nhan):
    assert bao_cao.tu_tin(*x) == nhan


def test_chua_hoc_roi_hoc_that_mot_buoi(ung_dung, aiigrow):
    with _tc(ung_dung) as c:
        a = _App(c)
        x = _bc(a).json()
        assert x["tuan"] | {"tu": "", "den": ""} == {"tu": "", "den": "", "soBuoi": 0, "buoi": None, "diem": 0, "diemTong": 0, "soXong": 0, "soMuc": 0,
                                                     "phut": 0, "buoiThieuPhut": 0, "buoiThieuDiem": 0, "tuTin": None}
        assert x["nhanXet"] is None and [b["trangThai"] for b in x["khoa"][0]["buoiCuaKhoa"]] == ["sap-hoc", "chua-mo"]
        for cau in ("Hello Rob", "this is my", "This is my mom.", "This is my father.", "I love my family."):
            r = a.noi(cau).json()
        assert r["xongBuoi"]
        truoc = kho.doc_td(a.id, "EN-BE")
        x = _bc(a).json()
        assert (x["tuan"]["soBuoi"], x["tuan"]["buoi"], x["tuan"]["soXong"], x["tuan"]["soMuc"], x["tuan"]["diem"], x["tuan"]["tuTin"]) == (1, 1, 4, 4, 40, "Rất tự tin")
        assert x["tuan"]["diemTong"] >= 40 and x["chon"] == "EN-BE"
        assert x["nhanXet"]["canRen"] == ["This is my mom."] and len(x["nhanXet"]["diemTot"]) == 2 and x["nhanXet"]["baMeThu"] == "Hỏi con «Who is this?»"
        assert [(b["so"], b["trangThai"], b["diem"]) for b in x["khoa"][0]["buoiCuaKhoa"]] == [(1, "xong", 40), (2, "sap-hoc", None)]
        assert kho.doc_td(a.id, "EN-BE") == truoc                                                    # chỉ đọc
        khac = _dk(c, ten="Nhà khác", dn="khac@gmail.com")["token"]
        assert _bc(a, khac).status_code == 404 and c.get(f"/api/m/con/{a.id}/bao-cao").status_code == 401


def test_hai_khoa_bien_tuan_va_buoi_cu(ung_dung, monkeypatch):
    with _tc(ung_dung) as c:
        a = _App(c)
        kho.ghi_sp({"ma": "EN-HAI", "ten": "Khoá hai", "master_prompt": "Bé.", "giaotrinh": GT})
        kho.xuat_ban("EN-HAI")
        assert c.post(f"/api/m/con/{a.id}/khoa", json={"ma": "EN-HAI"}, headers=_h(a.tok)).status_code == 200
        ban = kho.giao_trinh_cho(a.id, "EN-HAI")[1]
        con = kho.doc_hv(a.id)
        _ghi(a.id, "EN-BE", _tk(1, "2026-12-20 23:30:00", ban=ban), _tk(2, "2026-12-21 00:30:00", ban=ban), ban=ban, xong=True)
        _ghi(a.id, "EN-HAI", _tk(1, "2026-12-22 08:00:00", ban=ban, soXong=4, giay=0,
                                 cauCon=[{"id": "1", "cau": "Hi", "xong": True, "boQua": False, "noiLai": 0, "goiY": True}]), ban=ban, nut_i=0)
        x = bao_cao.bao_cao(con, T4)
        t = x["tuan"]
        assert (t["tu"], t["den"], t["soBuoi"], t["buoi"], t["soXong"], t["soMuc"], t["diem"], t["phut"]) == ("2026-12-21", "2026-12-27", 2, None, 7, 8, 80, 11)
        assert (x["nhanXet"]["khoa"], x["nhanXet"]["canRen"], x["nhanXet"]["diemTot"]) == ("Khoá hai", ["Hi"], [])
        assert [k["d"]["ma"] for k in x["khoa"]] == ["EN-BE", "EN-HAI"] and x["chon"] == "EN-HAI"
        assert all(b["trangThai"] == "xong" for b in x["khoa"][0]["buoiCuaKhoa"])                       # khoá xong hết: không có buổi «sắp học»
        sau = bao_cao.bao_cao(con, T4 + dt.timedelta(days=7))
        assert sau["tuan"]["soBuoi"] == 0 and sau["nhanXet"] is None and sau["khoa"] == x["khoa"]        # tuần mới về 0, tiến độ giữ nguyên
        cu = bao_cao.bao_cao(con, T4 - dt.timedelta(days=7))["nhanXet"]                                 # buổi cũ không có cauCon
        assert cu["chu"] == "Na học tốt." and cu["diemTot"] == cu["canRen"] == []


# ---------------------------------------------------------------- #307: buổi xong bằng «Luyện từng câu mẫu»

def _luyen(a, toi_buoi=1, sai_truoc=()):
    """Đi hết buổi bằng đường luyện từng câu (`tra-loi`) → tổng điểm nhận được."""
    u, tong = f"/api/m/con/{a.id}/hoc", 0
    for _ in range(60):
        b = a.c.get(u, headers=_h(a.tok)).json()["buoc"]
        if not b or b["buoi"]["so"] > toi_buoi:
            return tong
        for s in (["xyz"] if b["mauCauGoc"] in sai_truoc and b["vai"] == "moi" else []) + [b["mauCau"]]:
            r = a.c.post(f"{u}/tra-loi", json={"nodeId": b["nodeId"], "traLoi": s}, headers=_h(a.tok)).json()
            tong += r["diemThuong"]["cong"]
    raise AssertionError("không xong buổi")


def _noi_het(a):
    for cau in ("Hello Rob", "This is my mom.", "This is my father.", "I love my family."):
        r = a.noi(cau).json()
    assert r["xongBuoi"]


def test_chi_luyen_tung_cau_van_tinh_la_mot_buoi(ung_dung, aiigrow):
    with _tc(ung_dung) as c:
        a = _App(c)
        diem = _luyen(a, sai_truoc=("This is my mom.",))
        x = _bc(a).json()
        t = x["tuan"]
        assert (t["soBuoi"], t["buoi"], t["soXong"], t["soMuc"], t["phut"], t["buoiThieuPhut"], t["buoiThieuDiem"]) == (1, 1, 4, 4, 0, 1, 0)
        assert t["diem"] == diem == t["diemTong"] and t["tuTin"] == "Rất tự tin" and x["nhanXet"] is None
        assert [(b["trangThai"], b["diem"]) for b in x["khoa"][0]["buoiCuaKhoa"]] == [("xong", diem), ("sap-hoc", None)]


def test_luyen_va_noi_chuyen_cong_chung_khong_dem_doi(ung_dung, aiigrow):
    with _tc(ung_dung) as c:
        a = _App(c)
        _noi_het(a)
        diem = _luyen(a, 2)
        t = _bc(a).json()["tuan"]
        assert (t["soBuoi"], t["soXong"], t["soMuc"], t["diem"], t["buoiThieuPhut"]) == (2, 8, 8, 40 + diem, 1) and t["phut"] >= 1
        assert _bc(a).json()["nhanXet"]["buoi"] == 1                                  # nhận xét từ buổi nói chuyện
        c.post(f"/api/m/con/{a.id}/hoc/tra-loi", json={"hocLai": True}, headers=_h(a.tok))
        x = _bc(a).json()
        assert x["tuan"] == t and x["khoa"][0]["buoiCuaKhoa"][0]["trangThai"] == "sap-hoc"      # học lại không làm mất buổi đã xong trong tuần
        _luyen(a)
        assert _bc(a).json()["tuan"]["soBuoi"] == 3


def test_noi_do_roi_luyen_khong_dem_doi_va_khong_doan_diem(ung_dung, aiigrow):
    with _tc(ung_dung) as c:
        a = _App(c)
        a.noi("Hello Rob")
        assert _bc(a).json()["tuan"]["soBuoi"] == 0
        _luyen(a)
        assert _bc(a).json()["tuan"]["soBuoi"] == 1


def _luot(nut, luc, nhan="dung", **k):
    return {"luc": luc, "nut": nut, "nguoi": "x", "nhan": nhan, "ban": 1, "cach": "app", "giong": 1.0, **k}


def test_du_lieu_cu_lay_ngay_tu_luot_va_ghi_ro_khong_co(ung_dung):
    """Buổi luyện trước #307: ngày thật từ lượt; phút và điểm không có thì đếm là thiếu. Câu ôn về sau không kéo buổi cũ sang tuần này."""
    with _tc(ung_dung) as c:
        a = _App(c)
        ban = kho.giao_trinh_cho(a.id, "EN-BE")[1]
        luot = [_luot(f"b1-{i}", "2026-12-20 23:30:00") for i in (1, 2, 3, 4)] + [_luot("b1-1", "2026-12-22 08:00:00", on_tap=True)]
        luot += [_luot("b2-1", "2026-12-21 00:20:00", "sai"), *[_luot(f"b2-{i}", "2026-12-21 00:30:00") for i in (1, 2, 3, 4)]]
        _ghi(a.id, "EN-BE", ban=ban, xong=True, luot=[{**l, "ban": ban} for l in luot])
        con = kho.doc_hv(a.id)
        x = bao_cao.bao_cao(con, T4)
        t = x["tuan"]
        assert (t["soBuoi"], t["buoi"], t["soXong"], t["soMuc"], t["diem"], t["phut"], t["buoiThieuPhut"], t["buoiThieuDiem"]) == (1, 2, 4, 4, 0, 0, 1, 1)
        assert [(b["trangThai"], b["diem"]) for b in x["khoa"][0]["buoiCuaKhoa"]] == [("xong", None)] * 2
        assert bao_cao.bao_cao(con, T4 - dt.timedelta(days=7))["tuan"]["buoi"] == 1


def test_noi_lech_roi_noi_lai_duoc_van_la_cau_noi_duoc(ung_dung, aiigrow):
    """Câu hỏi ở #285: % đúng là kết quả cuối theo thiết kế; nói lệch hạ mức tự tin và vào «Cần rèn thêm», bỏ qua mới hạ %."""
    with _tc(ung_dung) as c:
        a = _App(c)
        for cau in ("Hello Rob", "this is my", "This is my mom.", "this is my", "This is my father.", "I love my family."):
            a.noi(cau)
        x = _bc(a).json()
        assert (x["tuan"]["soXong"], x["tuan"]["soMuc"], x["tuan"]["tuTin"]) == (4, 4, "Tự tin")
        assert x["nhanXet"]["canRen"] == ["This is my mom.", "This is my dad."]


def test_khoa_khong_phai_bai_noi_khong_bi_chia_buoi(ung_dung, monkeypatch):
    with _tc(ung_dung) as c:
        a = _App(c)
        _luyen(a)
        td = kho.doc_td(a.id, "EN-BE")
        assert len(bao_cao.buoi_luyen("EN-BE", td)) == 1
        monkeypatch.setattr(bao_cao.hoc_app, "loai_cua", lambda sp: "kien_thuc")
        assert bao_cao.buoi_luyen("EN-BE", td) == [] == bao_cao.buoi_luyen("KHONG-CO", td)
