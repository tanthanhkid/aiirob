"""Test `luat.py` (bộ luật rẽ nhánh admin sửa ở /admin). Phần chèn ôn bù trong phiên giọng nói đã gỡ
cùng `engine.py` (#153). KHÔNG gọi mạng."""
import luat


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
