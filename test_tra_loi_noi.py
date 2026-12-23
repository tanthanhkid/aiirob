"""Bộ khớp lời nói (mobile/src/lib/tra-loi-noi.ts): câu có dãy dấu dài không làm treo màn học. Chạy thật bằng Node (tự bỏ qua nếu máy không có Node ≥ 22.6)."""
import json
import pathlib
import shutil
import subprocess

import pytest

TEP = pathlib.Path(__file__).parent / "mobile" / "src" / "lib" / "tra-loi-noi.ts"


def test_day_dau_cau_dai_khong_lam_treo():
    """Regex /[…]+$/ chạy bậc hai khi giữa câu có dãy dấu dài (mã cũ mất ~40 giây ở ca này ⇒ quá hạn 15 giây); kết quả cắt dấu giữ nguyên."""
    node = shutil.which("node")
    if not node or tuple(map(int, subprocess.check_output([node, "-v"], text=True).strip()[1:].split(".")[:2])) < (22, 6):
        pytest.skip("cần Node ≥ 22.6")
    ma = f"""import {{ traLoiTuLoi as f }} from {json.dumps(TEP.as_uri())};
const dien = {{ loai: "dien_cho_trong" }}, trac = {{ loai: "trac_nghiem", luaChon: [{{ id: "x", noiDung: "Quả táo." }}] }};
const dai = "a" + ".".repeat(200000) + "a";
console.log(JSON.stringify([f(dai, dien) === dai, f(dai, trac), f("Xin chào?!…", dien), f("...", dien), f("..quả táo.,-", trac)]));"""
    ra = subprocess.check_output([node, "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", ma], text=True, timeout=15)
    assert json.loads(ra) == [True, None, "Xin chào", None, "x"]
