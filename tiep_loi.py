"""Rob tiếp lời con trong «Nói chuyện với Rob» (#244) — hàm THUẦN, không gọi AI. Chỉ cho câu tiếng Anh; giáo trình quyết câu nào được trả lời tự do.

KHUNG MỞ = câu trong `muc_tieu` / `chap_nhan` dừng ở chỗ còn thiếu ý («I like», «I live with», «My favorite drink is»): giáo trình nhận mọi thứ
con nói tiếp. Từ khung đó suy ra ba việc:
  · `chi_tiet`  — điều con vừa nói thêm («I like fried chicken» → «fried chicken») để Rob nhắc lại trước khi hỏi tiếp;
  · `do_dang`   — con mới nói «I like» rồi ngừng: chưa có ý, Rob mời nói tiếp thay vì tính đúng;
  · `tra_loi_ngan` — con đáp cụt mà có nghĩa («Pizza»): Rob nhận ý đó rồi mời nói cả câu, không báo «nghe không rõ».
Lời nhắc lại vừa hiện vừa đọc to (`noi_chuyen._rob_nhac`): cụm đã lọc lời xấu, dãy số, tên thật của con thì không đọc; mỗi cụm mới là một lần sinh giọng.
"""
import re

import ca_tinh
import o_bien

# Từ cuối câu mà sau nó còn thiếu ý. Không có play / read / swim…: «I play», «I swim» đứng một mình vẫn là câu.
_CHO_Y = set("like love enjoy eat want have got watch ride wash brush with to at my a an the some any is it's do".split())
_LAP = set("like love enjoy eat want have got with at is it's".split())        # khung nhắc lại được: phần sau là một cụm danh từ / tính từ
_HOI = set("what what's who when where why how do does did are".split())       # câu con HỎI Rob: «What do you like» đã trọn
_DEM = set("um uh ah oh er erm hmm uhm well so very too really just and or please".split())   # không tự thành ý
_CAT = set("i he she we they you because but when if".split())                 # tới đây là sang mệnh đề khác
_CHUC_NANG = _CHO_Y | _HOI | _DEM | _CAT | set("""i'm i'd i'll i've you're he's she's we're they're that's there there's here this that these those it am was were be
been can could may will would should not don't doesn't didn't can't isn't yes no yeah ok okay hello hi hey bye goodbye thank thanks sorry rob robot know of in on for from
me your you've say again right""".split())
_DOI = {"my": "your", "our": "your", "me": "you", "mine": "yours"}             # con nói «my mom» ⇒ Rob nói «Your mom»
_TU = re.compile(r"[^\W_](?:[^\W_]|['’-])*")
TOI_DA_TU = 5
_TIENG_DEM = set("um uh ah oh er erm hmm uhm".split())
# Con nối tiếp câu dở mà có một trong các từ này là đang nói câu KHÁC / hỏi Rob / chào, không phải phần còn lại của câu.
_SANG_CAU = (_CHUC_NANG | {"none", "never"}) - _DEM - set("eat watch ride wash brush with to at my a an the some any of in on for from me again right".split())
_SO_LON = set("zero thirty forty fifty sixty seventy eighty ninety hundred thousand million".split())
# Lời tục, chất cấm, bạo lực: chấm như thường nhưng Rob không nhắc lại và không coi là «câu ngắn có nghĩa».
_KHONG_NHAC = re.compile(r"(?<!\w)(?:\w*fuck\w*|(?:bull)?shit\w*|bitch\w*|bastards?|ass(?:es|holes?)?|dicks?|cocks?|puss(?:y|ies)|penis|vagina|boobs?|tits?|cunts?|whores?|sluts?|sex\w*|porn\w*|"
                         r"naked|nudes?|nigg\w*|fag\w*|rap(?:e|es|ed|ist)|kill\w*|murder\w*|suicide|die|dead|guns?|bombs?|drugs?|cocaine|heroin|weed|beers?|wines?|vodka|whisk(?:e)?y|alcohol|"
                         r"cigar\w*|vap(?:e|es|ing)|smoking|địt|đụ|đéo|đĩ|lồn|buồi|cặc|cứt|đái|ỉa|vcl|vkl|dcm|đcm|đmm|dkm|clgt|chó đẻ|con mẹ mày|rượu|bia|thuốc lá|ma tuý|ma túy)(?!\w)|@|https?:|www\.|\.com", re.I)
