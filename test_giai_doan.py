"""Test máy trạng thái 8 giai đoạn. Thuần logic, không mạng, không I/O."""
import giai_doan as G


def nut(i, gd=None):
    d = {"id": f"n{i:02d}", "bot": "b", "muc_tieu": "m", "tinh_huong": "t"}
    if gd:
        d["giai_doan"] = gd
    return d


def bai(*gds):
    return [nut(i + 1, g) for i, g in enumerate(gds)]


def chay(dp):
    """Đi hết buổi, trả danh sách id nút đã qua."""
    qua = []
    while True:
        i = dp.nut_hien_tai()
        if i is None:
            break
        qua.append(dp.nut_ds[i]["id"])
        if dp.xong_nut() is None:
            break
    return qua


# ---------------------------------------------------------------- tương thích

def test_giao_trinh_cu_khong_co_giai_doan():
    """`giaotrinh.json` và mọi bài sinh trước 22/09 phải chạy y như trước."""
    assert G.co_giai_doan(bai(None, None, None)) is False


def test_co_mot_nut_khai_la_coi_nhu_co_giai_doan():
    assert G.co_giai_doan(bai(None, "S7")) is True


def test_nut_khong_khai_roi_ve_S5():
    assert G.cua_nut(nut(1)) == G.MAC_DINH == "S5"


def test_giai_doan_la_khong_hop_le_cung_ve_mac_dinh():
    assert G.cua_nut(nut(1, "S99")) == "S5"


# ---------------------------------------------------------------- trình tự

def test_di_dung_thu_tu_giai_doan():
    dp = G.DieuPhoi(bai("S2", "S4", "S5", "S7"))
    assert chay(dp) == ["n01", "n02", "n03", "n04"]
    assert dp.da_qua == ["S2", "S4", "S5", "S7"]


def test_nhieu_nut_trong_cung_giai_doan_di_het():
    dp = G.DieuPhoi(bai("S5", "S5", "S5", "S7"))
    assert len(chay(dp)) == 4


def test_bo_qua_S3_khi_hang_doi_on_tap_rong():
    dp = G.DieuPhoi(bai("S3", "S5", "S7"), bo_qua_S3=True)
    assert chay(dp) == ["n02", "n03"] and "S3" not in dp.da_qua


def test_khong_bo_qua_S3_khi_co_muc_den_han():
    dp = G.DieuPhoi(bai("S3", "S5", "S7"), bo_qua_S3=False)
    assert "S3" in dp.da_qua


# ---------------------------------------------------------------- S7 bất khả xâm phạm

def test_het_ngan_sach_thi_cat_S6_chu_khong_cat_S7():
    """FR-BOT-022: vượt thời lượng thì rút ngắn giai đoạn linh hoạt, S7 vẫn phải chạy."""
    dp = G.DieuPhoi(bai("S5", "S5", "S5", "S6", "S7"), luot_toi_da=4)
    qua = chay(dp)
    assert "S7" in dp.da_qua, "S7 không bao giờ được cắt"
    assert "S6" not in dp.da_qua, "S6 phải bị cắt để chừa chỗ"
    assert qua[-1] == "n05"


def test_buoi_du_S7_thi_hop_le():
    dp = G.DieuPhoi(bai("S5", "S7"))
    chay(dp)
    assert dp.hop_le()[0] is True


def test_buoi_thieu_S7_thi_KHONG_hop_le():
    """BR-12: buổi không qua S7 là không hợp lệ, không tính vào tiến độ."""
    dp = G.DieuPhoi(bai("S5", "S5"))
    chay(dp)
    ok, vi_sao = dp.hop_le()
    # bài không có nút S7 nào thì không thể đòi — nhưng bài CÓ mà bỏ thì phải bắt
    assert ok is True, "bài không khai S7 thì không bắt lỗi ngược"

    dp2 = G.DieuPhoi(bai("S5", "S7"))
    dp2.bo_qua.add("S7")          # mô phỏng S7 bị bỏ
    chay(dp2)
    assert dp2.hop_le()[0] is False


def test_khong_co_nut_nao_thi_ket_thuc_ngay():
    dp = G.DieuPhoi([])
    assert dp.nut_hien_tai() is None and chay(dp) == []


def test_xep_gom_dung_theo_giai_doan():
    x = G.xep(bai("S5", "S7", "S5"))
    assert x["S5"] == [0, 2] and x["S7"] == [1] and x["S1"] == []
