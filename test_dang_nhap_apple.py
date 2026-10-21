"""Sign in with Apple (dang_nhap_apple.py, `POST /api/m/oauth/apple`) — Guideline 4.8.

Máy chủ kiểm identity token bằng JWKS công khai của Apple: chữ ký RS256, iss, aud = vn.aiilab.aiirob, exp/iat, nonce (SHA-256 của
nonce gốc, dùng một lần). Khoá RSA giả chỉ truyền qua tham số / monkeypatch trong test — KHÔNG gọi mạng."""
import hashlib
import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

import dang_nhap_apple as da
import kho
from test_api_m import _dk, _h, _tc
from test_chatgpt import MK
from test_chatgpt import ung_dung  # noqa: F401  (fixture)

KHOA = rsa.generate_private_key(public_exponent=65537, key_size=2048)
KHAC = rsa.generate_private_key(public_exponent=65537, key_size=2048)
JWK = json.loads(RSAAlgorithm.to_jwk(KHOA.public_key())) | {"kid": "k1", "alg": "RS256"}
lay_khoa = lambda kid: JWK if kid == "k1" else None  # noqa: E731
BAY = 1_792_224_000          # 2026-10-21 08:00 UTC
_so = [0]


def _hex(s):
    return hashlib.sha256(s.encode()).hexdigest()


def _token(bay=BAY, khoa=KHOA, kid="k1", alg="RS256", **sua):
    _so[0] += 1
    nonce = f"n-{_so[0]}"
    tai = {"iss": "https://appleid.apple.com", "aud": "vn.aiilab.aiirob", "exp": bay + 600, "iat": bay - 5, "sub": "000123.abc",
           "nonce": _hex(nonce), "email": "Lan@Gmail.com", "email_verified": "true"} | sua
    tai = {k: v for k, v in tai.items() if v is not None}
    return jwt.encode(tai, khoa, algorithm=alg, headers={"kid": kid}), nonce


def _kiem(t, nonce=None):
    return da.kiem_token(t[0], t[1] if nonce is None else nonce, lay_khoa=lay_khoa, bay_gio=BAY)


def _loi(fn, mau):
    with pytest.raises(da.LoiApple, match=mau):
        fn()


def test_token_dung():
    assert _kiem(_token()) == {"sub": "000123.abc", "email": "lan@gmail.com", "rieng_tu": False, "het": BAY + 600 + 60}


def test_tu_choi_iss_aud_han_nonce():
    _loi(lambda: _kiem(_token(iss="https://ke-gian.vn")), "không phải do Apple")
    _loi(lambda: _kiem(_token(aud="vn.ke-gian.app")), "ứng dụng khác")
    _loi(lambda: _kiem(_token(aud="vn.aiilab.aiicontrol.ph")), "ứng dụng khác")
    _loi(lambda: _kiem(_token(exp=BAY - 120)), "hết hạn")
    _loi(lambda: _kiem(_token(iat=BAY + 3600)), "tương lai")
    _loi(lambda: _kiem(_token(), "nonce-khac"), "không khớp")
    _loi(lambda: _kiem(_token(), ""), "không khớp")
    _loi(lambda: _kiem(_token(nonce=None)), "không khớp")
    assert _kiem(_token(exp=BAY - 30))["sub"] == "000123.abc"          # lệch giờ ≤ 60 s vẫn nhận


def test_tu_choi_chu_ky_kid_alg_sua_noi_dung():
    _loi(lambda: _kiem(_token(khoa=KHAC)), "Chữ ký")
    _loi(lambda: _kiem(_token(kid="k-la")), "không có trong danh sách")
    t, n = _token()
    d, _, k = t.split(".")
    import base64
    sua = base64.urlsafe_b64encode(json.dumps({"iss": "https://appleid.apple.com", "aud": "vn.aiilab.aiirob", "exp": BAY + 600,
                                               "iat": BAY, "sub": "ke-gian", "nonce": _hex(n)}).encode()).rstrip(b"=").decode()
    _loi(lambda: _kiem((f"{d}.{sua}.{k}", n)), "Chữ ký")
    hs = jwt.encode({"iss": "https://appleid.apple.com"}, "bi-mat-du-dai-cho-hs256-0123456789", algorithm="HS256", headers={"kid": "k1"})
    _loi(lambda: _kiem((hs, "x")), "thuật toán")
    _loi(lambda: _kiem(("abc.def", "x")), "đúng dạng|đọc được")


def test_email_chua_xac_minh_coi_nhu_khong_co():
    assert _kiem(_token(email_verified=False))["email"] is None
    assert _kiem(_token(email="x1@privaterelay.appleid.com", is_private_email="true"))["rieng_tu"] is True


def test_bundle_thu_qua_env(monkeypatch):
    monkeypatch.setenv("APPLE_BUNDLE_IDS", "vn.aiilab.aiirob.dev")
    assert da.aud_hop_le() == ["vn.aiilab.aiirob", "vn.aiilab.aiirob.dev"]


