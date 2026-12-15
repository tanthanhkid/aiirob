"""Giọng nói AIVE trong trang học của app (Thanh 15/12/2026, issue #228) — đọc to (TTS `T1`) và nghe bé nói (STT `S1`).

NGOẠI LỆ THỨ BA của luật «máy chủ không tốn token AI» (sau `ai_danh_gia.py`, `gia_su.py`): CHỈ giọng, KHÔNG dùng LLM `L1` của AIVE.
Chấm điểm không đi qua đây — chữ STT chỉ điền vào ô trả lời, bé vẫn bấm «Trả lời» và `hoc_app` chấm khớp chuỗi như cũ.

Env (đặt trên Vercel, KHÔNG ghi vào repo, không tự tạo khoá):
  AIVE_API_KEY            khoá AIVE. Thiếu ⇒ TẮT.
  GIONG_NOI_BAT           phải là 1/true/bat mới bật (mặc định TẮT dù có khoá — chi phí do Thanh quyết).
  AIVE_BASE_URL           mặc định https://aive.s2speech.com/v1
  GIONG_NOI_TOI_DA_CHU    ký tự tối đa một câu đọc (300)
  GIONG_NOI_DOC_NGAY      lượt SINH giọng mới / gia đình / ngày (200) — đọc lại câu đã cache không tính
  GIONG_NOI_NGHE_NGAY     lượt nghe (STT) / gia đình / ngày (100)

Cache TTS: `luu_tru.ghi_tam("giong-doc:<sha256>")` (Redis Upstash trên Vercel, tệp khi chạy máy), base64 mp3, hạn 30 ngày.
Khoá theo sha256(model + câu đã chuẩn hoá) ⇒ câu mẫu giống nhau giữa các bé chỉ sinh MỘT lần. Không log header / khoá.
"""
import base64
import datetime as dt
import hashlib
import logging
import os
import re

import httpx

import kho
import luu_tru

GOC_MAC_DINH = "https://aive.s2speech.com/v1"
MODEL_TTS, MODEL_STT = "T1", "S1"
VN = dt.timezone(dt.timedelta(hours=7))
CACHE_TTL = 30 * 86400
DEM_TTL = 2 * 86400
TOI_DA_AM = 2 * 1024 * 1024          # byte ghi âm tối đa (≈ 1–2 phút m4a) — dưới trần 4,5 MB thân request của Vercel
TOI_DA_MP3 = 700 * 1024              # mp3 trả về lớn hơn ⇒ không cache (giữ giá trị Redis < 1 MB)
TOI_DA_CHU_NGHE = 500
NGON_NGU = {"vi", "en"}
_HASH = re.compile(r"^[0-9a-f]{64}$")
_DUOI = {"audio/mp4": "m4a", "audio/m4a": "m4a", "audio/x-m4a": "m4a", "audio/aac": "m4a", "audio/webm": "webm",
         "audio/ogg": "ogg", "audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav", "audio/mpeg": "mp3",
         "audio/mp3": "mp3", "application/octet-stream": "m4a"}
log = logging.getLogger("giong_noi")


class LoiGiong(Exception):
    def __init__(self, ma: str, msg: str, http: int = 400):
        super().__init__(msg)
        self.ma, self.thong_diep, self.http = ma, msg, http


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
            "doc_ngay": _so("GIONG_NOI_DOC_NGAY", 200), "nghe_ngay": _so("GIONG_NOI_NGHE_NGAY", 100)}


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


def _giu_luot(loai: str, chu: str, tran: int) -> str:
    k = _k_luot(loai, chu)
    if luu_tru.dem(k, DEM_TTL) > tran:
        luu_tru.giam(k)
        raise LoiGiong("het_luot", "Hôm nay con đã dùng hết lượt giọng nói. Mai dùng tiếp nhé.", 429)
    return k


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


