"""#173: PROD /admin tab Nội dung hiện «undefined» ở nhãn trạng thái khoá.

Gốc: admin.html khai báo `function nhanTt` HAI lần (nhãn trạng thái khoá + nhận danh sách Thu tiền) trong cùng một script — JS
hoisting nên bản khai báo SAU đè bản trước, mọi lời gọi nhãn chạy hàm Thu tiền và trả `undefined`. Cùng lỗi: `ngayH` (tiến độ
«ngày N/M» bị hàm định dạng ngày giờ đè). Không lỗi cú pháp, không lỗi console — chỉ thấy bằng mắt. Test chặn cả lớp lỗi: trong mỗi
tệp HTML có JS, một tên hàm chỉ được khai báo một lần."""
import collections
import pathlib
import re

import pytest

GOC = pathlib.Path(__file__).parent
TEP = sorted(p for p in [GOC / "admin.html", GOC / "admin_ho_tro.html", GOC / "gioi_thieu.html", *GOC.glob("widget/*.html")] if p.exists())
KHAI_BAO = re.compile(r"^\s*function\s+([A-Za-z_$][\w$]*)\s*\(", re.M)


@pytest.mark.parametrize("tep", TEP, ids=lambda p: p.name)
def test_moi_ten_ham_chi_khai_bao_mot_lan(tep):
    dem = collections.Counter(KHAI_BAO.findall(tep.read_text(encoding="utf-8")))
    trung = {k: n for k, n in dem.items() if n > 1}
    assert not trung, f"{tep.name}: hàm khai báo trùng tên (bản sau đè bản trước — kiểu lỗi #173): {trung}"


def test_nhan_trang_thai_khoa_va_thu_tien_tach_ten():
    s = (GOC / "admin.html").read_text(encoding="utf-8")
    assert "function nhanTt(d)" in s and "function nhanTtDs(m)" in s
    assert 'm.type === "tt_ds") { nhanTtDs(m); }' in s
    assert "function ngayTdH(x)" in s and "function ngayH(t)" in s
