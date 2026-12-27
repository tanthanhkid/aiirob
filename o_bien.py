"""Ô biến trong câu mẫu bài nói (#245): `{ten}` (tên bé) và `{so}` (số 1–20, viết số hoặc chữ).

Ví dụ `muc_tieu` «I'm {ten}. I'm {so} years old.» khớp «I'm Na. I'm eight years old.» và «I'm Bin. I'm 6 years old.».
Chấm vẫn là khớp chuỗi (`mcp_hoc.cham` gọi `khop`), không gọi AI. Hàm THUẦN.

- `{ten}` khớp 1–10 từ chữ cái (họ tên đủ chữ hoặc tên thân mật dài «Na bé bỏng của mẹ», nói một phần tên cũng được) (tên Việt có dấu, tên nước ngoài) — trừ từ thông dụng («I'm hungry», «my name is what» không đạt).
- `{so}` khớp 1–20 bằng chữ số hoặc chữ tiếng Anh (one … twenty).
- STT hay rơi nháy đơn («Im Na»): so thêm một lượt đã bỏ nháy ở cả hai phía.
- Ô lạ (`{abc}`) không phải ô biến: `soan.kiem` chặn khi lưu.
"""
import re

import ca_tinh

BIEN = ("ten", "so")
_O = re.compile(r"\{(\w+)\}")
_GIU_CHO = {"ten": "zqxbienten", "so": "zqxbienso"}          # chữ cái thường: sống qua `ca_tinh.chuan`
_SO_CHU = ("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
           "seventeen eighteen nineteen twenty").split()
# Từ thông dụng KHÔNG phải tên (để «I'm {ten}» không nhận «I'm hungry»). Danh sách ngắn có chủ đích: tên lạ vẫn khớp.
_KHONG_TEN = set("""
a the i i'm im me mine you your he she it we they his her its our their this that these those here there
is am are was were be been not no yes ok okay so very too and or but of to in on at for from with what who where when why how
fine good great happy sad hungry thirsty tired sleepy sure ready sorry well bad hot cold big small little old young new
name years year boy girl kid child student teacher mom dad mother father brother sister friend baby
hello hi bye goodbye thanks thank please one two three four five six seven eight nine ten eleven twelve
thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty
""".split())
# Từ thông dụng hay nằm TRONG tên thân mật (#284; máy nghe ghi «bé» thành «be»): được đi kèm một chữ là tên, đứng một mình thì vẫn không phải tên.
_KEM_TEN = {"be", "baby", "little", "big", "small", "boy", "girl"}
_TU = r"[^\W\d_]+\d{0,3}"          # «na2» là một chữ của tên
_TEN_DAI = 10
_MAU_TEN = rf"(?:(?:{'|'.join(sorted(_KEM_TEN))}) ){{0,3}}{_TU}(?: (?:{_TU}|\d{{1,3}})){{0,{_TEN_DAI - 1}}}?"      # lười: «my name is na and i…» thử «na» trước
_MAU_BIEN = {
    "ten": f"(?P<ten>{_MAU_TEN})",
    "so": r"(?:20|1[0-9]|[1-9]|" + "|".join(sorted(_SO_CHU, key=len, reverse=True)) + ")",
}


def co_bien(s: str) -> bool:
    return any(m.group(1) in BIEN for m in _O.finditer(s or ""))


def o_la(s: str) -> list[str]:
    """Tên các ô `{…}` không thuộc BIEN (để `soan.kiem` báo)."""
    return [m.group(1) for m in _O.finditer(s or "") if m.group(1) not in BIEN]


def _gon(s: str) -> str:
    return " ".join(s.split())


def _regex(mau: str, bo_nhay: bool = False) -> re.Pattern | None:
    """Chuẩn hoá CẢ câu mẫu một lần (giữ chỗ ô biến bằng từ gác) — `{ten}'s` vẫn dính «'s» như lời nói «na's»."""
    if not co_bien(mau):
        return None
    t = _O.sub(lambda m: f" {_GIU_CHO[m.group(1)]}" if m.group(1) in BIEN else m.group(0), mau)
    t = _gon(ca_tinh.chuan(t))
    if bo_nhay:
        t = t.replace("'", "")
    rx, da_ten = re.escape(t), False
    for k, g in _GIU_CHO.items():
        while g in rx:
            p = _MAU_BIEN[k]
            if k == "ten":
                p = p if not da_ten else f"(?:{_MAU_TEN})"
                da_ten = True
            rx = rx.replace(g, p, 1)
    # «{ten}'s»: từ gác đứng trước nháy — bỏ dấu cách chen do giữ chỗ (đã thêm « » trước từ gác, không thêm sau)
    return re.compile(r"(?:^| )" + rx + r"(?: |$)")


def _ten_hop_le(m: re.Match) -> bool:
    ten = m.groupdict().get("ten")
    if not ten:
        return True
    tu = [w for w in ten.split() if not w.isdigit()]          # «Na 2»: số đi SAU một chữ là tên thì được, đứng một mình thì không
    while len(tu) > 1 and tu[-1] in _SO_CHU:                  # máy nghe ghi «na two»
        tu.pop()
    return not any(w in _KHONG_TEN for w in _bo_kem(tu))


