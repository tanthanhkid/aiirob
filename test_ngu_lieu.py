"""Test ngữ liệu buổi học (#24) — schema qua cổng `soan.kiem`. KHÔNG gọi mạng."""
import soan


def nut(ngu_lieu=None):
    d = {"id": "n01", "tinh_huong": "Nhà hàng", "bot": "Hãy nói: Three coffees, please.",
         "muc_tieu": "Three coffees, please.", "chap_nhan": [], "loi_thuong_gap": ["âm th"]}
    if ngu_lieu is not None:
        d["ngu_lieu"] = ngu_lieu
    return d


def gt(nuts):
    return {"ten": "Bài", "ket": "Hết bài rồi.", "nut": nuts}


# ---------------------------------------------------------------- schema

def test_ngu_lieu_khong_bat_buoc():
    assert soan.kiem(gt([nut()])) == []


def test_ngu_lieu_sai_kieu_bi_chan():
    assert any("ngu_lieu" in e for e in soan.kiem(gt([nut("ba từ")])))
    assert any("noi_dung" in e for e in soan.kiem(gt([nut([{"nghia": "ba"}])])))


def test_ngu_lieu_dung_kieu_thi_qua():
    assert soan.kiem(gt([nut([{"noi_dung": "three", "nghia": "ba", "phien_am": "/θriː/"}])])) == []


def test_ngu_lieu_khong_lot_vao_muc_tieu():
    """Ngữ liệu mẫu của schema có dạng 'My name is ...' — dấu lửng ở `muc_tieu` vẫn bị chặn."""
    n = nut([{"noi_dung": "My name is ...", "nghia": "Tôi tên là"}])
    n["muc_tieu"] = "My name is ..."
    n["bot"] = "Hãy nói: My name is ..."
    assert any("dấu lửng" in e for e in soan.kiem(gt([n])))
