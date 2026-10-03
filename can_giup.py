"""Nhận «không biết / khó quá / I don't know / dạ» — bé ĐANG BÍ, không phải trả lời sai (#63, #117).

Một bộ nhận diện dùng chung: bài luyện nói (`engine.la_can_giup`, thang hỗ trợ) và khoá kiến thức
(`mcp_hoc.check_answer` / `save_progress`). Luật tất định, 0 ms, không LLM.
"""
import re
import unicodedata


def _khong_dau(s: str) -> str:
    """Chữ thường, bỏ dấu tiếng Việt và dấu câu: «Con không biết!» → «con khong biet»."""
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d").replace("’", "'"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


# «Không biết» / «khó quá» / «I don't know» / «dạ» là bé ĐANG BÍ, không phải lạc đề — và cũng không
# phải xin bỏ câu (`doi_cau`). Chặn bằng luật tất định (0 ms, không LLM) VÀ nói rõ trong cả
# `prompt_phan_loai` lẫn `TIEU_CHI`: đường nào chấm cũng phải cùng kết luận.
CAN_GIUP = re.compile(
    r"\b(khong|chua|hok|ko)\s+(biet|nho|hieu|lam duoc|noi duoc|doc duoc)\b"
    r"|\bkho (qua|lam|ghe|vay)\b|\bquen (roi|mat)\b"
    r"|\b(do not|dont|don t|can t|cant|cannot) (know|say|speak|remember|do it)\b"
    r"|\bno idea\b|\bidk\b|\bnot sure\b|\b(too|so) hard\b|\bi forgot\b")
LA_CAU_HOI = re.compile(r"\b(la gi|nghia|the nao|tai sao|vi sao|doc sao|what|how|why|mean)\b")
CHI_AM_TIENG = {"da", "vang", "u", "uh", "um", "uhm", "hmm", "a", "o", "oh", "e"}


def la_can_giup(noi: str) -> bool:
    """Bé nói kiểu «không biết» / «khó quá» / «dạ» trơn → cần được giúp (thang hỗ trợ, #63).

    Chỉ xét câu NGẮN và không phải câu hỏi: «con không biết câu này nghĩa là gì» là `khac`,
    cần được đáp riêng chứ không phải bị đẩy sang đọc chậm.
    """
    c = _khong_dau(noi)
    tu = c.split()
    if not tu or len(tu) > 7 or LA_CAU_HOI.search(c):
        return False
    return bool(CAN_GIUP.search(c)) or all(t in CHI_AM_TIENG for t in tu)
