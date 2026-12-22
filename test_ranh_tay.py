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


def _chay(ca):
    node = shutil.which("node")
    if not node or tuple(map(int, subprocess.check_output([node, "-v"], text=True).strip()[1:].split(".")[:2])) < (22, 6):
        pytest.skip("cần Node ≥ 22.6")
    ma = (f"import {{ traLoiTuLoi }} from {json.dumps((SRC / 'lib' / 'tra-loi-noi.ts').as_uri())};"
          f"console.log(JSON.stringify({json.dumps(ca, ensure_ascii=False)}.map(([l, d]) => traLoiTuLoi(l, d))))")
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
    assert _chay(ca) == ["2,5 triệu", "5", None, None, "0", "-3", "Hà Nội", None, None]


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
