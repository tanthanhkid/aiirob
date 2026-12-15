"""Số đo sau buổi học (#33) — đọc lại thứ hệ thống ĐÃ GHI, không ghi thêm gì lên đường nóng.

Nguồn duy nhất là `du_lieu/tien_do/*.json`: mỗi lượt đã có `nut`, `nguoi`, `nhan`, `trung`,
`tong_ms`, và từ #33 thêm `ban`, `cach`, `on_bu`. Cố ý KHÔNG đọc `log/phien-*.txt`: log là
văn bản cho người soi, định dạng đổi theo từng lần sửa `self.log(...)`; dựng số liệu trên nó
là số liệu vỡ lặng lẽ ở lần đổi chữ kế tiếp.

Bốn thứ:
- `suc_khoe(ma)`   A1 — mỗi nút của mỗi bản: tỉ lệ nhãn, tỉ lệ trúng nhánh sinh sẵn, ôn bù.
- `cham_oan(ma)`   A2 — câu bị chấm `sai`/`lac_de` mà rất gần câu mục tiêu, hoặc Jev không chắc.
- `hanh_trinh(hv)` B1 — một học viên nhìn lại mình: điểm, lỗi hay mắc, từ đã học.
- `on_hom_nay(hv, ma)` B2 — các nút đến hạn ôn, kèm câu mục tiêu để hiện ra màn chọn bài.
"""
import datetime
import difflib
import json
import re
import statistics
import time
import unicodedata

import kho

# Ngưỡng A1. Nhỏ hơn TOI_THIEU lượt thì không tô gì: 1/2 lượt sai là 50% nhưng chẳng nói lên
# điều gì, và tô đỏ bừa là dạy admin lờ đi màu đỏ.
TOI_THIEU = 5
SAI_CAO = 0.40          # ≥40% lượt ở nút này là `sai`
TRUNG_THAP = 0.60       # <60% lượt ra tiếng bằng audio SINH SẴN

# Ngưỡng A2. Trên 0,93 thì khớp chuỗi đã tha rồi (`mcp_hoc.cham`); dưới 0,80 thì thường
# là sai thật. Khoảng giữa là chỗ bộ chấm NGHIÊM có thể mắng oan một câu nói đúng ý.
GAN_TU, GAN_DEN = 0.80, 0.93
TIN_THAP = 0.60         # Jev tự khai tin cậy dưới mức này

NHAN = ("dung", "sai", "lac_de", "doi_cau", "nghe_lai", "khac")


# cùng phép chuẩn hoá với `ca_tinh.chuan` (chép lại: so_lieu không cần kéo theo kho khối)
def _giu(ch: str) -> bool:
    """Ký tự giữ khi chuẩn hoá: chữ/số mọi bảng chữ + dấu kết hợp (Thái, Hindi: nhóm M*) + nháy đơn + dấu cách."""
    return ch.isalnum() or ch in "' " or unicodedata.category(ch)[0] == "M"


def chuan(s: str) -> str:
    """Chuẩn hoá chữ để chấm khớp chuỗi bài nói: chữ thường rồi NFKC (gộp chữ/số toàn khổ của bộ gõ Nhật), chỉ giữ chữ/số Unicode (Việt, Đức, Nhật, Thái…),
    nháy đơn GIỮA từ (I'm; nháy ở mép từ — trích dẫn ‘…’ — bỏ) và dấu cách.

    #237: trước đây lọc cứng a–z nên «học khác được không» thành «h c kh c c kh ng»; câu mẫu tiếng Nhật thành rỗng."""
    t = unicodedata.normalize("NFKC", (s or "").lower().replace("’", "'").replace("‘", "'"))
    t = "".join(ch if _giu(ch) else " " for ch in t)
    return re.sub(r"(?<!\S)'+|'+(?!\S)", " ", t).strip()


