"""Lõi của concept: bot cầm lái bài học, và SUY ĐOÁN TRƯỚC câu đáp.

Vòng đời một nút bài học `i`:
  1. bot đọc yêu cầu của nút i            (audio tĩnh, cache trên đĩa)
  2. cùng lúc, `suy_doan(i)` chạy ngầm:   1 lệnh LLM → 3 lời đáp (dung/sai/lac_de)
                                          → 4 lệnh TTS song song (thêm `sai2` theo mẫu)
  3. người học nói → STT → `phan_loai`    (khớp chuỗi trước, không khớp mới hỏi LLM)
  4. nhãn có trong 3 nhánh → phát audio ĐÃ CÓ. `khac` → đường đầy đủ LLM → TTS.
  5. `dung` → sang nút i+1, và audio "dung" đã CHỨA sẵn yêu cầu của nút i+1,
     nên `suy_doan(i+1)` bắt đầu ngay lúc người học còn đang nghe bot khen.

Mọi bước ghi vào `log/phien-*.txt` để soi concept có chạy đúng không.
"""
import asyncio
import collections
import difflib
import hashlib
import json
import pathlib
import re
import time
import unicodedata

import giai_doan
import kho
import khoi
import khuon_buoi
import luat
import luu_tru
import models

HERE = pathlib.Path(__file__).parent
CACHE = HERE / "cache"
LOG_DIR = HERE / "log"
if luu_tru.che_do() == "tep":        # Redis (Vercel): filesystem chỉ đọc, audio và dữ liệu nằm ở Redis
    CACHE.mkdir(exist_ok=True)
    LOG_DIR.mkdir(exist_ok=True)

# Audio vừa dùng giữ lại trong RAM của tiến trình: một buổi học đọc lại cùng vài câu
# (nhắc, nghe lại, lời mở nút) và mỗi lần kéo từ Redis là ~100 KB qua mạng.
_MP3_RAM: "collections.OrderedDict[str, bytes]" = collections.OrderedDict()
MP3_RAM_TOI_DA = 200

NHAN = ("dung", "sai", "lac_de", "doi_cau", "nghe_lai", "khac")
GIOI_HAN_KET = 4       # lượt KHÔNG đúng liên tiếp ở một nút (sai, lac_de, im lặng nhắc) thì bot tự qua câu
CAU = re.compile(r"(?<=[.!?…])\s+")
LATIN = re.compile(r"[A-Za-z\u00C0-\u024F\u1EA0-\u1EFF]")   # chữ Latin, gồm tiếng Việt có dấu


def chuan(s: str) -> str:
    return re.sub(r"[^a-z0-9' ]+", " ", s.lower().replace("’", "'")).strip()


# ---------------------------------------------------------------- giọng bot của sản phẩm (#64)
# Mọi câu cố định và mọi prompt đi qua `xh` = {"bot": ..., "hoc_vien": ...} của SẢN PHẨM, không
# viết cứng «mình/bạn»: bé 6 tuổi nghe «Bạn tới quầy nhập cảnh…» là giọng người lớn.
# Cache audio khoá theo chữ nên đổi xưng hô là tự tổng hợp lại, không phải xoá gì.

XUNG_HO_MAC_DINH = {"bot": "mình", "hoc_vien": "bạn"}
KHOI_NEN = ("ROLE", "TONE", "LANGUAGE_POLICY", "HARD_CONSTRAINTS", "SAFETY")   # khối đưa vào prompt đường nóng
GIOI_HAN_TRE_TU = 12                  # lời khen / sửa cho trẻ nhỏ: tối đa chừng này từ tiếng Việt
_TU_XH = re.compile(r"^[^\W\d_]+(?: [^\W\d_]+){0,2}$")       # 1–3 chữ cái, không dấu ngoặc / xuống dòng (vào prompt)
_TRE_EM = re.compile(r"trẻ em|trẻ nhỏ|thiếu nhi|mầm non|tiểu học|\bbé\b|\bkids?\b|\bchildren\b|\bchild\b", re.I)
_TUOI = re.compile(r"(\d{1,2})(?:\s*[-–]\s*\d{1,2})?\s*tuổi", re.I)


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


def hoa(s: str) -> str:
    return s[:1].upper() + s[1:]


def cau_doi_cau(xh=XUNG_HO_MAC_DINH):
    return f"Được rồi, {xh['bot']} đổi câu khác nhé."


def cau_dem_khac(xh=XUNG_HO_MAC_DINH):
    """Câu đệm phát NGAY khi rơi vào đường đầy đủ, che thời gian LLM + TTS."""
    return f"Để {xh['bot']} xem nào."


def cau_tam_nghi(xh=XUNG_HO_MAC_DINH):
    # "Mình" = cả hai cùng nghỉ, không đổi theo xưng hô: "Cô tạm nghỉ" nghe như cô bỏ đi
    return (f"Mình tạm nghỉ một chút nhé. Khi nào sẵn sàng, {xh['hoc_vien']} bấm "
            "Mở phiên học mới để học tiếp.")


def cau_nhac(muc_tieu: str, xh=XUNG_HO_MAC_DINH):
    return f"{hoa(xh['hoc_vien'])} còn đó không? {hoa(xh['bot'])} nói lại nhé: {muc_tieu}"


def cau_sai2(muc_tieu: str, xh=XUNG_HO_MAC_DINH):
    if xh != XUNG_HO_MAC_DINH:
        # Sản phẩm có xưng hô riêng (bé): không nói "chưa đúng" — lượt `sai` nghĩa là bé ĐÃ cố nói
        return (f"Gần đúng rồi! Nghe {xh['bot']} nói nhé: {muc_tieu.rstrip('.')}. "
                f"{hoa(xh['hoc_vien'])} nói lại nào: {muc_tieu}")
    return f"Chưa đúng lắm. Nghe kỹ nhé: {muc_tieu.rstrip('.')}. {hoa(xh['hoc_vien'])} nói lại nào: {muc_tieu}"


def cau_on_bu(xh=XUNG_HO_MAC_DINH):
    """Lượt kích ôn bù: khen rồi dẫn thẳng sang nút ôn (#62)."""
    return f"Giỏi lắm! {hoa(xh['bot'])} với {xh['hoc_vien']} ôn lại câu này nhé."


def cau_qua_cau(xh=XUNG_HO_MAC_DINH):
    """Tự qua câu khi bé kẹt (#63)."""
    # "mình" = cô và con cùng học; "cô học câu khác" sai nghĩa (gặp ở lần chạy thử 03/10)
    return f"Không sao đâu {xh['hoc_vien']}, mình học câu khác rồi quay lại sau nhé."


DOI_CAU, DEM_KHAC, TAM_NGHI = cau_doi_cau(), cau_dem_khac(), cau_tam_nghi()      # bản mặc định
ON_BU, QUA_CAU = cau_on_bu(), cau_qua_cau()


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

    Chỉ ROLE/TONE/LANGUAGE_POLICY/HARD_CONSTRAINTS/SAFETY vào prompt (KHOI_NEN): SCOPE là cả
    master prompt dài vài nghìn chữ, OUTPUT_CONTRACT là hợp đồng JSON của việc SOẠN bài — đưa
    vào prompt sinh lời bot là hai chỉ dẫn đá nhau.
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


CA_MAC_DINH = ca_tinh_tu_sp(None)


from can_giup import CAN_GIUP, CHI_AM_TIENG, LA_CAU_HOI, _khong_dau, la_can_giup  # noqa: E402,F401  (#117: dùng chung với khoá kiến thức)


def chia_cum(muc_tieu: str) -> list[str]:
    """Câu mẫu → các cụm 2–3 từ để đọc chậm: «Can I see the menu, please?» → [«Can I see», «the menu, please?»]."""
    w = muc_tieu.split()
    if len(w) <= 2:
        return [" ".join(w)]
    co = 3 if len(w) > 4 else 2
    cum = [w[i:i + co] for i in range(0, len(w), co)]
    if len(cum) > 1 and len(cum[-1]) == 1:      # đừng để cụm cuối chỉ một từ
        cuoi = cum.pop()
        cum[-1] += cuoi
    return [" ".join(c) for c in cum]


def cau_cham(muc_tieu: str, xh=XUNG_HO_MAC_DINH) -> str:
    """Bậc 2 của thang hỗ trợ: đọc chậm theo cụm. Chữ TẤT ĐỊNH (không LLM), nên TTS cache theo chữ."""
    return (f"{hoa(xh['bot'])} đọc chậm nhé. {'… '.join(chia_cum(muc_tieu))} "
            f"{hoa(xh['hoc_vien'])} nói cả câu nào: {muc_tieu}")


