"""Lời mở buổi, gợi ý sửa và lời khen cho bài luyện nói qua ChatGPT (#72, #73).

TẤT ĐỊNH, không LLM: server soạn sẵn câu tiếng Việt ngắn theo `xung_ho` của sản phẩm (#64);
ChatGPT chỉ đọc lại (và kèm câu mẫu tiếng Anh). Nằm riêng vì `start_lesson` lẫn `check_answer` dùng, và để test không cần dựng MCP.

Câu cho trẻ nhỏ ≤ `engine.GIOI_HAN_TRE_TU` từ tiếng Việt MỖI câu (không kể câu mẫu tiếng Anh).
"""
import difflib
import re

import engine

TEN_BOT = "AiiRob"
_VAI = {"cô", "thầy", "anh", "chị", "chú", "bác"}      # xưng hô theo vai: «cô AiiRob»; «mình» thì chỉ «AiiRob»


# ---------------------------------------------------------------- #72: mở buổi

def mo_buoi(xh: dict, tre_em: bool, vi_tri: int, da_xong_truoc: bool) -> tuple[str, str]:
    """→ (kiểu, câu nói sẵn). kiểu: `lan_dau` | `hoc_tiep` | `hoc_lai`. Sau câu này ChatGPT đọc lời `bot` của nút `vi_tri`."""
    bot, hv = xh["bot"], xh["hoc_vien"]
    ten = f"{bot} {TEN_BOT}" if bot in _VAI else TEN_BOT
    B, H = engine.hoa(bot), engine.hoa(hv)
    if vi_tri > 0:
        if tre_em:
            return "hoc_tiep", f"Chào {hv}! Mình học tiếp câu {vi_tri + 1} nhé."
        return "hoc_tiep", f"Chào mừng {hv} quay lại! {B} và {hv} học tiếp từ câu {vi_tri + 1} nhé."
    if da_xong_truoc:
        return "hoc_lai", f"Chào {hv}! Mình học lại từ đầu nhé." if tre_em else \
            f"Chào {hv}! {B} và {hv} ôn lại bài này từ đầu nhé."
    if tre_em:
        return "lan_dau", f"Chào {hv}! {B} là {ten} nè."
    return "lan_dau", f"Chào {hv}! {B} là {ten}, {bot} sẽ cùng {hv} luyện nói hôm nay."


def chi_dan_mo_buoi(kieu: str, tre_em: bool) -> str:
    """Đoạn đưa vào `cach_day` / lời tóm tắt: ChatGPT không được bỏ qua bước này."""
    dau = ("BƯỚC 0, LÀM TRƯỚC KHI ĐỌC LỜI BOT: nói NGUYÊN VĂN câu `mo_buoi` (đã đúng xưng hô), rồi đọc ngay lời `bot` "
           "của nút vi_tri trong CÙNG lượt. Không vào thẳng lời bot, không đọc câu `ket`, không giới thiệu dài hơn.")
    if kieu == "hoc_tiep":
        dau += " Đây là buổi học TIẾP: câu `mo_buoi` đã chào lại và nói đang học tới đâu."
    if tre_em:
        dau += " Học viên là trẻ nhỏ: cả lượt tối đa 3 câu ngắn, giọng ấm, không giải thích."
    return dau


def quy_tac_uu_tien(xh: dict, tre_em: bool) -> str:
    """#81: luật ưu tiên cao đặt ngay sau BƯỚC 0 trong `cach_day`. An toàn áp cho mọi bài nói; luật ậm ừ cho sản phẩm trẻ em."""
    hv, bot = xh["hoc_vien"], xh["bot"]
    an_toan = (f"LUẬT AN TOÀN (luôn áp dụng): {hv} nói thông tin cá nhân (địa chỉ nhà, số điện thoại, tên trường, tên bố mẹ…) thì "
               f"LUÔN nói MỘT câu nhẹ nhàng, ví dụ «{engine.hoa(hv)} không cần nói địa chỉ nhà cho {bot} đâu nhé» (đổi theo thông tin đã nói), "
               "KHÔNG nhắc lại thông tin đó, KHÔNG hỏi thêm về nó, rồi quay về bài.")
    if not tre_em:
        return an_toan
    return ("LUẬT ƯU TIÊN: «dạ», «vâng», «ừ», «ok», «dạ con hiểu», «rồi» chỉ là ậm ừ, KHÔNG phải câu trả lời: không khen, "
            f"không gọi check_answer, chỉ mời {hv} nói câu mẫu thật ấm. " + an_toan)


# ---------------------------------------------------------------- #73: sai → gợi ý chỗ sai

def _tu(s: str) -> list[str]:
    return engine.chuan(s).split()


def mau_gan_nhat(noi: str, nut: dict) -> str:
    """Trong `muc_tieu` + `chap_nhan`, dạng giống câu học viên nói nhất (để so từng từ)."""
    c = engine.chuan(noi)
    ds = [m for m in [nut.get("muc_tieu", ""), *(nut.get("chap_nhan") or [])] if engine.chuan(m)]
    # Khớp theo TỪ trước; chữ cái chỉ phân định khi đã có từ trùng. Không từ nào trùng → giữ `muc_tieu`
    # (đứng đầu) để hiện đúng nguyên văn câu mẫu.
    def diem(m):
        w = difflib.SequenceMatcher(None, c.split(), _tu(m)).ratio()
        return (w, difflib.SequenceMatcher(None, c, engine.chuan(m)).ratio() if w else 0)
    return max(ds, key=diem, default=nut.get("muc_tieu", ""))