def gan(noi: str, nut: dict) -> float:
    """Tỉ lệ giống nhất giữa câu nói và câu mục tiêu / các biến thể chấp nhận."""
    c = chuan(noi)
    if not c:
        return 0.0
    return max((difflib.SequenceMatcher(None, c, chuan(m)).ratio()
                for m in [nut.get("muc_tieu", ""), *nut.get("chap_nhan", [])] if m), default=0.0)


def tin_cay(cach: str | None):
    m = re.search(r"tin cậy (\d+(?:\.\d+)?)", cach or "")
    return float(m.group(1)) if m else None


def _moi_td(ma: str | None = None):
    kho._mkdir()
    for _p, chu in kho._doc_het(kho.TIEN_DO):      # qua tầng lưu: ở Redis không có tệp nào
        try:
            d = json.loads(chu)
        except Exception:
            continue
        if ma and d.get("san_pham") != ma:
            continue
        if kho.an_toan(d.get("hoc_vien") or "").startswith("thu-"):   # học thử của giáo viên (#40)
            continue
        yield d


def _gt_ban(sp: dict, n: int) -> dict:
    """Giáo trình của bản n; bản 0 / ảnh chụp mất thì dùng bản sống."""
    if n:
        anh = kho.doc_ban(sp["ma"], n)
        if anh and anh.get("giaotrinh"):
            return anh["giaotrinh"]
    return sp.get("giaotrinh") or {}


# ---------------------------------------------------------------- A1 sức khoẻ từng nút

def suc_khoe(ma: str) -> dict:
    sp = kho.doc_sp(ma)
    if not sp:
        raise ValueError(f"Không có sản phẩm «{ma}»")
    moi = sp.get("ban") or 0
    gom: dict[int, dict[str, list]] = {}         # bản → nút → [lượt]
    hv_nut: dict[tuple, set] = {}
    for td in _moi_td(ma):
        for l in td.get("luot") or []:
            # lượt ghi trước #33 không mang `ban` → quy về bản đang ghim trong tiến độ
            b = l.get("ban") or td.get("ban") or moi
            gom.setdefault(b, {}).setdefault(l.get("nut"), []).append(l)
            hv_nut.setdefault((b, l.get("nut")), set()).add(td.get("hoc_vien"))

    ban_ds = []
    for b in sorted(set(gom) | ({moi} if moi else set()), reverse=True):
        gt = _gt_ban(sp, b)
        dong = []
        for i, nut in enumerate(gt.get("nut") or []):
            ls = gom.get(b, {}).get(nut.get("id"), [])
            n = len(ls)
            dem = {k: sum(1 for l in ls if l.get("nhan") == k) for k in NHAN}
            trung = sum(1 for l in ls if l.get("trung"))
            ms = [l["tong_ms"] for l in ls if isinstance(l.get("tong_ms"), (int, float))]
            canh = []
            if n >= TOI_THIEU:
                if dem["sai"] / n >= SAI_CAO:
                    canh.append(f"{dem['sai']}/{n} lượt sai — câu mục tiêu khó, hoặc chấm quá gắt")
                if trung / n < TRUNG_THAP:
                    canh.append(f"chỉ {trung}/{n} lượt trúng nhánh sinh sẵn — nhiều lượt đi đường đầy đủ")
            dong.append({"i": i, "id": nut.get("id"), "tinh_huong": nut.get("tinh_huong", ""),
                         "muc_tieu": nut.get("muc_tieu", ""), "giai_doan": nut.get("giai_doan"),
                         "so_luot": n, "so_hv": len(hv_nut.get((b, nut.get("id")), ())),
                         "dem": dem, "ti_le_trung": round(trung / n, 3) if n else None,
                         "ti_le_sai": round(dem["sai"] / n, 3) if n else None,
                         "on_bu": sum(1 for l in ls if l.get("on_bu")),
                         "ms_trung_vi": round(statistics.median(ms)) if ms else None,
                         "canh": canh})
        tong = sum(d["so_luot"] for d in dong)
        ban_ds.append({"ban": b, "hien_hanh": b == moi, "so_luot": tong,
                       "ti_le_trung": round(sum(d["ti_le_trung"] * d["so_luot"] for d in dong
                                                if d["so_luot"]) / tong, 3) if tong else None,
                       "nut": dong})
    return {"ma": ma, "ten": sp.get("ten"), "ban_hien_hanh": moi, "toi_thieu": TOI_THIEU,
            "ban_ds": ban_ds}


