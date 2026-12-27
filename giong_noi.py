"""Giọng nói AIVE trong trang học của app (Thanh 15/12/2026, issue #228) — đọc to (TTS `T1`) và nghe bé nói (STT `S1`).

NGOẠI LỆ THỨ BA của luật «máy chủ không tốn token AI» (sau `ai_danh_gia.py`, `gia_su.py`): tệp này CHỈ giọng. LLM `L1` của AIVE nằm ở
`hoi_thoai.py` (ngoại lệ thứ tư, chỉ Premium), dùng chung khoá và địa chỉ.
Chấm điểm không đi qua đây — chữ STT chỉ điền vào ô trả lời, bé vẫn bấm «Trả lời» và `hoc_app` chấm khớp chuỗi như cũ.

Env (đặt trên Vercel, KHÔNG ghi vào repo, không tự tạo khoá):
  AIVE_API_KEY            khoá AIVE. Thiếu ⇒ TẮT.
  GIONG_NOI_BAT           phải là 1/true/bat mới bật (mặc định TẮT dù có khoá — chi phí do Thanh quyết).
  AIVE_BASE_URL           mặc định https://aive.s2speech.com/v1
  GIONG_NOI_TOI_DA_CHU    ký tự tối đa một câu đọc (300)
  GIONG_NOI_DOC_NGAY      lượt SINH giọng mới / gia đình / ngày (200) — đọc lại câu đã cache không tính
  GIONG_NOI_NGHE_NGAY     lượt nghe (STT) / gia đình / ngày (100)
  GIONG_NOI_DOC_IP_NGAY / GIONG_NOI_NGHE_IP_NGAY       trần mỗi IP / ngày (3000 / 1000) — rộng cho lớp học chung Wi‑Fi, chỉ chặn đốt hàng loạt
  GIONG_NOI_DOC_TONG_NGAY / GIONG_NOI_NGHE_TONG_NGAY   trần CẢ HỆ THỐNG / ngày (3000 / 2000) — chốt chặn cuối cho hoá đơn

CHỈ ĐỌC CHỮ CỦA BÀI: app không gửi câu, chỉ gửi `conId` + `nguon` (rob | mau | de + checkpointId | phan_hoi = lời khen dựng sẵn vừa trả |
hoi_thoai + tinId = câu Rob máy chủ đã lưu trong cuộc trò chuyện của ĐÚNG con đó, cache ngắn `CACHE_TTL_HT`); máy chủ lấy câu từ bước con đang học
(`hoc_app.buoc_hien_tai`) ⇒ không ai biến máy chủ thành dịch vụ TTS chữ tuỳ ý / chỗ đăng audio, và số câu khác nhau bị chặn bởi nội dung
giáo trình (cache dùng chung giữa các gia đình ⇒ dung lượng Redis tỉ lệ với giáo trình, không với số lượt).

Cache TTS: `luu_tru.ghi_tam("giong-doc:<sha256>")` (Redis Upstash trên Vercel, tệp khi chạy máy), base64 mp3, hạn 7 ngày.
Khoá theo HMAC(BI_MAT, model + câu đã chuẩn hoá) ⇒ câu mẫu giống nhau giữa các bé chỉ sinh MỘT lần, mà người ngoài không tự tính được
tên tệp từ câu. Tên thật của con bị thay bằng cách gọi («con»…) NGAY Ở MÁY CHỦ trước khi gửi AIVE (`gia_su._an_ten`, như gia sư).
Không log header / khoá.
"""
import base64
import datetime as dt
import hashlib
import hmac
import logging
import os
import re
import unicodedata

import httpx

import kho
import luu_tru

GOC_MAC_DINH = "https://aive.s2speech.com/v1"
MODEL_TTS, MODEL_STT = "T1", "S1"
VN = dt.timezone(dt.timedelta(hours=7))
CACHE_TTL = 7 * 86400
CACHE_TTL_HT = 6 * 3600              # câu hội thoại AI gần như không lặp lại ⇒ giữ ngắn cho khỏi đầy Redis
DEM_TTL = 2 * 86400
TOI_DA_AM = 2 * 1024 * 1024          # byte ghi âm tối đa (≈ 1–2 phút m4a) — dưới trần 4,5 MB thân request của Vercel
TOI_DA_MP3 = 700 * 1024              # mp3 trả về lớn hơn ⇒ không cache (giữ giá trị Redis < 1 MB)
TOI_DA_CHU_NGHE = 500
NGON_NGU = {"vi", "en"}              # S1 chỉ nhận hai mã này (đo 15/12: ja/de/zh/ko/fr… ⇒ 400 invalid_language)
_MA_NGON_NGU = re.compile(r"^[a-z]{2}$")  # khoá ngoại ngữ khác (ja, de…): KHÔNG gửi `language` ⇒ S1 tự nhận, không ép sang en (#233)
_HASH = re.compile(r"^[0-9a-f]{64}$")
_DUOI = {"audio/mp4": "m4a", "audio/m4a": "m4a", "audio/x-m4a": "m4a", "audio/aac": "m4a", "audio/webm": "webm",
         "audio/ogg": "ogg", "audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav", "audio/mpeg": "mp3",
         "audio/mp3": "mp3"}
