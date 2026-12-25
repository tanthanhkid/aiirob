"""Cổng cuối buổi nói chuyện: kiểm tra không trợ giúp, chưa đạt thì dạy lại câu sai rồi kiểm tra lại. Không gọi AI.

Câu của buổi khai `kiem_tra` (bắt buộc để có cổng) và `luyen` (tuỳ chọn, luyện mẫu ở tình huống mới trước khi kiểm tra), mỗi mục là
{"vi": tình huống tiếng Việt, "can": [[cụm, cụm thay thế], …], "cam"?: [cụm không được có], "mau"?: câu đáp mẫu, "tu"?: từ gợi ý}.
Lời đạt khi mỗi nhóm `can` có ít nhất một cụm và không có cụm `cam`. `kiem_tra` là một mục hoặc danh sách: mỗi vòng kiểm tra dùng một mục khác."""
import math
import re

import ca_tinh

NGUONG = 0.75
_NOI_LAI = re.compile(r"(?<!\w)(?:nhắc lại|nói lại|đọc lại|nghe không rõ|repeat|say (?:it|that) again|pardon)(?!\w)", re.I)


def _ds(nut: dict, k: str) -> list[dict]:
    v = nut.get(k)
    return [{"cam": [], "tu": "", "mau": nut.get("muc_tieu") or "", **x} for x in (v if isinstance(v, list) else [v]) if isinstance(x, dict) and x.get("vi") and x.get("can")]


def cua(nut: dict) -> list[dict]:
    return _ds(nut, "kiem_tra")


def _tron(s: str) -> str:
    return f" {' '.join(ca_tinh.chuan(s).split())} "


def dung(loi: str, muc: dict) -> bool:
    c = _tron(loi)
    return all(any(_tron(x) in c for x in nhom) for nhom in muc["can"]) and not any(_tron(x) in c for x in muc.get("cam") or [])


def _nhom_chu(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)


def loi_khai(nut: dict) -> str:
    """Lỗi của `kiem_tra` / `luyen` trong giáo trình; "" khi không khai hoặc khai đúng."""
    for k in ("kiem_tra", "luyen"):
        v = nut.get(k)
        if v is None:
            continue
        for x in v if isinstance(v, list) and v else [v]:
            if not (isinstance(x, dict) and isinstance(x.get("vi"), str) and x["vi"].strip() and isinstance(x.get("can"), list) and x["can"]
                    and all(n and _nhom_chu(n) for n in x["can"]) and _nhom_chu(x.get("cam") or [])
                    and all(isinstance(x.get(t) or "", str) for t in ("mau", "tu"))):
                return f"mỗi mục `{k}` phải có `vi` và `can` (danh sách nhóm cụm từ)"
            mau = x.get("mau") or nut.get("muc_tieu") or ""
            if not dung(mau, x):
                return f"`{k}`: câu đáp mẫu «{mau}» không đạt chính luật chấm của nó"
    return ""


def giu_cong(gt: dict, tu: int, den: int) -> int:
    """Đường học khác (luyện từng câu, chat) không được đẩy vị trí từ `tu` qua hết một buổi có kiểm tra."""
    import khuon_buoi
    for a, b in khuon_buoi.chia_buoi(gt):
        if b > tu and den >= b and any(cua(x) for x in gt["nut"][a:b]):
            return max(tu, b - 1)
    return den


def _moi(gt: dict, m: dict) -> dict | None:
    return gt["nut"][m["goc"]] if m.get("goc") is not None else None


def mo_luyen(gt: dict, st: dict) -> dict | None:
    """Phần luyện: tình huống của các câu mới, xen kẽ từng mẫu câu. None khi buổi không khai `luyen` hoặc không có kiểm tra."""
    nut = [(m, _moi(gt, m)) for m in st["muc"] if not m["on"]]
    ds = [(m, _ds(n, "luyen")) for m, n in nut if n]
    if not any(cua(n) for _, n in nut if n) or not any(x for _, x in ds):
        return None
    cau = [{**x[i], "id": m["id"], "khung": m["goi_y_trong"] or m["muc_tieu"]} for i in range(max(len(x) for _, x in ds)) for m, x in ds if i < len(x)]
    return {"cau": cau, "i": 0, "buoc": "hoi", "lan": 0, "dung": 0, "sai": []}


def dang_luyen(lt: dict) -> dict:
    return lt["cau"][lt["i"]]


def hoi_luyen(lt: dict) -> str:
    c = dang_luyen(lt)
    if lt["buoc"] == "day":
        return f"Nói theo mẫu: {c['mau']}"
    return c["vi"] + (f" Từ gợi ý: {c['tu']}." if c["tu"] else "")


