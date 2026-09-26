"""Máy chủ OAuth 2.1 tự làm cho plugin ChatGPT, theo MCP authorization spec.

Vì sao tự làm thay vì Auth0: bước đăng nhập phải CHỌN SẢN PHẨM, mà trang đó là của mình
thì chèn gì cũng được. Đổi lại phải tự giữ đúng từng luật dưới đây — mỗi luật là một chỗ
ChatGPT từ chối kết nối mà không giải thích nhiều.

KHÔNG TRẠNG THÁI: client_id (DCR), phiên chọn bài, mã uỷ quyền, access/refresh token đều là
JWT ký HMAC bằng `BI_MAT`, mỗi loại một `typ` riêng để không đem loại này dùng thay loại
kia. Chỗ cần lưu chỉ là "mã uỷ quyền này đổi chưa" và bộ đếm dò mã → `luu_tru`.

Danh tính = MÃ MỜI do admin cấp (`kho.hv_tu_ma`). Token mang tên học viên và dấu băm của mã;
mỗi lần gọi tool, server kiểm lại mã còn hiệu lực — thu hồi ở /admin là có tác dụng trong
vòng `NHO_MA` giây, không phải đợi token hết hạn.
"""
import base64
import hashlib
import hmac
import os
import secrets
import time
import urllib.parse

import httpx
import jwt
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

import kho
import luu_tru
import trang_oauth as trang

PHAM_VI = "hoc"
SONG_MA = 300               # mã uỷ quyền: 5 phút
SONG_CHON = 900             # từ lúc nhập mã tới lúc chọn bài
SONG_ACCESS = 3600
SONG_REFRESH = 90 * 86400
SONG_CLIENT = 10 * 365 * 86400   # client DCR phải sống suốt đời kết nối, không thì ChatGPT báo invalid_client
SAI_TOI_DA, KHOA_GIAY = 5, 15 * 60
NHO_MA = 60                 # giây giữ kết quả "mã còn hiệu lực" trong RAM


# ---------------------------------------------------------------- cấu hình

def goc() -> str:
    return os.environ["BASE_URL"].rstrip("/")


def issuer() -> str:
    return goc()


def resource() -> str:
    return goc() + "/mcp"


def bi_mat() -> str:
    s = os.environ.get("BI_MAT", "")
    if len(s) < 32:
        raise RuntimeError("BI_MAT phải dài ít nhất 32 ký tự")
    return s


def cung_resource(r: str | None) -> bool:
    return (r or "").rstrip("/") == resource().rstrip("/")


def dau_ma(ma: str) -> str:
    """Dấu HMAC của mã mời — để token nhận ra mã mà không mang chính mã (mã không hết hạn,
    token lộ thì chỉ lộ một giờ, còn lộ mã là lộ vĩnh viễn)."""
    return hmac.new(bi_mat().encode(), kho.chuan_ma(ma).encode(), hashlib.sha256).hexdigest()[:24]


_MA_RAM: dict[str, tuple[float, bool]] = {}


def ma_con_hieu_luc(dau: str, hv: str) -> bool:
    hit = _MA_RAM.get(dau)
    if hit and hit[0] > time.time():
        return hit[1]
    ok = any(d.get("trang_thai") == "hoat_dong" and d.get("hoc_vien") == hv and dau_ma(d["ma"]) == dau
             for d in kho.ds_ma_moi())
    _MA_RAM[dau] = (time.time() + NHO_MA, ok)
    return ok


# ---------------------------------------------------------------- JWT

def ky(noi_dung: dict, typ: str, song: int, aud: str | None = None) -> str:
    bay = int(time.time())
    d = {**noi_dung, "typ": typ, "iss": issuer(), "iat": bay, "exp": bay + song,
         "jti": secrets.token_urlsafe(9)}
    if aud:
        d["aud"] = aud
    return jwt.encode(d, bi_mat(), algorithm="HS256")


def doc(token: str, typ: str, aud: str | None = None) -> dict | None:
    try:
        d = jwt.decode(token, bi_mat(), algorithms=["HS256"], issuer=issuer(), audience=aud,
                       options={"require": ["exp", "iat", "iss", "typ"], "verify_aud": aud is not None})
    except jwt.PyJWTError:
        return None
    return d if d.get("typ") == typ else None


def bam(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:24]


# ---------------------------------------------------------------- client: DCR + CIMD

