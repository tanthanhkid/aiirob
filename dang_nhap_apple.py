"""Sign in with Apple trong app iOS (App Store Guideline 4.8 — app có đăng nhập Google/Facebook).

App gọi ASAuthorization (expo-apple-authentication) → identity token (JWT RS256 do Apple ký) → `POST /api/m/oauth/apple`.
Máy chủ tự kiểm token bằng khoá CÔNG KHAI của Apple (JWKS https://appleid.apple.com/auth/keys): chữ ký, iss, aud = bundle id của
app, exp/iat, nonce. KHÔNG cần khoá/secret nào của AiiLab (không đổi code lấy token, không gọi API Apple có xác thực).
Nonce: app sinh chuỗi ngẫu nhiên, đưa SHA-256 (hex) của nó cho Apple, gửi chuỗi gốc lên máy chủ — máy chủ băm lại so với `nonce`
trong token, và mỗi nonce chỉ dùng MỘT lần (`du_lieu/apple_nonce/`, ghi `SET NX`) nên token lộ trong hạn 10 phút không dùng lại được.
Liên kết tài khoản đi qua `kho.dang_nhap_mxh("apple", …)` — cùng luật gộp email đã xác minh như Google/Facebook.
"""
import hashlib
import json
import os
import time

import httpx
import jwt

import kho
import luu_tru

ISS = "https://appleid.apple.com"
JWKS = "https://appleid.apple.com/auth/keys"
LECH_GIO_S = 60
NHO_KHOA_S = 3600
TAI_LAI_TOI_THIEU_S = 300      # gặp kid lạ: tải lại JWKS tối đa 1 lần / 5 phút (mỗi tiến trình) — token rác không biến máy chủ thành máy gọi Apple
GIU_NONCE_S = 600              # tệp nonce cũ (không có hạn token) giữ 10 phút
DON_NONCE_S = 300              # dọn thư mục nonce tối đa 1 lần / 5 phút
_nho: dict = {"luc": 0.0, "thu": 0.0, "khoa": [], "don": 0.0}
_gio = time.time               # test thay đồng hồ


class LoiApple(ValueError):
    pass


def aud_hop_le() -> list[str]:
    """Bundle id app AiiRob — `aud` của token. Env `APPLE_BUNDLE_IDS` (phẩy) để thêm bản thử."""
    them = [s.strip() for s in os.environ.get("APPLE_BUNDLE_IDS", "").split(",") if s.strip()]
    return ["vn.aiilab.aiirob", *them]


def _khoa_apple(kid: str) -> dict | None:
    """Khoá công khai của Apple. Nhớ 1 giờ; hết hạn nhớ hoặc gặp `kid` lạ (Apple xoay khoá) thì tải lại — nhưng tối đa 1 lần / 5 phút,
    kể cả lần tải hỏng. Trong 5 phút đó `kid` lạ ⇒ None (token bị từ chối), khoá đã nhớ vẫn dùng được."""
    tim = lambda: next((k for k in _nho["khoa"] if k.get("kid") == kid), None)  # noqa: E731
    bay = _gio()
    if bay - _nho["luc"] < NHO_KHOA_S and tim():
        return tim()
    if bay - _nho["thu"] < TAI_LAI_TOI_THIEU_S:
        return tim()
    _nho["thu"] = bay
    try:
        r = httpx.get(JWKS, timeout=10)
        r.raise_for_status()
        khoa = r.json().get("keys") or []
    except (httpx.HTTPError, ValueError):
        if tim():
            return tim()                       # Apple trục trặc: dùng tạm khoá đã nhớ
        raise LoiApple("Chưa lấy được khoá của Apple — thử lại sau ít phút")
    _nho.update(luc=bay, khoa=khoa)
    return tim()


