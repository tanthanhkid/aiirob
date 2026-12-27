"""Lời mở buổi, gợi ý sửa và lời khen cho bài luyện nói qua ChatGPT (#72, #73).

TẤT ĐỊNH, không LLM: server soạn sẵn câu tiếng Việt ngắn theo `xung_ho` của sản phẩm (#64);
ChatGPT chỉ đọc lại (và kèm câu mẫu tiếng Anh). Nằm riêng vì `start_lesson` lẫn `check_answer` dùng, và để test không cần dựng MCP.

Câu cho trẻ nhỏ ≤ `ca_tinh.GIOI_HAN_TRE_TU` từ tiếng Việt MỖI câu (không kể câu mẫu tiếng Anh).
"""
import difflib
import re
import unicodedata

import can_giup
import ca_tinh
import o_bien

TEN_BOT = "AiiRob"
_VAI = {"cô", "thầy", "anh", "chị", "chú", "bác"}      # xưng hô theo vai: «cô AiiRob»; «mình» thì chỉ «AiiRob»


# ---------------------------------------------------------------- #72: mở buổi

def ten_goi(ten: str) -> str:
    """Tên Rob gọi con = ĐÚNG tên hiển thị Ba Mẹ đặt (#284): «Na bé bỏng» → «Na bé bỏng». Chỉ gộp khoảng trắng và bỏ chú thích «(…)».
    Người lớn (phụ huynh, giáo viên học thử) thì gọi bằng `ten_cuoi`."""
    return " ".join(re.sub(r"\([^)]*\)", " ", ten or "").split()) or " ".join(re.sub(r"[()]", " ", ten or "").split())


def ten_cuoi(ten: str) -> str:
    """«Nguyễn Văn An» → «An»: người Việt gọi người lớn bằng tên cuối."""
    phan = re.sub(r"\([^)]*\)", " ", ten or "").split()          # «Lan (học thử)» → «Lan»
    return phan[-1] if phan else ""


_HO = set("""nguyễn trần lê phạm hoàng huỳnh phan vũ võ đặng bùi đỗ hồ ngô đinh đoàn trịnh lương trương tạ phùng
nguyen tran le pham hoang huynh vu vo dang bui do ho ngo dinh doan trinh luong truong ta phung""".split())
_HO_HAY_TEN = set("dương lý đào lâm mai tô hà cao thái châu vương duong ly dao lam to ha thai chau vuong".split())   # «Mai Hoa» có thể là tên thân mật: chỉ coi là họ khi ≥ 3 chữ
_XUNG = {"bé", "be", "con", "em", "bạn", "cu", "cậu", "cô", "chị", "anh"}


def tach_chu(ten: str) -> list[str]:
    """Các chữ của tên, bỏ dấu câu / hình dính vào («Na✨», «Na-Na», «Na.») và số đứng riêng («Na 2» → Na: «I am 2» không phải tên)."""
    phan = re.split(r"[^\w'’]+|_+", unicodedata.normalize("NFC", ten_goi(ten)))
    return [p.strip("'’") for p in phan if any(c.isalpha() for c in p)]


def ten_che(con: dict) -> list[str]:
    """Mọi tên cần che của một con: tên đang dùng và các tên cũ (`ten_cu`) — bản chữ đã lưu trước khi Ba Mẹ đổi tên vẫn gọi tên cũ."""
    return sorted({t for t in [con.get("ten") or "", *(con.get("ten_cu") or [])] if t}, key=len, reverse=True)


