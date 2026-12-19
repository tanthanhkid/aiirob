"""Chấm điểm kiểm của kịch bản kiến thức — MỘT hàm cho cả widget lẫn chat/Voice.

Chấm theo MÃ (mã lựa chọn, con số, thứ tự, cặp), không theo chữ, nên học viên học bằng
tiếng Anh hay tiếng Việt cũng ra cùng một kết quả. Chỉ `dien_cho_trong` là chấm chữ, và
đáp án của nó khai theo từng ngôn ngữ.

Hai đường vào:
  · widget gửi câu trả lời CÓ CẤU TRÚC (`"a"`, `11236000`, `["b","a"]`, `{"t1":"p2"}`) → `cham()`;
  · chat/Voice gửi CÂU NÓI ("mình chọn B", "khoảng 11 triệu 236 nghìn") → `hieu()` đổi ra cấu
    trúc rồi mới `cham()`. `hieu()` trả cả cách nó hiểu, để ChatGPT xác nhận lại với học viên
    khi hiểu sai — chấm câu nói mà không nói mình hiểu gì là chấm oan không ai sửa được.
"""
import re
import unicodedata

import can_giup
import kien_thuc


# ---------------------------------------------------------------- chuẩn hoá chữ (mọi hệ chữ)

def chuan_chu(s: str) -> str:
    """NFKC, casefold, bỏ dấu câu và ký hiệu của MỌI hệ chữ, gộp khoảng trắng. Giữ nguyên
    dấu tiếng Việt và chữ Nhật/Trung — khác `engine.chuan` chỉ giữ a–z."""
    s = unicodedata.normalize("NFKC", s or "").casefold()
    s = "".join(" " if unicodedata.category(c)[0] in "PSZC" else c for c in s)
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- số

_NHAN = [  # (mẫu, hệ số) — dài trước ngắn
    (r"tỷ|tỉ|billion|bn", 1e9), (r"triệu|trieu|million|mn|tr", 1e6),
    (r"nghìn|ngàn|nghin|ngan|thousand|k", 1e3), (r"trăm|tram|hundred", 1e2),
]


def _he_don_vi(don_vi) -> float | None:
    """Hệ số đã nằm sẵn trong đơn vị của đáp án ("triệu đồng", {"en": "million VND"}) → 1e6."""
    ds = don_vi.values() if isinstance(don_vi, dict) else [don_vi]
    for x in ds:
        t = unicodedata.normalize("NFKC", str(x or "")).lower()
        for mau, he in _NHAN:
            if re.search(rf"(?<![a-zà-ỹ])(?:{mau})(?![a-zà-ỹ])", t):
                return he
    return None


def _so_don(s: str) -> float | None:
    """'11.236.000' / '11,236,000' / '11236000' / '11,5' / '11.5' → số."""
    s = s.strip().replace(" ", "")
    if not s:
        return None
    if re.fullmatch(r"-?\d{1,3}([.,]\d{3})+", s):              # phân nhóm hàng nghìn
        return float(re.sub(r"[.,]", "", s))
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+,\d+", s):            # 1.234,5 (kiểu Việt)
        return float(s.replace(".", "").replace(",", "."))
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+\.\d+", s):            # 1,234.5 (kiểu Anh)
        return float(s.replace(",", ""))
    if re.fullmatch(r"-?\d+([.,]\d+)?", s):
        return float(s.replace(",", "."))
    return None


def doc_so(s) -> float | None:
    """Câu có số → một số. Hiểu cả 'khoảng 11 triệu 236 nghìn', '11,24 triệu', '2.4tr', '25'."""
    if isinstance(s, bool):
        return None
    if isinstance(s, (int, float)):
        return float(s)
    t = unicodedata.normalize("NFKC", str(s or "")).lower()
    t = t.replace(" ", " ")
    manh = re.findall(r"(-?\d[\d.,]*)\s*(" + "|".join(p for p, _ in _NHAN) + r")?\b", t)
    if not manh:
        return None
    if not any(dv for _, dv in manh):
        return _so_don(manh[0][0].rstrip(".,"))
    tong = 0.0
    for so, dv in manh:                      # "11 triệu 236 nghìn 500" → cộng dồn
        v = _so_don(so.rstrip(".,"))
        if v is None:
            return None
        he = next((h for p, h in _NHAN if dv and re.fullmatch(p, dv)), 1)
        tong += v * he
    return tong


# ---------------------------------------------------------------- chấm có cấu trúc

