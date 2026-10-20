"""Phụ huynh đăng nhập / đăng ký bằng Google hoặc Facebook (Thanh 18/10 tối: «phụ huynh đăng ký bằng Google, Facebook
thoải mái, hoặc số điện thoại hoặc email»).

BẬT THEO ENV — không có env thì nút ẩn ở mọi trang và đường /dang-nhap/<nhà> trả 404:
    Google   GOOGLE_CLIENT_ID + GOOGLE_CLIENT_SECRET       callback: <BASE_URL>/dang-nhap/google/ve
    Facebook FACEBOOK_APP_ID + FACEBOOK_APP_SECRET         callback: <BASE_URL>/dang-nhap/facebook/ve

Luồng (authorization code, phía máy chủ):
    GET /dang-nhap/<nhà>?tiep=<đường>  → đặt cookie `mxh_n` (nonce) + chuyển sang nhà cung cấp, `state` = JWT ký bằng BI_MAT
                                         mang {nhà, tiep, băm nonce} — callback giả (CSRF) không có cookie khớp thì bị từ chối.
    GET /dang-nhap/<nhà>/ve?code&state  → đổi code lấy hồ sơ (máy chủ gọi Google/Facebook — không phải AI), `kho.dang_nhap_mxh`
                                         (liên kết sẵn → vào; email trùng tài khoản có sẵn → GỘP; chưa có → tạo phụ huynh mới),
                                         đặt cookie nhớ người rồi về `tiep`.
Cho APP DI ĐỘNG (Expo): `/dang-nhap/<nhà>?ve=app&den=<deep link>&thach=<base64url(sha256(verifier))>` (PKCE). Cùng luồng,
nhưng callback KHÔNG đặt cookie: tạo MÃ MỘT LẦN (ký, sống 2 phút, dùng một lần) rồi chuyển về `den?ma=<mã>&moi=0|1` (lỗi:
`den?loi=<câu>`); app đổi mã ở `POST /api/m/oauth/doi {ma, verifier}` lấy token phiên app. `den` hợp lệ: `aiirob://…`;
`exp://…` chỉ khi KHÔNG phải production. Google/Meta không cần đăng ký thêm redirect URI (callback vẫn `/dang-nhap/<nhà>/ve`).
`tiep` chỉ nhận đường nội bộ trong danh sách (/authorize?… của luồng kết nối ChatGPT/Claude, /phu-huynh, /thanh-toan) —
không có chuyển hướng mở. Quay về /authorize thì màn đăng nhập hiện «Tiếp tục với tên …» (một bấm) như mọi lần nhớ người.
"""
import base64
import hashlib
import hmac
import os
import re
import secrets
import urllib.parse

import httpx
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response

import kho
import luu_tru
import oauth

NHA = {
    "google": {"ten": "Google", "env": ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"),
               "auth": "https://accounts.google.com/o/oauth2/v2/auth"},
    "facebook": {"ten": "Facebook", "env": ("FACEBOOK_APP_ID", "FACEBOOK_APP_SECRET"),
                 "auth": "https://www.facebook.com/v21.0/dialog/oauth"},
}
COOKIE = "mxh_n"
TIEP_DUOC = ("/authorize?", "/phu-huynh", "/thanh-toan")


def bat(nha: str) -> bool:
    d = NHA.get(nha)
    return bool(d and all(os.environ.get(k) for k in d["env"]))


def ds_bat() -> list[str]:
    return [n for n in NHA if bat(n)]


def callback(nha: str) -> str:
    return f"{oauth.goc()}/dang-nhap/{nha}/ve"


def tiep_an_toan(tiep: str | None) -> str:
    t = str(tiep or "")
    if t.startswith("//") or "\\" in t or not any(t.startswith(x) for x in TIEP_DUOC):
        return "/phu-huynh"
    return t


LOGO = {
    "google": ('<svg width="20" height="20" viewBox="0 0 48 48" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3'
               'C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 '
               '12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" d="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 '
               '24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 '
               '0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-7.9l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path '
               'fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>'),
    "facebook": ('<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path fill="#1877F2" d="M24 12.07C24 5.41 18.63 0 '
                 '12 0S0 5.4 0 12.07C0 18.1 4.39 23.1 10.13 24v-8.44H7.08v-3.49h3.04V9.41c0-3.02 1.8-4.7 4.54-4.7 1.31 0 2.68.24 2.68.24'
                 'v2.97h-1.5c-1.5 0-1.96.93-1.96 1.89v2.26h3.33l-.53 3.5h-2.8V24C19.62 23.1 24 18.1 24 12.07z"/></svg>'),
}


