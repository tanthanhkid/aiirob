"""Test `kho.py` — vòng đời sản phẩm và tiến độ. KHÔNG gọi API nào.

Mỗi test chạy trên thư mục tạm riêng: `du_lieu/` thật có sản phẩm đang dùng, test mà ghi
vào đó là vừa bẩn dữ liệu vừa cho kết quả phụ thuộc thứ tự chạy.
"""
import json
import pathlib

import pytest

import kho


@pytest.fixture(autouse=True)
def kho_tam(tmp_path, monkeypatch):
    monkeypatch.setattr(kho, "DU_LIEU", tmp_path)
    monkeypatch.setattr(kho, "SAN_PHAM", tmp_path / "san_pham")
    monkeypatch.setattr(kho, "TIEN_DO", tmp_path / "tien_do")
    monkeypatch.setattr(kho, "NHOM", tmp_path / "nhom")      # thiếu dòng này thì seed ghi nhóm vào kho THẬT
    monkeypatch.setattr(kho, "BAN", tmp_path / "ban")
    kho._mkdir()
    return tmp_path


def sp(ma="EN-X", **kw):
    d = {"ma": ma, "ten": "Bài thử", "master_prompt": "prompt", "so_nut": 2,
         "giaotrinh": {"ten": "t", "ket": "k", "nut": [{"id": "n01"}, {"id": "n02"}]}}
    d.update(kw)
    return d


# ---------------------------------------------------------------- tên file

def test_ten_ascii_giu_nguyen():
    assert kho.an_toan("EN-NH") == "EN-NH"


def test_ten_co_dau_khong_dung_nhau():
    """«Bé An» và «Bê Ăn» cùng lọc về B-An; thiếu băm là hai người đè tiến độ của nhau."""
    assert kho.an_toan("Bé An") != kho.an_toan("Bê Ăn")


def test_ten_rong_van_ra_ten_file():
    assert kho.an_toan("") and kho.an_toan("   ")


def test_ten_on_dinh_qua_nhieu_lan_goi():
    lan_1, lan_2 = kho.an_toan("Bé An"), kho.an_toan("Bé An")
    assert lan_1 == lan_2


# ---------------------------------------------------------------- sản phẩm

def test_ghi_roi_doc_lai_ra_dung():
    kho.ghi_sp(sp())
    assert kho.doc_sp("EN-X")["ten"] == "Bài thử"


def test_doc_san_pham_khong_co_tra_none():
    assert kho.doc_sp("KHONG-CO") is None


def test_mac_dinh_la_nhap():
    kho.ghi_sp({"ma": "EN-Y", "ten": "x", "master_prompt": "", "so_nut": 2})
    assert kho.doc_sp("EN-Y")["trang_thai"] == kho.NHAP


def test_chi_xuat_ban_loc_dung():
    kho.ghi_sp(sp("EN-A", trang_thai=kho.XUAT_BAN))
    kho.ghi_sp(sp("EN-B", trang_thai=kho.NHAP))
    ma = [d["ma"] for d in kho.ds_san_pham(chi_xuat_ban=True)]
    assert ma == ["EN-A"]


def test_ghi_nguyen_tu_khong_de_lai_file_tam():
    kho.ghi_sp(sp())
    assert not list(kho.SAN_PHAM.glob("*.tam"))


def test_file_hong_hien_ra_chu_khong_bien_mat():
    """Bỏ qua im lặng thì sản phẩm biến mất khỏi danh sách mà không ai biết vì sao."""
    kho.ghi_sp(sp("EN-OK"))
    (kho.SAN_PHAM / "EN-HONG.json").write_text('{"ma": "EN-HONG", "ten": "cụt gi')
    ds = {d["ma"]: d for d in kho.ds_san_pham()}
    assert "EN-OK" in ds, "sản phẩm lành phải còn"
    assert "FILE HỎNG" in ds["EN-HONG"]["ten"]


def test_doc_sp_file_hong_thi_bao_loi_co_ten_file():
    (kho.SAN_PHAM / "EN-HONG.json").write_text("{khong phai json")
    with pytest.raises(ValueError, match="EN-HONG"):
        kho.doc_sp("EN-HONG")


# ---------------------------------------------------------------- tiến độ