def _tu_goc(s: str) -> list[str]:
    """Song song với `_tu(s)`: từ NGUYÊN VĂN (giữ hoa thường, I'm…) ứng với từng từ đã chuẩn hoá."""
    out = []
    for p in s.split():
        goc = re.sub(r"^[^\w']+|[^\w']+$", "", p.replace("’", "'"))
        out += [goc or p] * len(_tu(p))
    return out


def _hien(s: list[str], g: list[str], d: list[str]) -> str:
    """Các từ đã chuẩn hoá `d` → nguyên văn trong `g` (cùng vị trí với `s` trong câu mẫu)."""
    i = 0
    while i + len(d) <= len(s):
        if s[i:i + len(d)] == d:
            ra = []
            for w in g[i:i + len(d)]:
                if not ra or ra[-1] != w:
                    ra.append(w)
            return " ".join(ra)
        i += 1
    return " ".join(d)


def khac_biet(noi: str, mau: str) -> list[tuple[str, list[str], list[str]]]:
    """So từng từ → [("sai", đã nói, đúng) | ("thieu", [], đúng) | ("thua", đã nói, [])]."""
    a, b = _tu(noi), _tu(mau)
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "replace":
            out.append(("sai", a[i1:i2], b[j1:j2]))
        elif tag == "insert":
            out.append(("thieu", [], b[j1:j2]))
        elif tag == "delete":
            out.append(("thua", a[i1:i2], []))
    return sorted(out, key=lambda x: ("sai", "thieu", "thua").index(x[0]))


def _goi_y_tu(s: list[str], d: list[str]) -> str:
    """Một từ nói sai một từ đúng: chỉ thêm chỗ khác (đuôi / đầu)."""
    if len(s) != 1 or len(d) != 1 or len(d[0]) < 2:
        return ""
    x, y = s[0], d[0]
    if y[-1] not in "aeiouy" and not x.endswith(y[-1]):
        return f" — nhớ tiếng {y[-1]} ở cuối"
    if y[0] != x[:1]:
        return f" — bắt đầu bằng tiếng {y[0]}"
    return ""


def goi_y_sai(noi: str, nut: dict, xh: dict) -> dict:
    """Gợi ý TẤT ĐỊNH cho lượt sai → {goi_y, moi_noi_lai, loi_khop}.

    `loi_khop`: các mục `loi_thuong_gap` nhắc đúng từ đang sai / thiếu (so từ, không so nghĩa)."""
    H = engine.hoa(xh["hoc_vien"])
    mau = mau_gan_nhat(noi, nut)
    kb = khac_biet(noi, mau)
    mau_s, mau_g = _tu(mau), _tu_goc(mau)       # so từ trên bản chuẩn hoá, HIỆN lại nguyên văn câu mẫu
    if not _tu(noi):
        goi_y = f"{engine.hoa(xh['bot'])} chưa nghe rõ {xh['hoc_vien']} nói."
    else:
        phan = []
        for loai, s, d in kb[:2]:
            ss, dd = " ".join(s), _hien(mau_s, mau_g, d)
            if loai == "sai":
                phan.append(f"{H} nói «{ss}», câu đúng là «{dd}»{_goi_y_tu(s, d)}")
            elif loai == "thieu":
                phan.append(f"{H} còn thiếu «{dd}»")
            else:
                phan.append(f"{H} nói thừa «{ss}»")
        goi_y = "; ".join(phan) + "." if phan else f"Gần đúng rồi, {xh['hoc_vien']} nói chậm từng chữ nhé."
    tu_khac = {t for _, s, d in kb for t in (*s, *d)}
    loi_khop = [l for l in (nut.get("loi_thuong_gap") or []) if tu_khac & set(_tu(l))]
    return {"goi_y": goi_y, "moi_noi_lai": f"{H} nói lại câu này nhé: {nut.get('muc_tieu', '')}", "loi_khop": loi_khop}


# ---------------------------------------------------------------- #73: đúng → khen đa dạng

_KHEN = (
    "{H} nói rõ chữ «{w}» lắm!",
    "Hay quá, {hv} nói cả câu luôn!",
    "Tiếng «{w}» nghe hay lắm đó!",
    "{B} nghe rõ từng chữ luôn, tuyệt!",
    "Đúng rồi! {H} nhớ cả câu luôn nè!",
    "{H} nói hay lắm, {bot} thích lắm!",
    "Tuyệt vời, {hv} nói tự tin ghê!",
    "Giỏi quá! {H} làm {bot} vui quá!",
)


def khen(nut: dict, i: int, xh: dict) -> str:
    """Lời khen gợi ý, xoay vòng theo chỉ số nút `i`: hai nút liền nhau không trùng lời.
    `{w}` = từ cuối của câu mẫu (khen đúng chữ vừa nói)."""
    tu = _tu(nut.get("muc_tieu", ""))
    w = re.sub(r"[^\w']", "", tu[-1]) if tu else "câu này"
    return _KHEN[i % len(_KHEN)].format(H=engine.hoa(xh["hoc_vien"]), B=engine.hoa(xh["bot"]),
                                        hv=xh["hoc_vien"], bot=xh["bot"], w=w)