_SO = re.compile(o_bien._MAU_BIEN["so"] + "$")
# Giờ con nói, giữ nguyên cách viết của máy nghe: 6:30 · 6.30 · 6h30 · 6 30 · 10 p.m. · six thirty · half past six · quarter to seven · 6 o'clock · 6
_G = r"(?:2[0-4]|1[0-9]|0?[0-9]|twelve|eleven|ten|nine|eight|seven|six|five|four|three|two|one)"
_P = (r"(?:(?:oh|o) (?:one|two|three|four|five|six|seven|eight|nine)|(?:twenty|thirty|forty|fifty)(?:[ -](?:one|two|three|four|five|six|seven|eight|nine))?|"
      r"ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen)")
_GIO = re.compile(rf"(?:(?P<kem>(?:an? )?(?:half|quarter|(?:{_P}|five|[1-5]?[0-9])(?: minutes?)?) (?:past|to|after|till) {_G}(?: o'?clock)?)"
                  rf"|(?P<phut>{_G}(?: ?[:.h] ?| )[0-5][0-9]|{_G} {_P}|[0-9]{{1,2}}h)|(?P<tron>{_G}(?: o'?clock)?))(?P<buoi> ?[ap](?:\.? ?m\b\.?))?(?![\w:]|\.\d)", re.I)
_CON_SO = re.compile(r"\d|\b(?:half|quarter|past|to|till|or|minutes?|" + "|".join([*o_bien._SO_CHU, *sorted(_SO_LON)]) + r")\b", re.I)
_DAU_GIO = re.compile(r"(?:(?:um|uh|ah|oh|er|erm|hmm|uhm|well|so|at|about|around|maybe)\b[ ,.…]*)+", re.I)


def _tach(s: str) -> list[tuple[str, str]]:
    """[(chữ gốc, từ đã chuẩn hoá như lúc chấm)] — chữ gốc để nhắc lại đúng hoa/thường («TV»)."""
    return [(m.group().replace("’", "'"), w) for m in _TU.finditer(s or "") if (w := ca_tinh.chuan(m.group()))]


def _la_so(w: str) -> bool:
    return bool(_SO.match(w)) or w.isdigit() or w in _SO_LON


def _so_chu(t: list[tuple[str, str]]) -> str:
    """Số 1–20 con vừa nói, viết bằng chữ («8» → «eight»). "" khi có nhiều số («twenty one» không phải «twenty»)."""
    so = [w for _, w in t if _la_so(w)]
    w = so[0] if len(so) == 1 and _SO.match(so[0]) else ""
    return o_bien._SO_CHU[int(w) - 1] if w.isdigit() else w


def _gon_chu(s: str) -> str:
    return " ".join(ca_tinh.chuan(s).split())


def _mau(m: dict) -> list[str]:
    return [x for x in [m.get("muc_tieu") or "", *(m.get("chap_nhan") or [])] if x]


def _mo(mau: str) -> list[str] | None:
    """Các từ của khung mở; None khi `mau` là câu đã trọn ý."""
    if o_bien.co_bien(mau):
        return None
    w = ca_tinh.chuan(mau).split()
    if len(w) < 2 and w != ["it's"] or w[-1] not in _CHO_Y or w[0] in ("yes", "no"):
        return None
    if w[0] in _HOI and w[-1] not in ("a", "an", "the", "my", "some", "any"):
        return None
    return None if any(x in ("not", "never") or x.endswith("n't") for x in w) else w


def khung_mo(m: dict) -> list[list[str]]:
    return sorted((w for x in _mau(m) if (w := _mo(x))), key=len, reverse=True)


def _sau_khung(tu: list[str], khung: list[str]) -> int | None:
    n = len(khung)
    return next((i + n for i in range(len(tu) - n + 1) if tu[i:i + n] == khung), None)


def _hoi_gio(m: dict) -> bool:
    """Câu đang hỏi con MẤY GIỜ («I get up at six o'clock») — không phải lượt con hỏi giờ của Rob."""
    return any("clock" in x.lower() for x in _mau(m)) or "what time" in (m.get("rob_mo") or "").lower() and any(k[-1] == "at" for k in khung_mo(m))


def _gio(s: str) -> tuple[str, bool, str]:
    """`s` mở đầu bằng một giờ → (giờ nguyên chữ con nói, có phút / am / pm không, phần còn lại); không phải thì ("", False, s)."""
    s = " ".join(s.replace("’", "'").split())
    d = _DAU_GIO.match(s)
    s = s[d.end():] if d else s
    g = _GIO.match(s)
    if not g:
        return "", False, s
    return re.sub(r"^(\d{1,2}) (\d\d)(?!\w)", r"\1:\2", g[0]).strip(), not g["tron"] or bool(g["buoi"]), s[g.end():]