def test_tien_do_ghi_va_doc():
    kho.ghi_sp(sp())
    kho.ghi_td("Bé An", "EN-X", 3, False, {"nut": "n03", "nhan": "dung"})
    d = kho.doc_td("Bé An", "EN-X")
    assert d["nut_i"] == 3 and len(d["luot"]) == 1


def test_thieu_ten_thi_khong_ghi_nhung_co_bao():
    """Trước đây `return` lặng lẽ: học xong cả bài rồi mất sạch mà không đâu có một dòng nào."""
    kho.ghi_sp(sp())
    da_bao = []
    kho.ghi_td("", "EN-X", 1, False, log=lambda *a: da_bao.append(a))
    assert not kho.ds_td("EN-X")
    assert da_bao, "phải ghi log khi bỏ qua"


def test_hai_ten_gan_giong_khong_de_tien_do_cua_nhau():
    kho.ghi_sp(sp())
    kho.ghi_td("Bé An", "EN-X", 1, False)
    kho.ghi_td("Bê Ăn", "EN-X", 7, False)
    assert kho.doc_td("Bé An", "EN-X")["nut_i"] == 1


def test_xoa_san_pham_don_kem_tien_do():
    kho.ghi_sp(sp())
    kho.ghi_td("Bé Một", "EN-X", 1, False)
    kho.ghi_td("Bé Hai", "EN-X", 2, False)
    co, n = kho.xoa_sp("EN-X")
    assert co and n == 2
    assert not kho.ds_td("EN-X")


def test_xoa_san_pham_khong_dung_toi_san_pham_khac():
    kho.ghi_sp(sp("EN-A")); kho.ghi_sp(sp("EN-B"))
    kho.ghi_td("Bé An", "EN-A", 1, False)
    kho.ghi_td("Bé An", "EN-B", 1, False)
    kho.xoa_sp("EN-A")
    assert len(kho.ds_td("EN-B")) == 1


def test_tien_do_mo_coi_bi_loc_khoi_danh_sach():
    """Lưới an toàn cho file sản phẩm bị xoá bằng tay."""
    kho.ghi_td("Bé Ba", "EN-MA", 1, False)
    assert not [d for d in kho.ds_td() if d["san_pham"] == "EN-MA"]


def test_ds_td_kem_luot_gan_nhat():
    kho.ghi_sp(sp())
    kho.ghi_td("Bé An", "EN-X", 1, False, {"nut": "n01", "nhan": "sai"})
    kho.ghi_td("Bé An", "EN-X", 2, False, {"nut": "n02", "nhan": "dung"})
    d = kho.ds_td("EN-X")[0]
    assert d["so_luot"] == 2 and d["cuoi"]["nhan"] == "dung"


# ---------------------------------------------------------------- seed

def test_seed_nap_giaotrinh_thanh_san_pham_da_xuat_ban():
    kho.seed()
    d = kho.doc_sp("EN-DL")
    assert d and d["trang_thai"] == kho.XUAT_BAN and d["giaotrinh"]["nut"]


def test_seed_khong_de_len_kho_da_co():
    kho.ghi_sp(sp("EN-X", ten="giữ nguyên"))
    kho.seed()
    assert kho.doc_sp("EN-X")["ten"] == "giữ nguyên"
    assert kho.doc_sp("EN-DL") is None, "kho đã có thì seed không chạy"


# ---------------------------------------------------------------- quyền sử dụng

def test_mac_dinh_khong_siet_thi_ai_cung_hoc_duoc():
    assert kho.co_quyen("Bé Lạ", "EN-X")[0] is True


def test_siet_ma_chua_cap_thi_bi_chan():
    kho.ghi_cau_hinh({"siet_quyen": True})
    assert kho.co_quyen("Bé Lạ", "EN-X")[0] is False


def test_cap_dung_san_pham_thi_vao_duoc():
    kho.ghi_cau_hinh({"siet_quyen": True})
    kho.ghi_quyen("Bé An", [{"pham_vi": "san_pham", "ma": "EN-X", "trang_thai": "hoat_dong"}])
    assert kho.co_quyen("Bé An", "EN-X")[0] is True
    assert kho.co_quyen("Bé An", "EN-Y")[0] is False, "chỉ được đúng sản phẩm đã cấp"


