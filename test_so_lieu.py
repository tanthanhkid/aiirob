"""Test `so_lieu.py` (#33) — số đo sau buổi học. KHÔNG gọi API nào, chạy trên kho tạm."""
import time

import pytest

import kho
import so_lieu
import soan


@pytest.fixture(autouse=True)
def kho_tam(tmp_path, monkeypatch):
    monkeypatch.setattr(kho, "DU_LIEU", tmp_path)
    monkeypatch.setattr(kho, "SAN_PHAM", tmp_path / "san_pham")
    monkeypatch.setattr(kho, "TIEN_DO", tmp_path / "tien_do")
    monkeypatch.setattr(kho, "NHOM", tmp_path / "nhom")      # thiếu dòng này thì seed ghi nhóm vào kho THẬT
    monkeypatch.setattr(kho, "BAN", tmp_path / "ban")
    kho._mkdir()
    return tmp_path


def nut(i, muc, **kw):
    d = {"id": f"n0{i}", "tinh_huong": "t", "bot": f"Bạn nói: {muc}", "muc_tieu": muc,
         "chap_nhan": [], "loi_thuong_gap": ["lỗi thường gặp"]}
    d.update(kw)
    return d


def dung_sp(ma="EN-X"):
    gt = {"ten": "Bài thử", "ket": "Hết bài.",
          "nut": [nut(1, "A table for two, please.",
                      ngu_lieu=[{"noi_dung": "table", "nghia": "cái bàn", "phien_am": "/ˈteɪbəl/"}]),
                  nut(2, "Can I see the menu, please?")]}
    kho.ghi_sp({"ma": ma, "ten": "Bài thử", "master_prompt": "p", "giaotrinh": gt})
    return kho.xuat_ban(ma)


def luot(nut_id, nguoi, nhan, trung=True, **kw):
    return {"luc": kho.bay_gio(), "nut": nut_id, "nguoi": nguoi, "nhan": nhan,
            "trung": trung, "tong_ms": 10, **kw}


# ---------------------------------------------------------------- A1

def test_suc_khoe_to_do_nut_sai_nhieu_nhung_chi_khi_du_du_lieu():
    dung_sp()
    for _ in range(3):
        kho.ghi_td("an", "EN-X", 0, False, luot("n01", "a table", "sai", ban=1))
    kho.ghi_td("an", "EN-X", 0, False, luot("n01", "A table for two, please.", "dung", ban=1))
    kho.ghi_td("an", "EN-X", 1, False, luot("n02", "x", "khac", trung=False, ban=1))
    r = so_lieu.suc_khoe("EN-X")
    n1, n2 = r["ban_ds"][0]["nut"]
    assert n1["so_luot"] == 4 and n1["canh"] == []          # 4 < TOI_THIEU: chưa tô
    kho.ghi_td("binh", "EN-X", 0, False, luot("n01", "table", "sai", ban=1))
    n1 = so_lieu.suc_khoe("EN-X")["ban_ds"][0]["nut"][0]
    assert n1["so_luot"] == 5 and n1["so_hv"] == 2
    assert n1["dem"]["sai"] == 4 and n1["ti_le_sai"] == 0.8
    assert any("sai" in c for c in n1["canh"])
    assert n2["ti_le_trung"] == 0.0


def test_suc_khoe_tach_theo_ban_va_luot_cu_khong_co_ban():
    dung_sp()
    kho.ghim_ban("an", "EN-X", 1)
    kho.ghi_td("an", "EN-X", 0, False, luot("n01", "x", "sai"))          # lượt trước #33: không `ban`
    kho.xuat_ban("EN-X")                                               # bản 2
    kho.ghi_td("binh", "EN-X", 0, False, luot("n01", "x", "dung", ban=2))
    r = so_lieu.suc_khoe("EN-X")
    theo_ban = {b["ban"]: b for b in r["ban_ds"]}
    assert r["ban_hien_hanh"] == 2 and theo_ban[2]["hien_hanh"]
    assert theo_ban[1]["nut"][0]["dem"]["sai"] == 1
    assert theo_ban[2]["nut"][0]["dem"]["dung"] == 1


def test_suc_khoe_dem_on_bu():
    dung_sp()
    kho.ghi_td("an", "EN-X", 0, False, luot("n01", "x", "dung", ban=1, on_bu=True))
    assert so_lieu.suc_khoe("EN-X")["ban_ds"][0]["nut"][0]["on_bu"] == 1


# ---------------------------------------------------------------- A2

def test_cham_oan_gom_cau_gan_dung_va_cau_jev_khong_chac():
    dung_sp()
    kho.ghi_td("an", "EN-X", 0, False, luot("n01", "A table for two please sir", "sai", ban=1))
    kho.ghi_td("binh", "EN-X", 0, False, luot("n01", "A table for two please sir", "sai", ban=1))
    kho.ghi_td("an", "EN-X", 0, False, luot("n01", "I want pizza", "sai", ban=1,
                                            cach="jev(tin cậy 0.31)"))
    kho.ghi_td("an", "EN-X", 0, False, luot("n01", "banana", "sai", ban=1,
                                            cach="jev(tin cậy 0.95)"))       # sai thật, chắc chắn
    ds = so_lieu.cham_oan("EN-X")["ds"]
    assert [d["cau"] for d in ds] == ["A table for two please sir", "I want pizza"]
    assert ds[0]["so_lan"] == 2 and sorted(ds[0]["hoc_vien"]) == ["an", "binh"]
    assert "0.31" in ds[1]["vi_sao"][0]