def la_gio(loi: str, m: dict) -> str:
    """Cả lời con chỉ là một giờ có phút / buổi («6:30 am», «half past six») khi câu đang hỏi giờ → giờ đó; "" khi không phải."""
    g, ro, con = _gio(loi) if _hoi_gio(m) else ("", False, "")
    return g if ro and not re.search(r"\w", re.sub(r"\bplease\b", "", con, flags=re.I)) else ""


def do_dang(loi: str, m: dict) -> list[str] | None:
    """Con nói tới khung mở rồi ngừng («I like», «um I live with my») → các từ của khung; None khi lời con đã có ý."""
    tu = [w for _, w in _tach(loi)]
    noi = f" {' '.join(tu)} "
    for x in _mau(m):                                     # khớp một câu đã trọn của giáo trình thì là đủ ý
        if not _mo(x) and (o_bien.khop(noi, x) if o_bien.co_bien(x) else f" {_gon_chu(x)} " in noi):
            return None
    do = None
    viec = re.search(r"\b(?:to|you) do\b", m.get("rob_mo") or "", re.I)      # hỏi con LÀM gì: «I like to eat» đã là câu trả lời trọn
    for k in khung_mo(m):
        i = _sau_khung(tu, k)
        if i is None:
            continue
        if any(w not in _DEM | _CHO_Y for w in tu[i:]) or viec and re.search(r"\bto (?:eat|ride)$", " ".join(tu)):
            return None                                   # có ý ở MỘT khung là đủ: «I brush my teeth and I eat»
        do = do or k
    return do


def noi_tiep(truoc: str, loi: str) -> str:
    """Con nói dở (`truoc`) rồi nói tiếp → cả câu; "" khi lượt này là câu khác, câu hỏi hay lời chào. Chữ con lặp lại chỗ nối thì bỏ
    («I live with my» + «my mom» → «I live with my mom»)."""
    a, b = _tach(truoc), _tach(loi)
    wa, wb = [w for _, w in a], [w for _, w in b]
    n = next((n for n in range(min(len(wa), len(wb)), 0, -1) if wa[-n:] == wb[:n]), 0)
    b, wb = b[n:], wb[n:]
    xet = wb[1:] if wb[:1] == ["no"] and wa[-1:] == ["have"] else wb           # «I have» … «no brothers»
    xet = [w for i, w in enumerate(xet) if not (w == "am" and i and (_la_so(xet[i - 1]) or xet[i - 1][0].isdigit() or xet[i - 1] == "o'clock"))]   # «6:30 am»
    xet = xet[:next((i for i, w in enumerate(xet) if w in _CAT), len(xet))]    # «pizza because it's good»: chỉ xét phần trước mệnh đề sau
    if not xet or len(wb) > 10 or any(w in _SANG_CAU for w in xet) or all(w in _CHUC_NANG for w in xet) or xin_giup(loi):
        return ""
    if sum(1 for g, _ in b if not g.isascii()) > 2:
        return ""
    if n:                                                  # cắt trên chữ gốc: «at 6:30» → «6:30», không «6 30»
        loi = loi[[x for x in _TU.finditer(loi) if ca_tinh.chuan(x.group())][n].start():]
    return f"{truoc.rstrip(' .…,!?')} {loi}"


def chi_tiet(loi: str, m: dict) -> str:
    """Điều con vừa nói thêm, để Rob nhắc lại («fried chicken», «your mom and dad», «eight»). "" khi không chắc là một cụm gọn."""
    if _KHONG_NHAC.search(loi) or xin_giup(loi):
        return ""
    t = _tach(loi)
    tu = [w for _, w in t]
    if any("so" == b for b in re.findall(r"\{(\w+)\}", m.get("muc_tieu") or "")):
        return _so_chu(t)
    if _hoi_gio(m):
        goc = " ".join(loi.replace("’", "'").split())
        k = next((x for k in khung_mo(m) if k[-1] == "at" and (x := re.search(rf"(?<!\w){re.escape(' '.join(k))}(?!\w)", goc, re.I))), None)
        g, ro, con = _gio(goc[k.end():] if k else goc)
        if g and not _CON_SO.search(con) and (ro or not k and not re.search(r"\w", con)):
            return g
    for k in khung_mo(m):
        i = _sau_khung(tu, k)
        if i is None or k[-1] not in _LAP:
            continue
        j = next((n for n in range(i, len(tu)) if tu[n] in _CAT), len(tu))
        return _gon(t[i:j])
    return ""