def test_quyen_pham_vi_tat_ca():
    kho.ghi_cau_hinh({"siet_quyen": True})
    kho.ghi_quyen("Bé Cả", [{"pham_vi": "tat_ca", "trang_thai": "hoat_dong"}])
    assert kho.co_quyen("Bé Cả", "EN-X")[0] and kho.co_quyen("Bé Cả", "EN-Y")[0]


def test_quyen_het_han_thi_khong_tinh():
    kho.ghi_cau_hinh({"siet_quyen": True})
    kho.ghi_quyen("Bé Hết", [{"pham_vi": "san_pham", "ma": "EN-X",
                              "den_ngay": "2000-01-01", "trang_thai": "hoat_dong"}])
    assert kho.co_quyen("Bé Hết", "EN-X")[0] is False


def test_quyen_bi_thu_hoi_thi_khong_tinh():
    kho.ghi_cau_hinh({"siet_quyen": True})
    kho.ghi_quyen("Bé Thu", [{"pham_vi": "san_pham", "ma": "EN-X", "trang_thai": "da_thu_hoi"}])
    assert kho.co_quyen("Bé Thu", "EN-X")[0] is False


def test_siet_ma_khong_co_ten_thi_chan():
    kho.ghi_cau_hinh({"siet_quyen": True})
    assert kho.co_quyen("", "EN-X")[0] is False


# ---------------------------------------------------------------- Student State

def test_td_rong_khong_dung_chung_doi_tuong():
    """Hằng số có list/dict là đối tượng dùng chung — append vào đó sửa cho mọi lần sau."""
    a = kho.doc_td("Bé A", "EN-X"); a["luot"].append({"x": 1})
    assert kho.doc_td("Bé B", "EN-X")["luot"] == []


def test_dung_thi_nang_luc_thanh_da_dat():
    kho.ghi_sp(sp())
    kho.cap_nhat_hoc("Bé An", "EN-X", "n01", "dung")
    assert kho.doc_td("Bé An", "EN-X")["nang_luc"]["n01"] == "da_dat"


def test_sai_thi_dang_luyen_va_ghi_loi_hay_mac():
    kho.ghi_sp(sp())
    kho.cap_nhat_hoc("Bé An", "EN-X", "n01", "sai", loi_mac="quên please")
    kho.cap_nhat_hoc("Bé An", "EN-X", "n01", "sai", loi_mac="quên please")
    d = kho.doc_td("Bé An", "EN-X")
    assert d["nang_luc"]["n01"] == "dang_luyen"
    assert d["loi_hay_mac"]["quên please"] == 2


def test_leitner_dung_thi_nang_hop_sai_thi_ve_hop_dau():
    kho.ghi_sp(sp())
    kho.cap_nhat_hoc("Bé An", "EN-X", "n01", "dung")
    kho.cap_nhat_hoc("Bé An", "EN-X", "n01", "dung")
    hop2 = kho.doc_td("Bé An", "EN-X")["on_tap"][0]["hop"]
    kho.cap_nhat_hoc("Bé An", "EN-X", "n01", "sai")
    assert hop2 == 2 and kho.doc_td("Bé An", "EN-X")["on_tap"][0]["hop"] == 0


def test_hop_khong_vuot_qua_hop_cuoi():
    kho.ghi_sp(sp())
    for _ in range(10):
        kho.cap_nhat_hoc("Bé An", "EN-X", "n01", "dung")
    assert kho.doc_td("Bé An", "EN-X")["on_tap"][0]["hop"] == len(kho.LEITNER) - 1


def test_den_han_on_chi_tra_muc_qua_han():
    kho.ghi_sp(sp())
    kho.ghi_td("Bé An", "EN-X", 0, False)
    d = kho.doc_td("Bé An", "EN-X")
    d["on_tap"] = [{"nut": "n01", "hop": 0, "den_ngay": "2000-01-01"},
                   {"nut": "n02", "hop": 3, "den_ngay": "2099-01-01"}]
    kho._ghi_json(kho._p_td("Bé An", "EN-X"), d)
    assert kho.den_han_on("Bé An", "EN-X") == ["n01"]


