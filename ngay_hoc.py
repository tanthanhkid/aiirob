"""Đơn vị tiến độ người dùng thấy là NGÀY, không phải «nút» (góp ý Khang 17/10/2026).

«Nút» là mục nhỏ nhất của giáo trình trong code (`giaotrinh.nut`) và giữ nguyên tên trong dữ liệu. Ra giao diện
(trang chọn khoá, trang giáo viên, /admin, lời AiiRob nói với học viên) thì đếm theo ngày học:
  · gói giáo trình (`goi_prompt`): mỗi nút đã là một ngày — «Ngày N» lấy từ tiến độ gói;
  · bài luyện nói: một ngày = một BUỔI của khuôn buổi (`khuon_buoi.chia_buoi`, vài câu mới mỗi buổi);
  · khoá kiến thức: mỗi phần (một trang học) là một ngày.
Hàm thuần, không gọi AI, không ghi gì.
"""
import goi_prompt
import khuon_buoi
import kien_thuc


def ngay_cua(sp: dict | None, td: dict | None, gt: dict | None = None) -> tuple[int, int]:
    """→ (ngày đang học, tổng số ngày), đếm từ 1. Chưa có giáo trình → (0, 0). Đã xong → (tổng, tổng).
    `gt` = giáo trình học viên đang ghim (bản cũ); bỏ trống thì lấy giáo trình hiện tại của sản phẩm."""
    sp, td = sp or {}, td or {}
    gt = gt if gt is not None else (sp.get("giaotrinh") or {})
    if goi_prompt.la_goi(sp):
        so = goi_prompt.ds_so_ngay(sp)
        if not so:
            return 0, 0
        if td.get("xong"):
            return len(so), len(so)
        ngay = goi_prompt.td_goi(td, sp)["ngay"]
        return (so.index(ngay) + 1 if ngay in so else 1), len(so)
    nut = gt.get("nut") or []
    if not nut:
        return 0, 0
    nut_i = max(0, int(td.get("nut_i") or 0))
    if kien_thuc.la_kien_thuc(sp or gt):
        tong = len(nut)
        return (tong if td.get("xong") else min(nut_i + 1, tong)), tong
    tong = len(khuon_buoi.chia_buoi(gt))
    if td.get("xong"):
        return tong, tong
    return khuon_buoi.so_buoi_dang(gt, td, td.get("ban") or 0, nut_i), tong


def ngay_xong(td: dict | None, ngay: int, tong: int) -> int:
    """#292: số ngày / buổi đã HOÀN THÀNH, từ kết quả `ngay_cua` — đang ở buổi 2/3 mà chưa xong thì 1; xong khoá thì đủ."""
    return tong if (td or {}).get("xong") else max(0, ngay - 1)


def nhan(ngay: int, tong: int) -> str:
    """«Ngày 3/12» — chữ dùng chung cho mọi trang."""
    return f"Ngày {ngay}/{tong}" if tong else "chưa có nội dung"
