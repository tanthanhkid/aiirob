"""Lõi `khuon_buoi.py`: chia buổi, dựng giáo trình buổi 8 giai đoạn, tra nút, vị trí gốc. THUẦN — không kho, không mạng."""
import copy
import json
import pathlib
import re

import pytest

import ca_tinh
import giai_doan
import khuon_buoi as kb
import soan

GOC = json.loads((pathlib.Path(__file__).parent / "giaotrinh.json").read_text(encoding="utf-8"))
XH = {"bot": "cô", "hoc_vien": "con"}


def _nut(i, chu_de=None, **kw):
    n = {"id": f"x{i:02d}", "tinh_huong": f"Tình huống {i}", "bot": f"Hãy nói: Sentence number {i}.",
         "muc_tieu": f"Sentence number {i}.", "chap_nhan": [], "loi_thuong_gap": []}
    if chu_de:
        n["chu_de"] = chu_de
    n.update(kw)
    return n


def _gt(*chu_de):
    return {"ten": "Thử", "ket": "Hết khoá rồi.", "nut": [_nut(i, c) for i, c in enumerate(chu_de)]}


def _vai(b):
    return [x["_vai"] for x in b["nut"]]


# ---------------------------------------------------------------- chia buổi

def test_chia_buoi_khong_chu_de_cat_theo_so_moi():
    assert kb.chia_buoi(GOC) == [(0, 4), (4, 8), (8, 10)]
    assert kb.chia_buoi(_gt(*[None] * 4)) == [(0, 4)]
    assert kb.chia_buoi({"nut": []}) == []


def test_chia_buoi_co_chu_de_khong_cat_ngang_chu_de():
    assert kb.chia_buoi(_gt("A", "A", "B", "B", "B", "C")) == [(0, 2), (2, 5), (5, 6)]


def test_chia_buoi_chu_de_dai_hon_so_moi_van_cat_theo_so_moi():
    assert kb.chia_buoi(_gt(*["A"] * 6)) == [(0, 4), (4, 6)]


def test_chia_buoi_phu_hop_moi_cau_duoc_dung_dung_mot_lan():
    for gt in (GOC, _gt("A", "A", "B", "B", "B", "C"), _gt(*["A"] * 9)):
        ds = kb.chia_buoi(gt)
        assert ds[0][0] == 0 and ds[-1][1] == len(gt["nut"])
        assert all(a < b <= a + kb.SO_MOI for a, b in ds)
        assert all(ds[k][1] == ds[k + 1][0] for k in range(len(ds) - 1))


def test_khuon_san_la_mot_buoi_giu_nguyen_nut():
    gt = _gt(*[None] * 6)
    for n, gd in zip(gt["nut"], ["S1", "S4", "S5", "S5", "S7", "S8"]):
        n["giai_doan"] = gd
    assert kb.co_khuon_san(gt) and not kb.co_khuon_san(GOC)
    assert kb.chia_buoi(gt) == [(0, 6)]
    b = kb.dung_buoi(gt, 3)
    assert [x["id"] for x in b["nut"]] == [x["id"] for x in gt["nut"]]
    assert b["buoi"] == {"so": 1, "tong": 1, "tu": 0, "den": 6, "het_khoa": True}
    assert b["ket"] == gt["ket"]
    assert [x["_goc"] for x in b["nut"]] == list(range(6))
    assert all(x["_vai"] == "moi" for x in b["nut"])
    assert "buoi" not in gt and "_goc" not in gt["nut"][0], "không sửa giáo trình gốc"


def test_buoi_cua():
    assert [kb.buoi_cua(GOC, i) for i in (0, 3, 4, 7, 8, 9, 99)] == [0, 0, 1, 1, 2, 2, 2]


# ---------------------------------------------------------------- dựng buổi

def test_buoi_dau_khong_co_s2_s3_dung_thu_tu_8_giai_doan():
    b = kb.dung_buoi(GOC, 0, den_han=["n01", "n02"])
    gd = [x["giai_doan"] for x in b["nut"]]
    assert gd[0] == "S1" and gd[-1] == "S8"
    assert "S2" not in gd and "S3" not in gd, "buổi đầu chưa có gì để gợi nhớ / ôn"
    assert gd == sorted(gd), "đúng thứ tự giai đoạn để DieuPhoi đi tuần tự"
    assert _vai(b) == ["chao", "tu_moi", "moi", "moi", "moi", "moi", "mo", "kiem", "kiem", "tong_ket"]
    assert [x["id"] for x in b["nut"] if x["_vai"] == "moi"] == ["n01", "n02", "n03", "n04"]
    assert b["buoi"] == {"so": 1, "tong": 3, "tu": 0, "den": 4, "het_khoa": False}
    assert b["ket"] == "Xong buổi 1/3! Buổi sau mình học tiếp nhé."