def tu_ten(ten: str) -> list[str]:
    """Các chữ mà đứng MỘT MÌNH vẫn là tên con, để che trước khi gửi ra ngoài: họ tên thì chữ cuối («Nguyễn Văn An» → An), tên thân mật thì
    mọi chữ viết hoa trừ xưng hô («Na bé bỏng» → Na, «Bé Na» → Na); không chữ nào viết hoa thì lấy hết («na bé bỏng» → na, bỏng)."""
    phan = [re.sub(r"\d+$", "", p) or p for p in tach_chu(ten)]
    if not phan:
        return []
    if len(phan) >= 2 and phan[0].lower() in (_HO | _HO_HAY_TEN if len(phan) >= 3 else _HO) and phan[-1][:1].isupper() >= phan[0][:1].isupper():
        return [phan[-1]]
    rieng = [p for i, p in enumerate(phan) if p.lower() not in (_XUNG if i == 0 else {"bé", "be", "con", "em"})] or phan[-1:]      # «Minh Anh»: Anh là tên
    return list(dict.fromkeys([p for p in rieng if p[:1].isupper()] or rieng))


def cac_ten(ten: str) -> list[str]:
    """Mọi dạng tên cần che trong lời Rob / chữ gửi LLM, dài trước: tên hiển thị đủ chữ, bản bỏ «(…)», rồi từng chữ là tên."""
    ten = unicodedata.normalize("NFC", ten or "")
    ds = {" ".join(ten.split()), ten_goi(ten), *tu_ten(ten)}
    return sorted((t for t in ds if len(t) >= 2), key=len, reverse=True)


def mau_ten(t: str) -> str:
    """Biểu thức khớp nguyên từ một dạng tên, khoảng trắng dài ngắn đều khớp."""
    return r"(?<!\w)" + r"\s+".join(re.escape(p) for p in t.split()) + r"(?!\w)"


def ten_goi_ph(ten: str, ten_dang_nhap: str = "") -> str:
    """Tên gọi PHỤ HUYNH cho lời chào (#280): «8524_Trần Thị Kim Nghi» → «Nghi», «Mẹ Lan» → «Lan». Trả "" khi trường tên không phải tên
    người — trống, toàn số, email, «Phụ huynh», hoặc phần trước @ máy tự đặt lúc đăng ký — để app chào «Chào bạn!»."""
    ten = " ".join((ten or "").split())
    if "@" in ten or (ten and ten == (ten_dang_nhap or "").split("@")[0]):
        return ""
    ten = re.sub(r"^\d+\s*[_\-.:]\s*", "", ten)
    if unicodedata.normalize("NFC", ten).lower() == "phụ huynh":
        return ""
    goi = ten_cuoi(ten)
    chu = unicodedata.normalize("NFC", goi).replace("-", "").replace("'", "").replace("’", "")
    return goi if chu.isalpha() else ""


def mo_buoi(xh: dict, tre_em: bool, vi_tri: int, da_xong_truoc: bool, ten: str = "") -> tuple[str, str]:
    """→ (kiểu, câu nói sẵn). kiểu: `lan_dau` | `hoc_tiep` | `hoc_lai`. Sau câu này ChatGPT đọc lời `bot` của nút `vi_tri`.

    `ten` (tên thật từ tài khoản, góp ý Khang 10/10): lời chào gọi đúng tên — có tên trong câu đầu thì AI không còn
    hỏi «bạn tên gì?». Xưng hô (`hoc_vien`) vẫn dùng cho phần còn lại của câu."""
    bot, hv = xh["bot"], xh["hoc_vien"]
    if ten_goi(ten):
        mo_kieu, mo = mo_buoi(xh, tre_em, vi_tri, da_xong_truoc)
        goi = ten_goi(ten)
        return mo_kieu, mo.replace(f"Chào mừng {hv} quay lại!", f"Chào mừng {goi} quay lại!", 1).replace(f"Chào {hv}!", f"Chào {goi}!", 1)
    ten = f"{bot} {TEN_BOT}" if bot in _VAI else TEN_BOT
    B, H = ca_tinh.hoa(bot), ca_tinh.hoa(hv)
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
               f"LUÔN nói MỘT câu nhẹ nhàng, ví dụ «{ca_tinh.hoa(hv)} không cần nói địa chỉ nhà cho {bot} đâu nhé» (đổi theo thông tin đã nói), "
               "KHÔNG nhắc lại thông tin đó, KHÔNG hỏi thêm về nó, rồi quay về bài.")
    if not tre_em:
        return an_toan
    return ("LUẬT ƯU TIÊN: «dạ», «vâng», «ừ», «ok», «dạ con hiểu», «rồi» chỉ là ậm ừ, KHÔNG phải câu trả lời: không khen, "
            f"không gọi check_answer, chỉ mời {hv} nói câu mẫu thật ấm. " + an_toan)


