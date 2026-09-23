"""Test `luat.py` và việc chèn ôn bù trong `engine.Phien`. KHÔNG gọi mạng."""
import asyncio
import json

import pytest

import engine
import giai_doan
import kho
import luat
import models
import test_engine as te


@pytest.fixture(autouse=True)
def khong_ra_mang(tmp_path, monkeypatch):
    monkeypatch.setattr(kho, "DU_LIEU", tmp_path)
    monkeypatch.setattr(kho, "SAN_PHAM", tmp_path / "san_pham")
    monkeypatch.setattr(kho, "TIEN_DO", tmp_path / "tien_do")
    monkeypatch.setattr(kho, "BAN", tmp_path / "ban")
    monkeypatch.setattr(kho, "NHOM", tmp_path / "nhom")
    monkeypatch.setattr(engine, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(engine, "LOG_DIR", tmp_path / "log")
    (tmp_path / "cache").mkdir(); (tmp_path / "log").mkdir()

    async def tts_gia(text):
        return b"MP3:" + text[:20].encode()

    async def llm_gia(model, prompt, json_out=False, max_tokens=400):
        if "Trả JSON đúng 3 khoá" in prompt:
            return json.dumps({"dung": "Giỏi quá!", "sai": "Chưa đúng.", "lac_de": "Quay lại bài."})
        return "khac"

    async def jev_gia(state, tieu_chi, huong_dan, timeout=8.0):
        return NHAN[0], 0.9

    monkeypatch.setattr(models, "tts", tts_gia)
    monkeypatch.setattr(models, "llm", llm_gia)
    monkeypatch.setattr(models, "jev_chon", jev_gia)


NHAN = ["dung"]


def nut(i, gd=None):
    d = {"id": f"n0{i}", "tinh_huong": f"tình huống {i}", "bot": f"Hãy nói: câu {i}.",
         "muc_tieu": f"câu {i}.", "chap_nhan": [], "loi_thuong_gap": [f"lỗi {i}"]}
    if gd:
        d["giai_doan"] = gd
    return d


def gt(n=3, gd=None, bo_luat=None):
    d = {"ten": "Bài thử", "ket": "Hết bài.",
         "nut": [nut(i, gd[i - 1] if gd else None) for i in range(1, n + 1)]}
    if bo_luat is not None:
        d["luat"] = bo_luat
    return d


# ---------------------------------------------------------------- chấm điều kiện

def test_cham_so_sanh():
    assert luat.cham({"truong": "so_luot", "phep": ">=", "tri": 3}, {"so_luot": 3})
    assert not luat.cham({"truong": "so_luot", "phep": ">", "tri": 3}, {"so_luot": 3})


def test_cham_truong_la_thi_khong_no():
    assert not luat.cham({"truong": "khong_co", "phep": ">", "tri": 1}, {"so_luot": 9})


def test_kiem_bat_thieu_max_lap():
    loi = luat.kiem([{"ma": "x", "dieu_kien": {"truong": "so_luot", "phep": ">", "tri": 1},
                      "hanh_dong": {"kieu": "CHEN_ON"}}])
    assert any("max_lap" in e and "BR-19" in e for e in loi)


def test_kiem_bat_hanh_dong_la():
    loi = luat.kiem([{"ma": "x", "dieu_kien": {"truong": "so_luot", "phep": ">", "tri": 1},
                      "hanh_dong": {"kieu": "XOA_HET"}, "max_lap": 1}])
    assert any("CHEN_ON" in e for e in loi)


def test_bo_luat_mac_dinh_hop_le():
    assert luat.kiem(luat.LUAT_MAC_DINH) == []


def test_tran_lap_chan_lan_thu_hai():
    bl = luat.BoLuat([{"ma": "r", "dieu_kien": {"truong": "so_luot", "phep": ">=", "tri": 1},
                       "hanh_dong": {"kieu": "CHEN_ON", "chon": "nut_yeu_nhat"},
                       "max_lap": 1, "leo_thang": True}])
    assert bl.hoi({"so_luot": 5})["ma"] == "r"
    assert bl.duoc_chen("r", "n01", 1)
    assert not bl.duoc_chen("r", "n01", 1)
    # Trần đếm theo nút ĐƯỢC CHÈN: nút khác vẫn được ôn.
    assert bl.duoc_chen("r", "n02", 1)


def test_dieu_kien_khong_khop_thi_khong_co_luat():
    bl = luat.BoLuat([{"ma": "r", "dieu_kien": {"truong": "so_luot", "phep": ">", "tri": 9},
                       "hanh_dong": {"kieu": "CHEN_ON"}, "max_lap": 1}])
    assert bl.hoi({"so_luot": 2}) is None


def test_nut_yeu_nhat_lay_nut_sai_nhieu_nhat():
    ls = [{"nut": "n01", "nhan": "sai"}, {"nut": "n02", "nhan": "sai"},
          {"nut": "n01", "nhan": "sai"}, {"nut": "n03", "nhan": "dung"}]
    assert luat.nut_yeu_nhat(ls, gt(3)["nut"]) == 0


def test_nut_yeu_nhat_hoa_thi_lay_nut_gan_day():
    ls = [{"nut": "n01", "nhan": "sai"}, {"nut": "n03", "nhan": "sai"}]
    assert luat.nut_yeu_nhat(ls, gt(3)["nut"]) == 2


def test_khong_ai_sai_thi_khong_co_nut_yeu():
    assert luat.nut_yeu_nhat([{"nut": "n01", "nhan": "dung"}], gt(3)["nut"]) is None


# ---------------------------------------------------------------- trong phiên thật

LUAT_NGAY = [{"ma": "on_ngay", "dieu_kien": {"truong": "sai_lien_tiep", "phep": ">=", "tri": 1},
              "hanh_dong": {"kieu": "CHEN_ON", "chon": "nut_yeu_nhat"},
              "max_lap": 1, "leo_thang": True}]


def test_sai_roi_dung_thi_quay_lai_on_bu_roi_ve_dung_cho():
    p = engine.Phien(gt(3, bo_luat=LUAT_NGAY))

    async def kb():
        await p.bat_dau()
        NHAN[0] = "sai"
        await p.luot("nói bậy")                 # sai ở n01
        assert p.i == 0
        NHAN[0] = "dung"
        await p.luot("câu 1.")                  # đúng → luật chèn ôn bù chính n01
        assert p.nut()["id"] == "n01", "phải quay lại nút vừa yếu"
        await p.luot("câu 1.")                  # xong ôn bù → về đúng n02
        assert p.nut()["id"] == "n02"
        await p.luot("câu 2.")
        assert p.nut()["id"] == "n03", "sau ôn bù không được nhảy cóc mất nút nào"
    te.kich_ban(kb)


def test_on_bu_van_dung_audio_sinh_san():
    """Chèn ôn bù mà mất `audio SINH SẴN` là đánh đổi cả concept lấy một tính năng."""
    p = engine.Phien(gt(3, bo_luat=LUAT_NGAY))

    async def kb():
        await p.bat_dau()
        NHAN[0] = "sai"
        await p.luot("bậy")
        NHAN[0] = "dung"
        await p.luot("câu 1.")
        await p.luot("câu 1.")                  # lượt ôn bù
    te.kich_ban(kb)
    assert all(l["trung"] for l in p.lich_su), "lượt ôn bù phải trúng nhánh đã sinh sẵn"


def test_cham_tran_thi_di_tiep_chu_khong_ket():
    p = engine.Phien(gt(3, bo_luat=LUAT_NGAY))

    async def kb():
        await p.bat_dau()
        for _ in range(4):
            NHAN[0] = "sai"
            await p.luot("bậy")
            NHAN[0] = "dung"
            await p.luot(p.nut()["muc_tieu"])
            if p.i >= len(p.nut_ds):
                break
    te.kich_ban(kb)
    assert p.i >= 2, "chạm trần lặp phải ĐI TIẾP, không kẹt ở nút cũ"
    assert any(c["ma"] == "al_b19" for c in kho.ds_canh_bao()), "chạm trần phải leo thang"


def test_luat_khong_cat_S7():
    """BR-12 đứng trên mọi luật rẽ nhánh."""
    g = gt(3, gd=["S4", "S5", "S7"], bo_luat=LUAT_NGAY)
    p = engine.Phien(g)
    assert p.dp is not None

    async def kb():
        await p.bat_dau()
        while p.i < len(p.nut_ds):
            NHAN[0] = "sai"
            await p.luot("bậy")
            NHAN[0] = "dung"
            await p.luot(p.nut()["muc_tieu"])
    te.kich_ban(kb)
    assert "S7" in p.dp.da_qua and p.dp.hop_le()[0]


def test_khong_co_luat_rieng_thi_dung_bo_mac_dinh():
    p = engine.Phien(gt(2))
    assert p.luat.ds is luat.LUAT_MAC_DINH


def test_bo_luat_rong_thi_khong_bao_gio_chen():
    p = engine.Phien(gt(2, bo_luat=[]))

    async def kb():
        await p.bat_dau()
        NHAN[0] = "sai"
        await p.luot("bậy")
        NHAN[0] = "dung"
        await p.luot("câu 1.")
        assert p.nut()["id"] == "n02", "bộ luật rỗng thì đi thẳng"
    te.kich_ban(kb)