def cham(dk: dict, tra_loi, lang: str = "vi", nguon: str = "vi") -> dict:
    """→ {dung, diem (0..1), ly_do}. `tra_loi` có cấu trúc theo `loai` (xem docs/trang-hoc.md)."""
    loai, da = dk.get("loai"), dk.get("dap_an")
    if loai == "trac_nghiem":
        dung = sorted(da) if isinstance(da, list) else [da]
        chon = tra_loi if isinstance(tra_loi, list) else [tra_loi]
        chon = sorted(str(x).strip().lower() for x in chon if x is not None and str(x).strip())
        ok = chon == sorted(str(x).lower() for x in dung)
        if isinstance(da, list) and not ok and chon:
            trung = len(set(chon) & {str(x).lower() for x in da})
            thua = len(set(chon) - {str(x).lower() for x in da})
            return {"dung": False, "diem": round(max(0, trung - thua) / len(da), 2), "ly_do": "chưa đủ hoặc thừa lựa chọn"}
        return {"dung": ok, "diem": 1.0 if ok else 0.0, "ly_do": "" if ok else "chọn sai"}
    if loai == "tinh_so":
        v = doc_so(tra_loi)
        if v is None:
            return {"dung": False, "diem": 0.0, "ly_do": "không đọc được số"}
        ss = float(dk.get("sai_so") or 0)
        if dk.get("sai_so_phan_tram"):
            ss = max(ss, abs(float(da)) * float(dk["sai_so_phan_tram"]) / 100)
        ok = abs(v - float(da)) <= ss + 1e-9
        he = _he_don_vi(dk.get("don_vi"))
        if not ok and he:
            # Đáp án 115 với đơn vị "triệu đồng": học viên nói "115 million" (đọc ra 1,15e8) hay gõ
            # đủ "115.000.000" đều là đúng. Gặp thật 01/10 khi Claude Code học thử bằng tiếng Anh.
            ok = abs(v / he - float(da)) <= ss + 1e-9
        return {"dung": ok, "diem": 1.0 if ok else 0.0, "ly_do": "" if ok else "số chưa đúng"}
    if loai == "sap_xep":
        if not isinstance(tra_loi, list):
            return {"dung": False, "diem": 0.0, "ly_do": "cần một thứ tự"}
        tl = [str(x) for x in tra_loi]
        cac = [da] + list(dk.get("dap_an_khac") or [])
        if any(tl == list(x) for x in cac):
            return {"dung": True, "diem": 1.0, "ly_do": ""}
        dung_cho = sum(1 for a, b in zip(tl, da) if a == b)
        return {"dung": False, "diem": round(dung_cho / len(da), 2), "ly_do": f"đúng vị trí {dung_cho}/{len(da)}"}
    if loai == "ghep_cap":
        if not isinstance(tra_loi, dict):
            return {"dung": False, "diem": 0.0, "ly_do": "cần các cặp ghép"}
        dung = sum(1 for k, v in da.items() if tra_loi.get(k) == v)
        ok = dung == len(da)
        return {"dung": ok, "diem": round(dung / len(da), 2), "ly_do": "" if ok else f"đúng {dung}/{len(da)} cặp"}
    if loai == "dien_cho_trong":
        cac = da.get(lang) or [] if isinstance(da, dict) else list(da or [])
        c = chuan_chu(str(tra_loi or ""))
        ok = bool(c) and any(c == chuan_chu(x) for x in cac)
        return {"dung": ok, "diem": 1.0 if ok else 0.0, "ly_do": "" if ok else "chưa khớp đáp án chấp nhận"}
    return {"dung": False, "diem": 0.0, "ly_do": f"loại «{loai}» không chấm được"}


# ---------------------------------------------------------------- hiểu câu nói

_TIEN_TO = r"(?:đáp\s*án|dap\s*an|chọn|chon|câu|cau|phương\s*án|phuong\s*an|option|answer|choice)(?:\s*(?:is|là|la))?"