log = logging.getLogger("giong_noi")


class LoiGiong(Exception):
    def __init__(self, ma: str, msg: str, http: int = 400):
        super().__init__(msg)
        self.ma, self.thong_diep, self.http = ma, msg, http


class LoiDaTinhTien(LoiGiong):
    """AIVE đã trả 200 (đã tính tiền) nhưng nội dung hỏng ⇒ GIỮ lượt, không thì gọi lại vô hạn mà trần không đếm."""


# ---------------------------------------------------------------- cấu hình

def _so(k: str, mac_dinh: int) -> int:
    try:
        return max(0, int(os.environ.get(k) or mac_dinh))
    except ValueError:
        return mac_dinh


def _khoa() -> str:
    return (os.environ.get("AIVE_API_KEY") or "").strip()


def bat() -> bool:
    return (os.environ.get("GIONG_NOI_BAT") or "").strip().lower() in ("1", "true", "bat", "on") and bool(_khoa())


def cau_hinh() -> dict:
    return {"goc": (os.environ.get("AIVE_BASE_URL") or GOC_MAC_DINH).rstrip("/"),
            "toi_da_chu": _so("GIONG_NOI_TOI_DA_CHU", 300),
            "doc_ngay": _so("GIONG_NOI_DOC_NGAY", 200), "nghe_ngay": _so("GIONG_NOI_NGHE_NGAY", 400),
            "doc_ip": _so("GIONG_NOI_DOC_IP_NGAY", 3000), "nghe_ip": _so("GIONG_NOI_NGHE_IP_NGAY", 3000),
            "doc_tong": _so("GIONG_NOI_DOC_TONG_NGAY", 3000), "nghe_tong": _so("GIONG_NOI_NGHE_TONG_NGAY", 20000)}


def _kiem_bat():
    if not bat():
        raise LoiGiong("giong_noi_tat", "Tính năng giọng nói đang tắt.", 503)


def _ngay() -> str:
    return dt.datetime.now(VN).strftime("%Y-%m-%d")


def _dau() -> dict:
    return {"Authorization": f"Bearer {_khoa()}", "User-Agent": "node"}


# ---------------------------------------------------------------- lượt / ngày (giữ trước khi gọi, hỏng thì trả lại)

def _k_luot(loai: str, chu: str) -> str:
    return f"giong-{loai}:{kho.an_toan(chu)}:{_ngay()}"


TONG = "__tong__"                    # bộ đếm chung cả hệ thống (tên không trùng được id gia đình sau an_toan)


def _giu_luot(loai: str, chu: str, ip: str, c: dict) -> list[str]:
    """Giữ một lượt ở bộ đếm gia đình, IP và tổng (theo thứ tự đó); vượt bất kỳ ⇒ trả mọi bộ đã giữ, 429.
    → các khoá để trả lại khi gọi AIVE hỏng."""
    giu = []
    for k, tran, loi in [(_k_luot(loai, chu), c[f"{loai}_ngay"], "Hôm nay con đã dùng hết lượt giọng nói. Mai dùng tiếp nhé."),
                         (_k_luot(loai, "ip-" + (ip or "?")), c[f"{loai}_ip"], "Mạng này đã dùng hết lượt giọng nói hôm nay. Mai dùng tiếp nhé."),
                         (_k_luot(loai, TONG), c[f"{loai}_tong"], "Giọng nói đang quá tải hôm nay. Mai dùng tiếp nhé.")]:
        giu.append(k)
        if luu_tru.dem(k, DEM_TTL) > tran:
            _tra_luot(giu)
            raise LoiGiong("het_luot", loi, 429)
    return giu


def _tra_luot(ks: list[str]):
    for k in ks:
        luu_tru.giam(k)


