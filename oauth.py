"""Máy chủ OAuth 2.1 tự làm cho plugin ChatGPT, theo MCP authorization spec.

Vì sao tự làm thay vì Auth0: danh tính là MÃ HỌC VIÊN do admin cấp, không phải tài khoản
Google/email — học viên chưa có email trong hệ thống. Đổi lại phải tự giữ đúng từng luật
dưới đây — mỗi luật là một chỗ ChatGPT từ chối kết nối mà không giải thích nhiều.

Đăng nhập CHỈ hỏi "bạn là ai" (#35). Học bài nào thì chọn trong cuộc trò chuyện (tool
`list_lessons`), nên đổi bài không phải ngắt kết nối plugin. Trình duyệt đã từng vào học
(link riêng `/v/<mã>` hoặc gõ mã trên web) thì có cookie `dulich_hv`, và trang đăng nhập chỉ
còn một nút "Tiếp tục".

KHÔNG TRẠNG THÁI: client_id (DCR), cookie nhớ người, mã uỷ quyền, access/refresh token đều là
JWT ký HMAC bằng `BI_MAT`, mỗi loại một `typ` riêng để không đem loại này dùng thay loại
kia. Chỗ cần lưu chỉ là "mã uỷ quyền này đổi chưa" và bộ đếm dò mã → `luu_tru`.

HAI resource trên cùng một máy chủ OAuth (#40):
  · `/mcp`      — học viên, phạm vi `hoc`, đăng nhập bằng MÃ HỌC VIÊN;
  · `/mcp-soan` — giáo viên soạn bài, phạm vi `soan`, đăng nhập bằng MÃ GIÁO VIÊN. Thêm hai cửa:
    redirect về loopback (Claude Code chạy OAuth qua `http://localhost:<cổng>/callback`, RFC 8252),
    và khoá API (`typ` = `gv_api`, tạo ở /giao-vien hoặc /admin) cho agent không mở trình duyệt.
  Token mang `aud` = đúng resource đã xin, nên token học viên không mở được cửa soạn bài và ngược lại.

Danh tính = MÃ HỌC VIÊN (`kho.hv_tu_ma`). Token mang ID học viên và dấu băm của mã;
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
PHAM_VI_SOAN = "soan"
SONG_MA = 300               # mã uỷ quyền: 5 phút
SONG_NHO = 365 * 86400      # cookie nhớ người trên trình duyệt
COOKIE_NHO = "dulich_hv"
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


def resource_soan() -> str:
    return goc() + "/mcp-soan"


def loai_resource(r: str | None) -> str | None:
    """'hoc' | 'soan' | None (không phải resource của máy chủ này)."""
    r = (r or "").rstrip("/")
    return {resource(): "hoc", resource_soan(): "soan"}.get(r)


def cung_resource(r: str | None) -> bool:
    return loai_resource(r) is not None


def dau_ma(ma: str) -> str:
    """Dấu HMAC của mã mời — để token nhận ra mã mà không mang chính mã (mã không hết hạn,
    token lộ thì chỉ lộ một giờ, còn lộ mã là lộ vĩnh viễn)."""
    return hmac.new(bi_mat().encode(), kho.chuan_ma(ma).encode(), hashlib.sha256).hexdigest()[:24]


_MA_RAM: dict[str, tuple[float, bool]] = {}


def ma_con_hieu_luc(dau: str, hv: str) -> bool:
    """Mã trong token còn là mã HIỆN TẠI của học viên này không. Một lệnh GET (bản ghi học
    viên), không quét danh sách mã; đổi mã hay khoá mã ở /admin là sai ở đây."""
    k = f"{hv}|{dau}"
    hit = _MA_RAM.get(k)
    if hit and hit[0] > time.time():
        return hit[1]
    d = kho.doc_hv(hv)
    ok = bool(d and d.get("trang_thai") == "hoat_dong" and d.get("ma") and dau_ma(d["ma"]) == dau)
    _MA_RAM[k] = (time.time() + NHO_MA, ok)
    return ok


def gv_con_hieu_luc(dau: str, gv_id: str) -> bool:
    """Như `ma_con_hieu_luc`, cho giáo viên: mã trong token còn là mã của giáo viên đang hoạt động."""
    k = f"gv|{gv_id}|{dau}"
    hit = _MA_RAM.get(k)
    if hit and hit[0] > time.time():
        return hit[1]
    d = kho.doc_gv_id(gv_id)
    ok = bool(d and d.get("trang_thai") == "hoat_dong" and dau_ma(d["ma"]) == dau)
    _MA_RAM[k] = (time.time() + NHO_MA, ok)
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

def la_loopback(uri: str) -> bool:
    p = urllib.parse.urlsplit(uri or "")
    return p.scheme == "http" and p.hostname in ("localhost", "127.0.0.1")


def redirect_duoc_phep(uri: str, loopback: bool = False) -> bool:
    """Chỉ trả mã về ChatGPT (và localhost khi bật `CHO_LOCALHOST=1` cho MCP Inspector).
    Mở rộng hơn là ai cũng đăng ký được một app, dụ học viên đăng nhập rồi hốt token.

    `loopback=True` (chỉ cho resource soạn bài): nhận `http://localhost:*` — Claude Code nhận mã
    trên máy của chính giáo viên. Không mở cho học viên: học viên không có lý do dùng client
    loopback, và mở ra là thêm đường dụ học viên đăng nhập vào một app lạ."""
    p = urllib.parse.urlsplit(uri or "")
    if p.scheme == "https" and p.hostname == "chatgpt.com":
        return True
    if la_loopback(uri) and (loopback or os.environ.get("CHO_LOCALHOST") == "1"):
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
    # đăng ký nhận cả loopback (chưa biết client xin resource nào); /authorize mới chặn theo resource
    if not ru or not all(isinstance(u, str) and redirect_duoc_phep(u, loopback=True) for u in ru):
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
        "scopes_supported": [PHAM_VI, PHAM_VI_SOAN],
    })


def metadata_resource(_req: Request) -> Response:
    return JSONResponse({"resource": resource(), "authorization_servers": [issuer()],
                         "scopes_supported": [PHAM_VI], "bearer_methods_supported": ["header"],
                         "resource_name": os.environ.get("TEN_TRO_LY", "Luyện nói dulich")})


def metadata_resource_soan(_req: Request) -> Response:
    return JSONResponse({"resource": resource_soan(), "authorization_servers": [issuer()],
                         "scopes_supported": [PHAM_VI_SOAN], "bearer_methods_supported": ["header"],
                         "resource_name": os.environ.get("TEN_TRO_LY", "AiiRob") + " — soạn bài"})


def thach_thuc(loi: str | None = None, mo_ta: str | None = None, soan: bool = False) -> str:
    """Giá trị header WWW-Authenticate. `mo_ta` phải là ASCII: header HTTP mã hoá latin-1,
    chữ tiếng Việt có dấu làm Starlette nổ UnicodeEncodeError ngay lúc trả 401."""
    if soan:
        s = (f'Bearer resource_metadata="{goc()}/.well-known/oauth-protected-resource/mcp-soan", '
             f'scope="{PHAM_VI_SOAN}"')
    else:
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
    # Client loopback (Claude Code) chỉ được xin resource soạn bài; thiếu `resource` thì hiểu là nó
    res = q.get("resource") or (resource_soan() if la_loopback(ru) else resource())
    soan = loai_resource(res) == "soan"
    if ru not in client["redirect_uris"] or not redirect_duoc_phep(ru, loopback=soan):
        raise LoiTruocRedirect("redirect_uri không khớp client")
    return {"client_id": q.get("client_id"), "redirect_uri": ru, "state": q.get("state", ""),
            "code_challenge": q.get("code_challenge", ""), "method": q.get("code_challenge_method", ""),
            "response_type": q.get("response_type", ""), "resource": res,
            "scope": PHAM_VI_SOAN if soan else PHAM_VI, "ten_client": client["ten"]}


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


def ip_cua(req: Request) -> str:
    return (req.headers.get("x-forwarded-for") or (req.client.host if req.client else "")).split(",")[0].strip()


def bi_khoa(ip: str) -> bool:
    return luu_tru.doc_so(f"sai_ma:ip:{bam(ip)}") >= SAI_TOI_DA


def ghi_sai(ip: str):
    luu_tru.dem(f"sai_ma:ip:{bam(ip)}", KHOA_GIAY)


# ---------------------------------------------------------------- nhớ người trên trình duyệt

def nguoi_nho(req: Request) -> dict | None:
    """Cookie `dulich_hv` → {hv, mm, ten} nếu mã trong đó vẫn là mã hiện tại của người đó."""
    d = doc(req.cookies.get(COOKIE_NHO, ""), "nho")
    if not d or not ma_con_hieu_luc(d["mm"], d["hv"]):
        return None
    return {"hv": d["hv"], "mm": d["mm"], "ten": kho.ten_hv(d["hv"])}


def dat_nho(resp: Response, hv: str, mm: str) -> Response:
    """Cookie chỉ mang ID + dấu băm của mã, không mang chính mã. SameSite=Lax để còn đi theo
    lượt mở trang /authorize từ chatgpt.com (điều hướng cấp cao nhất)."""
    resp.set_cookie(COOKIE_NHO, ky({"hv": hv, "mm": mm}, "nho", SONG_NHO), max_age=SONG_NHO,
                    httponly=True, samesite="lax", secure=goc().startswith("https://"), path="/")
    return resp


async def kiem_ma(req: Request) -> Response:
    """POST /ma/kiem — trang đăng nhập gõ đủ 8 ký tự là hỏi ngay: đúng thì hiện tên, sai thì
    báo trước khi bấm. Tính vào cùng bộ đếm dò mã với /authorize (5 lần sai / 15 phút / IP)."""
    ip = ip_cua(req)
    if bi_khoa(ip):
        return JSONResponse({"loi": "Nhập sai nhiều lần. Chờ 15 phút rồi thử lại."}, 429)
    f = await req.form()
    hv, ly_do = kho.hv_tu_ma(str(f.get("ma", "")))
    if not hv:
        ghi_sai(ip)
        return JSONResponse({"loi": ly_do}, 200)
    return JSONResponse({"ten": kho.ten_hv(hv)}, headers={"Cache-Control": "no-store"})


async def nho_ma(req: Request) -> Response:
    """POST /nho-ma — trang học viên gọi sau khi mã đúng, để lần kết nối ChatGPT trên CÙNG
    trình duyệt khỏi gõ lại mã."""
    ip = ip_cua(req)
    if bi_khoa(ip):
        return JSONResponse({"ok": False}, 429)
    f = await req.form()
    ma = str(f.get("ma", ""))
    hv, _ = kho.hv_tu_ma(ma)
    if not hv:
        ghi_sai(ip)
        return JSONResponse({"ok": False})
    return dat_nho(JSONResponse({"ok": True}), hv, dau_ma(ma))


def _tham_code(y: dict, hv: str, mm: str, gv: str | None = None) -> dict:
    ai = {"gv": gv} if gv else {"hv": hv}
    code = ky({**ai, "mm": mm, "cid": bam(y["client_id"]), "ru": y["redirect_uri"],
               "cc": y["code_challenge"], "res": y["resource"], "scope": y["scope"]}, "code", SONG_MA)
    tham = {"code": code, "iss": issuer()}
    if y["state"]:
        tham["state"] = y["state"]
    return tham


def _cap_code(y: dict, hv: str, mm: str) -> Response:
    return dat_nho(_ve(y["redirect_uri"], _tham_code(y, hv, mm)), hv, mm)


async def uy_quyen(req: Request) -> Response:
    q = req.query_params if req.method == "GET" else await req.form()
    try:
        y = await _kiem_yeu_cau(q)
    except LoiTruocRedirect as e:
        return HTMLResponse(trang.loi(str(e)), 400)
    if loi := _loi_giao_thuc(y):
        return _loi_redirect(y, *loi)
    if y["scope"] == PHAM_VI_SOAN:
        return await _uy_quyen_gv(req, q, y)
    nho = nguoi_nho(req)
    if req.method == "GET":
        return HTMLResponse(trang.nhap_ma(y, nho=nho))

    if q.get("buoc") == "nho":
        # Một nút "Tiếp tục với tên …": danh tính lấy lại từ cookie ở ĐÂY, không tin form
        if not nho:
            return HTMLResponse(trang.nhap_ma(y, loi="Không nhận ra bạn nữa. Nhập mã học viên nhé."), 400)
        return _cap_code(y, nho["hv"], nho["mm"])

    ip = ip_cua(req)
    if bi_khoa(ip):
        return HTMLResponse(trang.nhap_ma(y, loi="Nhập sai nhiều lần. Chờ 15 phút rồi thử lại."), 429)
    if q.get("buoc") == "lop":
        # L2: tự vào lớp bằng mã lớp. Tính vào CÙNG bộ đếm dò mã — mã lớp cũng là thứ đoán được.
        hv_moi, ly_do = kho.vao_lop(str(q.get("ma_lop", "")), str(q.get("ten", "")))
        if not hv_moi:
            if ly_do == "Mã lớp không đúng":
                ghi_sai(ip)
            return HTMLResponse(trang.nhap_ma(y, loi=ly_do, mo_lop=True), 400)
        mm = dau_ma(hv_moi["ma"])
        url = y["redirect_uri"] + ("&" if "?" in y["redirect_uri"] else "?") + urllib.parse.urlencode(_tham_code(y, hv_moi["id"], mm))
        # Không chuyển thẳng về ChatGPT: học viên phải THẤY mã cá nhân một lần, không thì lần sau
        # (trình duyệt khác, trang web) họ không có gì để đăng nhập.
        return dat_nho(HTMLResponse(trang.da_vao_lop(hv_moi["ten"], hv_moi["ma"], url),
                                    headers={"Cache-Control": "no-store"}), hv_moi["id"], mm)
    ma = str(q.get("ma", ""))
    hv, ly_do = kho.hv_tu_ma(ma)
    if not hv:
        ghi_sai(ip)
        return HTMLResponse(trang.nhap_ma(y, loi=ly_do), 400)
    return _cap_code(y, hv, dau_ma(ma))


async def _uy_quyen_gv(req: Request, q, y: dict) -> Response:
    """Đăng nhập soạn bài: MÃ GIÁO VIÊN. Không nhớ cookie — soạn bài là việc ít người, ít lần,
    và refresh token đã giữ kết nối 90 ngày."""
    if req.method == "GET":
        return HTMLResponse(trang.nhap_ma_gv(y))
    ip = ip_cua(req)
    if bi_khoa("gv:" + ip):
        return HTMLResponse(trang.nhap_ma_gv(y, loi="Nhập sai nhiều lần. Chờ 15 phút rồi thử lại."), 429)
    gv = kho.doc_gv(str(q.get("ma", "")))
    if not gv or gv.get("trang_thai") != "hoat_dong":
        ghi_sai("gv:" + ip)
        return HTMLResponse(trang.nhap_ma_gv(y, loi="Mã giáo viên không đúng hoặc đã bị khoá"), 400)
    if not any(kho.gv_co_quyen(gv, x) for x in ("soan", "sua_tat_ca")):
        return HTMLResponse(trang.nhap_ma_gv(y, loi="Mã này chưa được cấp quyền soạn bài. Nhờ quản trị viên cấp."), 403)
    return _ve(y["redirect_uri"], _tham_code(y, "", dau_ma(gv["ma"]), gv=gv["id"]))


# ---------------------------------------------------------------- /token

def _loi_token(loi: str, mo_ta: str, ma=400) -> Response:
    return JSONResponse({"error": loi, "error_description": mo_ta}, ma,
                        headers={"Cache-Control": "no-store"})


AN_HAN_REFRESH = 60         # giây: ChatGPT gửi lại cùng refresh (lỗi mạng, hai tab) thì chưa coi là bị đánh cắp


def _cap(m: dict) -> Response:
    """Cấp access + refresh. `fam` là HỌ token: sinh ở lần đổi mã uỷ quyền, đi theo mọi lần
    refresh sau. Refresh xoay vòng — mỗi lần dùng cấp cái mới — và một refresh cũ bị dùng
    lại quá `AN_HAN_REFRESH` giây thì thu hồi CẢ HỌ (OAuth 2.1 §4.3.1): kẻ lấy được một
    refresh token chỉ dùng được đến lần chủ thật refresh kế tiếp, rồi cả hai cùng bị đá ra —
    chủ thật nhập lại mã là xong, kẻ kia thì hết đường."""
    soan = m.get("scope") == PHAM_VI_SOAN
    ton = {k: m[k] for k in ("hv", "gv", "mm", "cid") if k in m} | {
        "scope": PHAM_VI_SOAN if soan else PHAM_VI, "fam": m.get("fam") or secrets.token_urlsafe(9)}
    return JSONResponse({"access_token": ky(ton, "access", SONG_ACCESS, aud=resource_soan() if soan else resource()),
                         "token_type": "Bearer", "expires_in": SONG_ACCESS, "scope": ton["scope"],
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
        if f.get("resource") and loai_resource(f.get("resource")) != loai_resource(m.get("res")):
            return _loi_token("invalid_target", "resource không khớp lúc uỷ quyền")
        if not luu_tru.dat_neu_chua(f"ma_da_dung:{m['jti']}", SONG_MA + 60):
            return _loi_token("invalid_grant", "mã đã được dùng")
        return _cap(m)

    if kieu == "refresh_token":
        r = doc(f.get("refresh_token", ""), "refresh")
        if not r or r["cid"] != bam(cid):
            return _loi_token("invalid_grant", "refresh token không hợp lệ")
        if not (gv_con_hieu_luc(r["mm"], r["gv"]) if r.get("gv") else ma_con_hieu_luc(r["mm"], r.get("hv", ""))):
            return _loi_token("invalid_grant", "mã đã bị thu hồi")
        fam = r.get("fam")
        if fam:                                     # token cấp trước khi có xoay vòng không mang fam: vẫn nhận
            if luu_tru.doc_so(f"rt_ho_thu_hoi:{fam}"):
                return _loi_token("invalid_grant", "phiên đăng nhập đã bị thu hồi, kết nối lại bằng mã học viên")
            if luu_tru.dem(f"rt_da_dung:{r['jti']}", SONG_REFRESH + 60) > 1:
                # dùng lại: trong ân hạn thì cho (dat_neu_chua trả False = khoá ân hạn còn), quá thì thu hồi cả họ
                if luu_tru.dat_neu_chua(f"rt_an_han:{r['jti']}", AN_HAN_REFRESH):
                    luu_tru.dem(f"rt_ho_thu_hoi:{fam}", SONG_REFRESH + 60)
                    return _loi_token("invalid_grant", "refresh token đã dùng rồi — phiên bị thu hồi để an toàn")
            else:
                luu_tru.dat_neu_chua(f"rt_an_han:{r['jti']}", AN_HAN_REFRESH)
        return _cap(r)

    return _loi_token("unsupported_grant_type", "chỉ hỗ trợ authorization_code và refresh_token")


def xac_thuc_bearer(tieu_de: str | None) -> dict | None:
    if not (tieu_de or "").lower().startswith("bearer "):
        return None
    d = doc(tieu_de[7:].strip(), "access", aud=resource())
    return d if d and d.get("hv") else None


SONG_KHOA_API = 365 * 86400


def cap_khoa_api(gv: dict, nhan: str = "Claude Code") -> str:
    """Khoá API cho agent (Claude Code chạy không mở trình duyệt). JWT mang id giáo viên + dấu mã;
    `jti` ghi vào bản ghi giáo viên để thu hồi được. Trả về MỘT lần, không lưu khoá."""
    t = ky({"gv": gv["id"], "mm": dau_ma(gv["ma"])}, "gv_api", SONG_KHOA_API, aud=resource_soan())
    kho.them_khoa_api(gv["ma"], jwt.decode(t, options={"verify_signature": False})["jti"], nhan)
    return t


def xac_thuc_gv(tieu_de: str | None) -> dict | None:
    """Bearer cho /mcp-soan → {gv, mm} nếu là access token soạn bài hoặc khoá API còn hiệu lực."""
    if not (tieu_de or "").lower().startswith("bearer "):
        return None
    t = tieu_de[7:].strip()
    d = doc(t, "access", aud=resource_soan())
    if not d:
        d = doc(t, "gv_api", aud=resource_soan())
        if d:
            g = kho.doc_gv_id(d.get("gv", ""))
            if not g or d["jti"] not in {k["jti"] for k in g.get("khoa_api") or []}:
                return None
    if not d or not d.get("gv") or not gv_con_hieu_luc(d["mm"], d["gv"]):
        return None
    return d