def _bo_kem(tu: list[str]) -> list[str]:
    """Bỏ các từ đi kèm tên («be na» → «na»); không còn chữ nào thì giữ nguyên."""
    return [w for w in tu if w not in _KEM_TEN] or tu


def khop(noi_chuan: str, mau: str) -> bool:
    """Câu bé nói (đã `ca_tinh.chuan`) chứa câu mẫu có ô biến, theo ranh giới từ."""
    noi = _gon(noi_chuan or "")
    for bo_nhay in (False, True):
        rx = _regex(mau, bo_nhay)
        if not rx:
            return False
        c = noi.replace("'", "") if bo_nhay else noi
        if any(_ten_hop_le(m) for m in _tim_het(rx, c)):
            return True
    return False


def _tim_het(rx: re.Pattern, c: str):
    """Mọi chỗ khớp, kể cả chồng nhau (tên ứng viên đầu có thể là từ thông dụng, chỗ sau mới là tên)."""
    i = 0
    while i <= len(c):
        m = rx.search(c, i)
        if not m:
            return
        yield m
        i = m.start() + 1


def _tu_mau(mau: str) -> set[str]:
    return set(_gon(ca_tinh.chuan(bo_bien(mau))).split())


def dien_theo_loi(mau: str, noi: str, ten: str = "") -> str:
    """Thay ô biến bằng chính chữ bé vừa nói (để so từng từ / đo độ gần): `{ten}` → từ đầu tiên bé nói không có trong câu mẫu, không
    phải từ thông dụng / số (không có thì `ten`, rồi «___»); `{so}` → số 1–20 đầu tiên bé nói (không có thì «___»)."""
    noi_t = _gon(ca_tinh.chuan(noi or "")).split()
    co_dinh = _tu_mau(mau)
    so_re = re.compile(_MAU_BIEN["so"] + "$")
    # đoán tên ở đây chặt hơn `khop`: «an», «my» là tên Việt nhưng cũng là từ tiếng Anh («This is my mom» ≠ «This is {ten}'s mom»)
    la_ten = [w not in co_dinh and w not in _KHONG_TEN and w not in ("an", "my") and not so_re.match(w)
              and not w[:1].isdigit() for w in noi_t]
    ten_noi, con_lai = "", noi_t
    if True in la_ten:                           # cả cụm tên liền nhau («nguyễn thị ngọc anh», «be na», «na be bong»)
        i = la_ten.index(True)
        j = i
        kem = {"an", "my", *_KEM_TEN} - co_dinh
        while i and noi_t[i - 1] in _KEM_TEN - co_dinh:
            i -= 1
        while j < len(noi_t) and j - i < _TEN_DAI and (la_ten[j] or noi_t[j] in kem):
            j += 1
        k = j
        while k < len(noi_t) and so_re.match(noi_t[k]):
            k += 1
        if "{so}" not in mau or any(so_re.match(w) for w in noi_t[k:]):      # «na 2 i'm eight»: 2 thuộc tên vì sau đó còn số tuổi
            j = k
        ten_noi, con_lai = " ".join(noi_t[i:j]), noi_t[:i] + noi_t[j:]
    so_noi = next((w for w in con_lai if so_re.match(w)), "")
    return dien(mau, ten_noi or ten, so_noi)


def bo_bien(mau: str) -> str:
    """Câu mẫu bỏ ô biến — để đo độ gần (gần đúng) khi không khớp."""
    return _O.sub(lambda m: "" if m.group(1) in BIEN else m.group(0), mau or "")


def doan_co_dinh(mau: str) -> str:
    """Đoạn chữ cố định dài nhất (đã chuẩn hoá) giữa các ô biến — để chặn L1 nói trước câu kiểm (`hoi_thoai.cau_kiem`)."""
    doan = [_gon(ca_tinh.chuan(x)) for x in _O.split(mau or "")[::2]]
    return max(doan, key=len, default="")


def dien(s: str, ten: str = "", so: str = "") -> str:
    """Thay ô biến để HIỆN câu mẫu: `{ten}` → tên gọi của bé, `{so}` → tuổi; thiếu giá trị thì «___»."""
    gia_tri = {"ten": (ten or "").strip(), "so": str(so or "").strip()}
    return _O.sub(lambda m: (gia_tri[m.group(1)] or "___") if m.group(1) in BIEN else m.group(0), s or "")


VI_DU = {"ten": "Na", "so": "eight"}


def doc_to(s: str) -> str:
    """Câu để ĐỌC TO / gửi L1 (dịch vụ bên ngoài): ô biến thành ví dụ trung tính («I'm Na. I'm eight years old.») — câu đọc lên
    vẫn đúng ngữ pháp để bé nói theo, và không gửi tên thật của con ra ngoài."""
    return _O.sub(lambda m: VI_DU[m.group(1)] if m.group(1) in BIEN else m.group(0), s or "")
