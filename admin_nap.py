"""Nạp sản phẩm luyện nói mới qua kênh quản trị. Xem trước không ghi dữ liệu."""
import json
import re

import ca_tinh
import kho
import khoi
import khuon_buoi
import luat
import luu_tru
import soan


def _khong_trung(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Trường JSON bị lặp: {key[:80]}")
        obj[key] = value
    return obj


def _doc(raw):
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Chọn tệp hoặc dán JSON của sản phẩm luyện nói.")
    if len(raw.encode()) > 1024 * 1024:
        raise ValueError("Tệp vượt quá 1 MB.")
    d = json.loads(raw.removeprefix("\ufeff"), object_pairs_hook=_khong_trung)
    if not isinstance(d, dict) or not isinstance(d.get("giaotrinh"), dict):
        raise ValueError("Cần JSON sản phẩm gồm ma, ten và giaotrinh.")
    if d.get("kieu", "noi") not in ("noi", "luyen_noi", ""):
        raise ValueError("Chỉ nhận khóa luyện nói.")
    # Chỉ nhận nội dung soạn bài. Không nhập trạng thái, số bản, quyền hay lịch sử duyệt.
    sp = {k: d[k] for k in ("ma", "ten", "nhom", "bac", "doi_tuong", "master_prompt",
                             "khoi", "xung_ho", "giaotrinh", *kho.SO_KHOA) if k in d}
    for k in ("ma", "ten", "nhom", "doi_tuong", "master_prompt"):
        if not isinstance(sp.get(k, ""), str):
            raise ValueError(f"Trường {k} phải là văn bản.")
    ma = sp["ma"] = sp.get("ma", "").strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{1,19}", ma):
        raise ValueError("Mã sản phẩm cần 2–20 ký tự chữ không dấu, số, - hoặc _.")
    sp["ten"] = sp.get("ten", "").strip()
    if not sp["ten"]:
        raise ValueError("Thiếu tên sản phẩm.")
    if sp.get("nhom") and not kho.doc_nhom(sp["nhom"]):
        raise ValueError("Nhóm chưa tồn tại. Hãy tạo nhóm hoặc sửa mã nhóm trước khi nạp.")
    if "bac" in sp and type(sp["bac"]) is not int:
        raise ValueError("Bậc phải là số nguyên.")
    so, loi = kho.chuan_so_khoa(sp)
    if loi:
        raise ValueError(loi)
    sp.update(so)
    errors = khoi.kiem(sp.get("khoi", []), cap="L2")
    if "xung_ho" in sp:
        sp["xung_ho"], loi = ca_tinh.chuan_xung_ho(sp["xung_ho"])
        errors.extend(loi)
    gt = sp["giaotrinh"]
    errors.extend(soan.kiem(gt))
    if "luat" in gt:
        errors.extend(luat.kiem(gt["luat"]))
    if errors:
        raise ValueError("\n".join(errors[:10]).replace("nút ", "câu "))
    sp.update(kieu="noi", trang_thai=kho.NHAP, so_nut=len(gt["nut"]), sua_luc=kho.bay_gio())
    return sp


def nap(raw, luu=False):
    try:
        sp = _doc(raw)
        gt = sp["giaotrinh"]
        tom = {"ma": sp["ma"], "ten": sp["ten"], "nhom": sp.get("nhom"),
               "buoi": len(khuon_buoi.chia_buoi(gt)), "cau": sp["so_nut"],
               "luyen": sum(len(v) if isinstance(v, list) else int(bool(v))
                            for v in (n.get("luyen") for n in gt["nut"])),
               "kiem": sum(bool(n.get("kiem_tra")) for n in gt["nut"])}
        data = json.dumps(sp, ensure_ascii=False, allow_nan=False)
        data.encode("utf-8")
    except json.JSONDecodeError as e:
        return {"loi": f"JSON không hợp lệ ở dòng {e.lineno}, cột {e.colno}."}
    except (TypeError, AttributeError, KeyError, IndexError, RecursionError, UnicodeError):
        return {"loi": "Cấu trúc hoặc kiểu dữ liệu không hợp lệ. Kiểm tra các trường của giáo trình."}
    except ValueError as e:
        return {"loi": str(e)[:1600]}
    # Kiểm tra và ghi một lần (SET NX trên Redis) kể cả khi hai người cùng xem trước.
    ma = sp["ma"]
    path = kho.SAN_PHAM / f"{kho.an_toan(ma)}.json"
    if kho.doc_sp(ma) is not None or (luu and not luu_tru.ghi_neu_chua(path, kho.DU_LIEU, data)):
        return {"loi": f"Mã {ma} đã tồn tại. Hãy chọn mã khác. Không ghi đè sản phẩm cũ."}
    return {"tom": tom, "daLuu": luu}