def test_buoi_hai_co_goi_nho_va_cau_den_han_on():
    b = kb.dung_buoi(GOC, 4, den_han=["n01", "n99", "n04", "n02", "n03"])
    assert _vai(b)[:4] == ["chao", "goi_nho", "on", "on"], "S2 gợi nhớ câu cuối buổi trước, S3 tối đa SO_ON câu"
    ids = [x["id"] for x in b["nut"]]
    assert ids[1] == "n04~goi_nho" and ids[2:4] == ["n01~on", "n02~on"]
    assert "n04~on" not in ids and "n99~on" not in ids, "câu vừa gợi nhớ và id lạ không vào S3"
    assert [x["giai_doan"] for x in b["nut"]][:4] == ["S1", "S2", "S3", "S3"]
    assert b["buoi"]["so"] == 2 and b["buoi"]["tu"] == 4 and b["buoi"]["den"] == 8


def test_buoi_khong_den_han_thi_khong_co_s3():
    b = kb.dung_buoi(GOC, 4, den_han=[])
    assert "S3" not in [x["giai_doan"] for x in b["nut"]] and "S2" in [x["giai_doan"] for x in b["nut"]]


def test_buoi_cuoi_het_khoa_dung_loi_ket_goc():
    b = kb.dung_buoi(GOC, 9)
    assert b["buoi"] == {"so": 3, "tong": 3, "tu": 8, "den": 10, "het_khoa": True}
    assert b["ket"] == GOC["ket"]
    assert [x["id"] for x in b["nut"] if x["_vai"] == "moi"] == ["n09", "n10"]
    assert "Đây là buổi cuối" in b["nut"][-1]["bot"]


def test_tre_em_khong_co_s6():
    b = kb.dung_buoi(GOC, 0, xh=XH, tre_em=True)
    assert "S6" not in [x["giai_doan"] for x in b["nut"]] and "mo" not in _vai(b)
    nguoi_lon = kb.dung_buoi(GOC, 0, xh=XH, tre_em=False)
    assert "S6" in [x["giai_doan"] for x in nguoi_lon["nut"]]


def test_nut_moi_giu_id_goc_ban_sao_va_tong_hop_co_id_rieng():
    b = kb.dung_buoi(GOC, 4, den_han=["n01"])
    for x in b["nut"]:
        if x["_vai"] == "moi":
            assert x["id"] == x["_id_goc"] == GOC["nut"][x["_goc"]]["id"]
        elif x["_goc"] is None:
            assert x["id"] in kb.ID_TONG_HOP and x["_id_goc"] is None
        else:
            assert x["id"] == f"{x['_id_goc']}~{x['_vai']}"


@pytest.mark.parametrize("tre_em", [False, True])
@pytest.mark.parametrize("nut_i", [0, 3, 4, 7, 8, 9])
def test_moi_buoi_qua_soan_kiem_va_id_duy_nhat(nut_i, tre_em):
    den_han = [n["id"] for n in GOC["nut"]]
    b = kb.dung_buoi(GOC, nut_i, den_han, XH, tre_em)
    assert soan.kiem(b) == []
    ids = [x["id"] for x in b["nut"]]
    assert len(ids) == len(set(ids))


def test_moi_buoi_chay_duoc_voi_dieu_phoi_va_qua_s7():
    for nut_i in (0, 4, 8):
        b = kb.dung_buoi(GOC, nut_i, ["n01", "n02"], XH, False)
        assert giai_doan.co_giai_doan(b["nut"])
        dp = giai_doan.DieuPhoi(b["nut"])
        i, thu_tu = dp.nut_hien_tai(), []
        while i is not None:
            thu_tu.append(i)
            i = dp.xong_nut()
        assert thu_tu == list(range(len(b["nut"]))), "đi hết, đúng thứ tự, không bỏ nút nào"
        assert dp.hop_le()[0]


