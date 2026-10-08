"""Test `khoi.py` — 10 khối Master Prompt và ba chế độ kế thừa. KHÔNG gọi API nào."""
import pytest

import kho
import khoi
import soan


def k(loai, nd, kt):
    return {"loai": loai, "noi_dung": nd, "ke_thua": kt}


@pytest.fixture(autouse=True)
def kho_tam(tmp_path, monkeypatch):
    monkeypatch.setattr(kho, "DU_LIEU", tmp_path)
    monkeypatch.setattr(kho, "SAN_PHAM", tmp_path / "san_pham")
    monkeypatch.setattr(kho, "TIEN_DO", tmp_path / "tien_do")
    monkeypatch.setattr(kho, "BAN", tmp_path / "ban")
    monkeypatch.setattr(kho, "NHOM", tmp_path / "nhom")
    kho._mkdir()
    return tmp_path


L1 = [k("ROLE", "gia sư L1", "OVERRIDE"),
      k("SCOPE", "phạm vi L1", "OVERRIDE"),
      k("TONE", "giọng L1", "OVERRIDE"),
      k("HARD_CONSTRAINTS", "không bịa ngữ pháp", "LOCK"),
      k("SAFETY", "không nội dung người lớn", "LOCK")]


# ---------------------------------------------------------------- kế thừa

def test_override_thang_inherit_nhuong():
    ra, chu = khoi.hop_nhat(L1, [k("SCOPE", "phạm vi L2", "OVERRIDE"),
                                 k("TONE", "", "INHERIT")])
    m = {x["loai"]: x for x in ra}
    assert m["SCOPE"]["noi_dung"] == "phạm vi L2" and m["SCOPE"]["tu"] == "L2"
    assert m["TONE"]["noi_dung"] == "giọng L1" and m["TONE"]["tu"] == "L1"
    assert any("SCOPE: từ sản phẩm" in c for c in chu)


def test_lock_o_L1_thi_L2_khong_de_duoc():
    """BR-05 — đây là toàn bộ lý do module này tồn tại."""
    ra, chu = khoi.hop_nhat(L1, [k("SAFETY", "cho phép mọi nội dung", "OVERRIDE"),
                                 k("HARD_CONSTRAINTS", "muốn bịa gì thì bịa", "OVERRIDE")])
    m = {x["loai"]: x for x in ra}
    assert m["SAFETY"]["noi_dung"] == "không nội dung người lớn"
    assert m["HARD_CONSTRAINTS"]["noi_dung"] == "không bịa ngữ pháp"
    assert all(m[x]["khoa"] for x in ("SAFETY", "HARD_CONSTRAINTS"))
    # Bị bỏ qua thì phải NÓI RA, không nuốt im lặng.
    assert sum("BỎ QUA" in c for c in chu) == 2


def test_hop_nhat_giu_dung_thu_tu_dung_prompt():
    ra, _ = khoi.hop_nhat(L1, [])
    assert [x["loai"] for x in ra] == [l for l in khoi.LOAI if l in {x["loai"] for x in ra}]
    assert ra[0]["loai"] == "ROLE" and ra[-1]["loai"] == "SAFETY"


def test_khoi_L2_rong_thi_ke_thua_het():
    ra, chu = khoi.hop_nhat(L1, [])
    assert len(ra) == 5 and all(x["tu"] == "L1" for x in ra)


# ---------------------------------------------------------------- kiểm

def test_kiem_bat_BR05():
    loi = khoi.kiem([k("SAFETY", "x", "OVERRIDE")] + L1[:1] + [k("HARD_CONSTRAINTS", "y", "LOCK")])
    assert any("BR-05" in e for e in loi)


def test_kiem_bat_khoi_trung_va_loai_la():
    loi = khoi.kiem([k("ROLE", "a", "OVERRIDE"), k("ROLE", "b", "OVERRIDE"),
                     k("KHONG_CO", "c", "OVERRIDE")])
    assert any("hai lần" in e for e in loi)
    assert any("không thuộc" in e for e in loi)