def redirect_duoc_phep(uri: str) -> bool:
    """Chỉ trả mã về ChatGPT (và localhost khi bật `CHO_LOCALHOST=1` cho MCP Inspector).
    Mở rộng hơn là ai cũng đăng ký được một app, dụ học viên đăng nhập rồi hốt token."""
    p = urllib.parse.urlsplit(uri or "")
    if p.scheme == "https" and p.hostname == "chatgpt.com":
        return True
    if os.environ.get("CHO_LOCALHOST") == "1" and p.scheme == "http" and p.hostname in ("localhost", "127.0.0.1"):
        return True
    return False


_CIMD: dict[str, tuple[float, dict]] = {}
CIMD_HOST = ("chatgpt.com",)


async def _tai_cimd(url: str) -> dict | None:
    """Client ID Metadata Document: client_id là chính URL của tài liệu. Chỉ tải từ host
    trong danh sách — tải URL tuỳ ý do client đưa vào là SSRF."""
    p = urllib.parse.urlsplit(url)
    if p.scheme != "https" or p.hostname not in CIMD_HOST:
        return None
    hit = _CIMD.get(url)
    if hit and hit[0] > time.time():
        return hit[1]
    try:
        async with httpx.AsyncClient(timeout=3, follow_redirects=False) as c:
            r = await c.get(url, headers={"Accept": "application/json"})
        d = r.json() if r.status_code == 200 else None
    except Exception:
        d = None
    if not isinstance(d, dict) or d.get("client_id") != url:
        return None
    _CIMD[url] = (time.time() + 600, d)
    return d


async def doc_client(client_id: str) -> dict | None:
    """→ {redirect_uris, ten} hoặc None nếu client_id không phải của mình / CIMD hỏng."""
    if (client_id or "").startswith("https://"):
        d = await _tai_cimd(client_id)
        return {"redirect_uris": list(d.get("redirect_uris") or []),
                "ten": d.get("client_name") or "ChatGPT"} if d else None
    d = doc(client_id or "", "client")
    return {"redirect_uris": d["ru"], "ten": d.get("ten") or "client"} if d else None


async def dang_ky(req: Request) -> Response:
    """POST /register — RFC 7591. client_id là JWT mang sẵn redirect_uris, nên khỏi lưu."""
    try:
        m = await req.json()
    except Exception:
        return JSONResponse({"error": "invalid_client_metadata"}, 400)
    ru = m.get("redirect_uris") or []
    if not ru or not all(isinstance(u, str) and redirect_duoc_phep(u) for u in ru):
        return JSONResponse({"error": "invalid_redirect_uri",
                             "error_description": "redirect_uri không được phép"}, 400)
    if (m.get("token_endpoint_auth_method") or "none") != "none":
        return JSONResponse({"error": "invalid_client_metadata",
                             "error_description": "chỉ hỗ trợ token_endpoint_auth_method=none (public client + PKCE)"}, 400)
    ten = str(m.get("client_name") or "")[:80]
    cid = ky({"ru": ru, "ten": ten}, "client", SONG_CLIENT)
    return JSONResponse({"client_id": cid, "client_id_issued_at": int(time.time()), "client_name": ten,
                         "redirect_uris": ru, "token_endpoint_auth_method": "none",
                         "grant_types": ["authorization_code", "refresh_token"],
                         "response_types": ["code"]}, 201)


# ---------------------------------------------------------------- metadata

def metadata_as(_req: Request) -> Response:
    g = goc()
    return JSONResponse({
        "issuer": issuer(),
        "authorization_endpoint": f"{g}/authorize",
        "token_endpoint": f"{g}/token",
        "registration_endpoint": f"{g}/register",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "code_challenge_methods_supported": ["S256"],
        # ChatGPT chọn phương thức trong GIAO của danh sách này với danh sách trong CIMD của
        # nó; chỉ khai "none" thì nó dùng none dù CIMD của nó thích private_key_jwt hơn.
        "token_endpoint_auth_methods_supported": ["none"],
        "client_id_metadata_document_supported": True,
        # Khai true thì BẮT BUỘC trả `iss` ở MỌI phản hồi /authorize, kể cả phản hồi lỗi —
        # thiếu một chỗ là ChatGPT từ chối. Đổi lại được redirect URI cố định.
        "authorization_response_iss_parameter_supported": True,
        "scopes_supported": [PHAM_VI],
    })


def metadata_resource(_req: Request) -> Response:
    return JSONResponse({"resource": resource(), "authorization_servers": [issuer()],
                         "scopes_supported": [PHAM_VI], "bearer_methods_supported": ["header"],
                         "resource_name": os.environ.get("TEN_TRO_LY", "Luyện nói dulich")})