def _goi_stt(am: bytes, duoi: str, ngon_ngu: str) -> str:
    r = httpx.post(cau_hinh()["goc"] + "/audio/transcriptions", headers=_dau(), timeout=30,
                   data={"model": MODEL_STT, "language": ngon_ngu}, files={"file": (f"q.{duoi}", am, f"audio/{duoi}")})
    if r.status_code != 200:
        log.warning("AIVE STT lỗi HTTP %s", r.status_code)
        raise LoiGiong("aive_loi", "Máy nghe đang trục trặc, thử lại sau nhé.", 502)
    t = r.json().get("text")
    return t if isinstance(t, str) else ""


# ---------------------------------------------------------------- đọc to (TTS)

def chuan_chu(chu: str) -> str:
    return re.sub(r"\s+", " ", chu or "").strip()


def bam(chu: str) -> str:
    return hashlib.sha256(f"{MODEL_TTS}|{chu}".encode()).hexdigest()


def _k_cache(h: str) -> str:
    return "giong-doc:" + h


def _la_mp3(b: bytes) -> bool:
    return b[:3] == b"ID3" or (len(b) > 1 and b[0] == 0xFF and (b[1] & 0xE0) == 0xE0)


def doc(chu_gd: str, chu: str) -> dict:
    """→ {hash, cache}. Câu đã có trong cache: không gọi AIVE, không trừ lượt."""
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
    k = _giu_luot("doc", chu_gd, c["doc_ngay"])
    try:
        mp3 = _goi_tts(chu)
        if not mp3 or not _la_mp3(mp3):
            log.warning("AIVE TTS trả về không phải mp3 (%d byte)", len(mp3 or b""))
            raise LoiGiong("aive_loi", "Máy đọc đang trục trặc, thử lại sau nhé.", 502)
        if len(mp3) > TOI_DA_MP3:
            raise LoiGiong("chu_qua_dai", "Câu dài quá để đọc.")
    except LoiGiong:
        luu_tru.giam(k)
        raise
    except Exception as e:                       # mạng/timeout — không đưa chi tiết (có thể chứa URL) ra ngoài
        luu_tru.giam(k)
        log.warning("AIVE TTS hỏng: %s", type(e).__name__)
        raise LoiGiong("aive_loi", "Máy đọc đang trục trặc, thử lại sau nhé.", 502) from None
    luu_tru.ghi_tam(_k_cache(h), base64.b64encode(mp3).decode(), CACHE_TTL)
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
    return _DUOI.get((loai_noi_dung or "").split(";")[0].strip().lower())


def nghe(chu_gd: str, du_lieu: bytes, loai_noi_dung: str, ngon_ngu: str = "vi") -> dict:
    """byte ghi âm → {chu}. Chữ chỉ để điền ô trả lời; chấm vẫn ở `hoc_app`."""
    _kiem_bat()
    duoi = duoi_cua(loai_noi_dung)
    if not duoi:
        raise LoiGiong("sai_dinh_dang", "Định dạng ghi âm không hỗ trợ (cần m4a, webm, wav hoặc mp3).", 415)
    if not du_lieu:
        raise LoiGiong("thieu_am", "Chưa nghe thấy gì — bấm micro rồi nói nhé.")
    if len(du_lieu) > TOI_DA_AM:
        raise LoiGiong("am_qua_dai", "Đoạn ghi âm dài quá — nói ngắn lại nhé.", 413)
    ngon_ngu = ngon_ngu if ngon_ngu in NGON_NGU else "vi"
    k = _giu_luot("nghe", chu_gd, cau_hinh()["nghe_ngay"])
    try:
        t = _goi_stt(du_lieu, duoi, ngon_ngu)
    except LoiGiong:
        luu_tru.giam(k)
        raise
    except Exception as e:
        luu_tru.giam(k)
        log.warning("AIVE STT hỏng: %s", type(e).__name__)
        raise LoiGiong("aive_loi", "Máy nghe đang trục trặc, thử lại sau nhé.", 502) from None
    return {"chu": chuan_chu(t)[:TOI_DA_CHU_NGHE]}
