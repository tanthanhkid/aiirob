"""Học rảnh tay ở mọi loại khoá (trang học app): kiểm tĩnh màn + chạy thật bộ khớp lời nói → đáp án bằng Node (tự bỏ qua nếu máy không có Node ≥ 22.6)."""
import json
import pathlib
import re
import shutil
import subprocess

import pytest

SRC = pathlib.Path(__file__).parent / "mobile" / "src"
HOC = (SRC / "app" / "(app)" / "tre" / "[id]" / "hoc.tsx").read_text(encoding="utf-8")
THANH = (SRC / "lib" / "ranh-tay.tsx").read_text(encoding="utf-8")


def _chay(ca, ham="traLoiTuLoi"):
    node = shutil.which("node")
    if not node or tuple(map(int, subprocess.check_output([node, "-v"], text=True).strip()[1:].split(".")[:2])) < (22, 6):
        pytest.skip("cần Node ≥ 22.6")
    ma = (f"import {{ {ham} }} from {json.dumps((SRC / 'lib' / 'tra-loi-noi.ts').as_uri())};"
          f"console.log(JSON.stringify({json.dumps(ca, ensure_ascii=False)}.map(([l, d]) => {ham}(l, d))))")
    return json.loads(subprocess.check_output([node, "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", ma], text=True))


def _tn(*ds):
    return {"id": "c", "loai": "trac_nghiem", "de": "?", "daDat": False, "luaChon": [{"id": f"o{i}", "noiDung": x} for i, x in enumerate(ds)]}


def test_chon_dap_an_bang_loi():
    qua, dung = _tn("Quả táo", "Quả cam", "Quả táo xanh"), _tn("Đúng", "Sai")
    so = _tn("5", "15")
    ca = [("Quả cam.", qua), ("con chọn quả táo xanh ạ", qua), ("quả táo", qua), ("quả cam hay quả táo", qua), ("câu hai", qua), ("đáp án B", qua),
          ("ý thứ ba", qua), ("câu chín", qua), ("con chó", qua), ("không đúng", dung), ("Đúng!", dung), ("năm", so), ("", qua)]
    assert _chay(ca) == ["o1", "o2", "o0", None, "o1", "o1", "o2", None, None, None, "o0", "o0", None]


def test_so_va_dien_cho_trong():
    so, dien = {"id": "s", "loai": "tinh_so", "de": "?", "daDat": False}, {"id": "d", "loai": "dien_cho_trong", "de": "?", "daDat": False}
    ca = [("2,5 triệu.", so), ("con nghĩ là năm", so), ("hai mươi lăm", so), ("con không biết", so), ("không", so), ("-3", so),
          ("Hà Nội.", dien), ("  ", dien), ("abc", {**so, "loai": "sap_xep"})]
    assert _chay(ca) == ["2,5 triệu", "5", "25", None, "0", "-3", "Hà Nội", None, None]


def test_man_phu_moi_loai_khoa_va_khong_chong_giong():
    luot = HOC[HOC.index("const luotRt"):HOC.index("const dangRt")]
    assert "laAi && ht" in luot and 'buoc.loai === "noi"' in luot and 'buoc.loai === "kien_thuc"' in luot
    assert "oMan.current && !ranhTay" in HOC                 # đang rảnh tay ⇒ chỗ tự đọc khác im
    assert "Học rảnh tay với Rob" in HOC and "setRanhTay(false); }; }, [])" in HOC   # rời màn ⇒ tắt micro


def test_thanh_dung_thang_chu_khong_emoji_va_dung_khi_chay_nen():
    co = {int(x) for x in re.findall(r"<Chu\b[^>]*?\bco=\{(\d+)\}", THANH)}
    assert co and co <= {12, 14, 16, 20, 24}
    assert not [c for c in THANH if 0x1F000 <= ord(c) <= 0x1FAFF or 0x2600 <= ord(c) <= 0x27BF]
    assert 'AppState.addEventListener("change"' in THANH and "Linking.openSettings()" in THANH