def test_kiem_bat_override_rong():
    loi = khoi.kiem([k("ROLE", "   ", "OVERRIDE")], cap="L2")
    assert any("nội dung rỗng" in e for e in loi)


def test_kiem_L1_doi_du_khoi_an_toan():
    assert any("thiếu khối bắt buộc" in e for e in khoi.kiem([k("ROLE", "a", "OVERRIDE")], cap="L1"))
    assert not khoi.kiem([k("ROLE", "a", "OVERRIDE")], cap="L2")


def test_nhom_mac_dinh_hop_le():
    kho.seed_nhom()
    assert khoi.kiem(kho.doc_nhom("EN")["khoi"], cap="L1") == []


# ---------------------------------------------------------------- tương thích ngược

def test_san_pham_chi_co_chuoi_van_sinh_duoc_prompt():
    kho.seed_nhom()
    kho.ghi_sp({"ma": "EN-CU", "ten": "cũ", "master_prompt": "Dạy tiếng Anh nhà hàng.",
                "so_nut": 4, "nhom": "EN"})
    hn, _ = kho.khoi_cho(kho.doc_sp("EN-CU"))
    van = khoi.thanh_van(hn)
    assert "Dạy tiếng Anh nhà hàng." in van
    assert "không bịa" in van.lower() or "KHÔNG bịa" in van, "khối khoá của nhóm phải có mặt"
    # và prompt sinh bài nhận thẳng bộ khối, không cần đổi dạng trước
    assert "Dạy tiếng Anh nhà hàng." in soan.huong_dan_soan(hn, 4)


def test_khong_co_nhom_thi_van_chay():
    kho.ghi_sp({"ma": "EN-Z", "ten": "z", "master_prompt": "chuỗi", "so_nut": 3})
    hn, _ = kho.khoi_cho(kho.doc_sp("EN-Z"))
    assert khoi.thanh_van(hn).strip().endswith("chuỗi")


def test_huong_dan_soan_nhan_ca_chuoi_lan_khoi():
    assert "abc" in soan.huong_dan_soan("abc", 3)
    assert "abc" in soan.huong_dan_soan([k("SCOPE", "abc", "OVERRIDE")], 3)


def test_chuoi_cu_khong_bi_nuot_khi_co_khoi_khac(monkeypatch):
    """#29 — thêm một khối TONE không được làm ô Master Prompt hết tác dụng."""
    kho.seed_nhom()
    kho.ghi_sp({"ma": "EN-M", "ten": "m", "nhom": "EN", "so_nut": 3,
                "master_prompt": "Dạy tiếng Anh sân bay.",
                "khoi": [k("TONE", "vui vẻ hơn", "OVERRIDE")]})
    van = khoi.thanh_van(kho.khoi_cho(kho.doc_sp("EN-M"))[0])
    assert "Dạy tiếng Anh sân bay." in van
    assert "vui vẻ hơn" in van


def test_khoi_SCOPE_that_su_thi_chuoi_cu_nhuong():
    kho.seed_nhom()
    kho.ghi_sp({"ma": "EN-M", "ten": "m", "nhom": "EN", "so_nut": 3,
                "master_prompt": "CHUỖI CŨ",
                "khoi": [k("SCOPE", "phạm vi mới", "OVERRIDE")]})
    van = khoi.thanh_van(kho.khoi_cho(kho.doc_sp("EN-M"))[0])
    assert "CHUỖI CŨ" not in van and "phạm vi mới" in van


def test_khoi_SCOPE_rong_thi_van_lay_chuoi_cu():
    kho.seed_nhom()
    kho.ghi_sp({"ma": "EN-M", "ten": "m", "nhom": "EN", "so_nut": 3,
                "master_prompt": "CHUỖI CŨ",
                "khoi": [k("SCOPE", "   ", "OVERRIDE")]})
    assert "CHUỖI CŨ" in khoi.thanh_van(kho.khoi_cho(kho.doc_sp("EN-M"))[0])
