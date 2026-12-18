"""Màn «Nói chuyện với Rob» (#250) — kiểm tĩnh các tiêu chí đo được bằng máy, không cần dựng app:
không emoji, cỡ chữ chỉ thuộc thang 12/14/16/20/24, hàng nút đúng 3 (Gợi ý · Mic · Kết thúc), có đường gõ câu trả lời đi qua
cùng `guiChu` như khi nói, không còn đồng hồ. Chấm câu gõ «This is my mom.» ở máy chủ: test_noi_chuyen.py (cùng POST noiDung)."""
import pathlib
import re

GOC = pathlib.Path(__file__).parent / "mobile" / "src"
MAN = (GOC / "app" / "(app)" / "tre" / "[id]" / "noi-chuyen.tsx").read_text(encoding="utf-8")
LIB = (GOC / "lib" / "noi-chuyen.tsx").read_text(encoding="utf-8")
THANG = {12, 14, 16, 20, 24}


def test_khong_emoji():
    for ten, s in (("màn", MAN), ("lib", LIB)):
        la = [c for c in s if 0x1F000 <= ord(c) <= 0x1FAFF or 0x2600 <= ord(c) <= 0x27BF or ord(c) == 0xFE0F]
        assert not la, f"{ten} còn emoji: {la}"


def test_co_chu_theo_thang():
    co = {int(x) for x in re.findall(r"<Chu\b[^>]*?\bco=\{(\d+)\}", MAN)}
    co |= {int(x) for x in re.findall(r"fontSize:\s*(\d+)", MAN)}
    assert co and co <= THANG, f"cỡ chữ ngoài thang: {sorted(co - THANG)}"


def test_ba_nut_va_icon_bo_chung():
    assert re.search(r'<NutPhu ic="lap_lanh" chu="Gợi ý"', MAN)
    assert re.search(r'<NutTron ic="mic"', MAN)
    assert re.search(r'<NutPhu ic="dung" chu="Kết thúc"', MAN)
    assert MAN.count("<NutPhu ") == 2, "hàng nút dưới chỉ có Gợi ý · Mic · Kết thúc"
    assert "Chạm vào Rob để Rob dừng lại" in MAN


def test_go_cau_tra_loi_qua_cung_duong_cham():
    assert "Gõ câu trả lời" in MAN and "nc.guiChu(c)" in MAN
    assert "datGo" in LIB and "go.current" in LIB          # chế độ gõ: Rob đọc xong không mở micro


def test_khong_dong_ho():
    assert not re.search(r"dongho|dong_ho|useDemNguoc|VongDo|phút", MAN.replace("Khoảng 10 phút", ""))


def test_o_muc_tieu_2_cot_tren_may_hep():
    assert "width < 360" in MAN and "? 2 :" in MAN
    assert "numberOfLines" not in MAN                       # chữ ô mục tiêu xuống dòng, không cắt
