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
                                                     "phut": 0, "tuTin": None}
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