# ---------------------------------------------------------------- A2 hàng chờ chấm oan

def _p_bo_qua():
    return kho.DU_LIEU / "cham_oan_bo_qua.json"


def _doc_bo_qua() -> dict:
    p = _p_bo_qua()
    if kho._co(p):
        try:
            return json.loads(kho._doc(p))
        except Exception:
            pass
    return {}


def _khoa(nut_id: str, cau: str) -> str:
    return f"{nut_id}|{chuan(cau)}"


def _khoa_cu(nut_id: str, cau: str) -> str:
    """Khoá theo phép chuẩn hoá CŨ (chỉ a–z, trước #237) — mục admin đã bỏ qua lưu bằng khoá này vẫn được nhận."""
    return f"{nut_id}|" + re.sub(r"[^a-z0-9' ]+", " ", (cau or "").lower().replace("’", "'")).strip()


def cham_oan(ma: str) -> dict:
    """Gom theo (nút, câu đã chuẩn hoá). Chỉ đối chiếu với giáo trình SỐNG: câu đã được thêm
    vào `chap_nhan` rồi thì biến khỏi hàng chờ, kể cả khi lượt cũ vẫn nằm trong tiến độ."""
    sp = kho.doc_sp(ma)
    if not sp:
        raise ValueError(f"Không có sản phẩm «{ma}»")
    nut_theo_id = {n.get("id"): n for n in (sp.get("giaotrinh") or {}).get("nut") or []}
    bo = set(_doc_bo_qua().get(ma, []))
    gom: dict[str, dict] = {}
    for td in _moi_td(ma):
        for l in td.get("luot") or []:
            nut = nut_theo_id.get(l.get("nut"))
            if not nut or l.get("nhan") not in ("sai", "lac_de") or not (l.get("nguoi") or "").strip():
                continue
            c = chuan(l["nguoi"])
            if not c or c in {chuan(m) for m in [nut.get("muc_tieu", ""), *nut.get("chap_nhan", [])]}:
                continue
            g, tin = gan(l["nguoi"], nut), tin_cay(l.get("cach"))
            vi_sao = []
            if GAN_TU <= g < GAN_DEN:
                vi_sao.append(f"giống câu mẫu {g:.0%}")
            if l["nhan"] == "sai" and tin is not None and tin < TIN_THAP:
                vi_sao.append(f"bộ chấm chỉ tin {tin:.2f}")
            if not vi_sao:
                continue
            k = _khoa(nut["id"], l["nguoi"])
            # khoá cũ chỉ tin khi câu toàn ASCII (khoá cũ bỏ mọi chữ có dấu ⇒ «tôi», «tại», «tới» cùng một khoá)
            if k in bo or (c.isascii() and _khoa_cu(nut["id"], l["nguoi"]) in bo):
                continue
            m = gom.setdefault(k, {"khoa": k, "nut": nut["id"], "muc_tieu": nut.get("muc_tieu", ""),
                                   "cau": l["nguoi"].strip(), "nhan": l["nhan"], "gan": round(g, 3),
                                   "tin": tin, "vi_sao": vi_sao, "so_lan": 0, "hoc_vien": [],
                                   "cuoi": ""})
            m["so_lan"] += 1
            if td.get("hoc_vien") not in m["hoc_vien"]:
                m["hoc_vien"].append(td.get("hoc_vien"))
            m["cuoi"] = max(m["cuoi"], l.get("luc", ""))
    ten = kho.bang_ten()
    for m in gom.values():            # ID → tên để admin đọc; tiến độ trước #35 mang sẵn tên
        m["hoc_vien"] = [ten.get(kho.an_toan(h or ""), h) for h in m["hoc_vien"]]
    ds = sorted(gom.values(), key=lambda m: (-m["so_lan"], -m["gan"]))
    return {"ma": ma, "nguong": {"gan_tu": GAN_TU, "gan_den": GAN_DEN, "tin_thap": TIN_THAP},
            "ds": ds}


