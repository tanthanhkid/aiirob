"""Máy chủ OAuth 2.1 tự làm cho plugin ChatGPT, theo MCP authorization spec.

Vì sao tự làm thay vì Auth0: danh tính là TÀI KHOẢN do admin cấp (trước #42 là mã học viên), không phải
tài khoản Google/email — học viên chưa có email trong hệ thống. Đổi lại phải tự giữ đúng từng luật
dưới đây — mỗi luật là một chỗ ChatGPT từ chối kết nối mà không giải thích nhiều.

Đăng nhập CHỈ hỏi "bạn là ai" (#35). Học bài nào thì chọn trong cuộc trò chuyện (tool
`list_lessons`), nên đổi bài không phải ngắt kết nối plugin. Trình duyệt đã từng đăng nhập trên web
(/chon-khoa, /phu-huynh) thì có cookie `dulich_hv`, và trang đăng nhập chỉ còn một nút "Tiếp tục".

KHÔNG TRẠNG THÁI: client_id (DCR), cookie nhớ người, mã uỷ quyền, access/refresh token đều là
JWT ký HMAC bằng `BI_MAT`, mỗi loại một `typ` riêng để không đem loại này dùng thay loại
kia. Chỗ cần lưu chỉ là "mã uỷ quyền này đổi chưa" và bộ đếm dò mã → `luu_tru`.

HAI resource trên cùng một máy chủ OAuth (#40):
  · `/mcp`      — học viên / phụ huynh, phạm vi `hoc`;
  · `/mcp-soan` — giáo viên soạn bài, phạm vi `soan`, đăng nhập bằng MÃ GIÁO VIÊN. Thêm hai cửa:
    redirect về loopback (Claude Code chạy OAuth qua `http://localhost:<cổng>/callback`, RFC 8252),
    và khoá API (`typ` = `gv_api`, tạo ở /giao-vien hoặc /admin) cho agent không mở trình duyệt.
  Token mang `aud` = đúng resource đã xin. (#42 bỏ ranh giới này: `xac_thuc` nhận cả hai `aud`, vai
  trong token quyết tool nào chạy; loopback chặn tài khoản học viên ở `_cap_code`.)

MỘT PLUGIN, HAI VAI (#42): màn đăng nhập hỏi TÀI KHOẢN + MẬT KHẨU (`kho.dang_nhap_tk`); vai do
tài khoản quyết (học viên → `hv`, giáo viên → `gv`) và đi trong token. `/mcp` phục vụ một bộ tool
hợp nhất cho cả hai. Phụ huynh (18/10) là tài khoản `hv` có cờ `phu_huynh` — cùng đường với học viên.
Mã HỌC VIÊN đã bỏ hẳn (Thanh 18/10): không còn đăng nhập bằng mã 8 ký tự, /ma/kiem, /nho-ma; token/cookie mã cũ
cấp trước đó vẫn được kiểm (`ma_con_hieu_luc`) để không đá kết nối đang chạy. Mã lớp (vào lớp lần đầu, tự đặt
tài khoản) và mã giáo viên vẫn nhận.
Token đăng nhập bằng tài khoản mang `tk` + `mm` = dấu của BẢN BĂM mật khẩu (`dau_tk`): đổi mật khẩu
hay khoá tài khoản là mọi kết nối cũ chết trong `NHO_MA` giây.

Token cũ cấp bằng mã học viên mang ID học viên và dấu băm của mã. Kiểu nào cũng vậy, mỗi lần gọi tool server kiểm lại danh tính còn hiệu lực (`con_hieu_luc`) — thu hồi ở /admin là có tác dụng trong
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
# Trần theo IP cho đường MÃ (mã học viên, mã lớp): cả lớp ngồi sau một NAT, 5 thì vài em gõ nhầm là
# cả lớp bị khoá (#146). Mã 8 ký tự trên bảng 32 chữ = 32^8 tổ hợp, 20 lần / 15 phút vẫn vô nghĩa
# với kẻ dò. Trần theo TÀI KHOẢN (mật khẩu) và theo IP của /admin, /giao-vien giữ SAI_TOI_DA.
SAI_MA_IP = 20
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


def dau_tk(tk: dict) -> str:
    return hmac.new(bi_mat().encode(), f"tk:{tk['ten_dang_nhap']}:{tk.get('mat_khau', '')}".encode(),
                    hashlib.sha256).hexdigest()[:24]


def tk_con_hieu_luc(ten_dn: str, dau: str, hv: str | None = None, gv: str | None = None) -> bool:
    k = f"tk|{ten_dn}|{dau}|{hv}|{gv}"
    hit = _MA_RAM.get(k)
    if hit and hit[0] > time.time():
        return hit[1]
    d = kho.doc_tk(ten_dn)
    ok = bool(d and d.get("trang_thai") == "hoat_dong" and dau_tk(d) == dau
              and (hv is None or d.get("hv") == hv) and (gv is None or d.get("gv") == gv))
    if ok and gv:                                   # giáo viên bị khoá ở /admin thì tài khoản cũng thôi
        g = kho.doc_gv_id(gv)
        ok = bool(g and g.get("trang_thai") == "hoat_dong")
    if ok and hv:
        h = kho.doc_hv(hv)
        ok = bool(h and h.get("trang_thai") == "hoat_dong")
    _MA_RAM[k] = (time.time() + NHO_MA, ok)
    return ok


def _quen_tk(ten_dn: str):
    """Khoá tài khoản `ten_dn` vừa đổi chủ (kho.cat_tk_chua_xac_minh): bỏ kết quả «còn hiệu lực» đã nhớ trong RAM của tiến
    trình này. Tiến trình khác vẫn có thể nhớ tối đa NHO_MA giây — nhưng chỉ nhớ danh tính CŨ (hv cũ, nay đã khoá), không
    bao giờ trỏ sang tài khoản mới."""
    for k in [k for k in _MA_RAM if k.startswith(f"tk|{ten_dn}|")]:
        _MA_RAM.pop(k, None)


kho.NGHE_DOI_TK.append(_quen_tk)


def con_hieu_luc(d: dict) -> bool:
    """Danh tính trong token/cookie còn dùng được không — đủ ba kiểu: tài khoản, mã giáo viên, mã học viên."""
    if not d or not d.get("mm"):
        return False
    if d.get("tk"):
        return tk_con_hieu_luc(d["tk"], d["mm"], d.get("hv"), d.get("gv"))
    if d.get("gv"):
        return gv_con_hieu_luc(d["mm"], d["gv"])
    return bool(d.get("hv")) and ma_con_hieu_luc(d["mm"], d["hv"])


def ai_cua(d: dict) -> dict:
    """Phần danh tính của một payload: {hv|gv, mm, tk?}."""
    return {k: d[k] for k in ("hv", "gv", "mm", "tk") if d.get(k)}


def dat_danh_tinh(ai: dict | None):
    """Danh tính ĐÃ KIỂM (cookie/token còn hiệu lực) → danh tính của tầng kho cho phần còn lại của request (cách ly gia
    đình, `kho._AI`): `hv` = phụ huynh chủ tài khoản, `gv` = giáo viên (theo id)."""
    if not ai:
        return
    if ai.get("gv"):
        kho.dat_ai(kho.giao_vien(ai["gv"]))
    elif ai.get("hv"):
        kho.dat_ai(kho.phu_huynh(ai["hv"]))


def khoa_ob(ai: dict) -> str:
    """Khoá bản ghi onboard của một danh tính (token/cookie): giáo viên theo id, học viên theo CHỦ tài khoản."""
    return f"gv:{ai['gv']}" if ai.get("gv") else f"hv:{ai.get('hv', '')}"


def ten_client(d: dict) -> str:
    """Tên công cụ AI của một payload token, để báo «đã kết nối qua …»."""
    if d.get("typ") == "gv_api":
        return "Claude Code (khoá API)"
    return d.get("cn") or "trợ lý AI"


def ten_cua(ai: dict) -> str:
    if ai.get("gv"):
        return (kho.doc_gv_id(ai["gv"]) or {}).get("ten") or "giáo viên"
    return kho.ten_hv(ai.get("hv", ""))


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
    # Claude web / Desktop / di động (Connectors): đúng MỘT callback của Anthropic, khai cả claude.com
    # vì Anthropic báo trước có thể đổi sang đó (onboard 17/10: học viên chọn được Claude)
    if p.scheme == "https" and p.hostname in ("claude.ai", "claude.com") and p.path == "/api/mcp/auth_callback":
        return True
    if la_loopback(uri) and (loopback or os.environ.get("CHO_LOCALHOST") == "1"):
        return True
    return False


_CIMD: dict[str, tuple[float, dict]] = {}
CIMD_HOST = ("chatgpt.com", "claude.ai", "claude.com")   # claude.ai: Claude Code + Claude web dùng CIMD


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
                         "resource_name": os.environ.get("TEN_TRO_LY", "AiiRob")})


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


def khop_redirect(ru: str, ds: list[str]) -> bool:
    """`ru` có trong danh sách đăng ký không. Loopback thì BỎ QUA CỔNG (RFC 8252 §7.3): CIMD của Claude
    Code khai `http://localhost/callback` còn lúc chạy nó nghe một cổng ngẫu nhiên."""
    if ru in ds:
        return True
    if not la_loopback(ru):
        return False
    a = urllib.parse.urlsplit(ru)
    for u in ds:
        b = urllib.parse.urlsplit(u)
        if la_loopback(u) and (a.scheme, a.hostname, a.path or "/") == (b.scheme, b.hostname, b.path or "/"):
            return True
    return False


async def _kiem_yeu_cau(q) -> dict:
    client = await doc_client(q.get("client_id", ""))
    if not client:
        raise LoiTruocRedirect("client_id không hợp lệ")
    ru = q.get("redirect_uri", "")
    # Client loopback (Claude Code) chỉ được xin resource soạn bài; thiếu `resource` thì hiểu là nó
    res = q.get("resource") or (resource_soan() if la_loopback(ru) else resource())
    soan = loai_resource(res) == "soan"
    # loopback (Claude Code) qua được tới màn đăng nhập ở cả hai resource; tài khoản HỌC VIÊN bị
    # chặn lúc cấp mã (`_cap_code`) — chỉ giáo viên dùng client loopback.
    if not khop_redirect(ru, client["redirect_uris"]) or not redirect_duoc_phep(ru, loopback=True):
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


def bi_khoa(ip: str, tran: int = SAI_TOI_DA) -> bool:
    return luu_tru.doc_so(f"sai_ma:ip:{bam(ip)}") >= tran


def ghi_sai(ip: str, gt: str | None = None):
    """Một lần sai. `gt` = giá trị vừa sai (mã đã chuẩn hoá): cùng một mã sai chỉ tính MỘT lần
    trong cửa sổ khoá (#146). Trước đó một lần gõ nhầm bị đếm ba lần — `/ma/kiem` lúc gõ, `/authorize`
    lúc bấm, rồi `/ma/kiem` lần nữa khi trang báo lỗi tải lại với mã cũ — nên sai 2 lần là khoá IP.
    Kẻ dò thử mã KHÁC nhau mỗi lần nên vẫn bị đếm đủ."""
    if gt is not None and not luu_tru.dat_neu_chua(f"sai_ma:da:{bam(ip)}:{bam(gt)}", KHOA_GIAY):
        return
    luu_tru.dem(f"sai_ma:ip:{bam(ip)}", KHOA_GIAY)


# ---------------------------------------------------------------- nhớ người trên trình duyệt

def nguoi_nho(req: Request) -> dict | None:
    """Cookie `dulich_hv` → {hv|gv, mm, tk?, ten} nếu danh tính trong đó vẫn còn hiệu lực."""
    d = doc(req.cookies.get(COOKIE_NHO, ""), "nho")
    if not d or not con_hieu_luc(d):
        return None
    ai = ai_cua(d)
    dat_danh_tinh(ai)
    return {**ai, "ten": ten_cua(ai)}


def dat_nho(resp: Response, hv, mm: str | None = None) -> Response:
    """Cookie chỉ mang ID + dấu băm (của mã hoặc của băm mật khẩu), không mang mã hay mật khẩu.
    SameSite=Lax để còn đi theo lượt mở trang /authorize từ chatgpt.com (điều hướng cấp cao nhất).
    `hv` là dict danh tính (`ai_cua`) hoặc — kiểu cũ — ID học viên kèm `mm`."""
    ai = hv if isinstance(hv, dict) else {"hv": hv, "mm": mm}
    resp.set_cookie(COOKIE_NHO, ky(ai_cua(ai), "nho", SONG_NHO), max_age=SONG_NHO,
                    httponly=True, samesite="lax", secure=goc().startswith("https://"), path="/")
    return resp


def _tham_code(y: dict, ai: dict) -> dict:
    code = ky({**ai_cua(ai), "cid": bam(y["client_id"]), "cn": str(y.get("ten_client") or "")[:40], "ru": y["redirect_uri"],
               "cc": y["code_challenge"], "res": y["resource"], "scope": y["scope"]}, "code", SONG_MA)
    tham = {"code": code, "iss": issuer()}
    if y["state"]:
        tham["state"] = y["state"]
    return tham


def _cap_code(y: dict, ai: dict) -> Response:
    if ai.get("hv") and la_loopback(y["redirect_uri"]):
        # client loopback (Claude Code) chỉ dành cho giáo viên soạn bài
        return HTMLResponse(trang.nhap_ma(y, loi="Tài khoản học viên chỉ dùng trong ứng dụng trò chuyện AI."), 403)
    return dat_nho(_ve(y["redirect_uri"], _tham_code(y, ai)), ai)


async def uy_quyen(req: Request) -> Response:
    q = req.query_params if req.method == "GET" else await req.form()
    try:
        y = await _kiem_yeu_cau(q)
    except LoiTruocRedirect as e:
        return HTMLResponse(trang.loi(str(e)), 400)
    if loi := _loi_giao_thuc(y):
        return _loi_redirect(y, *loi)
    nho = nguoi_nho(req)
    if req.method == "GET":
        return HTMLResponse(trang.nhap_ma(y, nho=nho))

    buoc = q.get("buoc")
    if buoc == "nho":
        # Một nút "Tiếp tục với tên …": danh tính lấy lại từ cookie ở ĐÂY, không tin form
        if not nho:
            return HTMLResponse(trang.nhap_ma(y, loi="Không nhận ra bạn nữa. Đăng nhập lại nhé."), 400)
        return _cap_code(y, nho)

    # Mọi trang báo lỗi dưới đây giữ `nho` (#147): gõ sai một lần ở form phụ từng làm mất luôn
    # thẻ "Tiếp tục với tên …", phải tải lại trang mới thấy lại.
    ip = ip_cua(req)
    if bi_khoa(ip, SAI_MA_IP):
        return HTMLResponse(trang.nhap_ma(y, loi="Nhập sai nhiều lần. Chờ 15 phút rồi thử lại.", nho=nho), 429)

    if buoc == "tk":
        # #42: tài khoản + mật khẩu; vai do tài khoản quyết. Đếm sai theo IP VÀ theo tên đăng nhập —
        # chỉ theo IP thì kẻ dò đổi IP là dò tiếp một tài khoản mãi.
        # Trần IP của đường MẬT KHẨU giữ SAI_TOI_DA, đếm ở khoá riêng: trần 20 của đường mã (#146) mà
        # áp vào đây là dò kiểu "một mật khẩu, nhiều tài khoản" nhanh gấp 4.
        ten_dn = kho.chuan_ten_dn(str(q.get("ten_dn", "")))
        if bi_khoa("tk-ip:" + ip):
            return HTMLResponse(trang.nhap_ma(y, loi="Nhập sai nhiều lần. Chờ 15 phút rồi thử lại.",
                                              ten_dn=ten_dn, cho="tk", nho=nho), 429)
        if bi_khoa("tk:" + ten_dn):
            return HTMLResponse(trang.nhap_ma(y, loi="Tài khoản này nhập sai nhiều lần. Chờ 15 phút rồi thử lại.",
                                              ten_dn=ten_dn, cho="tk", nho=nho), 429)
        tk = kho.dang_nhap_tk(ten_dn, str(q.get("mat_khau", "")))
        if not tk:
            ghi_sai(ip)
            ghi_sai("tk-ip:" + ip)
            ghi_sai("tk:" + ten_dn)
            return HTMLResponse(trang.nhap_ma(y, loi="Sai email/số điện thoại hoặc mật khẩu.", ten_dn=ten_dn, cho="tk",
                                              nho=nho), 400)
        ai = {("gv" if tk["vai"] == "giao_vien" else "hv"): tk.get("gv") or tk.get("hv"),
              "mm": dau_tk(tk), "tk": tk["ten_dang_nhap"]}
        if not con_hieu_luc(ai):
            return HTMLResponse(trang.nhap_ma(y, loi="Tài khoản đang bị khoá.", ten_dn=ten_dn, cho="tk", nho=nho), 403)
        return _cap_code(y, ai)

    if buoc == "dang_ky":
        # Thanh 18/10 tối: phụ huynh ĐĂNG KÝ NGAY trong luồng kết nối của ChatGPT/Claude (kho ChatGPT từ chối app bắt người
        # dùng đăng ký ở nơi khác). Trần đăng ký theo IP chống tạo tài khoản hàng loạt.
        giu = {"ten": q.get("ten", ""), "dinh_danh": q.get("dinh_danh", "")}
        tk, ly_do, cho_ma = await dang_ky_web(q, ip)
        if not tk:
            return HTMLResponse(trang.nhap_ma(y, loi=ly_do, cho="dk", nho=nho, giu=giu | {"cho_ma": cho_ma}), 400 if ly_do else 200)
        return _cap_code(y, {"hv": tk["hv"], "mm": dau_tk(tk), "tk": tk["ten_dang_nhap"]})

    # đường lui: mã giáo viên (10 ký tự). Mã học viên (8 ký tự) đã bỏ hẳn (Thanh 18/10 câu 5).
    ma = str(q.get("ma", ""))
    if len(kho.chuan_ma(ma)) == 8:
        return HTMLResponse(trang.nhap_ma(y, loi="Mã học viên không còn dùng. Phụ huynh đăng nhập hoặc đăng ký bằng email / số điện thoại; "
                                                 "con học bằng hồ sơ trong tài khoản phụ huynh.", cho="ma", nho=nho, giu={"ma": ma}), 400)
    gv = kho.doc_gv(ma) if len(kho.chuan_ma(ma)) == 10 else None
    if gv and gv.get("trang_thai") == "hoat_dong":
        return _cap_code(y, {"gv": gv["id"], "mm": dau_ma(gv["ma"])})
    ghi_sai(ip, kho.chuan_ma(ma))
    return HTMLResponse(trang.nhap_ma(y, loi="Mã giáo viên không đúng", cho="ma", nho=nho, giu={"ma": ma}), 400)


DK_TOI_DA_IP = 10           # lượt tự đăng ký bằng SĐT mỗi IP mỗi giờ (tạo được hoặc trùng)
CAN_MA_EMAIL = "Đăng ký bằng email cần mã xác nhận. Hãy cập nhật ứng dụng AiiRob lên bản mới nhất rồi đăng ký lại."


def dang_ky_tk(f, ip: str) -> tuple[dict | None, str]:
    """Phụ huynh tự đăng ký KHÔNG mã, chỉ SĐT → (tài khoản KÈM băm | None, lý do). Email luôn bị từ chối bằng cùng một câu, không tra kho:
    email phải qua mã (`dang_ky_email`, #310)."""
    if "@" in str(f.get("dinh_danh", "")):
        return None, CAN_MA_EMAIL
    if luu_tru.doc_so(f"dk:ip:{bam(ip)}") >= DK_TOI_DA_IP:
        return None, "Đăng ký quá nhiều lần từ mạng này. Chờ một giờ rồi thử lại."
    try:
        tk = kho.dang_ky_ph(str(f.get("ten", "")), str(f.get("dinh_danh", "")), str(f.get("mat_khau", "")))
    except ValueError as e:
        if isinstance(e, kho.TrungTaiKhoan):
            luu_tru.dem(f"dk:ip:{bam(ip)}", 3600)
        return None, str(e)
    luu_tru.dem(f"dk:ip:{bam(ip)}", 3600)
    return kho.doc_tk(tk["ten_dang_nhap"]), ""


async def dang_ky_web(f, ip: str) -> tuple[dict | None, str, bool]:
    """Form đăng ký ở /authorize và /phu-huynh → (tài khoản KÈM băm | None, lý do, đang chờ mã). SĐT: một bước. Email: gửi form → thư mã →
    form nhập mã (trường `ma_xn`) kèm mật khẩu; máy chủ không giữ mật khẩu giữa hai bước."""
    import asyncio

    import dang_ky_email as dk
    ten, dd, mk = (str(f.get(k) or "") for k in ("ten", "dinh_danh", "mat_khau"))
    if "@" not in dd:
        return *dang_ky_tk(f, ip), False
    buoc_ma = "ma_xn" in f
    if not ten.strip():
        return None, "Cần nhập tên của phụ huynh", buoc_ma
    if not buoc_ma and mk and len(mk) < 6:                    # báo sớm; «Gửi lại mã» không kèm mật khẩu
        return None, "Mật khẩu ít nhất 6 ký tự", False
    try:                                                      # SMTP + PBKDF2 đồng bộ ⇒ chạy trong luồng
        if buoc_ma:
            return await asyncio.to_thread(dk.xac_nhan, dd, str(f.get("ma_xn") or "").strip(), mk, ten[:60]), "", False
        await asyncio.to_thread(dk.gui_ma, dd, ip)
        return None, "", True
    except dk.LoiDangKy as e:
        return None, e.thong_diep, buoc_ma or e.ma == "vua_gui"      # vừa gửi: mã trước còn dùng được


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
    soan = loai_resource(m.get("res")) == "soan" if m.get("res") else m.get("scope") == PHAM_VI_SOAN
    ton = {k: m[k] for k in ("hv", "gv", "mm", "tk", "cid", "cn") if k in m} | {
        "scope": PHAM_VI_SOAN if soan else PHAM_VI, "res": resource_soan() if soan else resource(),
        "fam": m.get("fam") or secrets.token_urlsafe(9)}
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
        if not con_hieu_luc(r):
            return _loi_token("invalid_grant", "tài khoản hoặc mã đã bị thu hồi / đổi mật khẩu")
        fam = r.get("fam")
        if fam:                                     # token cấp trước khi có xoay vòng không mang fam: vẫn nhận
            if luu_tru.doc_so(f"rt_ho_thu_hoi:{fam}"):
                return _loi_token("invalid_grant", "phiên đăng nhập đã bị thu hồi, kết nối lại và đăng nhập bằng tài khoản")
            if luu_tru.dem(f"rt_da_dung:{r['jti']}", SONG_REFRESH + 60) > 1:
                # dùng lại: trong ân hạn thì cho (dat_neu_chua trả False = khoá ân hạn còn), quá thì thu hồi cả họ
                if luu_tru.dat_neu_chua(f"rt_an_han:{r['jti']}", AN_HAN_REFRESH):
                    luu_tru.dem(f"rt_ho_thu_hoi:{fam}", SONG_REFRESH + 60)
                    return _loi_token("invalid_grant", "refresh token đã dùng rồi — phiên bị thu hồi để an toàn")
            else:
                luu_tru.dat_neu_chua(f"rt_an_han:{r['jti']}", AN_HAN_REFRESH)
        return _cap(r)

    return _loi_token("unsupported_grant_type", "chỉ hỗ trợ authorization_code và refresh_token")


def xac_thuc(tieu_de: str | None) -> dict | None:
    """Bearer cho `/mcp` và `/mcp-soan` (#42: cùng một bộ tool, vai đọc từ token) → payload có
    `hv` (học viên) hoặc `gv` (giáo viên), hoặc None. Nhận access token của cả hai resource và
    khoá API giáo viên (Claude Code)."""
    if not (tieu_de or "").lower().startswith("bearer "):
        return None
    t = tieu_de[7:].strip()
    d = doc(t, "access", aud=resource()) or doc(t, "access", aud=resource_soan())
    if not d:
        d = doc(t, "gv_api", aud=resource_soan())
        if d:
            g = kho.doc_gv_id(d.get("gv", ""))
            if not g or d["jti"] not in {k["jti"] for k in g.get("khoa_api") or []}:
                return None
    if not d or not (d.get("hv") or d.get("gv")) or not con_hieu_luc(d):
        return None
    return d


def xac_thuc_bearer(tieu_de: str | None) -> dict | None:
    """Giữ tên cũ cho test và chỗ gọi cũ: chỉ học viên."""
    d = xac_thuc(tieu_de)
    return d if d and d.get("hv") else None


SONG_KHOA_API = 365 * 86400


def cap_khoa_api(gv: dict, nhan: str = "Claude Code") -> str:
    """Khoá API cho agent (Claude Code chạy không mở trình duyệt). JWT mang id giáo viên + dấu mã;
    `jti` ghi vào bản ghi giáo viên để thu hồi được. Trả về MỘT lần, không lưu khoá."""
    t = ky({"gv": gv["id"], "mm": dau_ma(gv["ma"])}, "gv_api", SONG_KHOA_API, aud=resource_soan())
    kho.them_khoa_api(gv["ma"], doc(t, "gv_api", aud=resource_soan())["jti"], nhan)
    return t


def xac_thuc_gv(tieu_de: str | None) -> dict | None:
    d = xac_thuc(tieu_de)
    return d if d and d.get("gv") else None
