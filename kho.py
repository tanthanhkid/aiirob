"""Kho dữ liệu POC: sản phẩm (master prompt + giáo trình đã sinh) và tiến độ học viên.

File JSON phẳng trong `du_lieu/` — soi và sửa tay được bằng mắt, không thêm dependency.
Quy mô POC nên không cần khoá ghi: một máy, vài sản phẩm, vài học viên.
"""
import hashlib
import json
import os
import pathlib
import re
import time

HERE = pathlib.Path(__file__).parent
DU_LIEU = HERE / "du_lieu"
SAN_PHAM = DU_LIEU / "san_pham"
TIEN_DO = DU_LIEU / "tien_do"

NHAP, XUAT_BAN = "nhap", "xuat_ban"


def _mkdir():
    SAN_PHAM.mkdir(parents=True, exist_ok=True)
    TIEN_DO.mkdir(parents=True, exist_ok=True)


def an_toan(s: str) -> str:
    """Chuỗi bất kỳ → tên file an toàn.

    Tên học viên là tiếng Việt có dấu, mà lọc về ASCII thì "Bé An" và "Bê Ăn" ra cùng một
    tên — hai người đè tiến độ của nhau, im lặng. Nên hễ có ký tự bị thay là gắn thêm băm
    của chuỗi GỐC.
    """
    goc = (s or "").strip()
    sach = re.sub(r"[^A-Za-z0-9_-]+", "-", goc).strip("-")[:40]
    if sach == goc:
        return sach or "khong-ten"
    bam = hashlib.sha1(goc.encode()).hexdigest()[:6]
    return f"{sach or 'x'}-{bam}"


def bay_gio() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def _ghi_json(p: pathlib.Path, d: dict):
    """Ghi nguyên tử: file tạm cùng thư mục rồi `os.replace`.

    `write_text` thẳng thì tiến trình chết giữa chừng để lại JSON cụt. Với tiến độ thì mất
    một học viên, còn với sản phẩm thì `ds_san_pham` `continue` bỏ qua im lặng ⇒ **sản phẩm
    biến mất khỏi danh sách** mà không ai biết vì sao.
    """
    tam = p.with_suffix(p.suffix + ".tam")
    tam.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    os.replace(tam, p)                    # nguyên tử trên cùng filesystem


# ---------------------------------------------------------------- sản phẩm

def ds_san_pham(chi_xuat_ban=False) -> list[dict]:
    """Danh sách sản phẩm, KHÔNG kèm giáo trình (cho nhẹ). Mới sửa xếp trước."""
    _mkdir()
    out = []
    for p in SAN_PHAM.glob("*.json"):
        try:
            d = json.loads(p.read_text())
        except Exception as e:
            # Bỏ qua im lặng thì sản phẩm biến mất khỏi danh sách mà không ai biết vì sao.
            out.append({"ma": p.stem, "ten": f"⚠ FILE HỎNG — {e}", "trang_thai": "hong",
                        "so_nut": 0, "sua_luc": ""})
            continue
        if chi_xuat_ban and d.get("trang_thai") != XUAT_BAN:
            continue
        gt = d.get("giaotrinh") or {}
        out.append({"ma": d.get("ma"), "ten": d.get("ten"), "trang_thai": d.get("trang_thai", NHAP),
                    "so_nut": len(gt.get("nut", [])), "sua_luc": d.get("sua_luc", "")})
    return sorted(out, key=lambda d: d.get("sua_luc", ""), reverse=True)


def doc_sp(ma: str) -> dict | None:
    _mkdir()
    p = SAN_PHAM / f"{an_toan(ma)}.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except Exception as e:
        raise ValueError(f"File sản phẩm «{p.name}» hỏng, không đọc được: {e}") from e


def ghi_sp(d: dict) -> dict:
    _mkdir()
    d.setdefault("trang_thai", NHAP)
    d.setdefault("giaotrinh", None)
    d["sua_luc"] = bay_gio()
    _ghi_json(SAN_PHAM / f"{an_toan(d['ma'])}.json", d)
    return d


