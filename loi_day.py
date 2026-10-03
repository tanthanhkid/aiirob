"""Lời mở buổi cho bài luyện nói qua ChatGPT (#72).

TẤT ĐỊNH, không LLM: server soạn sẵn câu tiếng Việt ngắn theo `xung_ho` của sản phẩm (#64);
ChatGPT chỉ đọc lại (và kèm câu mẫu tiếng Anh). Nằm riêng để test không cần dựng MCP.

Câu cho trẻ nhỏ ≤ `engine.GIOI_HAN_TRE_TU` từ tiếng Việt MỖI câu (không kể câu mẫu tiếng Anh).
"""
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