# ---------------------------------------------------------------- #73: sai → gợi ý chỗ sai

def _tu(s: str) -> list[str]:
    return ca_tinh.chuan(s).split()


def mau_gan_nhat(noi: str, nut: dict) -> str:
    """Trong `muc_tieu` + `chap_nhan`, dạng giống câu học viên nói nhất (để so từng từ)."""
    c = ca_tinh.chuan(noi)
    ds = [m for m in [nut.get("muc_tieu", ""), *(nut.get("chap_nhan") or [])] if ca_tinh.chuan(m)]
    # Khớp theo TỪ trước; chữ cái chỉ phân định khi đã có từ trùng. Không từ nào trùng → giữ `muc_tieu`
    # (đứng đầu) để hiện đúng nguyên văn câu mẫu.
    def diem(m):
        w = difflib.SequenceMatcher(None, c.split(), _tu(m)).ratio()
        return (w, difflib.SequenceMatcher(None, c, ca_tinh.chuan(m)).ratio() if w else 0)
    return max(ds, key=diem, default=nut.get("muc_tieu", ""))


def _tu_goc(s: str) -> list[str]:
    """Song song với `_tu(s)`: từ NGUYÊN VĂN (giữ hoa thường, dấu tiếng Việt, I'm…) ứng với từng từ đã chuẩn hoá.

    Tách cùng ranh giới với `ca_tinh.chuan` («fine,thank» → «fine», «thank»); lệch số từ thì dùng nguyên cụm."""
    out = []
    for p in unicodedata.normalize("NFKC", s).split():
        n = len(_tu(p))
        q = p.replace("’", "'").replace("‘", "'")
        manh = [m.strip("'") for m in "".join(ch if ca_tinh._giu(ch) and ch != " " else " " for ch in q).split() if m.strip("'")]
        if len(manh) == n:
            out += manh
        else:
            goc = re.sub(r"(?:^[^\w']+)|(?:[^\w']+$)", "", p.replace("’", "'"))
            out += [goc or p] * n
    return out


def _hien(s: list[str], g: list[str], d: list[str], gop: bool = True) -> str:
    """Các từ đã chuẩn hoá `d` → nguyên văn trong `g` (cùng vị trí với `s`). `gop`: gộp từ nguyên văn lặp liền nhau
    (một cụm lệch số từ bị nhân bản trong `_tu_goc`) — chỉ cho câu mẫu; câu học viên giữ đúng từ lặp («very very»)."""
    i = 0
    while i + len(d) <= len(s):
        if s[i:i + len(d)] == d:
            ra = []
            for w in g[i:i + len(d)]:
                if not gop or not ra or ra[-1] != w:
                    ra.append(w)
            return " ".join(ra)
        i += 1
    return " ".join(d)