def xoa_sp(ma: str) -> tuple[bool, int]:
    """Xoá sản phẩm VÀ tiến độ của nó → (đã xoá sản phẩm?, số tiến độ đã xoá).

    Bỏ lại tiến độ thì bảng *Tiến độ* của admin hiện học viên của một sản phẩm không còn
    tồn tại, và càng dùng càng rác.
    """
    _mkdir()
    p = SAN_PHAM / f"{an_toan(ma)}.json"
    co = p.exists()
    if co:
        p.unlink()
    n = 0
    for q in TIEN_DO.glob(f"*__{an_toan(ma)}.json"):
        q.unlink()
        n += 1
    return co, n


# ---------------------------------------------------------------- tiến độ

def _p_td(hv: str, ma: str) -> pathlib.Path:
    return TIEN_DO / f"{an_toan(hv)}__{an_toan(ma)}.json"


def doc_td(hv: str, ma: str) -> dict:
    _mkdir()
    p = _p_td(hv, ma)
    if p.exists():
        try:
            return json.loads(p.read_text())
        except Exception:
            pass
    return {"hoc_vien": hv, "san_pham": ma, "nut_i": 0, "xong": False, "luot": []}


def ghi_td(hv: str, ma: str, nut_i: int, xong: bool, luot: dict | None = None, log=None):
    """Cập nhật vị trí đang học; `luot` có thì nối thêm vào lịch sử.

    Thiếu tên học viên hay mã sản phẩm thì KHÔNG ghi được — nhưng phải nói ra. Trước đây
    `return` lặng lẽ, nên học viên bỏ trống ô tên là học xong cả bài rồi mất sạch tiến độ
    mà không đâu có một dòng nào.
    """
    if not hv or not ma:
        if log:
            log("TIEN_DO", "KHÔNG ghi được",
                f"thiếu {'tên học viên' if not hv else ''}{' và ' if not hv and not ma else ''}"
                f"{'mã sản phẩm' if not ma else ''}")
        return
    d = doc_td(hv, ma)
    d["nut_i"], d["xong"], d["sua_luc"] = nut_i, xong, bay_gio()
    if luot:
        d["luot"].append(luot)
    _ghi_json(_p_td(hv, ma), d)


def ds_td(ma: str | None = None) -> list[dict]:
    """Tiến độ mọi học viên (của một sản phẩm, hoặc tất cả). Kèm lượt gần nhất.

    Bỏ qua bản ghi trỏ tới sản phẩm không còn — lưới an toàn cho tiến độ mồ côi do file bị
    xoá tay, vì `xoa_sp` đã dọn kèm rồi.
    """
    _mkdir()
    con = {p.stem for p in SAN_PHAM.glob("*.json")}
    out = []
    for p in TIEN_DO.glob("*.json"):
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        if ma and d.get("san_pham") != ma:
            continue
        if an_toan(d.get("san_pham") or "") not in con:
            continue
        luot = d.get("luot", [])
        out.append({"hoc_vien": d.get("hoc_vien"), "san_pham": d.get("san_pham"),
                    "nut_i": d.get("nut_i", 0), "xong": d.get("xong", False),
                    "so_luot": len(luot), "cuoi": luot[-1] if luot else None,
                    "sua_luc": d.get("sua_luc", "")})
    return sorted(out, key=lambda d: d.get("sua_luc", ""), reverse=True)


# ---------------------------------------------------------------- seed

def seed():
    """Kho rỗng thì nạp `giaotrinh.json` sẵn có thành sản phẩm đầu tiên, đã xuất bản —
    để hệ thống chạy được ngay và bài đã soạn tay không mất."""
    _mkdir()
    if any(SAN_PHAM.glob("*.json")):
        return
    p = HERE / "giaotrinh.json"
    if not p.exists():
        return
    gt = json.loads(p.read_text())
    ghi_sp({"ma": "EN-DL", "ten": gt.get("ten", "Tiếng Anh du lịch"),
            "master_prompt": "(Bài soạn tay ban đầu, không sinh từ master prompt.)",
            "so_nut": len(gt.get("nut", [])), "trang_thai": XUAT_BAN, "giaotrinh": gt})
