"""Ô biến trong câu mẫu bài nói (#245): `{ten}` (tên bé) và `{so}` (số 1–20, viết số hoặc chữ).

Ví dụ `muc_tieu` «I'm {ten}. I'm {so} years old.» khớp «I'm Na. I'm eight years old.» và «I'm Bin. I'm 6 years old.».
Chấm vẫn là khớp chuỗi (`mcp_hoc.cham` gọi `khop`), không gọi AI. Hàm THUẦN.

- `{ten}` khớp 1–3 từ chữ cái bất kỳ (tên Việt có dấu, tên nước ngoài).
- `{so}` khớp 1–20 bằng chữ số hoặc chữ tiếng Anh (one … twenty).
- Ô lạ (`{abc}`) không phải ô biến: `soan.kiem` chặn khi lưu.
"""
import re

import ca_tinh

BIEN = ("ten", "so")
_O = re.compile(r"\{(\w+)\}")
_SO_CHU = ("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
           "seventeen eighteen nineteen twenty").split()
_MAU_BIEN = {
    "ten": r"[^\W\d_]+(?: [^\W\d_]+){0,2}",
    "so": r"(?:20|1[0-9]|[1-9]|" + "|".join(sorted(_SO_CHU, key=len, reverse=True)) + ")",
}


def co_bien(s: str) -> bool:
    return any(m.group(1) in BIEN for m in _O.finditer(s or ""))


def o_la(s: str) -> list[str]:
    """Tên các ô `{…}` không thuộc BIEN (để `soan.kiem` báo)."""
    return [m.group(1) for m in _O.finditer(s or "") if m.group(1) not in BIEN]


def _regex(mau: str) -> re.Pattern | None:
    phan, cuoi = [], 0
    for m in _O.finditer(mau):
        if m.group(1) not in BIEN:
            continue
        phan.append(("chu", mau[cuoi:m.start()]))
        phan.append(("bien", m.group(1)))
        cuoi = m.end()
    phan.append(("chu", mau[cuoi:]))
    rx = []
    for loai, v in phan:
        if loai == "bien":
            rx.append(_MAU_BIEN[v])
        else:
            w = " ".join(ca_tinh.chuan(v).split())
            if w:
                rx.append(re.escape(w))
    if not any(loai == "bien" for loai, _ in phan):
        return None
    return re.compile(r"(?:^| )" + " ".join(rx) + r"(?: |$)")


def khop(noi_chuan: str, mau: str) -> bool:
    """Câu bé nói (đã `ca_tinh.chuan`) chứa câu mẫu có ô biến, theo ranh giới từ."""
    rx = _regex(mau)
    return bool(rx and rx.search(" ".join((noi_chuan or "").split())))


def bo_bien(mau: str) -> str:
    """Câu mẫu bỏ ô biến — để đo độ gần (gần đúng) khi không khớp."""
    return _O.sub(lambda m: "" if m.group(1) in BIEN else m.group(0), mau or "")


def dien(s: str, ten: str = "", so: str = "") -> str:
    """Thay ô biến để HIỆN câu mẫu: `{ten}` → tên gọi của bé, `{so}` → tuổi; thiếu giá trị thì «___»."""
    gia_tri = {"ten": (ten or "").strip(), "so": str(so or "").strip()}
    return _O.sub(lambda m: (gia_tri[m.group(1)] or "___") if m.group(1) in BIEN else m.group(0), s or "")
