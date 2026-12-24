"""Khoá luyện nói soạn sẵn trong repo (#342): nạp đúng một lần, không đè việc quản trị đã làm."""
import json

import pytest

import kho
import soan

THAT = kho.HERE / "mau_noi"


@pytest.fixture
def kho_tam(tmp_path, monkeypatch):
    monkeypatch.setattr(kho, "DU_LIEU", tmp_path)
    for ten, con in (("SAN_PHAM", "san_pham"), ("TIEN_DO", "tien_do"), ("NHOM", "nhom"), ("BAN", "ban")):
        monkeypatch.setattr(kho, ten, tmp_path / con)
    monkeypatch.setattr(kho, "MAU_NOI", THAT)
    kho._mkdir()


def test_en_gt_hop_le_du_6_buoi():
    d = json.loads((THAT / "EN-GT.json").read_text(encoding="utf-8"))
    assert soan.kiem(d["giaotrinh"]) == []
    chu_de = [n["chu_de"] for n in d["giaotrinh"]["nut"]]
    assert len(chu_de) == 24 and all(chu_de.count(c) == 4 for c in chu_de) and len(set(chu_de)) == 6
    assert all(n.get(k) for n in d["giaotrinh"]["nut"] for k in ("rob_mo", "khen", "gan_dung", "goi_y_trong"))
    assert not d["giaotrinh"].get("giai_doan")          # có giai_doan thì mất phần «Nói chuyện với Rob»


def test_nap_mot_lan_va_xuat_ban(kho_tam):
    kho.seed_khoa_noi()
    sp = kho.doc_sp("EN-GT")
    assert sp["trang_thai"] == kho.XUAT_BAN and sp["ban"] == 1 and sp["so_nut"] == 24
    assert kho.doc_ban("EN-GT", 1)
    sp["trang_thai"], sp["ten"] = kho.NHAP, "Tên quản trị sửa"
    kho.ghi_sp(sp)
    kho.seed_khoa_noi()
    sp = kho.doc_sp("EN-GT")
    assert (sp["trang_thai"], sp["ten"], sp["ban"]) == (kho.NHAP, "Tên quản trị sửa", 1)
    kho.xoa_sp("EN-GT")
    kho.seed_khoa_noi()
    assert not kho.doc_sp("EN-GT")                       # đã xoá thì không mọc lại


def test_khong_de_khoa_trung_ma(kho_tam):
    kho.ghi_sp({"ma": "EN-GT", "ten": "Khoá có sẵn"})
    kho.seed_khoa_noi()
    assert kho.doc_sp("EN-GT")["ten"] == "Khoá có sẵn"


def _ma():
    return sorted(p.stem for p in kho._ds(kho.SAN_PHAM, "*.json"))


def test_xoa_het_khoa_cu_thi_seed_khong_nap_lai(kho_tam):          # #347
    kho.ghi_sp({"ma": "EN-BE", "ten": "Khoá đang có"})               # kho đang chạy, chưa từng có cờ _seed_en_dl
    kho.seed()
    assert "EN-DL" not in _ma() and "EN-GT" in _ma()
    for ma in _ma():
        if ma != "EN-GT":
            kho.xoa_sp(ma)
    kho.seed()
    kho.seed()
    assert _ma() == ["EN-GT"]


def test_kho_trong_nap_en_dl_mot_lan(kho_tam):
    kho.seed()
    assert "EN-DL" in _ma() and kho.doc_sp("EN-DL")["trang_thai"] == kho.XUAT_BAN
    kho.xoa_sp("EN-DL")
    kho.seed()
    assert "EN-DL" not in _ma()
