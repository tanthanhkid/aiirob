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
    (DU_LIEU / "quyen").mkdir(parents=True, exist_ok=True)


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


def _td_rong() -> dict:
    """Bản ghi tiến độ rỗng. Phải là HÀM, không phải hằng số: list và dict trong một hằng
    số là đối tượng dùng chung, `append` vào đó sửa luôn hằng số cho mọi lần gọi sau —
    bộ test bắt được đúng cái này (số lượt cộng dồn giữa các test)."""
    return {"nut_i": 0, "xong": False, "luot": [],
            # Student State (tầng L4 của mô hình prompt 6 tầng trong FRD mục 2.3)
            "nang_luc": {},      # mã nút → dang_luyen|da_dat|can_on
            "loi_hay_mac": {},   # mô tả lỗi → số lần mắc
            "on_tap": [],        # hàng đợi Leitner: [{nut, hop, den_ngay}]
            "diem": []}          # lịch sử chấm cuối bài


def doc_td(hv: str, ma: str) -> dict:
    _mkdir()
    p = _p_td(hv, ma)
    if p.exists():
        try:
            return {**_td_rong(), **json.loads(p.read_text())}
        except Exception:
            pass
    return {**_td_rong(), "hoc_vien": hv, "san_pham": ma}


# Nguyên lý Leitner: trả lời đúng thì nâng hộp và giãn ngày ôn ra, sai thì về hộp 1.
# Khoảng cách theo FRD mục 3.4.3 (FR-ADM-033).
LEITNER = [1, 3, 7, 16, 35]


def cap_nhat_hoc(hv: str, ma: str, nut_id: str, nhan: str, loi_mac=None, log=None):
    """Cập nhật Student State sau một lượt: năng lực, lỗi hay mắc, hàng đợi ôn tập."""
    if not hv or not ma:
        return
    d = doc_td(hv, ma)
    nl = d["nang_luc"]
    if nhan == "dung":
        nl[nut_id] = "da_dat" if nl.get(nut_id) == "dang_luyen" else nl.get(nut_id, "da_dat")
        if nl.get(nut_id) != "da_dat":
            nl[nut_id] = "da_dat"
    elif nhan == "sai":
        nl[nut_id] = "dang_luyen"
        if loi_mac:
            d["loi_hay_mac"][loi_mac] = d["loi_hay_mac"].get(loi_mac, 0) + 1

    # hàng đợi ôn tập
    muc = next((x for x in d["on_tap"] if x["nut"] == nut_id), None)
    if nhan in ("dung", "sai"):
        if muc is None:
            muc = {"nut": nut_id, "hop": 0, "den_ngay": ""}
            d["on_tap"].append(muc)
        muc["hop"] = min(muc["hop"] + 1, len(LEITNER) - 1) if nhan == "dung" else 0
        muc["den_ngay"] = time.strftime(
            "%Y-%m-%d", time.localtime(time.time() + LEITNER[muc["hop"]] * 86400))
    _ghi_json(_p_td(hv, ma), d)
    if log:
        log("HOC", nut_id, f"năng lực={nl.get(nut_id)}",
            f"hộp Leitner={muc['hop'] if muc else '-'}", f"ôn lại {muc['den_ngay'] if muc else '-'}")


def den_han_on(hv: str, ma: str) -> list[str]:
    """Các nút đã đến hạn ôn lại — đầu vào cho giai đoạn ôn tập giãn cách."""
    if not hv or not ma:
        return []
    hom_nay = time.strftime("%Y-%m-%d")
    return [x["nut"] for x in doc_td(hv, ma)["on_tap"]
            if x.get("den_ngay") and x["den_ngay"] <= hom_nay]


def ghi_diem(hv: str, ma: str, diem: dict):
    if not hv or not ma:
        return
    d = doc_td(hv, ma)
    d["diem"].append({**diem, "luc": bay_gio()})
    _ghi_json(_p_td(hv, ma), d)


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
        diem = d.get("diem") or []
        on = [x for x in (d.get("on_tap") or []) if x.get("den_ngay")]
        out.append({"hoc_vien": d.get("hoc_vien"), "san_pham": d.get("san_pham"),
                    "nut_i": d.get("nut_i", 0), "xong": d.get("xong", False),
                    "so_luot": len(luot), "cuoi": luot[-1] if luot else None,
                    "diem": diem[-1] if diem else None, "so_lan_cham": len(diem),
                    "da_dat": sum(1 for v in (d.get("nang_luc") or {}).values() if v == "da_dat"),
                    "loi_hay_mac": d.get("loi_hay_mac") or {},
                    "on_tap": len(on), "sua_luc": d.get("sua_luc", "")})
    return sorted(out, key=lambda d: d.get("sua_luc", ""), reverse=True)


# ---------------------------------------------------------------- quyền sử dụng

QUYEN = None            # gán trong _mkdir, giữ cùng kiểu với SAN_PHAM/TIEN_DO
CAU_HINH_MAC_DINH = {"siet_quyen": False}


def _p_quyen(hv: str) -> pathlib.Path:
    return DU_LIEU / "quyen" / f"{an_toan(hv)}.json"