def da_dung(loai: str, chu: str) -> int:
    return luu_tru.doc_so(_k_luot(loai, chu))


# ---------------------------------------------------------------- gọi AIVE (test monkeypatch hai hàm này — không gọi mạng)

def _goi_tts(chu: str) -> bytes:
    r = httpx.post(cau_hinh()["goc"] + "/audio/speech", headers=_dau(), timeout=30,
                   json={"model": MODEL_TTS, "input": chu, "response_format": "mp3"})
    if r.status_code != 200:
        log.warning("AIVE TTS lỗi HTTP %s", r.status_code)
        raise LoiGiong("aive_loi", "Máy đọc đang trục trặc, thử lại sau nhé.", 502)
    return r.content


def _goi_stt(am: bytes, duoi: str, ngon_ngu: str | None) -> str:
    """`ngon_ngu` None ⇒ bỏ trường `language`, S1 tự nhận ngôn ngữ."""
    data = {"model": MODEL_STT, **({"language": ngon_ngu} if ngon_ngu else {})}
    r = httpx.post(cau_hinh()["goc"] + "/audio/transcriptions", headers=_dau(), timeout=30,
                   data=data, files={"file": (f"q.{duoi}", am, f"audio/{duoi}")})
    if r.status_code != 200:
        log.warning("AIVE STT lỗi HTTP %s", r.status_code)
        raise LoiGiong("aive_loi", "Máy nghe đang trục trặc, thử lại sau nhé.", 502)
    try:
        t = r.json().get("text")
    except Exception:
        log.warning("AIVE STT trả 200 nhưng không phải JSON đúng dạng")
        raise LoiDaTinhTien("aive_loi", "Máy nghe đang trục trặc, thử lại sau nhé.", 502) from None
    return t if isinstance(t, str) else ""


# ---------------------------------------------------------------- ngôn ngữ của câu luyện nói (#233)

# Chữ chỉ có ở một ngôn ngữ ⇒ chắc chắn (thắng cả tên khoá). Chữ Việt riêng: ă đ ơ ư ĩ ũ + khối dấu thanh U+1EA0–1EF9.
_CHU_RIENG = (("ja", re.compile(r"[\u3040-\u30ff]")), ("ko", re.compile(r"[\uac00-\ud7af\u1100-\u11ff]")),
              ("th", re.compile(r"[\u0e00-\u0e7f]")), ("ru", re.compile(r"[\u0400-\u04ff]")))
_VIET_RIENG = re.compile(r"[ăđơưĩũĂĐƠƯĨŨ\u1ea0-\u1ef9]")
_DAU_LATIN = re.compile(r"[àáâãèéêìíòóôõùúýÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝ]")   # nguyên âm có dấu tiếng Việt dùng chung Latin-1
_DAU_AU = re.compile(r"[äöüßñçœëïîûÄÖÜÑÇŒËÏÎÛ¿¡]")    # dấu chỉ có ở Đức/Tây Ban Nha/Pháp, tiếng Việt không có
_TEN_KHOA = (("ja", "nhật", "japan"), ("ko", "hàn", "korea"), ("zh", "trung|hoa", "chinese|mandarin"), ("de", "đức", "german|deutsch"),
             ("fr", "pháp", "french"), ("es", "tây ban nha", "spanish"), ("it", "ý", "italian"), ("ru", "nga", "russian"),
             ("th", "thái", "thai"), ("pt", "bồ đào nha", "portuguese"), ("id", "indonesia", "indonesia"), ("en", "anh", "english"),
             ("vi", "việt", "vietnam"))
_MA_KHOA = re.compile(r"^(vi|en|ja|ko|zh|de|fr|es|it|ru|th|pt|id)-", re.I)   # mã khoá «EN-KS», «JA-SC»… = tín hiệu mạnh nhất
_TEN_RE = [(ma, re.compile(rf"(?:tiếng|ngôn ngữ)\s+(?:{viet})(?!\w)|\b(?:{anh})")) for ma, viet, anh in _TEN_KHOA]