def thach_thuc(loi: str | None = None, mo_ta: str | None = None) -> str:
    """Giá trị header WWW-Authenticate. `mo_ta` phải là ASCII: header HTTP mã hoá latin-1,
    chữ tiếng Việt có dấu làm Starlette nổ UnicodeEncodeError ngay lúc trả 401."""
    s = f'Bearer resource_metadata="{goc()}/.well-known/oauth-protected-resource", scope="{PHAM_VI}"'
    if loi:
        s += f', error="{loi}", error_description="{mo_ta or loi}"'
    return s


# ---------------------------------------------------------------- /authorize

class LoiTruocRedirect(Exception):
    """Lỗi xảy ra khi CHƯA tin được redirect_uri: phải hiện trang lỗi, không được redirect —
    redirect về một URI chưa kiểm là biến máy chủ thành bàn đạp chuyển hướng."""


async def _kiem_yeu_cau(q) -> dict:
    client = await doc_client(q.get("client_id", ""))
    if not client:
        raise LoiTruocRedirect("client_id không hợp lệ")
    ru = q.get("redirect_uri", "")
    if ru not in client["redirect_uris"] or not redirect_duoc_phep(ru):
        raise LoiTruocRedirect("redirect_uri không khớp client")
    return {"client_id": q.get("client_id"), "redirect_uri": ru, "state": q.get("state", ""),
            "code_challenge": q.get("code_challenge", ""), "method": q.get("code_challenge_method", ""),
            "response_type": q.get("response_type", ""), "resource": q.get("resource") or resource(),
            "scope": q.get("scope") or PHAM_VI, "ten_client": client["ten"]}


def _ve(ru: str, tham: dict) -> Response:
    noi = "&" if "?" in ru else "?"
    return RedirectResponse(ru + noi + urllib.parse.urlencode(tham), 302)


def _loi_redirect(y: dict, loi: str, mo_ta: str) -> Response:
    tham = {"error": loi, "error_description": mo_ta, "iss": issuer()}
    if y.get("state"):
        tham["state"] = y["state"]
    return _ve(y["redirect_uri"], tham)


def _loi_giao_thuc(y: dict) -> tuple[str, str] | None:
    if y["response_type"] != "code":
        return "unsupported_response_type", "chỉ hỗ trợ response_type=code"
    if y["method"] != "S256" or not y["code_challenge"]:
        return "invalid_request", "bắt buộc PKCE S256"
    if not cung_resource(y["resource"]):
        return "invalid_target", "resource không phải máy chủ này"
    return None


def ds_bai_cho(hv: str) -> list[dict]:
    """Bài đã xuất bản mà học viên này được học — cùng luật với màn chọn bài trên web."""
    return [{"ma": d["ma"], "ten": d.get("ten") or d["ma"], "so_nut": d.get("so_nut", 0)}
            for d in kho.ds_san_pham(chi_xuat_ban=True) if kho.co_quyen(hv, d["ma"])[0]]


def ip_cua(req: Request) -> str:
    return (req.headers.get("x-forwarded-for") or (req.client.host if req.client else "")).split(",")[0].strip()


def bi_khoa(ip: str) -> bool:
    return luu_tru.doc_so(f"sai_ma:ip:{bam(ip)}") >= SAI_TOI_DA


def ghi_sai(ip: str):
    luu_tru.dem(f"sai_ma:ip:{bam(ip)}", KHOA_GIAY)


