"""Nối AiiRob → AiiGrow (app thưởng của Ba Mẹ): «Con học xong một bài» ⇒ webhook sang AiiGrow, bên đó tự cộng điểm thưởng.

Hợp đồng (phía AiiGrow: `aiigrow/server/lib/aiirob.ts`, `docs/API.md` mục «Webhook AiiRob»):
  POST AIIGROW_WEBHOOK_URL (mặc định https://aiigrow.aiilab.vn/api/aiirob)
  X-AiiRob-Timestamp: <giây Unix>
  X-AiiRob-Signature: sha256=<hex HMAC-SHA256(AIIROB_WEBHOOK_SECRET, "<timestamp>.<thân JSON nguyên văn>")>
  Thân: {suKien: "bai_dat", giaDinh, con, maBai, tenBai, diemSo 0–100}
AiiGrow tự xét ngưỡng đạt và chỉ cộng MỘT lần mỗi `maBai` (gửi trùng không cộng đôi), nên bên này cứ báo mỗi lần xong buổi/phần.

Liên kết theo học viên: Ba Mẹ dán mã «<family_id>.<child_id>» (hồ sơ Con trong app AiiGrow, mục «Liên kết AiiRob») vào hồ sơ con
trong app AiiRob (`/api/m/con/:id/aiigrow`). Mã lưu ngay trong bản ghi hồ sơ người học (`hoc_vien/<hv>.json`, trường `aiigrow`)
qua `kho` ⇒ ghi đi qua lưới cách ly gia đình như mọi lần ghi hồ sơ.

Không bao giờ làm hỏng luồng học: thiếu khoá / chưa liên kết ⇒ không gửi; lỗi mạng, hết giờ, AiiGrow trả lỗi ⇒ ghi một dòng log
rồi bỏ qua (`gui_bai_dat` không ném ngoại lệ). Timeout ngắn (AIIGROW_WEBHOOK_TIMEOUT, mặc định 3 giây). Log không chứa khoá/chữ ký.
"""
import hashlib
import hmac
import json
import os
import re
import time

import httpx

import kho

URL_MAC_DINH = "https://aiigrow.aiilab.vn/api/aiirob"
TIMEOUT_MAC_DINH = 3.0
TRUONG = "aiigrow"
MAU_MA = re.compile(r"^([A-Za-z0-9_-]{1,40})\.([A-Za-z0-9_-]{1,40})$")


# ---------------------------------------------------------------- mã liên kết

def chuan_ma(ma) -> str:
    """Bỏ khoảng trắng (dán từ tin nhắn hay kèm xuống dòng / cách) — phần còn lại giữ nguyên chữ hoa/thường."""
    return re.sub(r"\s+", "", ma) if isinstance(ma, str) else ""


def tach_ma(ma) -> tuple[str, str] | None:
    """«<family_id>.<child_id>» → (family_id, child_id), hoặc None khi sai dạng."""
    m = MAU_MA.match(chuan_ma(ma))
    return (m.group(1), m.group(2)) if m else None


def lien_ket(hv: str) -> str | None:
    """Mã AiiGrow đã lưu của học viên, hoặc None."""
    ma = ((kho.doc_hv(hv) or {}).get(TRUONG) or "") if hv else ""
    return ma if tach_ma(ma) else None


def dat_lien_ket(hv: str, ma) -> str | None:
    """Lưu (hoặc bỏ, khi `ma` rỗng) mã liên kết → mã đã lưu / None. Sai dạng ⇒ ValueError (câu tiếng Việt cho Ba Mẹ).
    Gọi sau cửa `kho.con_cua(hv, ghi=True)`; lưới `kho._cong` vẫn chặn ghi hồ sơ nhà khác."""
    d = kho.doc_hv(hv)
    if not d:
        raise kho.KhongThay()
    ma = chuan_ma(ma)
    if ma and not tach_ma(ma):
        raise ValueError("Mã liên kết AiiGrow có dạng <mã gia đình>.<mã con> — chép đúng từ hồ sơ Con trong app AiiGrow nhé.")
    if ma:
        d[TRUONG] = ma
    else:
        d.pop(TRUONG, None)
    d["sua_luc"] = kho.bay_gio()
    kho._ghi_json(kho._p_hv(hv), d)
    return ma or None