def cau_cham2(muc_tieu: str, xh=XUNG_HO_MAC_DINH) -> str:
    """Bậc 3: cũng theo cụm nhưng đổi lời — nhắc y nguyên một câu mãi là cái bẫy của #63."""
    # Không khen "gần được rồi": bậc này thường tới sau "con không biết", khen là nói sai sự thật
    return (f"Không sao đâu. {hoa(xh['bot'])} đọc lại nhé. {'… '.join(chia_cum(muc_tieu))} "
            f"{hoa(xh['hoc_vien'])} thử nói nào: {muc_tieu}")


class Log:
    """In ra stdout, và ghi thêm `log/*.txt` khi chạy file. Trên Vercel chỉ còn stdout —
    xem bằng `vercel logs`; đừng dựa vào log cho số liệu (số liệu đọc từ tiến độ)."""

    def __init__(self, ten=None):
        self.f = None
        if luu_tru.che_do() == "tep":
            LOG_DIR.mkdir(exist_ok=True)
            self.path = LOG_DIR / (ten or time.strftime("phien-%Y%m%d-%H%M%S.txt"))
            self.f = self.path.open("a")

    def __call__(self, buoc: str, *chi_tiet):
        line = f"{time.strftime('%H:%M:%S')}.{int(time.time() * 1000) % 1000:03d} | {buoc:<10} | " \
               + " | ".join(str(c) for c in chi_tiet)
        print(line, flush=True)
        if self.f:
            self.f.write(line + "\n")
            self.f.flush()


