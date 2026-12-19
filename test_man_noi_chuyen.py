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


# ---------------------------------------------------------------- #248: trạng thái lỗi / mất mạng
def test_248_khong_nghe_ro_the_vang_va_meo():
    assert 'luot?.ket === "chua_ro"' in MAN and "Rob chưa nghe rõ" in MAN and "Mẹo: tắt TV, cầm máy gần miệng hơn" in MAN


def test_248_micro_bi_chan_mo_cai_dat_va_go_thay():
    assert "Linking.openSettings()" in MAN and "Gõ câu trả lời thay" in MAN and "Rob chưa nghe được con" in MAN
    assert 'datTamDung("mic_chan")' in LIB and "Cần quyền micro" not in LIB
    # quay lại từ Cài đặt có quyền ⇒ Rob tự nghe lại (không cần mở lại buổi)
    assert 'q.granted && tamDungRef.current === "mic_chan"' in LIB and "batDauRef.current()" in LIB


def test_248_im_lang_30_giay_va_goi_rob_oi():
    assert re.search(r"const CHO_NOI_MS = 30000;", LIB)
    assert 'datTamDung("im_lang")' in LIB and "laGoiRob(chu)" in LIB and "GOI_TOI_DA" in LIB
    assert "Con ơi, con còn đó không?" in MAN and "Hoặc nói «Rob ơi» để học tiếp" in MAN
    # 15 giây tối đa tính từ lúc bé bắt đầu nói, không phải từ lúc mở micro (không thì 30 giây chờ không bao giờ tới)
    assert "bay - noiTu >= NOI_TOI_DA_MS" in LIB and "bay - dau >= NOI_TOI_DA_MS" not in LIB


def test_248_cuoc_goi_app_chay_nen_tam_dung_ngay():
    assert 'datTamDung("nen")' in LIB and 'AppState.addEventListener("change"' in LIB
    assert "Rob dừng lại chờ con" in MAN and "Rob nhắc lại câu vừa hỏi rồi mới nghe tiếp" in MAN


def test_248_rob_loi_luyen_cau_mau_hoac_bo_qua():
    assert 'luot.ket === "rob_loi"' in MAN and "Rob đang bận một chút" in MAN
    assert "Nghe mẫu" in MAN and "Bỏ qua câu này" in MAN and "Nói theo mẫu" in MAN
    assert "`mau:${mucId}`" in LIB and "boQua: true" in LIB


def test_248_ket_thuc_hoi_truoc_khi_dung():
    assert "usePreventRemove(chan" in MAN and "Dừng buổi học nha?" in MAN
    assert "Học tiếp với Rob" in MAN and "Dừng, lần sau học tiếp" in MAN
    assert "const ketThuc = () => { nc.dung(); router.back(); }" not in MAN


def test_248_mat_mang_thu_lai_cung_khoa():
    assert 'datTamDung("mat_mang")' in LIB and "treo.current" in LIB and "THU_MANG_MS" in LIB
    assert "Mất kết nối mạng" in MAN and "Thử kết nối lại" in MAN and "Không mất điểm, không mất tiến độ" in MAN
