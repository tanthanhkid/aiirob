"""Nạp một gói giáo trình "ăn liền" (Master Prompt + prompt từng ngày) từ dòng lệnh — cùng đường với
form /giao-vien/nap-goi, dùng khi nạp sẵn gói mẫu hoặc gói quá lớn để tải qua web.

    .venv/bin/python scripts/nap_goi.py <file.docx|.txt> <MA> "<tên khoá>" --tu-khoa "German,tiếng Đức" [--dut-ket "…"] [--nhap]
    DULICH_KHO=redis KV_REST_API_URL=… KV_REST_API_TOKEN=… .venv/bin/python scripts/nap_goi.py …   # nạp thẳng lên prod

Ghi đè nội dung gói cùng mã; tiến độ học viên giữ nguyên. Mã đang là khoá loại khác thì từ chối.
"""
import argparse
import pathlib
import sys

GOC = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

import goi_prompt  # noqa: E402
import kho  # noqa: E402
import luu_tru  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("tep")
ap.add_argument("ma")
ap.add_argument("ten")
ap.add_argument("--tu-khoa", default="")
ap.add_argument("--dut-ket", default="")
ap.add_argument("--nhap", action="store_true", help="chỉ lưu, không xuất bản")
a = ap.parse_args()

p = pathlib.Path(a.tep)
goi = goi_prompt.tach(goi_prompt.chu_tu_file(p.name, p.read_bytes()))
cu = kho.doc_sp(a.ma)
if cu and not goi_prompt.la_goi(cu):
    sys.exit(f"Mã {a.ma} đang là khoá loại khác — chọn mã khác.")
sp = goi_prompt.luu(a.ma, a.ten, goi, tu_khoa=a.tu_khoa.split(","), nguon=p.name, cau_dut_ket=a.dut_ket,
                    xuat_ban=not a.nhap)
print(f"[{luu_tru.che_do()}] {a.ma} · {sp.get('trang_thai')} · {sp['goi']['so_ngay']} ngày · "
      f"{sp['goi']['so_phu']} phần phụ · master {sp['goi']['do_dai_master']} ký tự")
for c in sp["goi"]["canh_bao"]:
    print("  cảnh báo:", c)
