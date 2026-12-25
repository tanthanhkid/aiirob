"""Cổng cuối buổi nói chuyện: kiểm tra không trợ giúp, chưa đạt thì dạy lại câu sai rồi kiểm tra lại. Không gọi AI.

Chỉ chạy khi câu của buổi khai `kiem_tra`: {"vi": tình huống tiếng Việt, "can": [[cụm, cụm thay thế], …]} — lời đạt khi mỗi nhóm có ít nhất một cụm."""
import math
import re

import ca_tinh

NGUONG = 0.75
_NOI_LAI = re.compile(r"(?<!\w)(?:nhắc lại|nói lại|đọc lại|nghe không rõ|repeat|say (?:it|that) again|pardon)(?!\w)", re.I)


def cua(nut: dict) -> dict | None:
    v = nut.get("kiem_tra")
    return v if isinstance(v, dict) and v.get("vi") and v.get("can") else None


def _tron(s: str) -> str:
    return f" {' '.join(ca_tinh.chuan(s).split())} "


def dung(loi: str, can: list[list[str]]) -> bool:
    c = _tron(loi)
    return all(any(_tron(x) in c for x in nhom) for nhom in can)


def loi_khai(nut: dict) -> str:
    """Lỗi của trường `kiem_tra` trong giáo trình; "" khi không khai hoặc khai đúng."""
    v = nut.get("kiem_tra")
    if v is None:
        return ""
    if not (isinstance(v, dict) and isinstance(v.get("vi"), str) and v["vi"].strip() and isinstance(v.get("can"), list) and v["can"]
            and all(isinstance(n, list) and n and all(isinstance(x, str) and x.strip() for x in n) for n in v["can"])):
        return "`kiem_tra` phải có `vi` và `can` (danh sách nhóm cụm từ)"
    return "" if dung(nut.get("muc_tieu") or "", v["can"]) else "`muc_tieu` không đạt chính `kiem_tra.can` của nó"


def giu_cong(gt: dict, tu: int, den: int) -> int:
    """Đường học khác (luyện từng câu, chat) không được đẩy vị trí từ `tu` qua hết một buổi có kiểm tra."""
    import khuon_buoi
    for a, b in khuon_buoi.chia_buoi(gt):
        if b > tu and den >= b and any(cua(x) for x in gt["nut"][a:b]):
            return max(tu, b - 1)
    return den


def mo(gt: dict, st: dict) -> dict | None:
    """Trạng thái kiểm tra của buổi: mọi câu mới, cộng câu ôn vừa nói sai. None khi buổi không khai `kiem_tra`."""
    cau = []
    for m in st["muc"]:
        k = cua(gt["nut"][m["goc"]]) if m.get("goc") is not None else None
        if k and (not m["on"] or st["sai"].get(m["id"])):
            cau.append({"id": m["id"], "id_goc": m["id_goc"], "vi": k["vi"], "can": k["can"], "cau": m["muc_tieu"], "ten": m["tinh_huong"]})
    if not cau:
        return None
    return {"cau": cau, "vong": 1, "buoc": "hoi", "cho": [c["id"] for c in cau], "dat": [], "hong": [], "lan": 0,
            "phai": [c["id"] for c in cau if st["sai"].get(c["id"])]}


def dang(kt: dict) -> dict:
    return next(c for c in kt["cau"] if c["id"] == kt["cho"][0])


def hoi(kt: dict) -> str:
    c = dang(kt)
    if kt["buoc"] == "day":
        return f"Nói theo mẫu: {c['cau']}"
    return f"Câu {[x['id'] for x in kt['cau']].index(c['id']) + 1}: {c['vi']}"


def qua(kt: dict) -> bool:
    return len(kt["dat"]) >= math.ceil(NGUONG * len(kt["cau"])) and set(kt["phai"]) <= set(kt["dat"])


def luot(kt: dict, loi: str, xh: dict) -> tuple[str, str]:
    """Một lượt → (kết quả, lời Rob); sửa `kt` tại chỗ. Kết quả: kt_nhac | kt_dung | kt_sai | kt_day | kt_dat."""
    bot, hv = xh["bot"], xh["hoc_vien"]
    if not _tron(loi).strip() or _NOI_LAI.search(loi):
        return "kt_nhac", hoi(kt)
    c = dang(kt)
    ok = dung(loi, c["can"])
    if kt["buoc"] == "day":
        if not ok and kt["lan"] < 1:
            kt["lan"] += 1
            return "kt_day", f"Chưa đúng mẫu, {hv} nói lại nhé: {c['cau']}"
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