def _tim_ma(t: str, ids: list[str]) -> list[str]:
    """Các mã lựa chọn nhắc tới trong câu: 'B', 'chọn b', '(c)', 'a và c', 'a, c'."""
    tl = t.lower()
    ids_l = [i.lower() for i in ids]
    # "chọn b" / "đáp án c" / "answer: a"
    m = re.findall(_TIEN_TO + r"\s*[:\-]?\s*\(?([a-z0-9])\)?(?![\w])", tl)
    if m:
        chon = [x for x in m if x in ids_l]
        if chon:
            # "đáp án a và c": thêm các mã đứng liền sau
            duoi = re.findall(r"(?:và|va|and|,|&)\s*\(?([a-z0-9])\)?(?![\w])", tl)
            return list(dict.fromkeys(chon + [x for x in duoi if x in ids_l]))
    # câu chỉ gồm các mã: "b", "a, c", "a và c"
    tron = re.fullmatch(r"\s*\(?([a-z0-9])\)?\s*((?:(?:,|và|va|and|&)\s*\(?[a-z0-9]\)?\s*)*)[.!]?\s*", tl)
    if tron:
        cac = [tron.group(1)] + re.findall(r"\(?([a-z0-9])\)?", tron.group(2) or "")
        cac = [x for x in cac if x in ids_l]
        if cac:
            return list(dict.fromkeys(cac))
    return []


def hieu(dk: dict, noi: str, lang: str, nguon: str):
    """Câu nói → (câu trả lời có cấu trúc | None, cách hiểu để đọc lại cho học viên)."""
    loai = dk.get("loai")
    noi = str(noi or "")
    if loai == "trac_nghiem":
        ids = [x["id"] for x in dk.get("lua_chon", [])]
        chon = _tim_ma(noi, ids)
        if not chon:                     # nói bằng nội dung lựa chọn
            c = chuan_chu(noi)
            for x in dk.get("lua_chon", []):
                nd = chuan_chu(kien_thuc.chu_hoac_nguon(x.get("noi_dung"), lang, nguon))
                if nd and (nd == c or (len(nd) >= 4 and nd in c)):
                    chon.append(x["id"])
        if not chon:
            return None, "không nhận ra lựa chọn nào"
        nhieu = isinstance(dk.get("dap_an"), list)
        tra = chon if nhieu else chon[0]
        if not nhieu and len(chon) > 1:
            return None, f"nhắc tới nhiều lựa chọn ({', '.join(chon)}), cần chọn một"
        return tra, "chọn " + ", ".join(chon)
    if loai == "tinh_so":
        v = doc_so(noi)
        return (v, f"số {v:g}") if v is not None else (None, "không đọc được số")
    if loai == "sap_xep":
        ids = [x["id"] for x in dk.get("muc", [])]
        tl = re.findall(r"(?<![\w])([a-z0-9]+)(?![\w])", noi.lower())
        thu_tu = [i for i in tl if i in [x.lower() for x in ids]]
        thu_tu = [ids[[x.lower() for x in ids].index(i)] for i in dict.fromkeys(thu_tu)]
        if len(thu_tu) != len(ids):
            return None, f"cần đủ {len(ids)} mục theo thứ tự, nhận được {len(thu_tu)}"
        return thu_tu, "thứ tự " + " → ".join(thu_tu)
    if loai == "ghep_cap":
        trai = {x["id"].lower(): x["id"] for x in dk.get("trai", [])}
        phai = {x["id"].lower(): x["id"] for x in dk.get("phai", [])}
        cap = {}
        for a, b in re.findall(r"(?<![a-z0-9])([a-z0-9]+)\s*(?:-|→|->|:|=|với|voi|with)\s*([a-z0-9]+)", noi.lower()):
            if a in trai and b in phai:
                cap[trai[a]] = phai[b]
        if len(cap) != len(trai):
            return None, f"cần ghép đủ {len(trai)} mục, nhận được {len(cap)}"
        return cap, ", ".join(f"{k}→{v}" for k, v in cap.items())
    if loai == "dien_cho_trong":
        return noi.strip(), f"điền «{noi.strip()}»"
    return None, "loại không hỗ trợ"


def la_bi(dk: dict, noi: str, tra, lang: str = "vi", nguon: str = "vi") -> bool:
    """«Con không biết» / «khó quá» / «I don't know» ở điểm kiểm (#117) — học viên ĐANG BÍ, không phải
    gõ sai số hay chọn sai. Dùng chung bộ nhận diện của bài luyện nói (`can_giup.la_can_giup`, #63).

    `tra` là kết quả `hieu()` của chính câu đó: hiểu được câu trả lời (có số, có mã lựa chọn) thì CHẤM
    như thường — «a» là lựa chọn A chứ không phải tiếng đệm, «không biết, chắc 5» là 5. Riêng
    `dien_cho_trong` luôn «hiểu» (mọi chữ đều là câu trả lời) nên chỉ coi là bí khi chữ đó không
    khớp đáp án nào."""
    if not can_giup.la_can_giup(noi):
        return False
    if dk.get("loai") == "dien_cho_trong":
        return not cham(dk, tra, lang, nguon)["dung"]
    return tra is None