def test_ghi_diem_noi_them_vao_lich_su():
    kho.ghi_sp(sp())
    kho.ghi_diem("Bé An", "EN-X", {"tong": 72, "dat": True})
    kho.ghi_diem("Bé An", "EN-X", {"tong": 80, "dat": True})
    d = kho.doc_td("Bé An", "EN-X")
    assert len(d["diem"]) == 2 and d["diem"][-1]["tong"] == 80 and d["diem"][0]["luc"]


# ---------------------------------------------------------------- cảnh báo

def test_them_va_doc_canh_bao():
    kho.them_canh_bao("al_b01", "Lệch chủ đề", "3/6 lượt", "Bé An", "EN-X", "n01")
    ds = kho.ds_canh_bao()
    assert len(ds) == 1 and ds[0]["muc"] == "trung_binh" and ds[0]["trang_thai"] == "moi"


def test_canh_bao_moi_nhat_dung_truoc():
    kho.them_canh_bao("al_b01", "cũ", "x")
    kho.them_canh_bao("al_b09", "mới", "y")
    assert kho.ds_canh_bao()[0]["ten"] == "mới"


def test_dong_canh_bao_theo_chi_so_da_dao():
    """Admin thấy danh sách mới-nhất-trước, nên chỉ số phải khớp thứ tự đó."""
    kho.them_canh_bao("al_b01", "cũ", "x")
    kho.them_canh_bao("al_b09", "mới", "y")
    kho.dong_canh_bao(0)
    ds = kho.ds_canh_bao()
    assert ds[0]["ten"] == "mới" and ds[0]["trang_thai"] == "da_xu_ly"
    assert ds[1]["trang_thai"] == "moi", "không được đóng nhầm cái khác"


def test_nguong_lay_mac_dinh_roi_bi_ghi_de():
    assert kho.nguong()["al_b09_tre_ms"] == kho.NGUONG_MAC_DINH["al_b09_tre_ms"]
    kho.ghi_cau_hinh({"nguong": {"al_b09_tre_ms": 999}})
    assert kho.nguong()["al_b09_tre_ms"] == 999
    assert kho.nguong()["al_b06_sai_lien_tiep"] == kho.NGUONG_MAC_DINH["al_b06_sai_lien_tiep"]


# ---------------------------------------------------------------- ghim bản (#21)

def gt_ban(nhan: str):
    """Giáo trình 3 nút, nội dung mang dấu để biết đang đọc bản nào."""
    return {"ten": f"bài {nhan}", "ket": "xong",
            "nut": [{"id": f"n0{i}", "bot": f"{nhan}-{i}", "muc_tieu": f"{nhan}-{i}",
                     "tinh_huong": "t", "chap_nhan": [], "loi_thuong_gap": []}
                    for i in (1, 2, 3)]}


def test_xuat_ban_danh_so_va_chup_anh():
    kho.ghi_sp(sp("EN-B", giaotrinh=gt_ban("A")))
    d = kho.xuat_ban("EN-B")
    assert d["ban"] == 1 and d["trang_thai"] == kho.XUAT_BAN
    assert kho.doc_ban("EN-B", 1)["giaotrinh"]["ten"] == "bài A"

    d["giaotrinh"] = gt_ban("B")
    kho.ghi_sp(d)
    assert kho.xuat_ban("EN-B")["ban"] == 2
    # Ảnh chụp cũ BẤT BIẾN: xuất bản lần hai không được đụng vào bản 1.
    assert kho.doc_ban("EN-B", 1)["giaotrinh"]["ten"] == "bài A"
    assert kho.doc_ban("EN-B", 2)["giaotrinh"]["ten"] == "bài B"