def ngon_ngu_cau(ten_khoa: str, cau: str, ma_khoa: str = "") -> str:
    """Mã ngôn ngữ (vi, en, ja, de…) con NÓI ở bước luyện nói — để nút «Nói» nghe đúng tiếng của khoá.
    Thứ tự: mã khoá có tiền tố ngôn ngữ («EN-KS» ⇒ en) → chữ riêng không phải Latin của câu mẫu (kana, hangul, Thái, Kirin) → tên khoá («Tiếng Nhật sơ cấp», «German A1»;
    khoá «Tiếng Anh» có tên riêng «Đà Nẵng» trong câu vẫn là en) → chữ Việt riêng → Hán/dấu Đức/Tây Ban Nha → dấu Latin khác
    (à é ê ô…, không kèm dấu châu Âu) ⇒ vi → en."""
    import unicodedata
    cau = unicodedata.normalize("NFC", cau or "")
    ten = unicodedata.normalize("NFC", ten_khoa or "").lower()
    m = _MA_KHOA.match(ma_khoa or "")
    if m:
        return m.group(1).lower()
    for ma, r in _CHU_RIENG:
        if r.search(cau):
            return ma
    for ma, r in _TEN_RE:
        if r.search(ten):
            return ma
    if _VIET_RIENG.search(cau):
        return "vi"
    if re.search(r"[\u4e00-\u9fff]", cau):
        return "zh"
    if re.search(r"[äöüßÄÖÜ]", cau):
        return "de"
    if re.search(r"[ñ¿¡Ñ]", cau):
        return "es"
    if _DAU_LATIN.search(cau) and not _DAU_AU.search(cau):
        return "vi"
    return "en"


# ---------------------------------------------------------------- đọc to (TTS)

def chuan_chu(chu: str) -> str:
    return re.sub(r"\s+", " ", chu or "").strip()


def bam(chu: str) -> str:
    import oauth
    return hmac.new(oauth.bi_mat().encode(), f"{MODEL_TTS}|{chu}".encode(), hashlib.sha256).hexdigest()


def _k_cache(h: str) -> str:
    return "giong-doc:" + h


def _la_mp3(b: bytes) -> bool:
    return b[:3] == b"ID3" or (len(b) > 1 and b[0] == 0xFF and (b[1] & 0xE0) == 0xE0)


def an_ten(chu: str, ten: str) -> str:
    """Thay tên thật của con bằng «con» — CHỈ dùng cho lời Rob (câu mẫu / đề là chữ bài học, không đụng). Khớp nguyên từ, PHÂN BIỆT
    hoa thường (tên viết hoa; «an toàn» không bị đổi), tên đủ chữ trước rồi từng chữ là tên (`loi_day.cac_ten`)."""
    import loi_day
    chu = unicodedata.normalize("NFC", chu)
    for t in loi_day.cac_ten(ten):
        chu = re.sub(loi_day.mau_ten(t), "con", chu)
    return chu


def _rob_doc(b: dict, ten: str) -> str:
    """Lời Rob để đọc to: câu có ô biến {ten}/{so} đọc bản gốc với ví dụ trung tính (#245) — không gửi tên thật ra TTS. Câu đó không có tên thật
    nên không che nữa: con tên «Na…» trùng ví dụ sẽ nghe «I'm con». Lời soạn sẵn cũng vậy (con tên «My» sẽ nghe «con mom»): tên thật chỉ có ở
    lời chào do máy chủ dựng (`khuon_buoi._chao`)."""
    import o_bien
    goc = b.get("loiRobGoc") or ""
    if o_bien.co_bien(goc):
        return o_bien.doc_to(goc)
    return an_ten(b.get("loiRob") or "", ten) if b.get("vai") == "chao" else b.get("loiRob") or ""


def k_phan_hoi(hv: str) -> str:
    return "giong-phan-hoi:" + kho.an_toan(hv)