def test_giao_trinh_chua_khai_chu_de_va_khong_ngu_lieu_van_dung_duoc_s4():
    b = kb.dung_buoi(GOC, 0)
    s4 = next(x for x in b["nut"] if x["_vai"] == "tu_moi")
    assert GOC["nut"][0]["muc_tieu"] in s4["bot"] and s4["muc_tieu"] in s4["bot"]


def test_s4_doc_tu_mau_tu_ngu_lieu_va_yeu_cau_doc_lai():
    gt = copy.deepcopy(GOC)
    gt["nut"][0]["ngu_lieu"] = [{"noi_dung": "reservation", "nghia": "đặt chỗ"}]
    s4 = next(x for x in kb.dung_buoi(gt, 0)["nut"] if x["_vai"] == "tu_moi")
    assert "reservation" in s4["muc_tieu"] and "đặt chỗ" in s4["bot"] and "đọc lại" in s4["bot"]


def test_dung_buoi_khong_sua_giao_trinh_goc():
    truoc = copy.deepcopy(GOC)
    kb.dung_buoi(GOC, 4, ["n01"], XH, True)
    assert GOC == truoc


def test_giao_trinh_rong():
    b = kb.dung_buoi({"ten": "x", "ket": "y", "nut": []}, 0)
    assert b["nut"] == [] and b["buoi"]["het_khoa"] is True


# ---------------------------------------------------------------- tra nút, vị trí gốc, id ghi

def test_tim_nut_theo_id_buoi():
    i, n = kb.tim_nut(GOC, "n04~kiem", 0)
    assert i == 3 and n is GOC["nut"][3] and n["muc_tieu"] == "I have a reservation."
    assert kb.tim_nut(GOC, "n04", 0)[0] == 3
    for tong_hop in kb.ID_TONG_HOP:
        i, n = kb.tim_nut(GOC, tong_hop, 0, XH)
        assert i == -1 and n is not None and n["id"] == tong_hop
    assert kb.tim_nut(GOC, "khong-co", 0) == (-1, None)
    assert kb.tim_nut(GOC, "khong-co~on", 0) == (-1, None)


def test_vi_tri_goc():
    b = kb.dung_buoi(GOC, 4)
    assert kb.vi_tri_goc(b, set()) == 4
    assert kb.vi_tri_goc(b, {4, 5}) == 6
    assert kb.vi_tri_goc(b, {4, 5, 6, 7}) == 8 == b["buoi"]["den"]
    assert kb.vi_tri_goc(b, {7}) == 4, "câu MỚI đầu tiên chưa qua"


def test_id_ghi_ban_sao_ve_id_goc_tong_hop_giu_id_rieng():
    b = kb.dung_buoi(GOC, 4, ["n01"])
    ghi = {x["id"]: kb.id_ghi(x) for x in b["nut"]}
    assert ghi["n04~goi_nho"] == "n04" and ghi["n01~on"] == "n01" and ghi["n05"] == "n05"
    assert ghi["chao"] == "chao" and ghi["tu-moi"] == "tu-moi" and ghi["tong-ket"] == "tong-ket"
    assert kb.id_ghi({"id": "n01"}) == "n01", "nút của giáo trình phẳng"


def test_ten_giai_doan_du_s1_den_s8():
    assert list(kb.TEN_GD) == list(giai_doan.THU_TU)


# ---------------------------------------------------------------- lời cố định cho bé: ≤ 12 từ tiếng Việt

def _tu_viet(c):
    """Cùng cách đếm với test_giong_bot: chỉ chữ Việt, bỏ chữ ASCII (câu mẫu tiếng Anh) trừ cô/con."""
    return [w for w in re.findall(r"[^\W\d_]+", c) if not (w.isascii() and w.lower() not in {"cô", "con"})]


def test_loi_co_dinh_cho_be_khong_qua_12_tu_viet():
    gt = copy.deepcopy(GOC)
    for n in gt["nut"]:                      # có ngữ liệu thì S4 đọc từ mẫu: phần dẫn vẫn phải ngắn
        n["ngu_lieu"] = [{"noi_dung": "reservation", "nghia": "đặt chỗ"}]
    for nut_i in (0, 4, 9):
        b = kb.dung_buoi(gt, nut_i, [], XH, True)
        for x in b["nut"]:
            if x["_vai"] in ("chao", "tong_ket", "tu_moi"):
                tu = _tu_viet(x["bot"].replace(x["muc_tieu"], " "))
                assert len(tu) <= ca_tinh.GIOI_HAN_TRE_TU, (x["id"], tu)