def _an_so(s: str) -> str:
    """Từ học viên có chữ số (số nhà, số điện thoại…) ⇒ «…» — không nhắc lại thông tin cá nhân (LUẬT AN TOÀN)."""
    return " ".join("…" if any(c.isdigit() for c in w) else w for w in s.split())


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
    if not (d[0].isascii() and s[0].isascii()):     # chỉ chữ Latin không dấu: «é», dấu Thái… không phải phụ âm cuối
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
    H = ca_tinh.hoa(xh["hoc_vien"])
    if any(o_bien.co_bien(m) for m in [nut.get("muc_tieu") or "", *(nut.get("chap_nhan") or [])]):
        # #245: ô biến {ten}/{so} ⇒ so với câu mẫu đã điền chính tên/số bé nói, để không «câu đúng là {ten}»
        nut = {**nut, "muc_tieu": o_bien.dien_theo_loi(nut.get("muc_tieu") or "", noi),
               "chap_nhan": [o_bien.dien_theo_loi(m, noi) for m in nut.get("chap_nhan") or [] if isinstance(m, str)]}
    mau = mau_gan_nhat(noi, nut)
    kb = khac_biet(noi, mau)
    mau_s, mau_g = _tu(mau), _tu_goc(mau)       # so từ trên bản chuẩn hoá, HIỆN lại nguyên văn câu mẫu
    noi_s, noi_g = _tu(noi), _tu_goc(noi)       # #237: phần học viên nói cũng HIỆN nguyên văn (giữ dấu tiếng Việt…)
    if not noi_s:
        goi_y = f"{ca_tinh.hoa(xh['bot'])} chưa nghe rõ {xh['hoc_vien']} nói."
    elif len(noi_s) >= 3 and not set(noi_s) & set(mau_s):
        # #237: cả câu không trùng từ nào với câu mẫu (vd. gõ tiếng Việt khi học tiếng Anh) → mời nói theo câu mẫu, không so
        # từng mảnh. KHÔNG nhắc lại nguyên câu học viên (có thể chứa địa chỉ, số điện thoại — LUẬT AN TOÀN ở trên); câu vẫn
        # còn trong ô trả lời của app. Câu ngắn lệch hẳn («phai» ↔ «I'm fine») vẫn so từng từ như cũ.
        goi_y = f"{H} nói chưa giống câu mẫu «{_hien(mau_s, mau_g, mau_s)}» — nghe rồi nói theo nhé."
    else:
        phan = []
        for loai, s, d in kb[:2]:
            ss, dd = _an_so(_hien(noi_s, noi_g, s, gop=False)), _hien(mau_s, mau_g, d)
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
    tu = _tu(o_bien.bo_bien(nut.get("muc_tieu", "")))           # #245: không khen «chữ ten» của ô biến {ten}
    w = re.sub(r"[^\w']", "", tu[-1]) if tu else "câu này"
    return _KHEN[i % len(_KHEN)].format(H=ca_tinh.hoa(xh["hoc_vien"]), B=ca_tinh.hoa(xh["bot"]),
                                        hv=xh["hoc_vien"], bot=xh["bot"], w=w)


# ---------------------------------------------------------------- (a) chọn khoá theo mã hoặc TÊN

def ten_khoa(d: dict) -> str:
    return f"{d['ten']} ({d['ma']})"


def liet_ke_khoa(ds: list[dict]) -> str:
    """«1. Tên (mã); 2. …» — ĐỦ mọi khoá, đánh số (dùng trong lỗi thường)."""
    return "; ".join(f"{i}. {ten_khoa(d)}" for i, d in enumerate(ds, 1))


def chon_khoa(ds: list[dict], q: str) -> list[dict]:
    """Khoá khớp `q` (mã HOẶC tên; không phân biệt hoa thường, bỏ dấu, khớp chứa). `ds` = các khoá học viên
    được học (`mcp_hoc.ds_bai`). Ưu tiên khớp CHÍNH XÁC (mã, rồi tên); không có thì khớp chứa (cả cụm, rồi mọi
    từ của `q` đều có trong tên/mã). Trả [] nếu không khớp; nhiều phần tử = mơ hồ."""
    k = can_giup._khong_dau(q or "")
    if not k:
        return []
    ma = [d for d in ds if can_giup._khong_dau(d["ma"]) == k]
    if ma:
        return ma
    ten = [d for d in ds if can_giup._khong_dau(d["ten"]) == k]
    if ten:
        return ten
    chua = [d for d in ds if k in can_giup._khong_dau(d["ten"]) or k in can_giup._khong_dau(d["ma"])]
    if chua:
        return chua
    # từ khoá của khoá (gói giáo trình khai «German», «tiếng Đức»): «hôm nay học German» → khoá tiếng Đức
    tk = [d for d in ds if any(can_giup._khong_dau(t) and (can_giup._khong_dau(t) == k or can_giup._khong_dau(t) in k.split()
                                                            or (" " in t and can_giup._khong_dau(t) in k))
                               for t in d.get("tu_khoa") or [])]
    if tk:
        return tk
    tu = k.split()
    return [d for d in ds if all(t in f"{can_giup._khong_dau(d['ten'])} {can_giup._khong_dau(d['ma'])}" for t in tu)]