def doc_cau_hinh() -> dict:
    p = DU_LIEU / "cau_hinh.json"
    if p.exists():
        try:
            return {**CAU_HINH_MAC_DINH, **json.loads(p.read_text())}
        except Exception:
            pass
    return dict(CAU_HINH_MAC_DINH)


def ghi_cau_hinh(d: dict) -> dict:
    _mkdir()
    c = {**doc_cau_hinh(), **d}
    _ghi_json(DU_LIEU / "cau_hinh.json", c)
    return c


def doc_quyen(hv: str) -> dict:
    _mkdir()
    p = _p_quyen(hv)
    if p.exists():
        try:
            return json.loads(p.read_text())
        except Exception:
            pass
    return {"hoc_vien": hv, "quyen": []}


def ghi_quyen(hv: str, quyen: list[dict]) -> dict:
    _mkdir()
    d = {"hoc_vien": hv, "quyen": quyen, "sua_luc": bay_gio()}
    _ghi_json(_p_quyen(hv), d)
    return d


def ds_quyen() -> list[dict]:
    _mkdir()
    out = []
    for p in (DU_LIEU / "quyen").glob("*.json"):
        try:
            out.append(json.loads(p.read_text()))
        except Exception:
            continue
    return sorted(out, key=lambda d: d.get("hoc_vien", ""))


def co_quyen(hv: str, ma: str) -> tuple[bool, str]:
    """(được học không?, lý do). Cưỡng chế ở ĐÂY, không chỉ ẩn ở giao diện (BR-02).

    `siet_quyen` tắt (mặc định) thì ai cũng học được — POC cần demo chạy ngay, nhưng cơ chế
    phải có sẵn và bật được, chứ không phải viết sau.
    """
    if not doc_cau_hinh().get("siet_quyen"):
        return True, "chưa siết quyền"
    if not hv:
        return False, "chưa có tên học viên"
    hom_nay = time.strftime("%Y-%m-%d")
    for q in doc_quyen(hv).get("quyen", []):
        if q.get("trang_thai") not in (None, "hoat_dong"):
            continue
        if q.get("den_ngay") and q["den_ngay"] < hom_nay:
            continue
        if q.get("pham_vi") == "tat_ca" or q.get("ma") == ma:
            return True, "có quyền"
    return False, f"«{hv}» chưa được cấp quyền dùng sản phẩm này"


# ---------------------------------------------------------------- cảnh báo (FRD mục 3.10)

# Ba loại đáng làm trước vì DỮ LIỆU ĐÃ CÓ SẴN trong log từng lượt.
NGUONG_MAC_DINH = {
    "al_b01_lech_ti_le": 0.20,    # tỷ lệ lượt off-topic trong một buổi (mặc định 20% theo FRD)
    "al_b01_lech_so_lan": 3,      # hoặc phải chuyển hướng quá 3 lần
    "al_b06_sai_lien_tiep": 4,    # lặp lại / treo: sai liên tiếp ở CÙNG một nút
    "al_b09_tre_ms": 3000,        # suy giảm hiệu năng: một lượt vượt ngưỡng này
}
MUC = {"al_b01": "trung_binh", "al_b06": "trung_binh", "al_b09": "cao"}


def nguong() -> dict:
    return {**NGUONG_MAC_DINH, **(doc_cau_hinh().get("nguong") or {})}


def them_canh_bao(ma_al: str, ten: str, chi_tiet: str, hv=None, sp=None, nut=None) -> dict:
    _mkdir()
    p = DU_LIEU / "canh_bao.json"
    try:
        ds = json.loads(p.read_text()) if p.exists() else []
    except Exception:
        ds = []
    cb = {"ma": ma_al, "ten": ten, "muc": MUC.get(ma_al, "thap"), "chi_tiet": chi_tiet,
          "hoc_vien": hv, "san_pham": sp, "nut": nut,
          "trang_thai": "moi", "luc": bay_gio()}
    ds.append(cb)
    _ghi_json_list(p, ds[-500:])            # giữ 500 bản ghi gần nhất, POC không cần hơn
    return cb


def ds_canh_bao() -> list[dict]:
    p = DU_LIEU / "canh_bao.json"
    try:
        return list(reversed(json.loads(p.read_text()))) if p.exists() else []
    except Exception:
        return []


def dong_canh_bao(i: int, trang_thai="da_xu_ly"):
    """`i` là chỉ số trong danh sách ĐÃ ĐẢO (mới nhất trước), đúng thứ tự admin thấy."""
    p = DU_LIEU / "canh_bao.json"
    try:
        ds = json.loads(p.read_text())
    except Exception:
        return
    j = len(ds) - 1 - i
    if 0 <= j < len(ds):
        ds[j]["trang_thai"] = trang_thai
        ds[j]["xu_ly_luc"] = bay_gio()
        _ghi_json_list(p, ds)


def _ghi_json_list(p: pathlib.Path, ds: list):
    tam = p.with_suffix(p.suffix + ".tam")
    tam.write_text(json.dumps(ds, ensure_ascii=False, indent=1))
    os.replace(tam, p)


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