def _sha256hex(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def kiem_token(token: str, nonce_goc: str, lay_khoa=None, aud: list[str] | None = None, bay_gio: float | None = None) -> dict:
    """Kiểm identity token → {sub, email (None nếu không có/chưa xác minh), rieng_tu}. `lay_khoa`/`bay_gio` chỉ để test.
    Ném LoiApple với câu nói rõ khi token không dùng được."""
    try:
        dau = jwt.get_unverified_header(token)
    except jwt.PyJWTError:
        raise LoiApple("Token Apple không đúng dạng")
    if dau.get("alg") != "RS256" or not dau.get("kid"):
        raise LoiApple("Token Apple sai thuật toán ký")
    jwk = (lay_khoa or _khoa_apple)(dau["kid"])
    if not jwk:
        raise LoiApple("Token Apple ký bằng khoá không có trong danh sách của Apple")
    try:
        khoa = jwt.PyJWK(jwk, "RS256").key
        tai = jwt.decode(token, khoa, algorithms=["RS256"], audience=aud or aud_hop_le(), issuer=ISS, leeway=LECH_GIO_S,
                         options={"require": ["iss", "aud", "exp", "iat", "sub"], "verify_iat": False, "verify_exp": False})
    except jwt.InvalidSignatureError:
        raise LoiApple("Chữ ký token Apple không đúng")
    except jwt.InvalidIssuerError:
        raise LoiApple("Token không phải do Apple cấp")
    except jwt.InvalidAudienceError:
        raise LoiApple("Token Apple cấp cho ứng dụng khác")
    except jwt.PyJWTError:
        raise LoiApple("Token Apple không đọc được")
    # Tự kiểm giờ (để test truyền `bay_gio`; PyJWT luôn dùng đồng hồ máy).
    bay = int(bay_gio if bay_gio is not None else time.time())
    if not isinstance(tai.get("exp"), (int, float)) or tai["exp"] + LECH_GIO_S < bay:
        raise LoiApple("Token Apple đã hết hạn — đăng nhập lại")
    if isinstance(tai.get("iat"), (int, float)) and tai["iat"] - LECH_GIO_S > bay:
        raise LoiApple("Token Apple có giờ cấp ở tương lai")
    if not nonce_goc or not isinstance(tai.get("nonce"), str) or tai["nonce"] != _sha256hex(nonce_goc):
        raise LoiApple("Token Apple không khớp phiên đăng nhập này")
    co = lambda v: v is True or v == "true"  # noqa: E731
    email = str(tai.get("email") or "").strip().lower() or None
    return {"sub": str(tai["sub"]), "email": email if email and co(tai.get("email_verified")) else None,
            "rieng_tu": co(tai.get("is_private_email")), "het": int(tai["exp"]) + LECH_GIO_S}


def _thu_muc_nonce():
    return kho.DU_LIEU / "apple_nonce"


def _dung_nonce(nonce_goc: str, het: int):
    """Ghi nonce một lần, kèm `het` = lúc token hết nhận (exp + lệch giờ): tới lúc đó mới được dọn — dọn sớm hơn là mở khe dùng lại token."""
    _don_nonce()
    p = _thu_muc_nonce() / f"{_sha256hex(nonce_goc)}.json"
    if not luu_tru.ghi_neu_chua(p, kho.DU_LIEU, json.dumps({"luc": kho.bay_gio(), "het": het})):
        raise LoiApple("Phiên đăng nhập Apple này đã dùng rồi — bấm đăng nhập lại")


def _don_nonce(bat_buoc: bool = False) -> int:
    """Xoá tệp nonce mà token của nó đã hết hạn (`het` đã qua); tệp cũ không có `het` thì giữ `GIU_NONCE_S` kể từ `luc`.
    Chạy tối đa 1 lần / 5 phút mỗi tiến trình (gọi kèm lượt đăng nhập Apple). → số tệp đã xoá."""
    bay = _gio()
    if not bat_buoc and bay - _nho["don"] < DON_NONCE_S:
        return 0
    _nho["don"] = bay
    n = 0
    for p, noi in kho._doc_het(_thu_muc_nonce()):
        try:
            d = json.loads(noi or "{}")
            het = d.get("het")
            if het is None:
                het = time.mktime(time.strptime(d["luc"], "%Y-%m-%d %H:%M:%S")) + GIU_NONCE_S   # `kho.bay_gio` = giờ máy
        except Exception:
            het = 0                                    # hỏng / không đọc được ⇒ dọn
        if bay > het:
            n += bool(kho._xoa(p))
    return n


def dang_nhap(token: str, nonce_goc: str, ten: str, **tc) -> tuple[dict, bool]:
    """→ (tài khoản, mới tạo). `ten`: Apple chỉ đưa họ tên cho app ở LẦN ĐẦU (không nằm trong token) — app gửi kèm.
    Không có email đã xác minh (bố mẹ không chia sẻ) vẫn vào được: tài khoản khoá «ap.<sub>»."""
    t = kiem_token(token, nonce_goc, **tc)
    _dung_nonce(nonce_goc, t["het"])
    da_lien_ket = kho._co(kho._p_lien_ket("apple", t["sub"]))
    truoc = kho.doc_tk(t["email"]) if t["email"] else None
    ten = (ten or "").strip()[:40] or ("Phụ huynh" if t["rieng_tu"] or not t["email"] else "")
    tk = kho.dang_nhap_mxh("apple", t["sub"], t["email"], ten)
    # mới = chưa liên kết và không gộp vào tài khoản có sẵn (so theo ID, không theo `tao_luc` — chỉ chính xác tới giây)
    return tk, not da_lien_ket and (not truoc or truoc.get("hv") != tk.get("hv"))