def test_hoc_vien_dang_hoc_do_khong_bi_doi_bai():
    """Đúng kịch bản 4 bước của issue #21."""
    kho.ghi_sp(sp("EN-B", giaotrinh=gt_ban("A")))
    kho.xuat_ban("EN-B")

    gt, ban, co_moi = kho.giao_trinh_cho("be-an", "EN-B")      # 1. vào học
    kho.ghim_ban("be-an", "EN-B", ban)
    assert gt["ten"] == "bài A" and ban == 1 and not co_moi
    kho.ghi_td("be-an", "EN-B", nut_i=2, xong=False)

    d = kho.doc_sp("EN-B")                                      # 2+3. sinh lại rồi xuất bản
    d["giaotrinh"] = gt_ban("B")
    kho.ghi_sp(d)
    kho.xuat_ban("EN-B")

    gt2, ban2, co_moi2 = kho.giao_trinh_cho("be-an", "EN-B")    # 4. vào tiếp
    assert gt2["ten"] == "bài A", "học viên đang học dở bị đổi bài giữa chừng"
    assert ban2 == 1 and co_moi2
    assert kho.doc_td("be-an", "EN-B")["nut_i"] == 2

    # Người vào SAU thì nhận bản mới — ghim không được đóng băng cả sản phẩm.
    gt3, ban3, _ = kho.giao_trinh_cho("be-binh", "EN-B")
    assert gt3["ten"] == "bài B" and ban3 == 2


def test_hoc_xong_roi_thi_len_ban_moi():
    kho.ghi_sp(sp("EN-B", giaotrinh=gt_ban("A")))
    kho.xuat_ban("EN-B")
    kho.ghim_ban("be-an", "EN-B", 1)
    kho.ghi_td("be-an", "EN-B", nut_i=2, xong=True)

    d = kho.doc_sp("EN-B"); d["giaotrinh"] = gt_ban("B"); kho.ghi_sp(d)
    kho.xuat_ban("EN-B")

    gt, ban, _ = kho.giao_trinh_cho("be-an", "EN-B")
    assert gt["ten"] == "bài B" and ban == 2
    kho.ghim_ban("be-an", "EN-B", ban)
    td = kho.doc_td("be-an", "EN-B")
    assert td["ban"] == 2 and td["nut_i"] == 0 and not td["xong"], "sang bản mới phải học lại từ đầu"


def test_san_pham_cu_khong_co_ban_van_chay():
    """Sản phẩm sinh trước 23/09: không có `ban`, không có ảnh chụp nào."""
    kho.ghi_sp(sp("EN-CU", giaotrinh=gt_ban("A"), trang_thai=kho.XUAT_BAN))
    gt, ban, _ = kho.giao_trinh_cho("be-an", "EN-CU")
    assert ban == 1 and gt["ten"] == "bài A"
    assert kho.doc_ban("EN-CU", 1) is not None, "phải tự chụp thành bản 1, không để học viên trôi nổi"
    assert kho.doc_sp("EN-CU")["ban"] == 1


def test_mat_anh_chup_thi_bao_chu_khong_im():
    kho.ghi_sp(sp("EN-B", giaotrinh=gt_ban("A")))
    kho.xuat_ban("EN-B")
    kho.ghim_ban("be-an", "EN-B", 1)
    kho.ghi_td("be-an", "EN-B", nut_i=1, xong=False)
    d = kho.doc_sp("EN-B"); d["giaotrinh"] = gt_ban("B"); kho.ghi_sp(d)
    kho.xuat_ban("EN-B")
    (kho.BAN / "EN-B__1.json").unlink()               # ảnh chụp bị xoá tay

    gt, ban, co_moi = kho.giao_trinh_cho("be-an", "EN-B")
    assert gt["ten"] == "bài B" and co_moi, "mất ảnh chụp thì rơi về bản sống NHƯNG phải báo"


def test_ds_td_chi_ra_ai_dang_o_ban_cu():
    kho.ghi_sp(sp("EN-B", giaotrinh=gt_ban("A")))
    kho.xuat_ban("EN-B")
    kho.ghim_ban("be-an", "EN-B", 1)
    kho.ghi_td("be-an", "EN-B", nut_i=1, xong=False)
    d = kho.doc_sp("EN-B"); d["giaotrinh"] = gt_ban("B"); kho.ghi_sp(d)
    kho.xuat_ban("EN-B")

    r = [x for x in kho.ds_td("EN-B") if x["hoc_vien"] == "be-an"][0]
    assert r["ban"] == 1 and r["ban_moi"] == 2


def test_xoa_sp_don_luon_anh_chup():
    kho.ghi_sp(sp("EN-B", giaotrinh=gt_ban("A")))
    kho.xuat_ban("EN-B")
    kho.xoa_sp("EN-B")
    assert not list(kho.BAN.glob("EN-B__*.json"))