def _ten_mp3(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()[:16] + ".mp3"


def _co_mp3(text: str) -> bool:
    if luu_tru.che_do() == "tep":
        return (CACHE / _ten_mp3(text)).exists()
    return _ten_mp3(text) in _MP3_RAM or luu_tru.co_bin(_ten_mp3(text))


async def _doc_mp3(ten: str) -> bytes | None:
    if luu_tru.che_do() == "tep":
        p = CACHE / ten
        return p.read_bytes() if p.exists() else None
    if ten in _MP3_RAM:
        _MP3_RAM.move_to_end(ten)
        return _MP3_RAM[ten]
    b = await asyncio.to_thread(luu_tru.doc_bin, ten)     # đừng chặn vòng sự kiện của cả phiên
    if b:
        _nho_mp3(ten, b)
    return b


def _nho_mp3(ten: str, b: bytes):
    _MP3_RAM[ten] = b
    while len(_MP3_RAM) > MP3_RAM_TOI_DA:
        _MP3_RAM.popitem(last=False)


async def _ghi_mp3(ten: str, b: bytes):
    if luu_tru.che_do() == "tep":
        (CACHE / ten).write_bytes(b)
        return
    _nho_mp3(ten, b)
    await asyncio.to_thread(luu_tru.ghi_bin, ten, b)


async def tts_cache(text: str, log: Log, ten: str):
    """MP3 cho một câu; câu đã gặp thì lấy từ cache (0 ms TTS, 0 đồng)."""
    cu = await _doc_mp3(_ten_mp3(text))
    if cu:
        log("TTS_CACHE", ten, f"{len(text)} chữ", "đã có sẵn")
        return cu
    t0 = time.monotonic()
    mp3 = await models.tts(text)
    await _ghi_mp3(_ten_mp3(text), mp3)
    log("TTS", ten, f"{len(text)} chữ", f"{(time.monotonic() - t0) * 1000:.0f} ms", f"{len(mp3) // 1024} KB")
    return mp3


async def ham_nong(gt: dict, log: Log, ca: dict | None = None) -> dict:
    """Tổng hợp trước mọi câu bot ĐỌC CHẮC CHẮN của một giáo trình.

    Chỉ hâm những câu chắc chắn đọc: lời mở từng nút và lời kết. KHÔNG hâm 3 nhánh đáp —
    chúng do LLM sinh ra mỗi lần một khác, nên đoán trước chữ để TTS là tổng hợp một câu
    không ai nghe, tức đốt tiền vào chỗ cache không bao giờ trúng.

    TTS chiếm ~66% chi phí một phiên, và người học ĐẦU TIÊN của một bài mới đang trả toàn
    bộ khoản đó trên đường nóng. Đẩy nó về lúc admin bấm nút là đổi chỗ chứ không phải giảm
    — nhưng đổi sang chỗ không ai phải chờ.
    """
    cau = [n["bot"] for n in gt.get("nut", []) if (n.get("bot") or "").strip()]
    if (gt.get("ket") or "").strip():
        cau.append(gt["ket"])
    # Lời tất định của thang hỗ trợ (#63): chữ biết trước nên hâm được, khác 3 nhánh do LLM sinh.
    xh = (ca or CA_MAC_DINH)["xung_ho"]      # đúng xưng hô của sản phẩm, không thì hâm nhầm câu không ai nghe
    cau += [cau_doi_cau(xh), cau_qua_cau(xh), cau_on_bu(xh)]
    for n in gt.get("nut", []):
        if (n.get("muc_tieu") or "").strip():
            cau += [cau_cham(n["muc_tieu"], xh), cau_cham2(n["muc_tieu"], xh)]
    cau = list(dict.fromkeys(cau))        # trùng chữ thì tổng hợp một lần, không bắn hai TTS song song
    co = sum(1 for c in cau if _co_mp3(c))
    log("HAM_NONG", f"{len(cau)} câu", f"{co} đã có sẵn", f"{len(cau) - co} phải tổng hợp")
    t0 = time.monotonic()
    await asyncio.gather(*(tts_cache(c, log, "ham_nong") for c in cau))
    ms = (time.monotonic() - t0) * 1000
    log("HAM_NONG", "xong", f"{ms:.0f} ms")
    return {"tong": len(cau), "da_co": co, "moi": len(cau) - co, "ms": round(ms)}


# ---------------------------------------------------------------- prompt

def dong_ngu_lieu(nut) -> str:
    """Ngữ liệu của nút thành một dòng cho prompt. Không có thì trả chuỗi rỗng.

    Đưa phiên âm vào đây để lời sửa của nhánh `sai` nói được «đọc là /θriː/» thay vì chỉ
    lặp lại câu mẫu. Nhánh `sai` vẫn sinh TRƯỚC khi biết người học sai chỗ nào — ngữ liệu
    không xoá được giới hạn đó, chỉ làm lời sửa cụ thể hơn.
    """
    nl = [m for m in (nut.get("ngu_lieu") or []) if isinstance(m, dict) and (m.get("noi_dung") or "").strip()]
    if not nl:
        return ""
    return "\nTừ vựng của nút này: " + "; ".join(
        f"{m['noi_dung']}" + (f" {m['phien_am']}" if m.get("phien_am") else "")
        + (f" = {m['nghia']}" if m.get("nghia") else "") for m in nl[:8])


def khoi_prompt(ca) -> str:
    """Phần giọng điệu chung của prompt sinh lời bot: khối L1+L2 của sản phẩm, xưng hô, giới hạn cho trẻ nhỏ."""
    ca = ca or CA_MAC_DINH
    xh = ca["xung_ho"]
    nen = (f"QUY TẮC NỀN CỦA SẢN PHẨM (luôn tuân theo; định dạng đầu ra thì theo chỉ dẫn ở cuối):\n{ca['khoi']}\n\n"
           if ca.get("khoi") else "")
    tre = (f"\nNgười học là trẻ nhỏ: mỗi lời khen hoặc lời sửa TỐI ĐA {GIOI_HAN_TRE_TU} từ tiếng Việt "
           "(không tính câu mẫu tiếng Anh), từ đơn giản, không thuật ngữ." if ca.get("tre_em") else "")
    return (f'{nen}Xưng hô: bot tự xưng "{xh["bot"]}", gọi người học là "{xh["hoc_vien"]}" trong MỌI câu.{tre}')


def prompt_sinh(nut, ca=None):
    ca = ca or CA_MAC_DINH
    ngan = (f"1-2 câu ngắn (tổng tối đa {GIOI_HAN_TRE_TU} từ tiếng Việt)" if ca.get("tre_em") else "1-2 câu")
    return f"""Bạn là giáo viên tiếng Anh vui vẻ, nói tiếng Việt với người học, qua giọng nói.
{khoi_prompt(ca)}
Bot vừa nói: "{nut['bot']}"
Câu mục tiêu người học phải nói: "{nut['muc_tieu']}"
Lỗi người Việt thường gặp ở câu này: {"; ".join(nut.get('loi_thuong_gap', []))}{dong_ngu_lieu(nut)}

Viết SẴN 3 lời bot sẽ nói ngay sau khi người học phản ứng. Trả JSON đúng 3 khoá:
"dung": một câu khen ngắn, tự nhiên, tối đa 8 từ, KHÔNG nhắc lại câu mẫu.
"sai": người học cố nói nhưng sai hoặc thiếu; {ngan} động viên, nhắc lỗi thường gặp nếu hợp, rồi đọc lại câu mẫu tiếng Anh và mời nói lại.
"lac_de": người học nói tiếng Việt hay chuyện khác; một câu nhẹ nhàng kéo về bài rồi đọc lại câu mẫu tiếng Anh.
Chỉ chữ thuần để đưa vào máy đọc: không markdown, không emoji, không ngoặc kép lồng."""


def dong_xung_ho_nguoi_hoc(xh) -> str:
    """Sản phẩm đổi xưng hô thì người học cũng nói theo («con không biết» với «cô»): báo cho bộ chấm.
    Mặc định (mình/bạn) trả rỗng để prompt giữ nguyên như đã đo."""
    if not xh or xh == XUNG_HO_MAC_DINH:
        return ""
    return (f'\nNgười học gọi bot là "{xh["bot"]}" và tự xưng "{xh["hoc_vien"]}" '
            f'(vd: "{xh["hoc_vien"]} không biết" là nói không biết).')


def prompt_phan_loai(nut, noi, xh=None):
    return f"""Chấm phản ứng của người Việt học tiếng Anh. Chữ lấy từ nhận dạng giọng nói nên có thể sai chính tả nhẹ.{dong_xung_ho_nguoi_hoc(xh)}
Câu mục tiêu: "{nut['muc_tieu']}"
Các cách nói khác vẫn đúng: {" / ".join(nut.get('chap_nhan', []))}
Người học nói: "{noi}"

Đây là bài LUYỆN NÓI ĐÚNG MẪU, không phải bài hiểu nghĩa. Chấm NGHIÊM:
- dung chỉ khi người học nói ĐÚNG câu mục tiêu hoặc ĐÚNG một trong các cách nói khác đã liệt kê ở trên (khác dấu câu, khác viết tắt kiểu I'm/I am, hay sai chính tả nhẹ do nhận dạng thì vẫn dung).
- Cùng nghĩa nhưng KHÁC TỪ KHOÁ (ví dụ "vacation" thành "travel", "hotel" thành "room", "three" thành "one", "menu" thành "order") là sai, không phải dung.
- Thiếu từ, thừa từ làm đổi nghĩa, hoặc câu bị cụt là sai.
Chữ toàn tiếng Việt (không cố nói tiếng Anh) thì KHÔNG BAO GIỜ là sai hay dung — chỉ có thể là lac_de, doi_cau, nghe_lai hoặc khac.
Trả về ĐÚNG MỘT từ:
dung     - đúng câu mục tiêu hoặc đúng một cách nói khác đã liệt kê
sai      - đang cố nói câu tiếng Anh đó nhưng sai, thiếu, khác từ khoá, hoặc chỉ cùng nghĩa
doi_cau  - CHỦ ĐỘNG xin qua câu khác / bỏ qua / xin câu dễ hơn (vd: "đổi câu khác đi", "bỏ qua", "cho câu dễ hơn", "next"). Chỉ than khó mà không xin đổi thì KHÔNG phải doi_cau
nghe_lai - muốn nghe lại câu mẫu / bot nói gì / nói lại đi (vd: "nói lại đi", "nghe lại", "câu gì cơ")
lac_de   - không cố trả lời, không yêu cầu gì, KHÔNG hỏi gì: than, ậm ừ, nói không biết, chuyện phiếm (vd: "khó quá", "con không biết", "I don't know", "dạ", "ờ chờ chút", "hôm nay mệt")
khac     - MỌI câu hỏi hoặc yêu cầu cụ thể khác cần được đáp riêng — hễ là câu hỏi thì là khac (vd: "window nghĩa là gì", "seat đọc sao", "tôi nói sai chỗ nào", "sao chưa đúng", "muốn ghế lối đi thì nói gì", "dừng học", "mình đang ở bài nào")"""


# Mô tả 6 nhãn cho Jev. Cùng luật với `prompt_phan_loai`, nhưng Jev nhận tiêu chí có cấu
# trúc chứ không nhận một prompt dài — sửa luật thì sửa CẢ HAI, không thì hai đường chấm khác
# nhau và chỉ lộ ra khi đường lui được dùng.
TIEU_CHI = {
    "dung": "Nói ĐÚNG câu mục tiêu, hoặc đúng một trong các cách nói khác đã liệt kê. Khác dấu câu, "
            "khác viết tắt kiểu I'm/I am, hoặc sai chính tả nhẹ do nhận dạng giọng nói thì vẫn là dung.",
    "sai": "Đang cố nói câu tiếng Anh đó nhưng sai, thiếu từ, thừa từ làm đổi nghĩa, câu bị cụt, hoặc "
           "dùng KHÁC TỪ KHOÁ dù cùng nghĩa (vacation thành travel, three thành one). Đây là bài luyện "
           "nói đúng mẫu, không phải bài hiểu nghĩa.",
    "lac_de": "Không cố trả lời, KHÔNG hỏi gì, không yêu cầu gì: than vãn, ậm ừ, nói không biết "
              "(khó quá, con không biết, I don't know, dạ), chuyện phiếm.",
    "doi_cau": "CHỦ ĐỘNG xin qua câu khác, bỏ qua, xin câu dễ hơn. Chỉ than khó mà không xin đổi câu "
               "thì KHÔNG phải doi_cau.",
    "nghe_lai": "Muốn nghe lại câu mẫu, hỏi bot vừa nói gì, xin đọc lại.",
    "khac": "MỌI câu hỏi hoặc yêu cầu cụ thể khác cần được đáp riêng — hễ là câu hỏi thì là khac. "
            "Ví dụ: hỏi nghĩa của từ, hỏi cách phát âm, hỏi mình sai chỗ nào, xin dừng học.",
}
HUONG_DAN = ("Chấm phản ứng của người Việt học tiếng Anh qua giọng nói. Chữ lấy từ nhận dạng "
             "giọng nói nên có thể sai chính tả nhẹ. Câu toàn tiếng Việt (không cố nói tiếng Anh) thì "
             "KHÔNG BAO GIỜ là dung hay sai.")


RUBRIC_MAC_DINH = {
    "tieu_chi": [
        {"ma": "dung_mau", "ten": "Nói đúng mẫu", "trong_so": 40},
        {"ma": "tu_luc", "ten": "Tự lực (ít phải nhắc)", "trong_so": 30},
        {"ma": "tham_gia", "ten": "Mức độ tham gia", "trong_so": 30},
    ],
    "nguong_dat": 60,
}


def prompt_cham(gt, rubric, lich_su, tre_em=True):
    """Chấm cuối bài. Bắt buộc có DẪN CHỨNG trích từ hội thoại (FR-BOT-040).

    `tre_em`: nhận xét viết cho phụ huynh (bài cho bé) hay cho chính người học (người lớn, vd khoá B1–B2) —
    trước đây luôn «cho phụ huynh», người đi làm đọc nhận xét gửi phụ huynh của mình."""
    doc_gia = "cho phụ huynh" if tre_em else "gửi thẳng người học (người lớn), xưng hô lịch sự"
    tc = "\n".join(f'- {t["ma"]} ({t["ten"]}), trọng số {t["trong_so"]}' for t in rubric["tieu_chi"])
    ls = "\n".join(f'{i + 1}. nút {l["nut"]} → {l["nhan"]}: «{l["nguoi"]}»'
                   for i, l in enumerate(lich_su))
    return f"""Bạn là giáo viên chấm một buổi luyện nói của người Việt học ngoại ngữ.

Bài: "{gt.get('ten')}"
Diễn biến cả buổi (nhãn: dung = nói đúng mẫu, sai = cố nói nhưng sai, lac_de/khac/doi_cau/nghe_lai = không phải câu trả lời):
{ls}

Chấm theo các tiêu chí sau, thang 0-100 mỗi tiêu chí:
{tc}

Trả JSON đúng cấu trúc:
{{"tieu_chi": {{"<mã tiêu chí>": {{"diem": <0-100>, "dan_chung": "<trích NGUYÊN VĂN một lượt nói của học viên làm căn cứ, hoặc nêu rõ số lần>"}}, ...}},
 "nhan_xet": "<1-2 câu {doc_gia}, tiếng Việt, khen cụ thể chứ đừng khen chung chung>",
 "can_luyen_them": ["<điểm cần luyện, cụ thể>", "..."]}}

Chỉ chữ thuần, không markdown. Dẫn chứng phải lấy từ diễn biến ở trên, không được bịa."""


def prompt_du_phong(nut, noi, ca=None):
    ca = ca or CA_MAC_DINH
    do_dai = (f"tối đa 2 câu, mỗi câu tối đa {GIOI_HAN_TRE_TU} từ tiếng Việt" if ca.get("tre_em")
              else "1-2 câu ngắn")
    return f"""Bạn là giáo viên tiếng Anh vui vẻ, nói tiếng Việt với người học, qua giọng nói.
{khoi_prompt(ca)}
Bài đang học: "{nut['bot']}" — câu mục tiêu: "{nut['muc_tieu']}".{dong_ngu_lieu(nut)}
Người học vừa nói: "{noi}"
Trả lời đúng điều họ hỏi trong {do_dai}, rồi kéo về bài: đọc lại câu mẫu tiếng Anh và mời nói lại.
Chỉ chữ thuần để đưa vào máy đọc, không markdown, không emoji."""


# ---------------------------------------------------------------- phiên

NHAC_SAU, TAM_NGHI_SAU = 10, 30      # giây im lặng sau khi bot nói xong → nhắc → tạm nghỉ
LUOT_TOI_DA_BUOI = 14                # ngân sách lượt một buổi; hết thì CẮT S3/S6, không cắt S7

# Hedge cho chặng phân loại: Jev chưa về sau bao nhiêu ms thì bắn thêm đường dự phòng.
# Đo 22/09: Jev trung vị 420 ms, chậm nhất 642 ms → 900 ms nghĩa là đường hai gần như không
# bao giờ chạy, chỉ cứu đúng những lượt Jev thật sự treo.
HEDGE_MS = 900
DUA_THANG: dict[str, int] = {}       # đường nào thắng bao nhiêu lần, để biết có đáng giữ cả hai


class Phien:
    """Một phiên học của MỘT học viên trên MỘT sản phẩm.

    Giáo trình được truyền vào (không đọc file lúc import nữa) vì mỗi sản phẩm trong
    `du_lieu/san_pham/` có giáo trình riêng, do admin sinh ra từ master prompt.
    """

    def __init__(self, gt: dict, bat_dau_tu=0, hoc_vien=None, ma_sp=None, ban=0, on_tap=False,
                 ca_tinh=None, log=None, nap_lai=False, da_qua=None):
        self.log = log or Log()
        # Giọng bot của SẢN PHẨM (xưng hô + khối Master Prompt, #64). Đọc từ kho ở đây, một lần mỗi
        # phiên, ngoài đường nóng; phiên chạy thử của admin (không có `ma_sp`) truyền `ca_tinh` vào.
        self.ca = ca_tinh or ca_tinh_tu_sp(kho.doc_sp(ma_sp) if ma_sp else None)
        self.xh = self.ca["xung_ho"]
        self.gt = gt
        self.nut_ds = gt["nut"]
        self.i = bat_dau_tu
        # Khuôn buổi (khuon_buoi.dung_buoi): `gt` có khoá `buoi` thì mỗi nút mang `_vai/_goc/_id_goc`.
        # Ghi lượt/Leitner theo id GỐC, tiến độ theo chỉ số GỐC. `da_qua` = `_goc` của các nút MỚI đã qua.
        self.buoi = gt.get("buoi") if isinstance(gt.get("buoi"), dict) else None
        self.da_qua_goc: set[int] = set(da_qua or [])
        self.lan_sai = 0
        self.ket = 0                   # lượt KHÔNG đúng liên tiếp ở nút này: sai, lac_de, nhắc im lặng (#63)
        self.hoc_vien, self.ma_sp = hoc_vien, ma_sp
        self.ban = ban                 # bản giáo trình đã ghim cho học viên này
        # Buổi ôn (#33 B2): giáo trình rút gọn chỉ gồm nút đến hạn. Vẫn ghi lượt và Leitner,
        # nhưng KHÔNG đụng vị trí đang học (`nut_i`/`xong`) của bài chính và không chấm rubric —
        # chỉ số nút trong buổi ôn không phải chỉ số nút của bài, ghi vào là học viên mở lại
        # bài chính thì nhảy sai chỗ.
        self.on_tap = on_tap
        # Luật rẽ nhánh: bộ luật của sản phẩm, hoặc bộ mặc định. Bộ đếm lặp sống theo buổi.
        self.luat = luat.BoLuat(gt.get("luat"), log=self.log)
        self._chen_ve = None           # đang ôn bù thì đây là nút phải quay lại sau khi xong
        self._ke_ghi_de: dict[int, int] = {}   # nút ôn bù → nút thật sự đi tiếp sau nó
        self.lich_su = []              # mọi lượt trong buổi, để chấm cuối bài có dẫn chứng
        if nap_lai and not on_tap:
            # `tiep`/`noi_lai` (#103): Phien dựng lại mỗi lần nối, nhưng buổi thì chưa hết — nạp
            # lại lượt của buổi đang dở để rubric, luật rẽ nhánh và AL-B01 thấy cả buổi. Một lần
            # lúc dựng phiên, ngoài đường nóng.
            self.lich_su = kho.lich_su_buoi(hoc_vien, ma_sp, ban)
        self._da_bao_b01 = False       # cảnh báo lệch chủ đề: một buổi báo một lần
        # Máy trạng thái 8 giai đoạn — CHỈ bật khi giáo trình thật có khai `giai_doan`.
        # Giáo trình cũ là chuỗi nút phẳng; bật bộ điều phối cho nó chỉ tạo một giai đoạn S5
        # dài, tức thêm mã mà không thêm gì.
        self.dp = None
        if giai_doan.co_giai_doan(self.nut_ds):
            # Không còn `bo_qua_S3`: S3 chạy khi giáo trình có nút S3 (khuôn buổi chỉ đưa nút S3 khi
            # có câu đến hạn ôn; khoá soạn sẵn có nút S3 là nội dung thật).
            self.dp = giai_doan.DieuPhoi(self.nut_ds, luot_toi_da=LUOT_TOI_DA_BUOI, log=self.log)
            self.i = self.dp.nut_hien_tai() or 0
            if bat_dau_tu and self.dp.nhay_toi(bat_dau_tu):      # nối lại giữa buổi: đúng nút, đúng giai đoạn
                self.i = bat_dau_tu
            if self.buoi and da_qua is None and self.i:           # không có bản lưu: suy từ thứ tự đi
                thu_tu = [j for g in giai_doan.THU_TU for j in self.dp.theo_gd[g]]
                truoc = thu_tu[:thu_tu.index(self.i)] if self.i in thu_tu else []
                self.da_qua_goc = {self.nut_ds[j]["_goc"] for j in truoc
                                   if self.nut_ds[j].get("_vai") == "moi" and self.nut_ds[j].get("_goc") is not None}
            self.log("GIAI_DOAN", "bật máy trạng thái 8 giai đoạn",
                     " → ".join(f"{g}({len(v)})" for g, v in giai_doan.xep(self.nut_ds).items() if v))
        self.nhanh: dict[int, asyncio.Task] = {}   # i → task trả {nhãn: (chữ, mp3)}
        self.log("BAT_DAU", gt.get("ten", "?"), f"{len(self.nut_ds)} nút",
                 f"sản phẩm={ma_sp}" + (f" bản {ban}" if ban else ""), f"học viên={hoc_vien or '(không ghi tên)'}",
                 "STT=gemini-3.5-transcribe-live (nghe dần)",
                 f"phân loại={models.PHAN_LOAI_MODEL} (lui về {models.CLASSIFY_MODEL})",
                 f"sinh={models.GEN_MODEL}",
                 f"TTS={models.TTS_MODEL}/{models.TTS_VOICE}")

    @classmethod
    def de_cham(cls, nut: dict, ca_tinh: dict | None = None, log=None, hoc_vien=None):
        """Phiên TỐI THIỂU chỉ để CHẤM một nút ngoài buổi học (bài xếp loại, #99).

        Đi qua `__init__` thật nên có đủ thuộc tính mà `phan_loai`/`khop_chuoi` đọc (`xh`, `ca`…) —
        dựng bằng `__new__` là mỗi lần thêm một thuộc tính vào `phan_loai` lại vỡ ở đây mà test
        buổi học không bắt được. `ca_tinh` là giọng của sản phẩm chứa nút (xưng hô ảnh hưởng tới
        luật chấm: «con không biết»). Bỏ `giai_doan` để khỏi bật máy trạng thái cho một nút lẻ;
        không ghi log BAT_DAU (mỗi câu trả lời một dòng nhiễu), `log` chỉ nhận dòng chấm.
        """
        n = {k: v for k, v in nut.items() if k != "giai_doan"}
        p = cls({"ten": "(chấm lẻ)", "ket": "", "nut": [n]}, hoc_vien=hoc_vien,
                ca_tinh=ca_tinh or CA_MAC_DINH, log=lambda *a: None)
        if log is not None:
            p.log = log
        return p

    def nut(self):
        return self.nut_ds[self.i]

    def cau_ke(self, i):
        """Lời bot mở nút đi tiếp sau nút i, hoặc lời kết nếu hết bài.

        Thường là nút i+1. Nhưng nút ÔN BÙ nằm lùi về sau, nên nút kế của nó không phải nút
        bên cạnh — không ghi đè thì nhánh `dung` sinh sẵn đọc lời mở của nút i+1 rồi hệ thống
        nhảy đi chỗ khác: bot mời học viên nói câu 2 xong lại hỏi câu 3. Người học nghe thấy
        ngay, mà log thì trông hoàn toàn bình thường.
        """
        j = self._ke_ghi_de.get(i, i + 1)
        return self.nut_ds[j]["bot"] if j < len(self.nut_ds) else self.gt["ket"]

    def ghi_tien_do(self, xong=False, luot=None):
        if self.on_tap:
            if luot:
                kho.them_luot(self.hoc_vien, self.ma_sp, luot)
            return
        if self.buoi:
            # Khuôn buổi: tiến độ theo chỉ số GỐC; `xong` (khoá) chỉ khi hết buổi VÀ hết khoá. Chỗ đang
            # dở của buổi ghi cùng lần ghi này (không thêm vòng đọc-ghi trên đường lượt).
            nut_i = self.buoi.get("den", 0) if xong else khuon_buoi.vi_tri_goc(self.gt, self.da_qua_goc)
            vi_tri = self.dp.nut_hien_tai() if self.dp is not None else None
            kho.ghi_td(self.hoc_vien, self.ma_sp, nut_i, bool(xong and self.buoi.get("het_khoa")), luot,
                       log=self.log, het_buoi=bool(xong),
                       buoi={"i": self.i if vi_tri is None else vi_tri, "da_qua": sorted(self.da_qua_goc), "nut_i": nut_i})
            return
        kho.ghi_td(self.hoc_vien, self.ma_sp, self.i, xong, luot, log=self.log)

    def _hoi_on(self, nut, sai_truoc: int, nhan: str):
        """Nửa QUYẾT của ôn bù: có chèn nút ôn không, và là nút nào. Chưa đụng con trỏ.

        Phải quyết TRƯỚC khi chọn audio của lượt (#62). Trước đây `_re_nhanh` chạy SAU khi
        audio đã chọn, nên lượt kích ôn bù phát nhánh `dung` sinh sẵn — nhánh đó đã ghép lời
        mở nút i+1 — rồi hệ thống nhảy về nút ôn: người học nghe câu B mà bị chấm theo câu A.

        Chấm trên lịch sử CỘNG lượt đang xử lý (chưa ghi vào `lich_su`, vì `tong_ms` chỉ biết
        sau khi chọn audio). Trả None, hoặc dict mô tả nút ôn để `_ap_on` làm nốt.
        """
        tt = luat.trang_thai(self.lich_su + [{"nut": khuon_buoi.id_ghi(nut), "nhan": nhan}], sai_truoc,
                             len(kho.den_han_on(self.hoc_vien, self.ma_sp)))
        r = self.luat.hoi(tt)
        if not r:
            return None
        j = luat.nut_yeu_nhat(self.lich_su + [{"nut": khuon_buoi.id_ghi(nut), "nhan": nhan}], self.nut_ds)
        if j is None or j >= len(self.nut_ds):
            return None
        ma, nut_on = r.get("ma") or "?", self.nut_ds[j]["id"]
        if not self.luat.duoc_chen(ma, nut_on, r.get("max_lap")):
            if r.get("leo_thang"):
                cb = kho.them_canh_bao("al_b19", "Chạm trần lặp ôn bù",
                                       f"luật «{ma}» đã chèn hết lượt cho nút {nut_on}, "
                                       "học viên vẫn chưa vững", self.hoc_vien, self.ma_sp, nut_on)
                self.log("CANH_BAO", cb["ma"], cb["muc"], cb["chi_tiet"])
            return None
        return {"j": j, "ma": ma, "nut_on": nut_on, "tt": tt, "r": r}

    def _ap_on(self, kh: dict):
        """Nửa LÀM của ôn bù. Gọi SAU khi con trỏ đã nhích (`self.i` là nơi phải quay lại).

        Chèn = quay lại một nút đã đi qua, không dựng nút mới: `self.nhanh` đánh khoá theo
        chỉ số nên chèn giữa `nut_ds` là mọi nhánh sinh sẵn trỏ nhầm nút. Quay lại nút cũ
        còn được thêm một thứ: 4 audio của nó đã nằm trong cache, ôn bù ra tiếng ngay.

        S7 không bị đụng tới: luật chỉ THÊM một lượt, không bao giờ bỏ qua nút nào.
        """
        j, ma, nut_on, tt, r = kh["j"], kh["ma"], kh["nut_on"], kh["tt"], kh["r"]
        dk = r["dieu_kien"]
        self.log("LUAT", ma, f"{dk['truong']}={tt.get(dk['truong'])}",
                 f"→ ôn bù nút {nut_on} (lần {self.luat.so_lan(ma, nut_on)}/{r.get('max_lap')})")
        self._chen_ve = self.i          # nơi phải quay lại; có thể là len(nut_ds) = lời kết
        # Nhánh đã sinh sẵn cho nút j đọc lời mở của nút j+1 — sai chỗ khi j là nút ôn bù.
        # Vứt đi và sinh lại NGAY, tức là sinh trong lúc người học còn đang nghe lời khen
        # của nút vừa xong: vẫn đúng cửa sổ suy đoán, vẫn 0 ms khi tới lượt.
        self._ke_ghi_de[j] = self._chen_ve
        t = self.nhanh.pop(j, None)
        if t is not None and not t.done():
            t.cancel()
        self.i = j
        self.suy_doan(j)

    def soi_canh_bao(self, nut, nhan, tong_ms):
        """Ba cảnh báo của FRD mục 3.10, đo từ chính dữ liệu lượt vừa xong.

        AL-B01 lệch chủ đề · AL-B06 lặp lại/treo · AL-B09 suy giảm hiệu năng. Chỉ những
        loại mà dữ liệu ĐÃ CÓ SẴN — cái nào phải đo thêm thì để lại chứ không đoán.
        """
        ng = kho.nguong()
        nut_id = nut["id"]          # nút của LƯỢT VỪA XỬ LÝ — `self.i` có thể đã vượt cuối bài

        if tong_ms > ng["al_b09_tre_ms"]:
            cb = kho.them_canh_bao("al_b09", "Suy giảm hiệu năng",
                                   f"một lượt mất {tong_ms:.0f} ms, vượt ngưỡng {ng['al_b09_tre_ms']} ms",
                                   self.hoc_vien, self.ma_sp, nut_id)
            self.log("CANH_BAO", cb["ma"], cb["muc"], cb["chi_tiet"])

        if nhan == "sai" and self.lan_sai >= ng["al_b06_sai_lien_tiep"]:
            cb = kho.them_canh_bao("al_b06", "Lặp lại / treo hội thoại",
                                   f"sai {self.lan_sai} lần liên tiếp ở cùng nút {nut_id}",
                                   self.hoc_vien, self.ma_sp, nut_id)
            self.log("CANH_BAO", cb["ma"], cb["muc"], cb["chi_tiet"])

        lech = [l for l in self.lich_su if l["nhan"] in ("lac_de", "khac")]
        n = len(self.lich_su)
        if n >= 4 and (len(lech) / n > ng["al_b01_lech_ti_le"]
                       or len(lech) > ng["al_b01_lech_so_lan"]) and not self._da_bao_b01:
            self._da_bao_b01 = True          # một buổi báo một lần, đừng làm ngập hàng đợi
            cb = kho.them_canh_bao("al_b01", "Lệch chủ đề vượt ngưỡng",
                                   f"{len(lech)}/{n} lượt lệch ({len(lech) / n:.0%}) trong buổi",
                                   self.hoc_vien, self.ma_sp, nut_id)
            self.log("CANH_BAO", cb["ma"], cb["muc"], cb["chi_tiet"])

    async def cham_buoi(self):
        """Chấm cả buổi theo rubric, cuối bài. Ngoài đường nóng — người học đã nghe lời kết.

        Trả về dict điểm, hoặc None nếu không chấm được. Không để lỗi chấm điểm làm hỏng
        buổi học: học xong rồi, điểm chỉ là báo cáo.
        """
        lich_su = [l for l in self.lich_su if l.get("nguoi")]
        if not lich_su or self.on_tap:          # buổi ôn không phải một buổi học: không chấm rubric
            return None
        rubric = self.gt.get("rubric") or RUBRIC_MAC_DINH
        t0 = time.monotonic()
        try:
            raw = await models.llm(models.GEN_MODEL, prompt_cham(self.gt, rubric, lich_su, self.ca.get("tre_em", True)),
                                   json_out=True, max_tokens=2048)
            d = json.loads(raw)
        except Exception as e:
            self.log("LOI", "chấm buổi hỏng", repr(e))
            return None
        tong = 0.0
        for t in rubric["tieu_chi"]:
            tong += float(d.get("tieu_chi", {}).get(t["ma"], {}).get("diem", 0)) * t["trong_so"] / 100
        d["tong"] = round(tong)
        d["dat"] = d["tong"] >= rubric.get("nguong_dat", 60)
        self.log("CHAM", f"tổng {d['tong']}/100", "ĐẠT" if d["dat"] else "chưa đạt",
                 f"{(time.monotonic() - t0) * 1000:.0f} ms",
                 " · ".join(f'{k}={v.get("diem")}' for k, v in d.get("tieu_chi", {}).items()))
        kho.ghi_diem(self.hoc_vien, self.ma_sp, d)
        return d

    def con_quyen(self) -> tuple[bool, str]:
        """Lớp 3/3 cưỡng chế phạm vi (BR-02): kiểm lại ngay trong Bot Engine.

        Quyền có thể bị thu hồi GIỮA phiên đang học — kiểm một lần lúc `bat_dau` là không đủ.
        Phiên chạy thử của admin (`ma_sp=None`) không bị chặn.
        """
        if not self.ma_sp:
            return True, "phiên chạy thử"
        return kho.co_quyen(self.hoc_vien, self.ma_sp)

    # ---- suy đoán trước -------------------------------------------------

    def suy_doan(self, i):
        """Suy đoán nút i VÀ nút i+1: người học trả lời nhanh hơn 5 s sinh nhánh thì vẫn không phải chờ."""
        for j in (i, i + 1):
            if j < len(self.nut_ds) and j not in self.nhanh:
                self.nhanh[j] = asyncio.create_task(self._suy_doan(j))

    async def _suy_doan(self, i):
        nut = self.nut_ds[i]
        t0 = time.monotonic()
        self.log("SUY_DOAN", nut["id"], "bắt đầu sinh 3 nhánh", models.GEN_MODEL)
        raw = await models.llm(models.GEN_MODEL, prompt_sinh(nut, self.ca), json_out=True, max_tokens=2048)
        loi = json.loads(raw)
        t_llm = (time.monotonic() - t0) * 1000
        chu = {
            "dung": f"{loi['dung']} {self.cau_ke(i)}",
            "sai": loi["sai"],
            "sai2": cau_sai2(nut["muc_tieu"], self.xh),
            "lac_de": loi["lac_de"],
            # Hai bậc của thang hỗ trợ (#63): chữ tất định, KHÔNG qua LLM — chỉ thêm TTS (cache theo chữ,
            # nên chỉ người học đầu tiên của nút trả tiền, và `ham_nong` có thể trả trước).
            "cham": cau_cham(nut["muc_tieu"], self.xh),
            "cham2": cau_cham2(nut["muc_tieu"], self.xh),
        }
        self.log("SUY_DOAN", nut["id"], f"LLM xong {t_llm:.0f} ms",
                 *(f"{k}=«{v[:60]}…»" if len(v) > 60 else f"{k}=«{v}»" for k, v in chu.items()))
        mp3s = await asyncio.gather(*(tts_cache(v, self.log, f"{nut['id']}/{k}") for k, v in chu.items()))
        self.log("SUY_DOAN", nut["id"], f"SẴN SÀNG sau {(time.monotonic() - t0) * 1000:.0f} ms",
                 f"{len(chu)} audio nằm chờ")
        return dict(zip(chu, zip(chu.values(), mp3s)))

    # ---- bắt đầu ----------------------------------------------------------

    def gd_bot(self, nut=None) -> dict:
        """Trường giai đoạn/buổi gắn vào tin `bot` (không I/O, an toàn trên đường nóng). Rỗng khi
        giáo trình không khai giai đoạn. `nut` mặc định là nút hiện tại (nút bot đang mời nói)."""
        if nut is None:
            nut = self.nut_ds[self.i] if self.i < len(self.nut_ds) else None
        gd = ((nut or {}).get("giai_doan") or "").strip().upper()
        out = {}
        if gd in khuon_buoi.TEN_GD:
            out = {"giai_doan": gd, "ten_giai_doan": khuon_buoi.TEN_GD[gd]}
        if self.buoi and out:
            out["buoi"] = {"so": self.buoi.get("so"), "tong": self.buoi.get("tong")}
        return out

    async def bat_dau(self):
        self.lan_sai = self.ket = 0
        self.suy_doan(self.i)                  # chạy ngầm trong lúc bot chào
        nut = self.nut_ds[self.i]
        self.log("NUT", nut["id"], nut["tinh_huong"], f"mục tiêu «{nut['muc_tieu']}»",
                 "mở lại phiên" if self.i else "")
        mp3 = await tts_cache(nut["bot"], self.log, f"{nut['id']}/mo_bai")
        return {"type": "bot", "text": nut["bot"], "nut": nut["id"], "nhanh": "mo_bai",
                "muc_tieu": nut["muc_tieu"], **self.gd_bot(nut)}, mp3

    async def nhac(self):
        """Im 10 s sau khi bot nói xong: nhắc ngắn, đọc lại câu mục tiêu."""
        nut = self.nut()
        self.ket += 1                  # im lặng cũng là một lượt chưa đúng trong thang hỗ trợ
        text = cau_nhac(nut["muc_tieu"], self.xh)
        self.log("NHAC", nut["id"], f"im {NHAC_SAU} s", f"«{text}»")
        return {"type": "bot", "text": text, "nut": nut["id"], "nhanh": "nhac",
                "muc_tieu": nut["muc_tieu"], **self.gd_bot(nut)}, await tts_cache(text, self.log, f"{nut['id']}/nhac")

    async def tam_nghi(self):
        """Im 30 s: đóng phiên, giữ lại nút đang học để mở lại."""
        self.log("TAM_NGHI", self.nut()["id"], f"im {TAM_NGHI_SAU} s", "đóng phiên, giữ nút để mở lại")
        text = cau_tam_nghi(self.xh)
        return {"type": "bot", "text": text, "nut": self.nut()["id"], "nhanh": "tam_nghi",
                "muc_tieu": self.nut()["muc_tieu"], **self.gd_bot(self.nut())}, await tts_cache(text, self.log, "tam_nghi")

    # ---- một lượt của người học --------------------------------------------

    def khop_chuoi(self, noi: str):
        """Chữ có khớp câu mục tiêu (hoặc biến thể chấp nhận) không → tỉ lệ, hoặc None.
        Dùng cả trên chữ TẠM lúc đang nói: khớp rồi thì thả nút là trả lời, khỏi chờ chữ cuối."""
        nut = self.nut()
        c = chuan(noi)
        for mau in [nut["muc_tieu"], *nut.get("chap_nhan", [])]:
            m = chuan(mau)
            ti_le = difflib.SequenceMatcher(None, c, m).ratio()
            if m and (m in c or ti_le >= 0.93):   # dưới ngưỡng thì để LLM chấm, đừng tha nhầm
                return ti_le
        return None

    async def _phan_loai_dua(self, nut, noi):
        """Jev là đường chính; **quá `HEDGE_MS` mà chưa về thì bắn thêm** flash-lite song song
        và lấy cái nào xong trước (FR-BOT-062: phải có dự phòng khi mô hình chính chậm hoặc lỗi).

        Đây là *hedged request*, không phải chạy đua mù: đo 22/09 Jev trung vị 420 ms, nên
        đường thứ hai hầu như không bao giờ được bắn — chỉ tốn thêm tiền đúng những lượt Jev
        thật sự chậm. Chạy đua vô điều kiện sẽ tốn gấp đôi số lệnh để đổi lấy gần như không gì.

        Trả (nhãn, cách, ms) hoặc (None, …) nếu cả hai đường đều không cho nhãn dùng được.
        """
        t0 = time.monotonic()
        state = {"cau_muc_tieu": nut["muc_tieu"],
                 "cach_noi_khac_van_dung": nut.get("chap_nhan", []),
                 "nguoi_hoc_vua_noi": noi}
        if self.xh != XUNG_HO_MAC_DINH:      # cùng thông tin với `prompt_phan_loai`: hai đường phải cùng luật
            state["nguoi_hoc_tu_xung"] = self.xh["hoc_vien"]

        async def duong_jev():
            nhan, tin = await models.jev_chon(state, TIEU_CHI, HUONG_DAN)
            if nhan not in NHAN:
                raise ValueError(f"Jev trả nhãn lạ «{nhan}»")
            return "jev", nhan, tin

        async def duong_llm():
            raw = await models.llm(models.CLASSIFY_MODEL, prompt_phan_loai(nut, noi, self.xh), max_tokens=64)
            r = raw.strip().lower().replace(" ", "_")
            nhan = next((n for n in NHAN if r.startswith(n)), None)
            if not nhan:
                raise ValueError(f"LLM trả chữ lạ «{raw}»")
            return "llm", nhan, None

        tasks = {asyncio.create_task(duong_jev())}
        loi = []
        han = HEDGE_MS / 1000
        while tasks:
            xong, cho = await asyncio.wait(tasks, timeout=han, return_when=asyncio.FIRST_COMPLETED)
            if not xong and han is not None:             # Jev chậm → bắn thêm đường dự phòng
                self.log("DUA", nut["id"], f"Jev chưa về sau {HEDGE_MS} ms",
                         f"bắn thêm {models.CLASSIFY_MODEL}")
                tasks = cho | {asyncio.create_task(duong_llm())}
                han = None                                # từ giờ chờ tới khi có cái đầu tiên
                continue
            tasks = cho
            for t in xong:
                try:
                    ten, nhan, tin = t.result()
                except Exception as e:
                    loi.append(repr(e))
                    continue
                for k in tasks:
                    k.cancel()
                ms = (time.monotonic() - t0) * 1000
                DUA_THANG[ten] = DUA_THANG.get(ten, 0) + 1
                cach = f"{ten}(tin cậy {tin:.2f})" if isinstance(tin, (int, float)) else ten
                if len(DUA_THANG) > 1 or DUA_THANG.get("llm"):
                    cach += f" [thắng: {' · '.join(f'{k}={v}' for k, v in DUA_THANG.items())}]"
                return nhan, cach, ms
        if loi:
            self.log("LOI", nut["id"], "mọi đường phân loại hỏng", "; ".join(loi[:2]),
                     f"→ rơi về {models.CLASSIFY_MODEL}")
        return None, "", 0.0

    async def phan_loai(self, noi: str):
        """→ (nhãn, cách, ms). Khớp chuỗi trước: 0 ms, 0 đồng."""
        nut = self.nut()
        ti_le = self.khop_chuoi(noi)
        if ti_le is not None:
            return "dung", f"khop_chuoi({ti_le:.2f})", 0.0
        if la_can_giup(noi):
            return "lac_de", "can_giup(luật tất định)", 0.0
        if not LATIN.search(noi):
            # STT từng trả «तुम हटवा» cho một tiếng ồn → LLM chấm "sai" oan. Không Latin = không nghe rõ.
            return "lac_de", "chữ không Latin, coi là không nghe rõ", 0.0
        nhan, cach, ms = await self._phan_loai_dua(nut, noi)
        if nhan:
            return nhan, cach, ms

        t0 = time.monotonic()
        try:
            raw = await models.llm(models.CLASSIFY_MODEL, prompt_phan_loai(nut, noi, self.xh), max_tokens=64)
        except Exception as e:
            # Mọi model đều hỏng. FR-BOT-062: dùng phản hồi dự phòng an toàn chứ đừng để
            # lượt học bay mất. `lac_de` là nhãn an toàn nhất — audio đã sinh sẵn, và bot
            # chỉ kéo người học về bài, không mắng ai và không khen oan.
            ms = (time.monotonic() - t0) * 1000
            self.log("LOI", nut["id"], f"mọi đường phân loại hỏng: {e!r}",
                     "→ dùng lac_de (dự phòng an toàn)")
            kho.them_canh_bao("al_b09", "Suy giảm hiệu năng",
                              f"mọi model phân loại đều lỗi: {e}", self.hoc_vien, self.ma_sp, nut["id"])
            return "lac_de", "du_phong_an_toan", ms
        ms = (time.monotonic() - t0) * 1000
        # So 3 chữ đầu: "lac_de" từng bị cắt thành "lac" khi max_tokens quá nhỏ, và mọi
        # chữ lạ đều rơi về `khac` (đường đầy đủ) — an toàn nhưng chậm, nên phải soát log.
        r = raw.strip().lower().replace(" ", "_")
        nhan = next((n for n in NHAN if r.startswith(n)), None) or \
               {"dun": "dung", "sai": "sai", "lac": "lac_de", "doi": "doi_cau", "ngh": "nghe_lai"}.get(r[:3], "khac")
        if nhan == "khac" and not r.startswith("kha"):
            self.log("LOI", nut["id"], f"phân loại trả chữ lạ «{raw}» → khac")
        return nhan, f"llm({models.CLASSIFY_MODEL})", ms

    async def luot(self, noi: str, stt_ms: float = 0.0, stt_cach: str = "gõ chữ"):
        """Một lượt, tính từ lúc người học THẢ NÚT. `stt_ms` là phần đã chờ chữ cuối sau khi thả.
        Trả (nguoi, do, bot, mp3, ket_thuc?). Đường nóng nằm hết ở đây."""
        t0 = time.monotonic() - stt_ms / 1000
        nut = self.nut()
        self.log("STT" if stt_cach != "gõ chữ" else "CHU", nut["id"], f"sau thả nút {stt_ms:.0f} ms", stt_cach, f"«{noi}»")

        som = None
        if self.khop_chuoi(noi) is None and LATIN.search(noi) and not la_can_giup(noi):
            # Đoán trước đường đầy đủ SONG SONG với phân loại: ra `khac` thì câu trả lời đã sẵn
            # (tiết kiệm ~1 s), ra nhãn khác thì huỷ — tốn một lệnh flash-lite ~0,0001 $.
            som = asyncio.create_task(models.llm(models.DU_PHONG_MODEL, prompt_du_phong(nut, noi, self.ca), max_tokens=512))
        nhan, cach, pl_ms = await self.phan_loai(noi)
        self.log("PHAN_LOAI", nut["id"], nhan, cach, f"{pl_ms:.0f} ms")
        if som is not None and nhan != "khac":
            som.cancel()

        # Ôn bù chỉ xét sau lượt ĐÚNG ở nút thường. Sau `doi_cau` thì không: người học vừa xin bỏ
        # câu này, kéo họ quay lại chính nó ngay là làm ngược điều họ nói.
        sai_truoc = self.lan_sai           # giữ lại: ôn bù cần biết đã sai mấy lần MỚI đúng
        # Thang hỗ trợ (#63): đếm lượt KHÔNG đúng liên tiếp ở nút (kể cả lần im lặng đã nhắc).
        # Bậc 1 lời sinh sẵn như cũ; bậc 2–3 đọc chậm theo cụm (chữ tất định, TTS đã sinh sẵn);
        # tới `GIOI_HAN_KET` thì bot TỰ qua câu — nhắc y nguyên mãi là ngõ cụt với bé nhỏ.
        n_ket = self.ket + 1 if nhan in ("sai", "lac_de") else 0
        giup = nhan == "lac_de" and la_can_giup(noi)
        qua_cau = n_ket >= GIOI_HAN_KET
        on = self._hoi_on(nut, sai_truoc, nhan) if nhan == "dung" and self._chen_ve is None else None

        trung, them = False, None
        text_nut = nut["id"]               # nút mà lời phát ra đang nói về (đổi khi lượt này kích ôn bù)
        if on is not None:                 # khen rồi dẫn thẳng sang nút ôn: ghép hai MP3 đã có, 0 ms
            nut_on = self.nut_ds[on["j"]]
            text, text_nut, trung = f"{cau_on_bu(self.xh)} {nut_on['bot']}", nut_on["id"], True
            mp3 = await tts_cache(cau_on_bu(self.xh), self.log, "on_bu") + \
                  await tts_cache(nut_on["bot"], self.log, f"{nut_on['id']}/mo_bai")
        elif qua_cau:                                     # bé kẹt quá lâu: qua nút kế bằng đường `doi_cau`
            text, mp3 = await self._ghep_qua_nut(cau_qua_cau(self.xh), "qua_cau")
            trung = True
        elif nhan == "nghe_lai":                            # đọc lại yêu cầu của nút: audio đã có từ đầu
            text, trung = nut["bot"], True
            mp3 = await tts_cache(text, self.log, f"{nut['id']}/mo_bai")
        elif nhan == "doi_cau":                           # qua nút kế: ghép hai MP3 đã có, không TTS mới
            text, mp3 = await self._ghep_qua_nut(cau_doi_cau(self.xh), "doi_cau")
            trung = True
        elif nhan == "khac":                              # đường đầy đủ, nhưng KHÔNG bắt chờ:
            text = cau_dem_khac(self.xh)                  # câu đệm cache phát ngay, câu trả lời tới nối sau
            mp3 = await tts_cache(text, self.log, "dem_khac")
            them = self.du_phong(nut, noi, som)
        else:
            b = min(max(n_ket, 1), 3) - 1
            if nhan == "sai":
                khoa = ("sai", "sai2", "cham2")[b]
            elif nhan == "lac_de":                       # «không biết» đi thẳng bậc đọc chậm, không nhắc «quay lại bài»
                khoa = (("cham", "cham2", "cham2") if giup else ("lac_de", "cham", "cham2"))[b]
            else:
                khoa = nhan
            self.suy_doan(self.i)
            task = self.nhanh[self.i]
            if not task.done():
                t1 = time.monotonic()
                self.log("CHO", nut["id"], "suy đoán chưa xong, người học nhanh hơn bot")
                await asyncio.wait({task})
                self.log("CHO", nut["id"], f"đợi thêm {(time.monotonic() - t1) * 1000:.0f} ms")
            try:
                text, mp3 = task.result()[khoa]
                trung = True
            except Exception as e:               # suy đoán hỏng → đường đầy đủ
                self.log("LOI", nut["id"], f"suy đoán hỏng: {e!r}", "→ dự phòng")
                text = cau_dem_khac(self.xh)
                mp3, cach = await tts_cache(text, self.log, "dem_khac"), "du_phong"
                them = self.du_phong(nut, noi, som)

        tong = (time.monotonic() - t0) * 1000
        self.log("TRA_LOI", nut["id"], nhan, "audio SINH SẴN" if trung else "đường đầy đủ",
                 f"TỔNG {tong:.0f} ms", f"«{text[:80]}»")

        # Ghi lượt vào lịch sử TRƯỚC khi hỏi luật: luật chấm trên trạng thái ĐÃ GỒM lượt vừa
        # rồi. Hỏi trước khi ghi thì tỉ lệ sai của buổi luôn trễ một lượt, và lượt cuối —
        # lượt quyết định — không bao giờ được tính.
        # `ban`, `cach`, `on_bu`, `on_tap` là cho số đo sau buổi (so_lieu.py, #33): tỉ lệ trúng
        # theo từng BẢN, hàng chờ chấm oan cần tin cậy của Jev, và lượt ôn bù không được tính
        # như một lần thử đầu.
        ban_ghi = {"luc": kho.bay_gio(), "nut": khuon_buoi.id_ghi(nut), "nguoi": noi,
                   "nhan": nhan, "trung": trung, "tong_ms": round(tong),
                   "ban": self.ban, "cach": cach}
        if qua_cau:
            ban_ghi["tu_qua"] = True       # nút này bé chưa qua được: so_lieu / ôn tập nhìn vào đây
        if self._chen_ve is not None:
            ban_ghi["on_bu"] = True
        if self.on_tap:
            ban_ghi["on_tap"] = True
        self.lich_su.append(ban_ghi)

        ket_thuc = False
        if nhan in ("dung", "doi_cau") or qua_cau:
            self.lan_sai = self.ket = 0
            if self.buoi and nut.get("_vai") == "moi" and nut.get("_goc") is not None:
                self.da_qua_goc.add(nut["_goc"])         # câu MỚI đã qua → vi_tri_goc / tiến độ
            if self._chen_ve is not None:
                # Vừa xong nút ôn bù. KHÔNG hỏi `xong_nut()` lần nữa — bộ điều phối đã nhích
                # con trỏ từ trước khi rẽ, hỏi thêm lần nữa là nhảy cóc mất một nút.
                self._ke_ghi_de.pop(self.i, None)
                self.i, self._chen_ve = self._chen_ve, None
                self.log("LUAT", "xong ôn bù", f"quay lại nút thứ {self.i + 1}"
                         if self.i < len(self.nut_ds) else "quay lại lời kết")
            else:
                if self.dp is not None:
                    ke = self.dp.xong_nut()      # bot KHÔNG tự quyết nhảy giai đoạn
                    self.i = ke if ke is not None else len(self.nut_ds)
                else:
                    self.i += 1
                if on is not None:
                    self._ap_on(on)
            if self.i < len(self.nut_ds):
                self.suy_doan(self.i)          # chạy ngầm trong lúc người học nghe khen + yêu cầu mới
                ke = self.nut_ds[self.i]
                self.log("NUT", ke["id"], ke["tinh_huong"], f"mục tiêu «{ke['muc_tieu']}»")
            else:
                ket_thuc = True
                self.log("KET_THUC", "hết bài")
        elif nhan in ("sai", "lac_de"):
            self.ket = n_ket
            if nhan == "sai":
                self.lan_sai += 1

        self.ghi_tien_do(ket_thuc, ban_ghi)
        # Student State: năng lực + lỗi hay mắc + hàng đợi Leitner. Lỗi ghi theo
        # `loi_thuong_gap` của nút — đây là giới hạn đã biết của concept (nhánh `sai` sinh
        # TRƯỚC khi biết sai chỗ nào), không phải lỗi thật vừa xảy ra.
        self.soi_canh_bao(nut, nhan, tong)
        if qua_cau:
            cb = kho.them_canh_bao("al_b06", "Lặp lại / treo hội thoại",
                                   f"kẹt {n_ket} lượt liên tiếp ở nút {nut['id']}, bot đã tự qua câu",
                                   self.hoc_vien, self.ma_sp, nut["id"])
            self.log("CANH_BAO", cb["ma"], cb["muc"], cb["chi_tiet"])
        # Tự qua câu = nút CHƯA vững: ghi như một lần sai để vào hàng ôn Leitner (hộp 0, ôn sớm nhất).
        if not self.buoi or nut.get("_goc") is not None:     # nút tổng hợp («I'm ready!») không vào Leitner
            kho.cap_nhat_hoc(self.hoc_vien, self.ma_sp, khuon_buoi.id_ghi(nut), "sai" if qua_cau else nhan,
                             loi_mac=(nut.get("loi_thuong_gap") or [None])[0] if nhan == "sai" else None,
                             log=self.log)

        do = {"type": "do", "stt_ms": round(stt_ms), "stt_cach": stt_cach, "phan_loai_ms": round(pl_ms),
              "tong_ms": round(tong), "nhanh": nhan, "cach": "du_phong" if nhan == "khac" else cach, "trung": trung,
              "ket": n_ket}
        nhanh_bot = ("on_bu" if on is not None else "tu_qua" if qua_cau
                     else "ho_tro" if nhan in ("sai", "lac_de") and khoa in ("cham", "cham2") else nhan)
        # `muc_tieu` = câu tiếng Anh học viên phải nói TIẾP THEO (sau khi đã nhích con trỏ), để UI hiện
        # thẻ lớn. Hết bài thì rỗng. Lượt `khac` / `nghe_lai` / sai thì vẫn là câu của nút hiện tại.
        bot = {"type": "bot", "text": text, "nut": text_nut, "nhanh": nhanh_bot,
               "muc_tieu": self.nut_ds[self.i]["muc_tieu"] if self.i < len(self.nut_ds) else "",
               **self.gd_bot()}
        return noi, do, bot, mp3, ket_thuc, them

    async def _ghep_qua_nut(self, cau_dau: str, ten: str):
        """Lời qua câu + lời mở nút kế → (chữ, MP3). Ghép byte hai MP3 đã có, không TTS mới
        (an toàn với MP3 CBR cùng cấu hình từ cùng một API — xem CLAUDE.md)."""
        ke = self.nut_ds[self.i + 1]["id"] if self.i + 1 < len(self.nut_ds) else "ket"
        mp3 = await tts_cache(cau_dau, self.log, ten) + \
              await tts_cache(self.cau_ke(self.i), self.log, f"{ke}/mo_bai")
        return f"{cau_dau} {self.cau_ke(self.i)}", mp3

    async def du_phong(self, nut, noi, som=None):
        """Câu trả lời cho câu hỏi ngoài dự đoán, yield (câu, mp3) theo thứ tự.
        LLM viết xong (~1 s) → tách câu → TTS MỌI câu song song → trả câu nào xong trước theo đúng thứ tự.
        Stream của Gemini không về dần thật (chữ đầu 908 ms, xong 999 ms) nên không stream LLM."""
        t0 = time.monotonic()
        text = await (som if som is not None else models.llm(models.DU_PHONG_MODEL, prompt_du_phong(nut, noi, self.ca), max_tokens=512))
        t_llm = (time.monotonic() - t0) * 1000           # ≈0 nếu đã đoán trước xong trong lúc phân loại
        cau = [c.strip() for c in CAU.split(text) if c.strip()]
        # câu quá ngắn thì gộp với câu sau cho TTS đọc khỏi cụt
        gom = []
        for c in cau:
            if gom and len(gom[-1]) < 15:
                gom[-1] += " " + c
            else:
                gom.append(c)
        tasks = [asyncio.create_task(tts_cache(c, self.log, f"{nut['id']}/khac{i}")) for i, c in enumerate(gom)]
        for i, (c, t) in enumerate(zip(gom, tasks)):
            mp3 = await t
            if i == 0:
                self.log("DU_PHONG", nut["id"], f"LLM {t_llm:.0f} ms", f"câu đầu sẵn sau {(time.monotonic() - t0) * 1000:.0f} ms",
                         f"{len(gom)} câu", f"«{text[:80]}»")
            yield c, mp3
        self.log("DU_PHONG", nut["id"], f"gửi hết sau {(time.monotonic() - t0) * 1000:.0f} ms")