# ---------------------------------------------------------------- ký + gửi

def ky(bimat: str, ts: str, than: str) -> str:
    """Chữ ký đúng hợp đồng: "sha256=" + hex HMAC-SHA256(khoá, "<ts>.<thân>") — thân là ĐÚNG chuỗi gửi đi."""
    return "sha256=" + hmac.new(bimat.encode("utf-8"), f"{ts}.{than}".encode("utf-8"), hashlib.sha256).hexdigest()


def than_bai_dat(ma_lk: str, ma_bai: str, ten_bai: str, diem_so) -> str:
    """Thân JSON (một chuỗi cố định để ký và gửi cùng một byte)."""
    gd, con = tach_ma(ma_lk) or ("", "")
    try:
        diem = max(0, min(100, int(round(float(diem_so)))))
    except (TypeError, ValueError):
        diem = 0
    return json.dumps({"suKien": "bai_dat", "giaDinh": gd, "con": con, "maBai": str(ma_bai)[:80],
                       "tenBai": str(ten_bai or ma_bai)[:120], "diemSo": diem}, separators=(",", ":"))


def _log(**k):
    print(json.dumps({"su_kien": "aiigrow_webhook", **k}, ensure_ascii=False), flush=True)


def _timeout() -> float:
    try:
        return max(0.5, min(10.0, float(os.environ.get("AIIGROW_WEBHOOK_TIMEOUT") or TIMEOUT_MAC_DINH)))
    except ValueError:
        return TIMEOUT_MAC_DINH


def gui_bai_dat(hv: str, ma_bai: str, ten_bai: str, diem_so, bay_gio: float | None = None) -> bool:
    """Báo AiiGrow «Con học xong một bài» → True khi AiiGrow nhận (2xx). KHÔNG BAO GIỜ ném ngoại lệ."""
    try:
        bimat = (os.environ.get("AIIROB_WEBHOOK_SECRET") or "").strip()
        if not bimat:
            return False
        ma = lien_ket(hv)
        if not ma:
            return False
        than = than_bai_dat(ma, ma_bai, ten_bai, diem_so)
        ts = str(int(bay_gio if bay_gio is not None else time.time()))
        url = (os.environ.get("AIIGROW_WEBHOOK_URL") or "").strip() or URL_MAC_DINH
        r = httpx.post(url, content=than.encode("utf-8"), timeout=_timeout(),
                       headers={"content-type": "application/json", "x-aiirob-timestamp": ts, "x-aiirob-signature": ky(bimat, ts, than)})
        ok = 200 <= r.status_code < 300
        _log(hv=hv, ma_bai=str(ma_bai)[:80], http=r.status_code, ok=ok)
        return ok
    except Exception as e:                       # mạng, hết giờ, DNS, kho lỗi… — luồng học đi tiếp
        _log(hv=hv, ma_bai=str(ma_bai)[:80], loi=type(e).__name__)
        return False


def bao_bai_dat(hv: str, sp: dict, duoi: str, ten: str, diem_so) -> bool:
    """Tiện cho các điểm gọi (hoc_app, mcp_hoc): maBai = "<mã khoá>:<duoi>", tenBai = "<tên khoá> · <ten>"."""
    try:
        ma_sp = (sp or {}).get("ma") or ""
        ten_sp = (sp or {}).get("ten") or ma_sp
        return gui_bai_dat(hv, f"{ma_sp}:{duoi}", f"{ten_sp} · {ten}" if ten else ten_sp, diem_so)
    except Exception:
        return False
