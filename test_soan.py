"""Test cổng kiểm giáo trình. KHÔNG gọi API — chỉ chạy `soan.kiem()` trên dữ liệu dựng tay.

Đây là cổng giữ cho concept suy đoán trước còn ý nghĩa, nên nó phải bắt được đúng những
dạng hỏng mà LLM thật sự hay trả về.
"""
import json
import pathlib

import soan


def nut(**kw):
    d = {"id": "n01", "tinh_huong": "Ở nhà hàng",
         "bot": "Bạn hãy nói: A table for two, please.",
         "muc_tieu": "A table for two, please.",
         "chap_nhan": ["Two people, please."], "loi_thuong_gap": ["quên please"]}
    d.update(kw)
    return d


def gt(*nuts, **kw):
    d = {"ten": "Bài thử", "ket": "Xong rồi, giỏi lắm.", "nut": list(nuts) or [nut()]}
    d.update(kw)
    return d


def test_giao_trinh_hop_le_thi_khong_loi():
    assert soan.kiem(gt()) == []


def test_giao_trinh_that_trong_repo_van_dat():
    """`giaotrinh.json` là hạt giống nạp vào kho lần chạy đầu — nó phải luôn qua được cổng."""
    p = pathlib.Path(__file__).parent / "giaotrinh.json"
    assert soan.kiem(json.loads(p.read_text())) == []


def test_bot_khong_chua_muc_tieu_bi_chan():
    """Luật sống còn: bot không đọc câu mẫu thì 4 audio sinh sẵn chẳng dẫn đi đâu."""
    loi = soan.kiem(gt(nut(bot="Bạn hãy nói một câu đặt bàn nhé.")))
    assert any("không chứa nguyên văn" in e for e in loi)


def test_muc_tieu_con_cho_trong_bi_chan():
    loi = soan.kiem(gt(nut(muc_tieu="My name is [tên].", bot="Nói: My name is [tên].")))
    assert any("chỗ trống" in e for e in loi)


def test_muc_tieu_co_dau_lung_bi_chan():
    loi = soan.kiem(gt(nut(muc_tieu="I would like...", bot="Nói: I would like...")))
    assert any("dấu lửng" in e for e in loi)


def test_id_trung_bi_chan():
    loi = soan.kiem(gt(nut(), nut()))
    assert any("trùng" in e for e in loi)


def test_thieu_truong_bat_buoc_bi_chan():
    for k in ("tinh_huong", "bot", "muc_tieu"):
        loi = soan.kiem(gt(nut(**{k: ""})))
        assert any(k in e for e in loi), f"không bắt được thiếu `{k}`"


def test_thieu_ten_hoac_ket_bi_chan():
    assert any("ten" in e for e in soan.kiem(gt(ten="")))
    assert any("ket" in e for e in soan.kiem(gt(ket="")))


def test_chap_nhan_sai_kieu_bi_chan():
    loi = soan.kiem(gt(nut(chap_nhan="một chuỗi chứ không phải danh sách")))
    assert any("chap_nhan" in e for e in loi)


def test_loi_thuong_gap_sai_kieu_bi_chan():
    loi = soan.kiem(gt(nut(loi_thuong_gap=[1, 2])))
    assert any("loi_thuong_gap" in e for e in loi)


def test_nut_rong_bi_chan():
    assert soan.kiem({"ten": "a", "ket": "b", "nut": []})


def test_khong_phai_object_bi_chan():
    assert soan.kiem(["đây là danh sách"])
    assert soan.kiem("đây là chuỗi")


def test_bao_du_moi_loi_chu_khong_dung_o_cai_dau():
    """Sửa một vòng một lỗi thì người soạn phải sinh lại năm lần."""
    loi = soan.kiem(gt(nut(id="", tinh_huong="", bot="", muc_tieu="")))
    assert len(loi) >= 4


def test_prompt_soan_co_kem_loi_lan_truoc():
    p = soan.prompt_soan("master", 5, ["nút n01: thiếu `bot`"])
    assert "thiếu `bot`" in p and "BỊ TỪ CHỐI" in p


def test_prompt_soan_khong_co_loi_thi_khong_nhac_lan_truoc():
    assert "BỊ TỪ CHỐI" not in soan.prompt_soan("master", 5)