def dong_khoa(i: int, d: dict, so_buoi: int = 0, buoi_ht: int = 0) -> str:
    """Một dòng của text `list_lessons`: «1. Tên (mã) — buổi x/y» (bài nói) hoặc «— phần x/y» (khoá kiến thức)."""
    if d.get("kieu", "noi") == "noi" and so_buoi:
        if d.get("xong"):
            tt = f"buổi {so_buoi}/{so_buoi} — đã xong"
        elif d.get("da_hoc"):
            tt = f"buổi {max(1, buoi_ht)}/{so_buoi}"
        else:
            tt = f"buổi 1/{so_buoi} — chưa học"
    elif d.get("xong"):
        tt = "đã xong"
    elif d.get("kieu") == "goi_prompt":
        tt = f"ngày {d['nut_i'] + 1}/{d['so_nut']}" + ("" if d.get("da_hoc") else " — chưa học")
    elif d.get("da_hoc"):
        tt = f"phần {d['nut_i'] + 1}/{d['so_nut']}"
    else:
        tt = "chưa học"
    return f"{i}. {ten_khoa(d)} — {tt}"


# ---------------------------------------------------------------- (b) khuôn buổi: luật cho `cach_day`

def chi_dan_buoi(buoi: dict, tre_em: bool) -> str:
    """Đoạn đầu `cach_day` của bài nói: `nut` là các nút của MỘT BUỔI, đi đúng thứ tự, hết S8 là hết buổi."""
    so, tong = buoi["so"], buoi["tong"]
    sau = ("Đây là buổi CUỐI: hết S8 thì save_progress rồi nói `ket` (lời kết khoá)." if buoi["het_khoa"] else
           f"Hết S8 thì save_progress, chào hẹn học viên BUỔI SAU (buổi {so + 1}/{tong}) bằng một câu ngắn; "
           "KHÔNG tự sang phần mới, KHÔNG dạy thêm câu nằm ngoài danh sách `nut`, kể cả khi học viên còn hứng.")
    return (f"KHUÔN BUỔI {so}/{tong}: `nut` là các nút của riêng buổi này (mỗi nút có giai_doan S1..S8 và vai). "
            "Đi ĐÚNG THỨ TỰ trong `nut`, không bỏ nút, không đảo: S1 chào xác nhận sẵn sàng; S2 gợi nhớ câu buổi trước; "
            "S3 ôn câu đến hạn; S4 (id tu-moi) ĐỌC từ/câu mẫu rồi YÊU CẦU học viên ĐỌC LẠI theo, chờ họ đọc xong mới sang nút kế; "
            "S5 câu mới; S6 tình huống mở hơn; S7 ÔN LẠI chủ đề vừa học (đọc lại câu đã học); S8 (id tong-ket) tổng kết. "
            "check_answer truyền đúng id của nút đang dạy (có thể là n04~kiem, chao, tu-moi, tong-ket). "
            + sau
            + (" Học viên là trẻ nhỏ: mỗi nút vẫn ngắn, không giảng." if tre_em else ""))


def tom_tat_buoi(ten_bai: str, nut: list[dict], buoi: dict) -> str:
    gd = [n.get("giai_doan") for n in nut if n.get("giai_doan")]
    tuyen = f" ({gd[0]}→{gd[-1]})" if gd else ""
    return (f"Bài «{ten_bai}», buổi {buoi['so']}/{buoi['tong']}: {len(nut)} nút{tuyen}, câu mới từ câu {buoi['tu'] + 1} "
            f"đến câu {buoi['den']}.")