def chap_nhan_them(ma: str, nut_id: str, cau: str, kiem) -> dict:
    """Thêm một câu vào `chap_nhan` của đúng một nút — luật "nới từng câu, đừng sửa prompt".

    Đi qua CÙNG cổng `kiem` với `sua_nut` (truyền vào để khỏi import soan ở đây). Giống
    `sua_nut`: sửa giáo trình sống, học viên đang ghim bản cũ nhận khi admin xuất bản lại.
    """
    sp = kho.doc_sp(ma)
    if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
        raise ValueError("Sản phẩm chưa có giáo trình")
    nut = next((n for n in sp["giaotrinh"]["nut"] if n.get("id") == nut_id), None)
    if not nut:
        raise ValueError(f"Không có nút «{nut_id}» trong giáo trình hiện hành")
    cau = (cau or "").strip()
    if not chuan(cau):
        raise ValueError("Câu rỗng")
    ds = nut.setdefault("chap_nhan", [])
    if chuan(cau) not in {chuan(x) for x in ds}:
        ds.append(cau)
    loi = kiem(sp["giaotrinh"])
    if loi:
        raise ValueError("Giáo trình không hợp lệ sau khi thêm:\n" + "\n".join("• " + e for e in loi))
    return kho.ghi_sp(sp)


def bo_qua_oan(ma: str, khoa: str):
    """Admin xác nhận "sai thật" → không hiện lại câu này ở nút này nữa."""
    d = _doc_bo_qua()
    ds = d.setdefault(ma, [])
    if khoa not in ds:
        ds.append(khoa)
    kho._ghi_json(_p_bo_qua(), d)


# ---------------------------------------------------------------- B1 hành trình

def _chuoi_ngay(ngay: set[str]) -> int:
    """Số ngày học liên tiếp tính tới hôm nay (hoặc hôm qua — chưa học hôm nay chưa phải đứt)."""
    d = datetime.date.today()
    if d.isoformat() not in ngay:
        d -= datetime.timedelta(days=1)
    n = 0
    while d.isoformat() in ngay:
        n += 1
        d -= datetime.timedelta(days=1)
    return n


