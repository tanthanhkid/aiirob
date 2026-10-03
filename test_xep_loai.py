"""Test thuật toán xếp loại thích ứng. KHÔNG gọi mạng — chấm được truyền vào dạng bool."""
import pytest

import kho
import xep_loai


@pytest.fixture(autouse=True)
def kho_tam(tmp_path, monkeypatch):
    monkeypatch.setattr(kho, "DU_LIEU", tmp_path)
    monkeypatch.setattr(kho, "SAN_PHAM", tmp_path / "san_pham")
    monkeypatch.setattr(kho, "TIEN_DO", tmp_path / "tien_do")
    monkeypatch.setattr(kho, "BAN", tmp_path / "ban")
    monkeypatch.setattr(kho, "NHOM", tmp_path / "nhom")      # thiếu dòng này thì seed ghi nhóm vào kho THẬT
    kho._mkdir()
    for ma, bac in (("L1", 1), ("L2", 2), ("L3", 3)):
        kho.ghi_sp({"ma": ma, "ten": f"Bậc {bac}", "bac": bac, "master_prompt": "", "so_nut": 4,
                    "trang_thai": kho.XUAT_BAN,
                    "giaotrinh": {"ten": ma, "ket": "k",
                                  "nut": [{"id": f"n0{i}", "bot": "b", "muc_tieu": "m",
                                           "tinh_huong": "t"} for i in range(1, 5)]}})


def phien():
    return xep_loai.PhienXepLoai("Bé An", lambda *a: None)


def lam(p, dung_theo_bac):
    """Chạy hết bài; `dung_theo_bac` là hàm bậc → có trả lời đúng không."""
    p.mo_vong()
    for _ in range(40):
        dung = dung_theo_bac(p.bac_hien_tai()["bac"])
        buoc = p.cham(dung)
        if buoc == "xong":
            break
        if buoc in ("len", "xuong", "xac_nhan"):
            p.mo_vong()
    return p.ket_luan()


def test_bat_dau_o_bac_giua():
    assert phien().bac_hien_tai()["bac"] == 2, "thang 3 bậc thì khởi đầu ở bậc 2 (FRD mục 3.6.2)"


def test_dung_het_thi_leo_len_bac_cao_nhat():
    kl = lam(phien(), lambda bac: True)
    assert kl["ma_bac_dat"] == "L3" and not kl["can_ra_soat"]


def test_sai_het_thi_ha_ve_bac_thap_nhat():
    kl = lam(phien(), lambda bac: False)
    assert kl["ma_bac_dat"] == "L1"


def test_dung_o_bac_thap_sai_o_bac_cao_thi_dung_o_giua():
    kl = lam(phien(), lambda bac: bac <= 1)
    assert kl["ma_bac_dat"] == "L1", "chỉ làm được bậc 1 thì kết luận bậc 1"


def test_khong_vuot_qua_so_vong_toi_da():
    p = phien()
    lam(p, lambda bac: bac == 2)          # cứ đúng ở bậc 2 → dễ lặp
    assert p.vong <= xep_loai.VONG_TOI_DA


def test_tin_cay_thap_thi_gan_co_ra_soat():
    kl = lam(phien(), lambda bac: False)
    assert kl["can_ra_soat"] is True
    assert any(c["ma"] == "al_u02" for c in kho.ds_canh_bao()), "phải bắn cảnh báo cần rà soát"


def test_moi_vong_boc_ngau_nhien_de_khong_hoc_tu():
    """FR-ADM-062: thi lại không được ra đúng bộ câu cũ."""
    bo = set()
    for _ in range(8):
        p = phien()
        bo.add(tuple(n["id"] for n in p.mo_vong()))
    assert len(bo) > 1


def test_khong_co_bai_xuat_ban_thi_bao_khong_co_bai(monkeypatch):
    monkeypatch.setattr(xep_loai, "thang_cho", lambda hv: [])
    assert phien().co_bai() is False


def test_ket_luan_khi_chua_lam_gi_thi_can_ra_soat():
    assert phien().ket_luan()["can_ra_soat"] is True