def test_con_hoi_khac_con_tra_loi():
    hoi = [("con không hiểu", ""), ("em chưa biết làm", ""), ("mom là gì", "This is my mom."), ("tại sao lại thế", ""), ("cho con gợi ý", ""), ("khó quá", ""),
           ("I don't know", "Red."), ("đáp án là gì", "")]
    khong = [("quả cam", ""), ("What is this?", "What is this?"), ("where is the breakfast room", "Where is the breakfast room?"), ("ba triệu", ""), ("câu hai", ""),
             ("I am six", "I am six.")]
    assert _chay(hoi, "laHoi") == [True] * len(hoi) and _chay(khong, "laHoi") == [False] * len(khong)
    assert _chay([("mẹ tiếng Anh nói sao", ""), ("ai em sít", ""), ("ờ", "")], "laCauViet") == [True, False, False]


def test_giang_bai_noi_dung_duong_va_co_loi_ve():
    """Hỏi / bí ⇒ `hoc/giao-vien` (không tính sai); máy chủ cũ 404, hết lượt, tắt ⇒ học như cũ; đọc lời Rob chỉ theo id."""
    assert "/hoc/giao-vien`" in HOC and "[404, 429, 503].includes(e.status)" in HOC and 'nguon: "giao_vien", tinId: giangDang.id' in HOC
    assert "sauSai: true }).catch(() => null)" in HOC         # đã chấm xong thì lỗi lúc giảng không làm mất kết quả
    assert 'nhan === "nghe_vi"' in THANH


def test_so_viet_bang_chu():
    """Máy nghe ghi «ba triệu» thành chữ: phải chấm được (thử bản web 22/12 thấy Rob giảng mãi vì không đổi ra số)."""
    so = {"id": "s", "loai": "tinh_so", "de": "?", "daDat": False}
    ca = {"ba triệu": "3000000", "con nghĩ là hai mươi bốn triệu đồng": "24000000", "mười một triệu hai trăm ba mươi sáu nghìn": "11236000", "bảy triệu rưỡi": "7500000",
          "hai phẩy năm": "2.5", "không phẩy năm": "0.5", "mười lăm": "15", "hai mươi": "20", "một trăm linh năm": "105", "một trăm mười một phẩy sáu": "111.6", "mười hai ạ": "12",
          "hai mươi mốt": "21", "không phải mười": "10", "hai năm": None, "ba hay bốn": None, "con không biết": None, "tám chín mười": None, "ten": "10", "không": "0"}
    assert dict(zip(ca, _chay([(k, so) for k in ca]))) == ca


def test_so_noi_tat_khong_doan_va_so_co_linh():
    so = {"id": "s", "loai": "tinh_so", "de": "?", "daDat": False}
    mo = ["hai mươi năm", "mười năm", "một triệu hai", "một trăm hai", "ba nghìn tư"]
    ro = {"hai trăm rưỡi": "250", "một nghìn không trăm linh năm": "1005", "hai nghìn linh năm": "2005", "hai trăm năm mươi": "250", "một trăm linh hai": "102",
          "hai triệu rưỡi": "2500000", "một triệu hai trăm nghìn": "1200000", "mười lăm": "15", "hai mươi lăm": "25", "ba triệu": "3000000"}
    assert _chay([(x, so) for x in mo]) == [None] * len(mo)
    assert _chay([(x, so) for x in ro]) == list(ro.values())


def test_con_hoi_ma_rob_chua_giang_duoc_thi_khong_cham_sai():
    g = HOC[HOC.index("const guiRt"):HOC.index("const tiep = ")]
    assert "ket === null" in g and g.index("ket === null") < g.index("await cham(") and "setDocLai(true)" in g
    assert "docLai || " in HOC                              # đọc lại liền mấy lần cũng phải nghỉ, không đọc mãi