def test_hoc_vien_co_id_ma_khoa_duoc(kho_tam):
    d = kho.tao_hv("  Bé   An ", "lớp tối")
    hv = d["id"]
    assert d["ten"] == "Bé An" and hv.startswith("hv-") and len(kho.chuan_ma(d["ma"])) == 8 and "-" in d["ma"]
    assert not set(kho.chuan_ma(d["ma"])) & set("01OI")
    # gõ thường, thiếu gạch, thừa khoảng trắng vẫn nhận
    assert kho.hv_tu_ma(" " + d["ma"].lower().replace("-", " ") + " ")[0] == hv
    assert kho.hv_tu_ma("ZZZZ-ZZZZ")[0] is None
    kho.dat_trang_thai_hv(hv, "thu_hoi")
    ra, ly_do = kho.hv_tu_ma(d["ma"])
    assert ra is None and "thu hồi" not in ly_do          # không xác nhận cho người dò
    kho.dat_trang_thai_hv(hv, "hoat_dong")
    assert kho.hv_tu_ma(d["ma"])[0] == hv
    assert [x["id"] for x in kho.ds_hv()] == [hv]


def test_sua_ten_doi_ma_khong_mat_tien_do_va_quyen(kho_tam):
    """Chỗ hỏng của #35: trước đây tên là khoá, sửa tên = thành người khác."""
    kho.ghi_sp(sp())
    d = kho.tao_hv("Be An")
    hv, ma_cu = d["id"], d["ma"]
    kho.ghi_td(hv, "EN-X", 1, False, luot={"nut": "n01", "nhan": "dung"})
    kho.ghi_quyen(hv, [{"pham_vi": "san_pham", "ma": "EN-X"}])
    kho.sua_hv(hv, ten="Bé An")
    ma_moi = kho.doi_ma(hv)["ma"]
    assert ma_moi != ma_cu
    assert kho.hv_tu_ma(ma_cu)[0] is None and kho.hv_tu_ma(ma_moi)[0] == hv
    assert kho.doc_td(hv, "EN-X")["nut_i"] == 1 and kho.doc_quyen(hv)["quyen"]
    assert [(x["hoc_vien"], x["ten"]) for x in kho.ds_td()] == [(hv, "Bé An")]
    b = kho.bang_hv()[0]
    assert b["ten"] == "Bé An" and b["quyen"][0]["ma"] == "EN-X" and b["tien_do"][0]["nut_i"] == 1


def test_tim_trung_bo_dau_hoa_thuong(kho_tam):
    kho.tao_hv("Bé Ánh Đào")
    assert [d["ten"] for d in kho.tim_trung("be  anh dao")] == ["Bé Ánh Đào"]
    assert kho.tim_trung("Bé Anh") == [] and kho.tim_trung("") == []


def test_chuyen_nguoi_cu_khong_doi_ten_file(kho_tam):
    """Tiến độ và quyền ghi trước #35 mang TÊN; ID của người đó = an_toan(tên) = tên file."""
    kho.ghi_sp(sp())
    kho.ghi_td("Bé GĐ", "EN-X", 2, False)
    kho.ghi_td("ken", "EN-X", 1, False)
    kho.ghi_quyen("Bé Lạ", [{"pham_vi": "san_pham", "ma": "EN-X"}])
    truoc = sorted(p.name for p in kho.TIEN_DO.iterdir())
    moi = kho.chuyen_hv()
    assert sorted((d["id"], d["ten"]) for d in moi) == sorted(
        [(kho.an_toan("Bé GĐ"), "Bé GĐ"), ("ken", "ken"), (kho.an_toan("Bé Lạ"), "Bé Lạ")])
    assert sorted(p.name for p in kho.TIEN_DO.iterdir()) == truoc
    assert kho.chuyen_hv() == []                               # chạy lại vô hại
    hv = kho.an_toan("Bé GĐ")
    assert kho.doc_td(hv, "EN-X")["nut_i"] == 2                 # tiến độ cũ mở được bằng ID
    assert {x["ten"] for x in kho.ds_td()} == {"Bé GĐ", "ken"}
    assert kho.co_quyen(kho.an_toan("Bé Lạ"), "EN-X")[0]