def chu_cua_bai(con: dict, nguon: str, ck: str = "") -> str:
    """Câu cần đọc lấy từ bước con đang học: rob = lời Rob (đã bỏ tên), mau = câu mẫu bài nói, de = đề điểm kiểm `ck`,
    phan_hoi = lời khen vừa trả, hoi_thoai / noi_chuyen / giao_vien = câu Rob có id lượt `ck`."""
    import hoc_app
    if nguon == "hoi_thoai":
        import hoi_thoai
        return hoi_thoai.cau_rob(con, ck)
    if nguon == "noi_chuyen":                     # nói chuyện với Rob (#246): câu Rob có id `ck` của buổi đang dở
        import noi_chuyen
        return noi_chuyen.cau_rob(con, ck)
    if nguon == "giao_vien":                      # Rob giảng bài ở trang học rảnh tay (#318)
        import giao_vien
        return giao_vien.cau_rob(con, ck)
    if nguon == "on_mau":                         # ôn câu nói sai (#329): `ck` = «<mã khoá>|<id câu>», không theo bước đang học
        import on_cau
        try:
            return on_cau.cau_doc(con, ck)
        except hoc_app.LoiHoc as e:
            raise LoiGiong("khong_co_bai", e.thong_diep, e.http) from None
    if nguon == "phan_hoi":
        return luu_tru.doc_tam(k_phan_hoi(con["id"])) or ""
    _, b, _ = hoc_app.buoc_hien_tai(con)
    if not b:
        raise LoiGiong("khong_co_bai", "Không có bài đang học để đọc.", 404)
    if nguon == "rob":
        ten = con.get("ten") or ""
        if b["loai"] == "kien_thuc":
            return f"Phần này mình học: {b['mucTieuHoc']}" if b.get("mucTieuHoc") else ""
        return _rob_doc(b, ten)
    if nguon == "mau" and b["loai"] == "noi":
        import o_bien
        goc = b.get("mauCauGoc") or ""
        return o_bien.doc_to(goc) if o_bien.co_bien(goc) else (b.get("mauCau") or "")   # #245: không gửi tên con ra TTS
    if nguon == "de" and b["loai"] == "kien_thuc":
        for x in b.get("diemKiem") or []:
            if x.get("id") == ck:
                return x.get("de") or ""
        raise LoiGiong("khong_co_bai", "Bài tập này không còn ở bước đang học.", 404)
    raise LoiGiong("nguon_sai", "Không có câu này để đọc.")


def phan_san(con: dict, tin_id: str) -> str | None:
    """Lời Rob `tin_id` của buổi nói chuyện có chữ riêng của con (#244) → phần soạn sẵn trong câu đó ("" khi không có); câu soạn sẵn hẳn ⇒ None."""
    import noi_chuyen
    return noi_chuyen.phan_san(con, tin_id)


def doc_rieng(chu_gd: str, chu: str, san: str, ip: str = "") -> dict:
    """Câu có chữ con vừa nói (#244): gần như không lặp ⇒ nhớ đệm ngắn. Hết lượt / máy đọc hỏng thì lùi về phần soạn sẵn `san` ĐÃ có trong đệm
    (không gọi máy đọc lần nữa); chưa có thì ném lỗi như thường, app vẫn hiện chữ và cho con nói tiếp."""
    try:
        return doc(chu_gd, chu, ip, CACHE_TTL_HT)
    except LoiGiong:
        h = bam(chuan_chu(san))
        if san and luu_tru.doc_tam(_k_cache(h)):
            return {"hash": h, "cache": True}
        raise


def doc(chu_gd: str, chu: str, ip: str = "", ttl: int = CACHE_TTL) -> dict:
    """`chu` = câu máy chủ đã lấy từ bài (`chu_cua_bai`) → {hash, cache}. Câu đã có trong cache: không gọi AIVE, không trừ lượt."""
    _kiem_bat()
    c = cau_hinh()
    chu = chuan_chu(chu)
    if not chu:
        raise LoiGiong("thieu_chu", "Chưa có câu để đọc.")
    if len(chu) > c["toi_da_chu"]:
        raise LoiGiong("chu_qua_dai", f"Câu dài quá — tối đa {c['toi_da_chu']} ký tự.")
    h = bam(chu)
    if luu_tru.doc_tam(_k_cache(h)):
        return {"hash": h, "cache": True}
    k = _giu_luot("doc", chu_gd, ip, c)
    try:
        mp3 = _goi_tts(chu)
    except LoiDaTinhTien:
        raise
    except LoiGiong:
        _tra_luot(k)
        raise
    except Exception as e:                       # mạng/timeout — không đưa chi tiết (có thể chứa URL) ra ngoài
        _tra_luot(k)
        log.warning("AIVE TTS hỏng: %s", type(e).__name__)
        raise LoiGiong("aive_loi", "Máy đọc đang trục trặc, thử lại sau nhé.", 502) from None
    # AIVE đã trả 200 (đã tính tiền) ⇒ từ đây hỏng cũng GIỮ lượt, không thì gọi lại vô hạn mà không bị trần chặn
    if not mp3 or not _la_mp3(mp3):
        log.warning("AIVE TTS trả về không phải mp3 (%d byte)", len(mp3 or b""))
        raise LoiDaTinhTien("aive_loi", "Máy đọc đang trục trặc, thử lại sau nhé.", 502)
    if len(mp3) > TOI_DA_MP3:
        raise LoiDaTinhTien("chu_qua_dai", "Câu dài quá để đọc.")
    luu_tru.ghi_tam(_k_cache(h), base64.b64encode(mp3).decode(), ttl)
    return {"hash": h, "cache": False}