# ---------------------------------------------------------------- qua API (đồng hồ thật, khoá giả qua monkeypatch)

@pytest.fixture
def apple(monkeypatch):
    monkeypatch.setattr(da, "_khoa_apple", lay_khoa)
    return lambda **sua: _token(bay=int(time.time()), **sua)


def _vao(c, t, ten=""):
    return c.post("/api/m/oauth/apple", json={"identityToken": t[0], "nonce": t[1], "ten": ten})


def test_api_tao_moi_roi_dang_nhap_lai_theo_sub(ung_dung, apple):
    with _tc(ung_dung) as c:
        assert c.get("/api/m/cau-hinh").json()["apple"] is True
        r = _vao(c, apple(sub="000555.moi", email="moi@gmail.com"), "Nguyễn Lan")
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["moi"] is True and j["ph"]["tenDangNhap"] == "moi@gmail.com" and j["ph"]["ten"] == "Nguyễn Lan"
        assert c.get("/api/m/toi", headers=_h(j["token"])).status_code == 200
        tk = kho.doc_tk("moi@gmail.com")
        assert tk["lien_ket"] == {"apple": "000555.moi"} and tk["email_xac_minh"] is True
        # lần sau Apple không gửi email (bố mẹ đổi chia sẻ) vẫn vào đúng tài khoản theo sub
        r2 = _vao(c, apple(sub="000555.moi", email=None, email_verified=None))
        assert r2.status_code == 200 and r2.json()["moi"] is False and r2.json()["ph"]["id"] == j["ph"]["id"]


def test_api_gop_vao_tai_khoan_email_da_xac_minh(ung_dung, apple):
    with _tc(ung_dung) as c:
        r = _vao(c, apple(sub="000556.a", email="an@gmail.com"))
        hv = r.json()["ph"]["id"]
        t = kho.doc_tk("an@gmail.com")
        assert t["email_xac_minh"] is True
        r2 = _vao(c, apple(sub="000557.b", email="an@gmail.com"))     # Apple ID thứ hai cùng email đã xác minh ⇒ gộp
        assert r2.json()["ph"]["id"] == hv and r2.json()["moi"] is False


def test_api_email_chua_xac_minh_cua_ke_dang_ky_truoc_thi_khong_gop(ung_dung, apple):
    with _tc(ung_dung) as c:
        xau = _dk(c, "Kẻ Xấu", "lan@gmail.com")                       # đăng ký email+mật khẩu, chưa OTP
        r = _vao(c, apple(sub="000558.lan", email="lan@gmail.com"))
        assert r.status_code == 200
        assert r.json()["ph"]["id"] != xau["ph"]["id"] and r.json()["moi"] is True


def test_api_khong_email_van_vao_duoc_bang_khoa_ap(ung_dung, apple):
    with _tc(ung_dung) as c:
        r = _vao(c, apple(sub="000559.an-email", email=None, email_verified=None))
        assert r.status_code == 200 and r.json()["ph"]["tenDangNhap"].startswith("ap.") and r.json()["ph"]["ten"] == "Phụ huynh"


def test_api_nonce_dung_mot_lan_va_token_sai_tra_401(ung_dung, apple):
    with _tc(ung_dung) as c:
        t = apple(sub="000560.x")
        assert _vao(c, t).status_code == 200
        r = _vao(c, t)
        assert r.status_code == 401 and "đã dùng rồi" in r.json()["message"]
        r = _vao(c, apple(aud="vn.aiilab.aiicontrol.ph"))
        assert r.status_code == 401 and "ứng dụng khác" in r.json()["message"]
        assert _vao(c, ("", "")).status_code == 401


def test_api_email_giao_vien_bi_chan(ung_dung, apple):
    kho.tao_tk("gv@aiilab.vn", MK, "giao_vien", "Cô Hoa")
    with _tc(ung_dung) as c:
        r = _vao(c, apple(sub="000561.gv", email="gv@aiilab.vn"))
        assert r.status_code == 401 and "giáo viên" in r.json()["message"]


def test_api_xoa_tai_khoan_dang_nhap_apple_xoa_lien_ket_dang_nhap_lai_ra_tai_khoan_moi(ung_dung, apple):
    """5.1.1(v): tài khoản Apple xoá được trong app; AiiRob chỉ xoá dữ liệu phía mình (thu hồi token Apple là việc chờ)."""
    with _tc(ung_dung) as c:
        j = _vao(c, apple(sub="000600.xoa", email="xoa@gmail.com")).json()
        h = _h(j["token"])
        assert c.post("/api/m/con", json={"ten": "Na"}, headers=h).status_code == 200
        assert kho._co(kho._p_lien_ket("apple", "000600.xoa"))
        t = c.get("/api/m/toi", headers=h).json()
        assert t["lienKet"] == ["apple"] and t["goiAppleDen"] is None
        import iap_apple
        kho._ghi_json(iap_apple._p_gd(j["ph"]["id"]), {"gd": {"1": {"het": "2099-01-01T00:00:00+00:00"}}})   # gói App Store còn hạn
        assert c.get("/api/m/toi", headers=h).json()["goiAppleDen"] == "2099-01-01"
        assert c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=h).status_code == 200
        assert not kho._co(kho._p_lien_ket("apple", "000600.xoa")) and kho.doc_tk("xoa@gmail.com") is None
        assert kho.doc_hv(j["ph"]["id"]) is None
        j2 = _vao(c, apple(sub="000600.xoa", email="xoa@gmail.com")).json()
        assert j2["moi"] is True and j2["ph"]["id"] != j["ph"]["id"]
        assert c.get("/api/m/gia-dinh", headers=_h(j2["token"])).json()["con"] == []