def hanh_trinh(hv: str) -> dict:
    """Mọi sản phẩm học viên này đã chạm vào. Chỉ sản phẩm còn tồn tại."""
    if not hv:
        return {"hoc_vien": "", "sp": [], "ngay_hoc": 0, "chuoi_ngay": 0, "tong_luot": 0}
    hom_nay = time.strftime("%Y-%m-%d")
    out, ngay, tong = [], set(), 0
    for td in _moi_td():
        if td.get("hoc_vien") != hv and kho.an_toan(td.get("hoc_vien") or "") != kho.an_toan(hv):
            continue
        try:
            sp = kho.doc_sp(td.get("san_pham") or "")
        except ValueError:
            continue
        if not sp:
            continue
        gt = _gt_ban(sp, td.get("ban") or 0)
        nut_ds = gt.get("nut") or []
        theo_id = {n.get("id"): n for n in nut_ds}
        luot = td.get("luot") or []
        tong += len(luot)
        ngay |= {l["luc"][:10] for l in luot if l.get("luc")}
        nl = td.get("nang_luc") or {}
        tu, thay = [], set()
        for nid, tt in nl.items():
            if tt != "da_dat" or nid not in theo_id:
                continue
            for m in theo_id[nid].get("ngu_lieu") or []:
                if isinstance(m, dict) and (m.get("noi_dung") or "").strip() and m["noi_dung"] not in thay:
                    thay.add(m["noi_dung"])
                    tu.append({"noi_dung": m["noi_dung"], "nghia": m.get("nghia", ""),
                               "phien_am": m.get("phien_am", "")})
        loi = sorted((td.get("loi_hay_mac") or {}).items(), key=lambda kv: -kv[1])[:5]
        den_han = [x for x in td.get("on_tap") or [] if x.get("den_ngay") and x["den_ngay"] <= hom_nay]
        diem = [{"tong": d.get("tong"), "dat": d.get("dat"), "luc": d.get("luc", ""),
                 "nhan_xet": d.get("nhan_xet", "")} for d in td.get("diem") or []]
        out.append({"ma": sp["ma"], "ten": sp.get("ten") or gt.get("ten", ""),
                    "xuat_ban": sp.get("trang_thai") == kho.XUAT_BAN,
                    "so_nut": len(nut_ds), "nut_i": td.get("nut_i", 0), "xong": td.get("xong", False),
                    "da_dat": sum(1 for v in nl.values() if v == "da_dat"),
                    "so_luot": len(luot), "diem": diem,
                    "loi_hay_mac": [{"loi": k, "so_lan": v} for k, v in loi],
                    "tu_da_hoc": tu, "den_han": len(den_han), "sua_luc": td.get("sua_luc", "")})
    out.sort(key=lambda d: d["sua_luc"], reverse=True)
    return {"hoc_vien": kho.ten_hv(hv), "sp": out, "ngay_hoc": len(ngay), "chuoi_ngay": _chuoi_ngay(ngay),
            "tong_luot": tong}


# ---------------------------------------------------------------- B2 ôn hôm nay

def on_hom_nay(hv: str, ma: str) -> list[dict]:
    """Nút đến hạn ôn (Leitner) của một học viên trên một sản phẩm, theo giáo trình đã ghim."""
    if not hv or not ma:
        return []
    ids = kho.den_han_on(hv, ma)
    if not ids:
        return []
    sp = kho.doc_sp(ma)
    if not sp:
        return []
    td = kho.doc_td(hv, ma)
    theo_id = {n.get("id"): n for n in _gt_ban(sp, td.get("ban") or 0).get("nut") or []}
    return [{"id": i, "muc_tieu": theo_id[i].get("muc_tieu", "")} for i in ids if i in theo_id]


def gt_on(hv: str, ma: str) -> dict | None:
    """Giáo trình rút gọn cho buổi ôn: chỉ các nút đến hạn, bỏ `giai_doan` và `luat`.

    Bỏ giai đoạn vì buổi ôn không phải một buổi học đầy đủ — bật máy 8 giai đoạn cho 3 nút
    ôn thì BR-12 sẽ báo "không qua S7" oan. Bỏ luật vì ôn bù trong buổi ôn là ôn của ôn.
    Nút giữ nguyên `bot`/`muc_tieu`/… nên audio `mo_bai` đã nằm trong cache: ra tiếng ngay.
    """
    ids = {x["id"] for x in on_hom_nay(hv, ma)}
    if not ids:
        return None
    sp = kho.doc_sp(ma)
    td = kho.doc_td(hv, ma)
    goc = _gt_ban(sp, td.get("ban") or 0)
    nut = [{k: v for k, v in n.items() if k != "giai_doan"} for n in goc.get("nut") or []
           if n.get("id") in ids]
    return {"ten": f"Ôn tập — {goc.get('ten') or sp.get('ten', '')}",
            "ket": f"Xong phần ôn hôm nay rồi, {len(nut)} câu đã được nhắc lại. Hẹn bạn lần sau nhé!",
            "nut": nut,
            "luat": []}     # danh sách RỖNG, không phải thiếu khoá: thiếu thì BoLuat lấy LUAT_MAC_DINH