def luot_luyen(lt: dict, loi: str, xh: dict) -> tuple[str, str]:
    """Một lượt luyện → (lt_nhac | lt_dung | lt_sai | lt_day | lt_xong, lời Rob). Sai thì nói lại theo mẫu (tối đa hai lần) rồi mới sang câu kế."""
    if not _tron(loi).strip() or _NOI_LAI.search(loi):
        return "lt_nhac", hoi_luyen(lt)
    c = dang_luyen(lt)
    ok = dung(loi, c)
    if not ok and lt["buoc"] == "hoi":
        lt["buoc"] = "day"
        if c["id"] not in lt["sai"]:
            lt["sai"].append(c["id"])
        return "lt_sai", f"Chưa đúng. {hoi_luyen(lt)}"
    if not ok and lt["lan"] < 1:
        lt["lan"] += 1
        return "lt_day", f"Gần được rồi, {xh['hoc_vien']} nói lại nhé: {c['mau']}"
    ket = "lt_dung" if lt["buoc"] == "hoi" else "lt_day"
    lt["dung"] += ket == "lt_dung"
    lt.update(i=lt["i"] + 1, buoc="hoi", lan=0)
    dau = "Đúng rồi!" if ok else "Mình sang câu kế."
    return ("lt_xong", dau) if lt["i"] >= len(lt["cau"]) else (ket, f"{dau} {hoi_luyen(lt)}")


def mo(gt: dict, st: dict) -> dict | None:
    """Trạng thái kiểm tra của buổi: mọi câu mới, cộng câu ôn vừa nói sai. None khi buổi không khai `kiem_tra`."""
    cau, sai = [], {i for i, n in st["sai"].items() if n} | set((st.get("lt_kq") or {}).get("sai") or [])
    for m in st["muc"]:
        k = cua(_moi(gt, m) or {})
        if k and (not m["on"] or m["id"] in sai):
            cau.append({"id": m["id"], "id_goc": m["id_goc"], "ds": k, "cau": m["muc_tieu"], "ten": m["tinh_huong"]})
    if not cau:
        return None
    return {"cau": cau, "vong": 1, "buoc": "hoi", "cho": [c["id"] for c in cau], "dat": [], "hong": [], "lan": 0,
            "phai": [c["id"] for c in cau if c["id"] in sai]}


def dang(kt: dict) -> dict:
    c = next(c for c in kt["cau"] if c["id"] == kt["cho"][0])
    return {**c, **c["ds"][(kt["vong"] - 1) % len(c["ds"])]}


def hoi(kt: dict) -> str:
    c = dang(kt)
    if kt["buoc"] == "day":
        return f"Nói theo mẫu: {c['mau']}"
    return f"Câu {[x['id'] for x in kt['cau']].index(c['id']) + 1}: {c['vi']}"


def qua(kt: dict) -> bool:
    return len(kt["dat"]) >= math.ceil(NGUONG * len(kt["cau"])) and set(kt["phai"]) <= set(kt["dat"])


def luot(kt: dict, loi: str, xh: dict) -> tuple[str, str]:
    """Một lượt → (kết quả, lời Rob); sửa `kt` tại chỗ. Kết quả: kt_nhac | kt_dung | kt_sai | kt_day | kt_dat."""
    bot, hv = xh["bot"], xh["hoc_vien"]
    if not _tron(loi).strip() or _NOI_LAI.search(loi):
        return "kt_nhac", hoi(kt)
    c = dang(kt)
    ok = dung(loi, c)
    if kt["buoc"] == "day":
        if not ok and kt["lan"] < 1:
            kt["lan"] += 1
            return "kt_day", f"Chưa đúng mẫu, {hv} nói lại nhé: {c['mau']}"
        kt["lan"] = 0
        kt["cho"].pop(0)
        if kt["cho"]:
            return "kt_day", f"{'Tốt rồi!' if ok else 'Mình sang câu kế.'} {hoi(kt)}"
        kt.update(buoc="hoi", vong=kt["vong"] + 1, cho=[x["id"] for x in kt["cau"] if x["id"] not in kt["dat"]])
        return "kt_day", f"Giờ {bot} kiểm tra lại, không xem mẫu nhé. {hoi(kt)}"
    kt["cho"].pop(0)
    if ok:
        kt["dat"].append(c["id"])
    elif c["id"] not in kt["hong"]:
        kt["hong"].append(c["id"])
    ket, dau = ("kt_dung", "Đúng rồi!") if ok else ("kt_sai", "Câu này chưa đúng.")
    if kt["cho"]:
        return ket, f"{dau} {hoi(kt)}"
    if qua(kt):
        return "kt_dat", dau
    kt.update(buoc="day", lan=0, cho=[x["id"] for x in kt["cau"] if x["id"] not in kt["dat"]])
    return ket, (f"{dau} {hv.capitalize()} đúng {len(kt['dat'])}/{len(kt['cau'])} câu, chưa đạt. "
                 f"Mình học lại {len(kt['cho'])} câu rồi kiểm tra lại nhé. {hoi(kt)}")
