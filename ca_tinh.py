"""Giọng của SẢN PHẨM và các hàm chữ THUẦN — không gọi mạng, không gọi AI.

Tách ra từ `engine.py` (08/10/2026, #153) khi gỡ phiên giọng nói trên web: máy chủ không còn
gọi LLM/TTS/STT nào, toàn bộ việc nghe–nói–chấm mềm do AI của NGƯỜI DÙNG làm qua MCP. Những gì
còn lại ở đây là thứ MCP (`mcp_hoc`, `loi_day`, `goi_y`, `xep_loai`, `mcp_soan`, `tham_dinh`) và
/admin vẫn cần: chuẩn hoá chữ để chấm khớp chuỗi, xưng hô (#64), nhận diện khoá trẻ em, rubric
chấm buổi mặc định.
"""
import re
import unicodedata

import khoi
import kho

GIOI_HAN_TRE_TU = 12                  # lời khen / sửa cho trẻ nhỏ: tối đa chừng này từ tiếng Việt
XUNG_HO_MAC_DINH = {"bot": "mình", "hoc_vien": "bạn"}
KHOI_NEN = ("ROLE", "TONE", "LANGUAGE_POLICY", "HARD_CONSTRAINTS", "SAFETY")   # khối đưa vào giọng bot
_TU_XH = re.compile(r"^[^\W\d_]+(?: [^\W\d_]+){0,2}$")       # 1–3 chữ cái, không dấu ngoặc / xuống dòng
_TRE_EM = re.compile(r"trẻ em|trẻ nhỏ|thiếu nhi|mầm non|tiểu học|\bbé\b|\bkids?\b|\bchildren\b|\bchild\b", re.I)
_TUOI = re.compile(r"(\d{1,2})(?:\s*[-–]\s*\d{1,2})?\s*tuổi", re.I)

# Rubric chấm cả buổi luyện nói khi giáo trình không khai `rubric`. Trước đây server gọi LLM chấm
# (`engine.prompt_cham`); nay AI của người dùng chấm rồi nộp qua `submit_session_review`.
RUBRIC_MAC_DINH = {
    "tieu_chi": [
        {"ma": "dung_mau", "ten": "Nói đúng mẫu", "trong_so": 40},
        {"ma": "tu_luc", "ten": "Tự lực (ít phải nhắc)", "trong_so": 30},
        {"ma": "tham_gia", "ten": "Mức độ tham gia", "trong_so": 30},
    ],
    "nguong_dat": 60,
}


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


def hoa(s: str) -> str:
    return s[:1].upper() + s[1:]


def chuan_xung_ho(x) -> tuple[dict, list[str]]:
    """Trường `xung_ho` của sản phẩm → (bản đã điền mặc định, danh sách lỗi). Thiếu / rỗng = mặc định."""
    if x is None or x == "":
        return dict(XUNG_HO_MAC_DINH), []
    if not isinstance(x, dict):
        return dict(XUNG_HO_MAC_DINH), ["`xung_ho` phải là {bot, hoc_vien}"]
    ra, loi = {}, []
    for k, ten in (("bot", "bot tự xưng"), ("hoc_vien", "gọi học viên")):
        v = re.sub(r"\s+", " ", str(x.get(k) or "")).strip().lower()
        if not v:
            ra[k] = XUNG_HO_MAC_DINH[k]
        elif len(v) > 20 or not _TU_XH.match(v):
            loi.append(f"Xưng hô ({ten}): 1–3 chữ, tối đa 20 ký tự, không số / dấu câu — «{v[:30]}»")
            ra[k] = XUNG_HO_MAC_DINH[k]
        else:
            ra[k] = v
    return ra, loi


def la_tre_em(sp: dict | None, khoi_ds: list[dict]) -> bool:
    """Sản phẩm nói với trẻ nhỏ không: đọc `doi_tuong` + khối ROLE/TONE/OBJECTIVE đã ghép.

    Không đọc SAFETY / HARD_CONSTRAINTS: «không nói chuyện người lớn với trẻ em» là luật cho MỌI
    sản phẩm, đọc nó thì sản phẩm người lớn nào cũng thành sản phẩm trẻ em.
    """
    chu = " ".join([(sp or {}).get("doi_tuong") or ""] +
                   [k.get("noi_dung") or "" for k in khoi_ds if k.get("loai") in ("ROLE", "TONE", "OBJECTIVE")])
    if any(int(m.group(1)) <= 12 for m in _TUOI.finditer(chu)):
        return True
    return bool(_TRE_EM.search(chu))


def ca_tinh_tu_sp(sp: dict | None) -> dict:
    """Sản phẩm → {xung_ho, khoi (văn bản L1+L2 đã ghép), tre_em}. Thiếu sản phẩm thì mặc định.

    Chỉ ROLE/TONE/LANGUAGE_POLICY/HARD_CONSTRAINTS/SAFETY (KHOI_NEN): SCOPE là cả master prompt
    dài vài nghìn chữ, OUTPUT_CONTRACT là hợp đồng JSON của việc SOẠN bài.
    """
    if not sp:
        return {"xung_ho": dict(XUNG_HO_MAC_DINH), "khoi": "", "tre_em": False}
    xh, _ = chuan_xung_ho(sp.get("xung_ho"))
    try:
        hn, _ = kho.khoi_cho(sp)
    except Exception:                  # kho hỏng thì vẫn học được, chỉ mất giọng riêng
        hn = []
    return {"xung_ho": xh, "tre_em": la_tre_em(sp, hn),
            "khoi": khoi.thanh_van([k for k in hn if k.get("loai") in KHOI_NEN])}
