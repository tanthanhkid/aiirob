"""Rob tiếp lời con trong «Nói chuyện với Rob» (#244) — hàm THUẦN, không gọi AI. Chỉ cho câu tiếng Anh; giáo trình quyết câu nào được trả lời tự do.

KHUNG MỞ = câu trong `muc_tieu` / `chap_nhan` dừng ở chỗ còn thiếu ý («I like», «I live with», «My favorite drink is»): giáo trình nhận mọi thứ
con nói tiếp. Từ khung đó suy ra ba việc:
  · `chi_tiet`  — điều con vừa nói thêm («I like fried chicken» → «fried chicken») để Rob nhắc lại trước khi hỏi tiếp;
  · `do_dang`   — con mới nói «I like» rồi ngừng: chưa có ý, Rob mời nói tiếp thay vì tính đúng;
  · `tra_loi_ngan` — con đáp cụt mà có nghĩa («Pizza»): Rob nhận ý đó rồi mời nói cả câu, không báo «nghe không rõ».
Lời nhắc lại chỉ HIỆN trên màn, không đọc to: đọc chữ tự do của con là mỗi lượt một lần sinh giọng mới (tốn tiền), và máy đọc chỉ đọc chữ của bài.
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
_SO = re.compile(o_bien._MAU_BIEN["so"] + "$")


def _tach(s: str) -> list[tuple[str, str]]:
    """[(chữ gốc, từ đã chuẩn hoá như lúc chấm)] — chữ gốc để nhắc lại đúng hoa/thường («TV»)."""
    return [(m.group().replace("’", "'"), w) for m in _TU.finditer(s or "") if (w := ca_tinh.chuan(m.group()))]


def _so_chu(t: list[tuple[str, str]]) -> str:
    """Số 1–20 con vừa nói, viết bằng chữ («8» → «eight»)."""
    w = next((w for _, w in t if _SO.match(w)), "")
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


def do_dang(loi: str, m: dict) -> list[str] | None:
    """Con nói tới khung mở rồi ngừng («I like», «um I live with my») → các từ của khung; None khi lời con đã có ý."""
    tu = [w for _, w in _tach(loi)]
    noi = f" {' '.join(tu)} "
    for x in _mau(m):                                     # khớp một câu đã trọn của giáo trình thì là đủ ý
        if not _mo(x) and (o_bien.khop(noi, x) if o_bien.co_bien(x) else f" {_gon_chu(x)} " in noi):
            return None
    for k in khung_mo(m):
        i = _sau_khung(tu, k)
        if i is not None:
            return k if all(w in _DEM | _CHO_Y for w in tu[i:]) else None
    return None


def chi_tiet(loi: str, m: dict) -> str:
    """Điều con vừa nói thêm, để Rob nhắc lại («fried chicken», «your mom and dad», «eight»). "" khi không chắc là một cụm gọn."""
    t = _tach(loi)
    tu = [w for _, w in t]
    if any("so" == b for b in re.findall(r"\{(\w+)\}", m.get("muc_tieu") or "")):
        return _so_chu(t)
    for k in khung_mo(m):
        i = _sau_khung(tu, k)
        if i is None or k[-1] not in _LAP:
            continue
        j = next((n for n in range(i, len(tu)) if tu[n] in _CAT), len(tu))
        return _gon(t[i:j])
    return ""


def _gon(t: list[tuple[str, str]]) -> str:
    while t and t[0][1] in _DEM - {"very", "too", "so", "really"}:
        t = t[1:]
    while t and t[-1][1] in _DEM | _CHO_Y:
        t = t[:-1]
    la = sum(1 for g, _ in t if not g.isascii())          # «phở», «bún chả» thì nhắc lại; cả câu tiếng Việt thì không
    if not t or len(t) > TOI_DA_TU or la > 2 or t[0][1] in _LAP | {"it", "this", "that", "them"} or any(re.search(r"\d{3}", w) for _, w in t) or all(w in _CHUC_NANG for _, w in t):
        return ""
    return " ".join(_DOI.get(w, g) for g, w in t)


def tra_loi_ngan(loi: str, m: dict) -> str:
    """Lời đáp cụt mà có nghĩa cho câu đang hỏi → cụm đó; "" khi không phải. Có nghĩa = 1–4 từ, không có đại từ / động từ khung / lời chào,
    VÀ câu này nhận trả lời tự do (có khung mở) hoặc từ đó nằm trong câu mẫu / cách nói khác của giáo trình, hoặc là số khi câu hỏi số."""
    if not loi.replace("’", "'").isascii():
        return ""
    t = _tach(loi)
    while t and t[0][1] in _DEM:
        t = t[1:]
    while t and t[-1][1] in _DEM:
        t = t[:-1]
    y = [w for _, w in t if w not in ("a", "an", "the", "my", "some", "with", "to", "at", "and")]
    if not y or len(t) > 4 or any(w in _CHUC_NANG for w in y):
        return ""
    so = "{so}" in (m.get("muc_tieu") or "")
    if any(_SO.match(w) or w.isdigit() for w in y):
        if so:
            return _so_chu(t)
        if any(w.isdigit() for w in y):
            return ""
    co = {w for x in _mau(m) for w in ca_tinh.chuan(o_bien.bo_bien(x)).split()} - _CHUC_NANG
    if so or not khung_mo(m) and not any(w in co for w in y):
        return ""
    return " ".join(_DOI.get(w, g) for g, w in t)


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