def test_chap_nhan_them_di_qua_cong_kiem_va_bien_khoi_hang_cho():
    dung_sp()
    cau = "A table for two please sir"
    kho.ghi_td("an", "EN-X", 0, False, luot("n01", cau, "sai", ban=1))
    so_lieu.chap_nhan_them("EN-X", "n01", cau, soan.kiem)
    assert cau in kho.doc_sp("EN-X")["giaotrinh"]["nut"][0]["chap_nhan"]
    assert so_lieu.cham_oan("EN-X")["ds"] == []
    so_lieu.chap_nhan_them("EN-X", "n01", cau.upper(), soan.kiem)           # không nhân đôi
    assert len(kho.doc_sp("EN-X")["giaotrinh"]["nut"][0]["chap_nhan"]) == 1


def test_chap_nhan_them_bi_chan_khi_giao_trinh_hong():
    dung_sp()
    with pytest.raises(ValueError, match="không hợp lệ"):
        so_lieu.chap_nhan_them("EN-X", "n01", "ok", lambda gt: ["hỏng thử"])
    with pytest.raises(ValueError, match="Không có nút"):
        so_lieu.chap_nhan_them("EN-X", "n99", "ok", soan.kiem)


def test_bo_qua_oan_khong_hien_lai():
    dung_sp()
    kho.ghi_td("an", "EN-X", 0, False, luot("n01", "A table for two please sir", "sai", ban=1))
    k = so_lieu.cham_oan("EN-X")["ds"][0]["khoa"]
    so_lieu.bo_qua_oan("EN-X", k)
    assert so_lieu.cham_oan("EN-X")["ds"] == []


# ---------------------------------------------------------------- B1

def test_hanh_trinh_gom_diem_loi_tu_da_hoc_va_chuoi_ngay():
    dung_sp()
    kho.ghim_ban("an", "EN-X", 1)
    kho.ghi_td("an", "EN-X", 1, False, luot("n01", "A table for two, please.", "dung", ban=1))
    kho.cap_nhat_hoc("an", "EN-X", "n01", "dung")
    kho.cap_nhat_hoc("an", "EN-X", "n02", "sai", loi_mac="quên please")
    kho.ghi_diem("an", "EN-X", {"tong": 72, "dat": True, "nhan_xet": "tốt"})
    r = so_lieu.hanh_trinh("an")
    assert r["chuoi_ngay"] == 1 and r["ngay_hoc"] == 1 and r["tong_luot"] == 1
    (sp,) = r["sp"]
    assert sp["da_dat"] == 1 and sp["so_nut"] == 2
    assert sp["diem"][0]["tong"] == 72
    assert sp["loi_hay_mac"] == [{"loi": "quên please", "so_lan": 1}]
    assert [t["noi_dung"] for t in sp["tu_da_hoc"]] == ["table"]
    assert so_lieu.hanh_trinh("ai-khac")["sp"] == []
    assert so_lieu.hanh_trinh("")["sp"] == []


def test_chuoi_ngay_tinh_ca_khi_chua_hoc_hom_nay():
    import datetime
    d = datetime.date.today()
    hq = (d - datetime.timedelta(days=1)).isoformat()
    hk = (d - datetime.timedelta(days=2)).isoformat()
    xa = (d - datetime.timedelta(days=5)).isoformat()
    assert so_lieu._chuoi_ngay({hq, hk, xa}) == 2
    assert so_lieu._chuoi_ngay({d.isoformat(), hq}) == 2
    assert so_lieu._chuoi_ngay({xa}) == 0


# ---------------------------------------------------------------- B2

def _den_han(hv, ma, nut_id):
    d = kho.doc_td(hv, ma)
    d["on_tap"] = [{"nut": nut_id, "hop": 1, "den_ngay": time.strftime("%Y-%m-%d")}]
    kho._ghi_json(kho._p_td(hv, ma), d)


def test_on_hom_nay_va_giao_trinh_on_rut_gon():
    dung_sp()
    kho.ghim_ban("an", "EN-X", 1)
    assert so_lieu.on_hom_nay("an", "EN-X") == [] and so_lieu.gt_on("an", "EN-X") is None
    _den_han("an", "EN-X", "n02")
    assert so_lieu.on_hom_nay("an", "EN-X") == [{"id": "n02", "muc_tieu": "Can I see the menu, please?"}]
    gt = so_lieu.gt_on("an", "EN-X")
    assert [n["id"] for n in gt["nut"]] == ["n02"]
    assert gt["luat"] == []                  # rỗng, KHÔNG thiếu: thiếu thì ra luật mặc định
    assert soan.kiem(gt) == []               # vẫn là giáo trình hợp lệ


def test_buoi_on_khong_dung_vi_tri_bai_chinh():
    import engine
    dung_sp()
    kho.ghim_ban("an", "EN-X", 1)
    kho.ghi_td("an", "EN-X", 1, False)
    _den_han("an", "EN-X", "n02")
    p = engine.Phien(so_lieu.gt_on("an", "EN-X"), hoc_vien="an", ma_sp="EN-X", ban=1, on_tap=True)
    assert p.dp is None and p.luat.ds == []
    p.ghi_tien_do(xong=True, luot=luot("n02", "x", "dung", on_tap=True))
    td = kho.doc_td("an", "EN-X")
    assert td["nut_i"] == 1 and td["xong"] is False      # vị trí bài chính còn nguyên
    assert td["luot"][-1]["on_tap"] is True