def nut(tiep: str) -> str:
    """Các nút «Tiếp tục với Google / Facebook» — chỉ nhà nào đã có env. Không nhà nào ⇒ chuỗi rỗng (không hiện gì)."""
    ds = ds_bat()
    if not ds:
        return ""
    q = urllib.parse.urlencode({"tiep": tiep_an_toan(tiep)})
    return ('<div class="mxh">' + "".join(
        f'<a class="nut-mxh" href="/dang-nhap/{n}?{q}">{LOGO[n]}<span>Tiếp tục với {NHA[n]["ten"]}</span></a>' for n in ds)
        + '</div><div class="chia">hoặc</div>')


MAU_THACH = re.compile(r"[A-Za-z0-9_-]{32,128}")     # base64url(sha256) = 43 ký tự, cho dư biên
SONG_MA_APP = 120


def den_hop_le(den: str) -> bool:
    """Deep link app được quay về: `aiirob://` luôn được; `exp://` (Expo Go) chỉ khi không phải production."""
    if not den or len(den) > 500 or re.search(r"[\s\\]", den):
        return False
    if den.startswith("aiirob://"):
        return True
    return den.startswith("exp://") and os.environ.get("VERCEL_ENV") != "production"


def _noi_den(den: str, **q) -> str:
    return den + ("&" if "?" in den else "?") + urllib.parse.urlencode(q)


def tao_ma_app(ai: dict, thach: str, moi: bool) -> str:
    """Mã một lần cho app: mang danh tính + `thach` (băm verifier PKCE); sống 2 phút; `doi_ma_app` đánh dấu đã dùng."""
    return oauth.ky({**oauth.ai_cua(ai), "thach": thach, "moi": bool(moi)}, "app_ma", SONG_MA_APP)


def doi_ma_app(ma: str, verifier: str) -> tuple[dict | None, bool, str]:
    """Mã + verifier → (danh tính, tài khoản mới?, lý do). Mã chỉ đổi được MỘT lần (kể cả khi verifier sai: mã coi như
    đã lộ). Sai verifier / mã hết hạn / đã dùng ⇒ (None, False, lý do)."""
    d = oauth.doc(ma or "", "app_ma")
    sai = (None, False, "Mã đăng nhập không đúng hoặc đã hết hạn")
    if not d or not verifier or not luu_tru.dat_neu_chua("app_ma:" + str(d.get("jti")), SONG_MA_APP + 60):
        return sai
    khop = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    if not hmac.compare_digest(khop, str(d.get("thach", ""))):
        return sai
    ai = oauth.ai_cua(d)
    if not oauth.con_hieu_luc(ai):
        return sai
    return ai, bool(d.get("moi")), ""


async def bat_dau(req: Request) -> Response:
    nha = req.path_params["nha"]
    if not bat(nha):
        return HTMLResponse("Chưa bật đăng nhập bằng " + NHA.get(nha, {}).get("ten", nha), 404)
    nonce = secrets.token_urlsafe(16)
    noi = {"nha": nha, "tiep": tiep_an_toan(req.query_params.get("tiep")), "nb": oauth.bam(nonce)}
    if req.query_params.get("ve") == "app":
        den, thach = req.query_params.get("den", ""), req.query_params.get("thach", "")
        if not den_hop_le(den):
            return HTMLResponse("Địa chỉ quay về app không hợp lệ", 400)
        if not MAU_THACH.fullmatch(thach):
            return HTMLResponse("Thiếu mã thách thức PKCE", 400)
        noi |= {"ve": "app", "den": den, "thach": thach}
    state = oauth.ky(noi, "mxh", 600)
    d = NHA[nha]
    q = {"client_id": os.environ[d["env"][0]], "redirect_uri": callback(nha), "response_type": "code", "state": state}
    if nha == "google":
        q |= {"scope": "openid email profile", "prompt": "select_account"}
    else:
        q |= {"scope": "public_profile,email"}
    r = RedirectResponse(d["auth"] + "?" + urllib.parse.urlencode(q), 302)
    r.set_cookie(COOKIE, nonce, max_age=600, httponly=True, samesite="lax", secure=oauth.goc().startswith("https://"),
                 path="/dang-nhap")
    return r