async def uy_quyen(req: Request) -> Response:
    q = req.query_params if req.method == "GET" else await req.form()
    try:
        y = await _kiem_yeu_cau(q)
    except LoiTruocRedirect as e:
        return HTMLResponse(trang.loi(str(e)), 400)
    if loi := _loi_giao_thuc(y):
        return _loi_redirect(y, *loi)
    if req.method == "GET":
        return HTMLResponse(trang.nhap_ma(y))

    ip = ip_cua(req)
    if q.get("buoc") == "chon":
        # Bước 2: đã qua mã, giờ chọn bài. `phien` là JWT ký ở bước 1 nên không giả được.
        ph = doc(str(q.get("phien", "")), "chon")
        if not ph or ph["cid"] != bam(y["client_id"]):
            return HTMLResponse(trang.nhap_ma(y, loi="Phiên đăng nhập đã hết hạn. Nhập lại mã nhé."), 400)
        ds = ds_bai_cho(ph["hv"])
        ma_sp = str(q.get("san_pham", ""))
        if ma_sp not in {d["ma"] for d in ds}:
            return HTMLResponse(trang.chon_bai(y, ph["hv"], ds, str(q.get("phien")), loi="Chọn một bài trong danh sách."), 400)
        code = ky({"hv": ph["hv"], "mm": ph["mm"], "sp": ma_sp, "cid": bam(y["client_id"]),
                   "ru": y["redirect_uri"], "cc": y["code_challenge"], "res": y["resource"],
                   "scope": PHAM_VI}, "code", SONG_MA)
        tham = {"code": code, "iss": issuer()}
        if y["state"]:
            tham["state"] = y["state"]
        return _ve(y["redirect_uri"], tham)

    # Bước 1: nhập mã mời
    if bi_khoa(ip):
        return HTMLResponse(trang.nhap_ma(y, loi="Nhập sai nhiều lần. Chờ 15 phút rồi thử lại."), 429)
    ma = str(q.get("ma", ""))
    hv, ly_do = kho.hv_tu_ma(ma)
    if not hv:
        ghi_sai(ip)
        return HTMLResponse(trang.nhap_ma(y, loi=ly_do), 400)
    ds = ds_bai_cho(hv)
    phien = ky({"hv": hv, "mm": dau_ma(ma), "cid": bam(y["client_id"])}, "chon", SONG_CHON)
    return HTMLResponse(trang.chon_bai(y, hv, ds, phien))


# ---------------------------------------------------------------- /token

def _loi_token(loi: str, mo_ta: str, ma=400) -> Response:
    return JSONResponse({"error": loi, "error_description": mo_ta}, ma,
                        headers={"Cache-Control": "no-store"})


def _cap(m: dict) -> Response:
    ton = {k: m[k] for k in ("hv", "mm", "sp", "cid")} | {"scope": PHAM_VI}
    return JSONResponse({"access_token": ky(ton, "access", SONG_ACCESS, aud=resource()),
                         "token_type": "Bearer", "expires_in": SONG_ACCESS, "scope": PHAM_VI,
                         "refresh_token": ky(ton, "refresh", SONG_REFRESH)},
                        headers={"Cache-Control": "no-store", "Pragma": "no-cache"})


async def doi_token(req: Request) -> Response:
    f = await req.form()
    kieu, cid = f.get("grant_type"), f.get("client_id", "")
    if not cid and req.headers.get("authorization", "").lower().startswith("basic "):
        try:   # vài client gửi client_id qua Basic dù đã khai "none"
            cid = urllib.parse.unquote(base64.b64decode(req.headers["authorization"][6:]).decode().split(":")[0])
        except Exception:
            cid = ""
    if not await doc_client(cid):
        return _loi_token("invalid_client", "client_id không hợp lệ", 401)

    if kieu == "authorization_code":
        m = doc(f.get("code", ""), "code")
        if not m or m["cid"] != bam(cid) or m["ru"] != f.get("redirect_uri"):
            return _loi_token("invalid_grant", "mã không hợp lệ hoặc hết hạn")
        ver = f.get("code_verifier", "")
        tinh = base64.urlsafe_b64encode(hashlib.sha256(ver.encode()).digest()).rstrip(b"=").decode()
        if not ver or not hmac.compare_digest(tinh, m["cc"]):
            return _loi_token("invalid_grant", "PKCE không khớp")
        if f.get("resource") and not cung_resource(f.get("resource")):
            return _loi_token("invalid_target", "resource không phải máy chủ này")
        if not luu_tru.dat_neu_chua(f"ma_da_dung:{m['jti']}", SONG_MA + 60):
            return _loi_token("invalid_grant", "mã đã được dùng")
        return _cap(m)

    if kieu == "refresh_token":
        r = doc(f.get("refresh_token", ""), "refresh")
        if not r or r["cid"] != bam(cid):
            return _loi_token("invalid_grant", "refresh token không hợp lệ")
        if not ma_con_hieu_luc(r["mm"], r["hv"]):
            return _loi_token("invalid_grant", "mã học viên đã bị thu hồi")
        return _cap(r)

    return _loi_token("unsupported_grant_type", "chỉ hỗ trợ authorization_code và refresh_token")


def xac_thuc_bearer(tieu_de: str | None) -> dict | None:
    if not (tieu_de or "").lower().startswith("bearer "):
        return None
    return doc(tieu_de[7:].strip(), "access", aud=resource())