def am(h: str) -> bytes | None:
    """mp3 đã cache theo hash (None nếu không có / hash sai dạng)."""
    if not _HASH.match(h or ""):
        return None
    v = luu_tru.doc_tam(_k_cache(h))
    if not v:
        return None
    try:
        return base64.b64decode(v)
    except Exception:
        return None


# ---------------------------------------------------------------- nghe bé nói (STT)

def duoi_cua(loai_noi_dung: str) -> str | None:
    """MIME → đuôi tệp gửi AIVE. `audio/*` lạ (vd Android báo audio/mp4a-latm, audio/3gpp cho tệp .m4a) ⇒ m4a — AIVE tự nhận dạng nội dung.
    `application/octet-stream` / rỗng / loại khác ⇒ None: khi đó chỉ tin byte (`nhan_dang`)."""
    m = (loai_noi_dung or "").split(";")[0].strip().lower()
    return _DUOI.get(m) or ("m4a" if m.startswith("audio/") else None)


def nhan_dang(b: bytes) -> str | None:
    """Đuôi theo byte đầu tệp (magic bytes) — THẮNG header: app Android (expo/fetch gửi Blob từ file://) đã gửi Content-Type RỖNG,
    Android cũ còn gọi .m4a là audio/mpeg. ISO BMFF `ftyp` (m4a/mp4/3gp — cùng khung chứa) ⇒ m4a; RIFF…WAVE ⇒ wav; EBML ⇒ webm; OggS ⇒ ogg;
    ID3 / khung MPEG audio ⇒ mp3; ADTS AAC thô ⇒ m4a (như audio/aac). Không nhận ra ⇒ None."""
    b = b or b""
    if len(b) >= 12 and b[4:8] == b"ftyp":
        return "m4a"
    if len(b) >= 12 and b[:4] == b"RIFF" and b[8:12] == b"WAVE":
        return "wav"
    if b[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    if b[:4] == b"OggS":
        return "ogg"
    if b[:3] == b"ID3":
        return "mp3"
    if len(b) >= 2 and b[0] == 0xFF and (b[1] & 0xF0) == 0xF0 and (b[1] & 0x06) == 0:
        return "m4a"                            # ADTS: đồng bộ 12 bit, layer = 00
    if len(b) >= 2 and b[0] == 0xFF and (b[1] & 0xE0) == 0xE0 and (b[1] & 0x06) != 0:
        return "mp3"                            # khung MPEG audio: đồng bộ 11 bit, layer ≠ 00
    return None


def nghe(chu_gd: str, du_lieu: bytes, loai_noi_dung: str, ngon_ngu: str | None = "vi", ip: str = "") -> dict:
    """byte ghi âm → {chu}. Chữ chỉ để điền ô trả lời; chấm vẫn ở `hoc_app`."""
    _kiem_bat()
    if not du_lieu:
        raise LoiGiong("thieu_am", "Chưa nghe thấy gì — bấm micro rồi nói nhé.")
    duoi = nhan_dang(du_lieu) or duoi_cua(loai_noi_dung)
    if not duoi:
        log.warning("nghe: không nhận ra định dạng (content-type %r, %d byte, đầu %s)", (loai_noi_dung or "")[:60], len(du_lieu),
                    du_lieu[:12].hex())
        raise LoiGiong("sai_dinh_dang", "Định dạng ghi âm không hỗ trợ (cần m4a, webm, wav hoặc mp3).", 415)
    if len(du_lieu) > TOI_DA_AM:
        raise LoiGiong("am_qua_dai", "Đoạn ghi âm dài quá — nói ngắn lại nhé.", 413)
    ngon_ngu = ngon_ngu if ngon_ngu in NGON_NGU else None if _MA_NGON_NGU.match(ngon_ngu or "") else "vi"
    k = _giu_luot("nghe", chu_gd, ip, cau_hinh())
    try:
        t = _goi_stt(du_lieu, duoi, ngon_ngu)
    except LoiDaTinhTien:
        raise
    except LoiGiong:
        _tra_luot(k)
        raise
    except Exception as e:
        _tra_luot(k)
        log.warning("AIVE STT hỏng: %s", type(e).__name__)
        raise LoiGiong("aive_loi", "Máy nghe đang trục trặc, thử lại sau nhé.", 502) from None
    return {"chu": chuan_chu(t)[:TOI_DA_CHU_NGHE]}
