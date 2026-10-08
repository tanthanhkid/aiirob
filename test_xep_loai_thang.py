"""#100: thang xếp loại theo đối tượng (bé / người lớn) — phần thuần của bài xếp loại. Bài xếp loại chạy qua
MCP (`placement_start` / `placement_answer`), trang web giọng nói đã gỡ (#153). KHÔNG gọi mạng."""
import json

import kho
from test_kien_thuc import ung_dung_kt  # noqa: F401  (fixture)

CO_CON = {"bot": "cô", "hoc_vien": "con"}
GT = {
    "ten": "Bài thử", "ket": "Hết bài rồi, giỏi lắm.",
    "nut": [
        {"id": "n01", "tinh_huong": "Nhà hàng", "bot": "Hãy nói: A table for two, please.",
         "muc_tieu": "A table for two, please.", "chap_nhan": ["Two people, please."],
         "loi_thuong_gap": ["quên please"]},
        {"id": "n02", "tinh_huong": "Thực đơn", "bot": "Hãy nói: Can I see the menu?",
         "muc_tieu": "Can I see the menu?", "chap_nhan": [], "loi_thuong_gap": []},
    ],
}


def _sp(ma, ten, bac=0, **kw):
    d = {"ma": ma, "ten": ten, "bac": bac, "master_prompt": "", "so_nut": len(GT["nut"]),
         "trang_thai": kho.XUAT_BAN, "giaotrinh": GT}
    d.update(kw)
    kho.ghi_sp(d)


# ---------------------------------------------------------------- #100: thang theo đối tượng

import xep_loai  # noqa: E402

BE = {"xung_ho": CO_CON, "doi_tuong": "Bé 6 tuổi chưa đọc thạo"}


def _hai_thang():
    """2 bài bé (bậc 0, 1), 2 bài người lớn (bậc 1, 2) + một khoá kiến thức (không được vào thang nào)."""
    _sp("BE-1", "Bé chào hỏi", 0, **BE)
    _sp("BE-2", "Bé màu sắc", 1, **BE)
    _sp("NL-1", "Khách sạn A1", 1)
    _sp("NL-2", "Nhà hàng", 2)
    kho.ghi_sp({"ma": "KT-1", "ten": "Kiến thức", "kieu": "kien_thuc", "bac": 1, "trang_thai": kho.XUAT_BAN,
                "master_prompt": "", "so_nut": 1, "giaotrinh": {"ten": "k", "nut": [{"id": "k1", "noi_dung": "x"}]}})


def _ma(thang):
    return [x["ma"] for x in thang]


def _chi_5_bai():
    _hai_thang()
    for d in kho.ds_san_pham():            # bỏ phần seed
        if d["ma"] not in ("BE-1", "BE-2", "NL-1", "NL-2", "KT-1"):
            kho.xoa_sp(d["ma"])


def _hoc_luc(hv, ma, luc):
    kho.ghi_td(hv, ma, 1, False)
    d = kho.doc_td(hv, ma)
    d["sua_luc"] = luc
    kho._ghi_json(kho._p_td(hv, ma), d)


def test_thang_tach_theo_doi_tuong_va_bo_khoa_kien_thuc(ung_dung_kt):
    _chi_5_bai()
    assert _ma(xep_loai.thang_bac(True)) == ["BE-1", "BE-2"]
    assert _ma(xep_loai.thang_bac(False)) == ["NL-1", "NL-2"]
    assert "KT-1" not in _ma(xep_loai.thang_bac())


def test_chon_thang_theo_hoc_vien(ung_dung_kt):
    _chi_5_bai()
    assert _ma(xep_loai.thang_cho("hv-moi")) == ["NL-1", "NL-2"], "chưa có dấu vết nào ⇒ người lớn"
    _hoc_luc("hv-a", "NL-1", "2026-10-01 09:00:00")
    _hoc_luc("hv-a", "BE-1", "2026-10-02 09:00:00")
    assert _ma(xep_loai.thang_cho("hv-a")) == ["BE-1", "BE-2"], "bài học gần nhất là bài bé"
    _hoc_luc("hv-b", "BE-1", "2026-10-01 09:00:00")
    _hoc_luc("hv-b", "NL-2", "2026-10-02 09:00:00")
    assert _ma(xep_loai.thang_cho("hv-b")) == ["NL-1", "NL-2"], "bài học gần nhất là bài người lớn"
    # chưa học gì nhưng được cấp quyền đích danh bài bé
    kho.ghi_quyen("hv-c", [{"ma": "BE-2", "trang_thai": "hoat_dong"}])
    assert _ma(xep_loai.thang_cho("hv-c")) == ["BE-1", "BE-2"]


def test_phien_xep_loai_cua_be_chi_hoi_bai_be(ung_dung_kt):
    _chi_5_bai()
    _hoc_luc("hv-a", "BE-1", "2026-10-02 09:00:00")
    p = xep_loai.PhienXepLoai("hv-a", lambda *a: None)
    assert _ma(p.thang) == ["BE-1", "BE-2"]
    p.mo_vong()
    ids = {n["id"] for sp in p.thang for n in sp["nut"]}
    assert p.nhiem_vu_ke()["id"] in ids


def test_en_be_co_bac_trong_du_lieu_goc():
    import pathlib
    d = json.loads((pathlib.Path(__file__).parent / "du_lieu/san_pham/EN-BE.json").read_text())
    assert d["bac"] == 0