# ---------------------------------------------------------------- tải lại JWKS có giới hạn + dọn nonce cũ (21/10)

@pytest.fixture
def dong_ho(monkeypatch):
    """Đồng hồ giả cho dang_nhap_apple + bộ nhớ khoá trống; trả [giây hiện tại] để test chỉnh."""
    gio = [1_000_000.0]
    monkeypatch.setattr(da, "_gio", lambda: gio[0])
    monkeypatch.setattr(da, "_nho", {"luc": 0.0, "thu": 0.0, "khoa": [], "don": 0.0})
    return gio


def test_jwks_kid_la_tai_lai_toi_da_1_lan_moi_5_phut(monkeypatch, dong_ho):
    import httpx
    goi, hong = [], [False]

    def gia(url, timeout=None):
        goi.append(url)
        if hong[0]:
            raise httpx.ConnectError("mất mạng")
        return httpx.Response(200, json={"keys": [JWK]}, request=httpx.Request("GET", url))
    monkeypatch.setattr(httpx, "get", gia)
    assert da._khoa_apple("k1") == JWK and len(goi) == 1
    assert da._khoa_apple("k1") == JWK and len(goi) == 1               # nhớ 1 giờ
    for _ in range(50):                                                # token rác với kid lạ: không gọi Apple dồn dập
        assert da._khoa_apple("k-la") is None
    assert len(goi) == 1
    dong_ho[0] += 299
    assert da._khoa_apple("k-la") is None and len(goi) == 1
    dong_ho[0] += 2                                                    # quá 5 phút từ lần tải trước ⇒ được tải lại một lần
    assert da._khoa_apple("k-la") is None and len(goi) == 2
    assert da._khoa_apple("k-la") is None and len(goi) == 2
    assert da._khoa_apple("k1") == JWK                                 # khoá đã nhớ vẫn dùng được trong lúc chặn
    dong_ho[0] += 3700                                                 # hết hạn nhớ + Apple trục trặc: dùng tạm khoá đã nhớ
    hong[0] = True
    assert da._khoa_apple("k1") == JWK and len(goi) == 3
    dong_ho[0] += 400
    with pytest.raises(da.LoiApple, match="Chưa lấy được khoá"):
        da._khoa_apple("k-moi")
    assert len(goi) == 4


def test_don_nonce_chi_xoa_khi_token_da_het_han(ung_dung, dong_ho):
    import time as t
    tm = da._thu_muc_nonce()
    bay = dong_ho[0]
    cu = lambda giay: t.strftime("%Y-%m-%d %H:%M:%S", t.localtime(bay - giay))  # noqa: E731
    mau = {"het-roi": {"luc": cu(700), "het": int(bay) - 1},
           "con-han": {"luc": cu(700), "het": int(bay) + 30},             # ghi 11 phút trước nhưng token còn nhận ⇒ GIỮ (không mở khe dùng lại)
           "cu-qua-10-phut": {"luc": cu(601)},                           # tệp kiểu cũ (#204) không có het
           "cu-moi": {"luc": cu(60)}}
    for ten, d in mau.items():
        kho._ghi_json(tm / f"{ten}.json", d)
    kho._ghi_json(tm / "hong.json", {"luc": "không phải giờ"})
    assert da._don_nonce(bat_buoc=True) == 3
    assert sorted(p.stem for p, _ in kho._doc_het(tm)) == ["con-han", "cu-moi"]
    assert da._don_nonce() == 0                                        # vừa dọn: 5 phút sau mới dọn lại
    dong_ho[0] += 301
    assert da._don_nonce() == 1                                        # «con-han» đã hết hạn


def test_dang_nhap_ghi_han_token_vao_nonce_va_van_chan_dung_lai(ung_dung, apple):
    with _tc(ung_dung) as c:
        t = apple(sub="000700.n")
        assert _vao(c, t).status_code == 200
        (p, noi), = [(p, n) for p, n in kho._doc_het(da._thu_muc_nonce())]
        assert json.loads(noi)["het"] > time.time() + 500                # exp (~10 phút) + 60 s
        da._don_nonce(bat_buoc=True)                                    # token còn hạn ⇒ không bị dọn
        assert _vao(c, t).status_code == 401

