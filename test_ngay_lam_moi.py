"""Premium F: lượt / gói hết hạn có NGÀY cụ thể — ngày làm mới lượt (giờ VN) và ngày hết hạn gói trong API trang học."""
import datetime as dt

import ai_danh_gia
import api_m
import gia_su
import thu_tien

VN = dt.timezone(dt.timedelta(hours=7))


def test_ngay_lam_moi_theo_gio_vn_va_qua_nam():
    for f in (gia_su.ngay_lam_moi, ai_danh_gia.ngay_lam_moi):
        # 31/10 18:00 UTC = 01/11 01:00 giờ VN → đang tháng 11 → làm mới 01/12
        assert f(dt.datetime(2026, 10, 31, 18, 0, tzinfo=dt.timezone.utc)) == "2026-12-01"
        assert f(dt.datetime(2026, 10, 20, 9, 0, tzinfo=VN)) == "2026-11-01"
        assert f(dt.datetime(2026, 12, 15, 9, 0, tzinfo=VN)) == "2027-01-01"


def test_trang_thai_gia_su_co_ngay_lam_moi(monkeypatch):
    monkeypatch.setattr(gia_su, "la_premium", lambda hv: False)
    monkeypatch.setattr(gia_su, "da_dung", lambda chu: 20)
    t = gia_su.trang_thai("chu-x", "con-x")
    assert t["luotCon"] == 0 and t["lamMoi"] == gia_su.ngay_lam_moi()


def test_het_han_luc_lay_tu_trang_thai_bi_chan(monkeypatch):
    monkeypatch.setattr(thu_tien, "bi_chan", lambda hv: {"trang_thai": "het_han", "den": "2026-10-30"})
    assert api_m._het_han_luc("con-x") == "2026-10-30"
    monkeypatch.setattr(thu_tien, "bi_chan", lambda hv: None)
    assert api_m._het_han_luc("con-x") is None
