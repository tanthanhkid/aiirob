"""Người học hỏi nghĩa / nói không hiểu ⇒ trả lời bằng nghĩa soạn sẵn trong giáo trình, không gọi AI. Chỉ chạy khi câu khai `nghia`."""
import re
import unicodedata

import ca_tinh
import tiep_loi


def _khong_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d").replace("’", "'"))
    return " ".join(ca_tinh.chuan("".join(c for c in s if not unicodedata.combining(c))).split())


_AI = re.compile(r"\b(tai sao|vi sao|sao (?:lai|khong)|khac (?:gi|nhau)|why|difference)\b")
_NGHIA = re.compile(r"\b(nghia|la gi|la sao|giai thich|dich (?:cau|tu|ra|giup)|tieng anh|what does .*\bmean|what's the meaning|what is the meaning|meaning of|"
                    r"what do you mean)\b")
_BI = re.compile(r"\b(khong (?:hieu|biet|nho)|chua hieu|hong (?:hieu|biet)|bi roi|quen (?:roi|mat)|goi y|kho qua|giup (?:minh|con|em|toi|voi))\b")
_BI_ANH = re.compile(r"(?:(?:sorry|um|uh|oh|well|rob|no) )*(?:i (?:don't|do not|dont) (?:know|understand|get it|remember)(?: (?:it|that|this|what to say|how to say it|the question))?"
                     r"|i'm (?:confused|lost|not sure)|no idea|i have no idea|help me(?: please)?|can you help me|please help|i forgot|what)(?: (?:sorry|rob|please))*")
_HOI = re.compile(r"^(?:what|why|how|when|where|who|which|can|could|do|does|did|is|are|should|would)\b")
_BO = set("to the a an of in on for and is it my your you i have been out up la gi nghia tu cau nay do".split())


def loai(loi: str) -> str:
    """nghia = hỏi nghĩa · bi = không hiểu, không biết nói gì · "" = không phải (kể cả câu hỏi vì sao / khác gì: để AI)."""
    s = _khong_dau(loi)
    if _AI.search(s):
        return ""
    if _NGHIA.search(s):
        return "nghia"
    return "bi" if _BI.search(s) or _BI_ANH.fullmatch(s) else ""


def _giong(a: str, b: str) -> bool:
    return a == b or (min(len(a), len(b)) >= 4 and (a.startswith(b) or b.startswith(a)))


def tra_tu(loi: str, ngu_lieu: list[dict]) -> dict | None:
    """Mục từ vựng người học đang hỏi: theo chữ tiếng Anh, hoặc theo nghĩa tiếng Việt («người địa phương» nói sao)."""
    s = _khong_dau(loi)
    hoi = [w for w in s.split() if w not in _BO]
    tot, diem = None, 0
    for x in ngu_lieu:
        chu = [w for w in _khong_dau(x.get("noi_dung") or "").replace("-", " ").split() if w not in _BO]
        n = sum(any(_giong(w, h) for h in hoi) for w in chu)
        nghia = _khong_dau(x.get("nghia") or "")
        if len(nghia.split()) >= 2 and nghia in s:
            n += 5
        if n > diem:
            tot, diem = x, n
    return tot


def dap(loi: str, m: dict, muc: list[dict], xh: dict) -> str:
    """Lời Rob cho câu hỏi ở mục `m`; "" ⇒ không phải lượt trợ giúp, đi đường cũ."""
    k = loai(loi) if m.get("nghia") else ""
    if not k:
        return ""
    dau = tiep_loi.dau_cau(m)
    thu = f"{ca_tinh.hoa(xh['hoc_vien'])} thử bắt đầu bằng: {dau}…" if dau else f"{ca_tinh.hoa(xh['hoc_vien'])} nói thử nhé: {m['muc_tieu']}"
    ca_cau = f"Câu mẫu «{m['muc_tieu']}» nghĩa là: {m['nghia']}"
    if k == "nghia":
        x = tra_tu(loi, [*(m.get("ngu_lieu") or []), *(y for z in muc for y in z.get("ngu_lieu") or [])])
        return f"«{x['noi_dung']}» nghĩa là «{x['nghia']}». {thu}" if x else f"{ca_cau} {thu}"
    return f"Không sao! {xh['bot'].capitalize()} vừa hỏi: {m['rob_mo_vi']} {ca_cau} {thu}"


def la_ke(loi: str) -> bool:
    """Lời kể tiếng Anh tự do, không phải câu hỏi (không cần AI giải đáp)."""
    s = _khong_dau(loi)
    return len(s.split()) >= 3 and "?" not in loi and loi.isascii() and not _HOI.search(s) and not _AI.search(s)


def moi_theo_mau(m: dict, xh: dict) -> str:
    dau = tiep_loi.dau_cau(m)
    return f"Cảm ơn {xh['hoc_vien']} đã kể! Giờ nói bằng mẫu câu hôm nay nhé" + (f", bắt đầu bằng: {dau}…" if dau else f": {m['muc_tieu']}")