def doi_code(nha: str, code: str) -> dict:
    """code → {"sub", "email" (đã xác minh, hoặc None), "ten"}. Tách hàm để test thay được (không gọi mạng)."""
    with httpx.Client(timeout=10) as c:
        if nha == "google":
            t = c.post("https://oauth2.googleapis.com/token", data={
                "code": code, "client_id": os.environ["GOOGLE_CLIENT_ID"], "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
                "redirect_uri": callback(nha), "grant_type": "authorization_code"}).json()
            u = c.get("https://openidconnect.googleapis.com/v1/userinfo",
                      headers={"Authorization": f"Bearer {t['access_token']}"}).json()
            return {"sub": str(u["sub"]), "email": u.get("email") if u.get("email_verified") else None, "ten": u.get("name") or ""}
        t = c.get("https://graph.facebook.com/v21.0/oauth/access_token", params={
            "client_id": os.environ["FACEBOOK_APP_ID"], "client_secret": os.environ["FACEBOOK_APP_SECRET"],
            "redirect_uri": callback(nha), "code": code}).json()
        u = c.get("https://graph.facebook.com/v21.0/me", params={"fields": "id,name,email",
                                                                  "access_token": t["access_token"]}).json()
        return {"sub": str(u["id"]), "email": u.get("email"), "ten": u.get("name") or ""}


def _loi(thong_diep: str, ma: int = 400) -> HTMLResponse:
    import trang_oauth as t
    return HTMLResponse(t._khung(f'<h1>Chưa đăng nhập được</h1>{t._bao(thong_diep)}'
                                 '<a class="nut" href="/dang-nhap">Thử lại</a>', tab="Đăng nhập"), ma,
                        headers={"Cache-Control": "no-store"})


async def ve(req: Request) -> Response:
    nha = req.path_params["nha"]
    if not bat(nha):
        return HTMLResponse("Chưa bật", 404)
    q = req.query_params
    st = oauth.doc(q.get("state", ""), "mxh")
    nonce = req.cookies.get(COOKIE, "")
    if not st or st.get("nha") != nha or not nonce or oauth.bam(nonce) != st.get("nb"):
        return _loi("Phiên đăng nhập đã hết hoặc không khớp. Bấm thử lại từ đầu.")
    app = st.get("ve") == "app" and den_hop_le(st.get("den", ""))      # luồng app: lỗi quay về app, không hiện trang web

    def loi(thong_diep: str, ma: int = 400) -> Response:
        r = RedirectResponse(_noi_den(st["den"], loi=thong_diep), 303) if app else _loi(thong_diep, ma)
        r.delete_cookie(COOKIE, path="/dang-nhap")
        return r
    if q.get("error") or not q.get("code"):
        return loi(f"Bạn chưa cho phép {NHA[nha]['ten']} chia sẻ thông tin đăng nhập.")
    t0 = kho.bay_gio()
    try:
        u = doi_code(nha, q["code"])
        da_lien_ket = kho._co(kho._p_lien_ket(nha, u["sub"]))      # đã liên kết từ trước ⇒ chắc chắn không phải tài khoản mới
        tk = kho.dang_nhap_mxh(nha, u["sub"], u.get("email"), u.get("ten") or "")
    except ValueError as e:
        return loi(str(e))
    except Exception:
        return loi(f"{NHA[nha]['ten']} không trả lời. Thử lại sau ít phút, hoặc đăng ký bằng email / số điện thoại.", 502)
    if tk.get("trang_thai") != "hoat_dong":
        return loi("Tài khoản đang bị khoá.", 403)
    ai = {"hv": tk["hv"], "mm": oauth.dau_tk(tk), "tk": tk["ten_dang_nhap"]}
    if app:
        moi = not da_lien_ket and (tk.get("tao_luc") or "") >= t0               # tạo ngay trong lượt này (gộp vào tài khoản cũ thì tao_luc cũ)
        r = RedirectResponse(_noi_den(st["den"], ma=tao_ma_app(ai, st["thach"], moi), moi=int(moi)), 303)
        r.delete_cookie(COOKIE, path="/dang-nhap")
        return r
    r = oauth.dat_nho(RedirectResponse(tiep_an_toan(st.get("tiep")), 303), ai)
    r.delete_cookie(COOKIE, path="/dang-nhap")
    return r
