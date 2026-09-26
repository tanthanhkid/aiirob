"""Chấm một câu nói theo đúng luật của dulich-mvp: khớp chuỗi, không hỏi LLM.

Chép từ `engine.chuan` / `Phien.khop_chuoi` chứ không import: trên Vercel chỉ có thư mục
`chatgpt/`, còn `engine.py` kéo theo cả khoá API lẫn Gemini Live. `test_chatgpt.py` so hai
bản với nhau để chúng không lệch dần mà không ai biết.

Luật vẫn NGHIÊM như bản giọng nói: cùng nghĩa mà khác từ khoá là sai. Muốn nới cho một câu
thì thêm vào `chap_nhan` của nút, đừng nới ở đây.
"""
import difflib
import re

NGUONG = 0.93          # trùng `engine.khop_chuoi`: từ đây trở lên là đúng
GAN_DUNG = 0.80        # trùng `so_lieu`: 0,80–0,93 là vùng "chấm oan" — nên động viên, cho nói lại


def chuan(s: str) -> str:
    return re.sub(r"[^a-z0-9' ]+", " ", (s or "").lower().replace("’", "'")).strip()


def cham(noi: str, nut: dict) -> dict:
    """→ {ket_qua: dung|sai, diem, gan_dung}. `diem` là tỉ lệ giống câu mẫu gần nhất."""
    c = chuan(noi)
    diem = 0.0
    for mau in [nut.get("muc_tieu", ""), *(nut.get("chap_nhan") or [])]:
        m = chuan(mau)
        if not m:
            continue
        ti_le = difflib.SequenceMatcher(None, c, m).ratio()
        if m in c or ti_le >= NGUONG:
            return {"ket_qua": "dung", "diem": round(ti_le, 2), "gan_dung": False}
        diem = max(diem, ti_le)
    return {"ket_qua": "sai", "diem": round(diem, 2), "gan_dung": diem >= GAN_DUNG}