def _gon(t: list[tuple[str, str]]) -> str:
    t = [x for x in t if x[1] not in _TIENG_DEM]
    while t and t[0][1] in (_DEM | {"to"}) - {"very", "too", "so", "really"}:
        t = t[1:]
    while t and t[-1][1] in _DEM | _CHO_Y:
        t = t[:-1]
    la = sum(1 for g, _ in t if not g.isascii())          # «phở», «bún chả» thì nhắc lại; cả câu tiếng Việt thì không
    if not t or len(t) > TOI_DA_TU or la > 2 or t[0][1] in _LAP | {"it", "this", "that", "them"} or any(re.search(r"\d{3}", w) for _, w in t) or sum(1 for _, w in t if _la_so(w)) > 2 or any(w[0].isdigit() for _, w in t[1:]) or all(w in _CHUC_NANG for _, w in t):
        return ""
    return " ".join(_DOI.get(w, g) for g, w in t)


def tra_loi_ngan(loi: str, m: dict) -> str:
    """Lời đáp cụt mà có nghĩa cho câu đang hỏi → cụm đó; "" khi không phải. Có nghĩa = 1–4 từ, không có đại từ / động từ khung / lời chào,
    VÀ câu này nhận trả lời tự do (có khung mở) hoặc từ đó nằm trong câu mẫu / cách nói khác của giáo trình, hoặc là số khi câu hỏi số."""
    if not loi.replace("’", "'").isascii() or _KHONG_NHAC.search(loi):
        return ""
    if g := la_gio(loi, m):
        return g
    t = _tach(loi)
    while t and t[0][1] in _DEM:
        t = t[1:]
    while t and t[-1][1] in _DEM:
        t = t[:-1]
    y = [w for _, w in t if w not in ("a", "an", "the", "my", "some", "with", "to", "at", "and")]
    if not y or len(t) > 4 or any(w in _CHUC_NANG for w in y):
        return ""
    so = "{so}" in (m.get("muc_tieu") or "")
    if any(_la_so(w) for w in y):
        if any(len(w) > 2 and w.isdigit() for w in y) or sum(1 for w in y if w.isdigit()) > 2:
            return ""                                     # số điện thoại, năm sinh…
        if any("{so}" in x for x in _mau(m)):             # «6», «six thirty» cho câu hỏi mấy giờ
            if _hoi_gio(m) and any(not _la_so(w) and w != "o'clock" for w in y):
                return loi.strip(" .,!?…")                # «before seven» không phải «seven»
            return _so_chu(t) or loi.strip(" .,!?…")
        if all(_la_so(w) for w in y) or any(w[0].isdigit() for w in y[1:]):
            return ""
    co = {w for x in _mau(m) for w in ca_tinh.chuan(o_bien.bo_bien(x)).split()} - _CHUC_NANG
    if so or not khung_mo(m) and not any(w in co for w in y):
        return ""
    return " ".join(_DOI.get(w, g) for g, w in t)


def dang_ke(loi: str) -> bool:
    """Lời con có chữ mang nghĩa để hỏi tiếp («A dog», «I like cats»), không phải chào, xin giúp, tiếng Việt hay lời không nên nhắc."""
    if not loi.replace("’", "'").isascii() or _KHONG_NHAC.search(loi) or xin_giup(loi):
        return False
    return any(w not in _CHUC_NANG and not _la_so(w) and len(w) > 1 for _, w in _tach(loi))


def dau_cau(m: dict) -> str:
    """Phần đầu câu để mời con («I like», «My favorite drink is») = chữ trước chỗ trống của `goi_y_trong`; không có thì ""."""
    g = m.get("goi_y_trong") or ""
    d = g.split("___", 1)[0].strip() if "___" in g else ""
    return "" if o_bien.co_bien(d) or len(d) < 3 else d       # «I ___ and go…»: một chữ «I» không giúp con mở câu


_XIN = re.compile(r"(?<!\w)(?:không (?:biết|nhớ|hiểu)|hông biết|quên (?:rồi|mất)|gợi ý|bí rồi|giúp con|khó quá|i (?:don't|do not) (?:know|remember|understand)|"
                  r"no idea|help me|i forgot)(?!\w)", re.I)


def xin_giup(loi: str) -> bool:
    """Con nói mình bí / xin gợi ý (không phải đang thử trả lời)."""
    return bool(_XIN.search((loi or "").replace("’", "'")))
