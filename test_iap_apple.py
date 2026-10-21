"""IAP Apple (StoreKit 2): xác minh JWS tại máy chủ (apple_jws.py) + ghi gói gia đình (iap_apple.py) + Notifications V2.
Chuỗi chứng chỉ GIẢ ở test_fixtures/apple_gia (tao.sh): gốc giả → trung gian → lá có OID như Apple, kèm chuỗi «gốc lạ».
Gốc giả CHỈ truyền qua tham số `goc` — code chạy thật luôn dùng Apple Root CA G3 (có test chứng minh)."""
import base64
import datetime as dt
import json
import pathlib
import time

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

import apple_jws
import iap_apple
import kho
import thu_tien as tt
from test_chatgpt import MK, ma_ph, ung_dung  # noqa: F401  (fixture)

F = pathlib.Path(__file__).parent / "test_fixtures" / "apple_gia"
_cert = lambda t: x509.load_pem_x509_certificate((F / t).read_bytes())   # noqa: E731
_der = lambda t: base64.b64encode(_cert(t).public_bytes(serialization.Encoding.DER)).decode()   # noqa: E731
GOC = [_cert("goc.pem")]
CHUOI = [_der("la.pem"), _der("trung-gian.pem"), _der("goc.pem")]
CHUOI_LA = [_der("la-la.pem"), _der("trung-gian-la.pem"), _der("goc-la.pem")]
KHOA = serialization.load_pem_private_key((F / "la.p8.key").read_bytes(), None)
KHOA_LA = serialization.load_pem_private_key((F / "la-la.p8.key").read_bytes(), None)
NGAY = 86_400_000
_so = [0]


def _b64(o) -> str:
    return base64.urlsafe_b64encode(json.dumps(o).encode()).rstrip(b"=").decode()


def ky(payload, x5c=None, khoa=None, alg="ES256") -> str:
    dau = f"{_b64({'alg': alg, 'x5c': x5c or CHUOI})}.{_b64(payload)}"
    r, s = decode_dss_signature((khoa or KHOA).sign(dau.encode(), ec.ECDSA(hashes.SHA256())))
    return f"{dau}.{base64.urlsafe_b64encode(r.to_bytes(32, 'big') + s.to_bytes(32, 'big')).rstrip(b'=').decode()}"


def gd(**them):
    _so[0] += 1
    nay = int(time.time() * 1000)
    return {"bundleId": "vn.aiilab.aiirob", "productId": "vn.aiilab.aiirob.nam", "type": "Auto-Renewable Subscription",
            "transactionId": f"t{_so[0]}", "originalTransactionId": "goc-1", "purchaseDate": nay - NGAY,
            "expiresDate": nay + 365 * NGAY, "environment": "Sandbox", **them}


@pytest.fixture
def nha(ung_dung):
    """Hai phụ huynh (mỗi nhà một con). Trạng thái gói đọc với cấu hình «bat: True» truyền thẳng (_han) — không bật công tắc thật
    (bật cần env SePay)."""
    out = []
    for ten in ("Chị An", "Anh Bảo"):
        chu = kho.doc_tk(ma_ph(ten))["hv"]
        kho.them_ho_so(chu, "Na")
        out.append(chu)
    return out


def _han(chu):
    return tt.trang_thai_gd(chu, {**tt.cau_hinh(), "bat": True})


def _het_goi_apple(chu) -> bool:
    """Gói App Store của nhà này đã hết: không có, hoặc hạn ≤ hôm nay. (Không so trang_thai tổng: hoàn tiền hôm nay cắt hạn về đúng
    ngày hôm nay — hạn tính theo NGÀY nên hôm nay vẫn «hieu_luc», và tài khoản mới còn dùng thử.)"""
    h = iap_apple.han_apple(chu)
    return h is None or h <= tt.hom_nay()


def test_jws_hop_le_va_goc_that_tu_choi_chuoi_gia():
    assert apple_jws.xac_minh_jws(ky(gd()), goc=GOC)["productId"] == "vn.aiilab.aiirob.nam"
    assert "CN=Apple Root CA - G3" in apple_jws._GOC_APPLE[0].subject.rfc4514_string()
    with pytest.raises(apple_jws.LoiJws, match="không nối tới gốc"):
        apple_jws.xac_minh_jws(ky(gd()))          # không truyền gốc ⇒ Apple G3 ⇒ chuỗi giả bị từ chối


def test_jws_ca_xau():
    t = ky(gd()).split(".")
    with pytest.raises(apple_jws.LoiJws, match="Chữ ký JWS sai"):
        apple_jws.xac_minh_jws(f"{t[0]}.{_b64({**gd(), 'expiresDate': 9_999_999_999_999})}.{t[2]}", goc=GOC)
    with pytest.raises(apple_jws.LoiJws, match="không nối tới gốc"):
        apple_jws.xac_minh_jws(ky(gd(), x5c=CHUOI_LA, khoa=KHOA_LA), goc=GOC)
    with pytest.raises(apple_jws.LoiJws, match="Chữ ký JWS sai"):
        apple_jws.xac_minh_jws(ky(gd(), khoa=KHOA_LA), goc=GOC)
    with pytest.raises(apple_jws.LoiJws, match="không do trung gian ký"):
        apple_jws.xac_minh_jws(ky(gd(), x5c=[CHUOI_LA[0], CHUOI[1]], khoa=KHOA_LA), goc=GOC)
    with pytest.raises(apple_jws.LoiJws, match="ES256"):
        apple_jws.xac_minh_jws(ky(gd(), alg="none"), goc=GOC)
    with pytest.raises(apple_jws.LoiJws, match="x5c"):
        apple_jws.xac_minh_jws(ky(gd(), x5c=[CHUOI[0]]), goc=GOC)
    with pytest.raises(apple_jws.LoiJws):
        apple_jws.xac_minh_jws("abc", goc=GOC)
    with pytest.raises(apple_jws.LoiJws, match="hết hạn"):
        apple_jws.xac_minh_jws(ky(gd()), goc=GOC, luc=dt.datetime(2060, 1, 1, tzinfo=dt.timezone.utc))


def test_mua_ghi_goi_gia_dinh_khong_nhan_doi(nha):
    an, _ = nha
    j = ky(gd(transactionId="mua-1"))
    r = iap_apple.nhan_giao_dich(an, j, goc=GOC)
    assert r["conHan"] and r["pid"] == "vn.aiilab.aiirob.nam"
    iap_apple.nhan_giao_dich(an, j, goc=GOC)
    assert list(iap_apple._doc(iap_apple._p_gd(an))["gd"]) == ["mua-1"]
    assert _han(an)["trang_thai"] == "hieu_luc"
    con = kho.ds_ho_so(an)[0]["id"]
    assert tt.trang_thai(con, {**tt.cau_hinh(), "bat": True})["trang_thai"] == "hieu_luc"   # con thấy gói của nhà


def test_goc_da_gan_nha_khac_409(nha):
    an, bao = nha
    iap_apple.nhan_giao_dich(an, ky(gd(originalTransactionId="goc-x", transactionId="x1")), goc=GOC)
    with pytest.raises(iap_apple.LoiIap) as e:
        iap_apple.nhan_giao_dich(bao, ky(gd(originalTransactionId="goc-x", transactionId="x2")), goc=GOC)
    assert e.value.http == 409 and e.value.ma == "iap_da_gan"
    assert _han(bao)["trang_thai"] != "hieu_luc"


@pytest.mark.parametrize("sai", [{"bundleId": "vn.aiilab.aiicontrol.ph"}, {"productId": "vn.khac.thang"}, {"type": "Consumable"},
                                 {"expiresDate": None}])
def test_bundle_san_pham_loai_sai_400_khong_gan(nha, sai):
    with pytest.raises(iap_apple.LoiIap) as e:
        iap_apple.nhan_giao_dich(nha[0], ky(gd(originalTransactionId="goc-sai", **sai)), goc=GOC)
    assert e.value.http == 400 and iap_apple.chu_cua_goc("goc-sai") is None


def test_giao_dich_het_han_khong_co_goi(nha):
    nay = int(time.time() * 1000)
    r = iap_apple.nhan_giao_dich(nha[1], ky(gd(originalTransactionId="goc-h", purchaseDate=nay - 40 * NGAY, expiresDate=nay - 9 * NGAY,
                                               productId="vn.aiilab.aiirob.thang")), goc=GOC)
    assert r["conHan"] is False and _han(nha[1])["trang_thai"] != "hieu_luc"


def test_hoan_tien_roi_gui_lai_jws_cu_van_het_goi(nha):
    """Chặn phát lại (như aiicontrol #14): app còn giữ JWS mua cũ không có revocationDate."""
    an, _ = nha
    nay = int(time.time() * 1000)
    mua = ky(gd(originalTransactionId="goc-hoan", transactionId="h1", expiresDate=nay + 300 * NGAY))
    assert iap_apple.nhan_giao_dich(an, mua, goc=GOC)["conHan"]
    hoan = ky(gd(originalTransactionId="goc-hoan", transactionId="h1", expiresDate=nay + 300 * NGAY, revocationDate=nay - 1000))
    assert iap_apple.nhan_giao_dich(an, hoan, goc=GOC)["conHan"] is False
    assert iap_apple.nhan_giao_dich(an, mua, goc=GOC)["conHan"] is False
    assert iap_apple.nhan_giao_dich(an, mua, goc=GOC)["conHan"] is False
    assert _het_goi_apple(an)


def test_chua_thu_hoi_ban_cu_khong_lui_han(nha):
    nay = int(time.time() * 1000)
    r1 = iap_apple.nhan_giao_dich(nha[0], ky(gd(originalTransactionId="goc-l", transactionId="l1", expiresDate=nay + 30 * NGAY)), goc=GOC)
    r2 = iap_apple.nhan_giao_dich(nha[0], ky(gd(originalTransactionId="goc-l", transactionId="l1", expiresDate=nay + 2 * NGAY)), goc=GOC)
    assert r2["den"] == r1["den"]


def test_thong_bao_v2(nha):
    an, _ = nha
    nay = int(time.time() * 1000)
    g = "goc-tb"
    iap_apple.nhan_giao_dich(an, ky(gd(originalTransactionId=g, transactionId="tb1", productId="vn.aiilab.aiirob.thang",
                                       expiresDate=nay + 2 * NGAY)), goc=GOC)

    def tb(loai, giao_dich, **them):
        return ky({"notificationType": loai, "data": {"bundleId": "vn.aiilab.aiirob", "signedTransactionInfo": ky(giao_dich)}, **them})
    r = iap_apple.xu_ly_thong_bao(tb("DID_RENEW", gd(originalTransactionId=g, transactionId="tb2", productId="vn.aiilab.aiirob.thang",
                                                     expiresDate=nay + 33 * NGAY)), goc=GOC)
    assert r["loai"] == "DID_RENEW" and _han(an)["trang_thai"] == "hieu_luc"
    for tx, het in (("tb2", 33), ("tb1", 2)):
        iap_apple.xu_ly_thong_bao(tb("REFUND", gd(originalTransactionId=g, transactionId=tx, productId="vn.aiilab.aiirob.thang",
                                                  expiresDate=nay + het * NGAY, revocationDate=nay - 1000)), goc=GOC)
    assert _het_goi_apple(an)
    assert iap_apple.xu_ly_thong_bao(tb("SUBSCRIBED", gd(originalTransactionId="goc-chua-gan")), goc=GOC)["boQua"] == "chua_gan"
    assert iap_apple.chu_cua_goc("goc-chua-gan") is None
    assert iap_apple.xu_ly_thong_bao(ky({"notificationType": "TEST"}), goc=GOC)["loai"] == "TEST"
    t = tb("DID_RENEW", gd(originalTransactionId=g)).split(".")
    for xau in (f"{t[0]}.{_b64({'notificationType': 'DID_RENEW'})}.{t[2]}",
                ky({"notificationType": "TEST"}, x5c=CHUOI_LA, khoa=KHOA_LA),
                ky({"notificationType": "DID_RENEW", "data": {"bundleId": "khac", "signedTransactionInfo": "x"}}),
                ky({"notificationType": "DID_RENEW", "data": {"bundleId": "vn.aiilab.aiirob",
                                                              "signedTransactionInfo": ky(gd(originalTransactionId=g), x5c=CHUOI_LA, khoa=KHOA_LA)}})):
        with pytest.raises(iap_apple.LoiIap):
            iap_apple.xu_ly_thong_bao(xau, goc=GOC)
    with pytest.raises(iap_apple.LoiIap):
        iap_apple.xu_ly_thong_bao(ky({"notificationType": "TEST"}))      # gốc thật từ chối chuỗi giả


def test_bang_san_pham_va_bac_phu_thu():
    c = tt.cau_hinh()
    sp = {s["pid"]: s for s in iap_apple.bang_san_pham(c)}
    assert sp["vn.aiilab.aiirob.thang"]["gia"] == c["gia_app_thang"] == 59_000
    assert sp["vn.aiilab.aiirob.nam"]["gia"] == c["gia_app_nam"] == 590_000
    assert sp["vn.aiilab.aiirob.thang.c6"]["gia"] == 59_000 + 25_000
    assert sp["vn.aiilab.aiirob.nam.c7"]["gia"] == 590_000 + 2 * 25_000 * 12
    assert len(sp) == 2 * (1 + iap_apple.CON_TOI_DA_IAP - c["so_con_thuong"])
    assert iap_apple.san_pham_cho(3, c) == {"thang": "vn.aiilab.aiirob.thang", "nam": "vn.aiilab.aiirob.nam"}
    assert iap_apple.san_pham_cho(6, c)["thang"] == "vn.aiilab.aiirob.thang.c6"
    assert iap_apple.san_pham_cho(11, c) == {"thang": None, "nam": None}


def test_api_goi_iap_tat_mac_dinh_va_bat(ung_dung, monkeypatch):
    from starlette.testclient import TestClient
    with TestClient(ung_dung, base_url="https://hoc.example.test") as c:
        r = c.post("/api/m/dang-ky", json={"ten": "Mẹ IAP", "dinhDanh": "iap@vidu.vn", "mk": MK})
        h = {"Authorization": "Bearer " + r.json()["token"]}
        assert c.post("/api/m/goi/iap", json={"signedTransaction": "x"}, headers=h).status_code == 503
        assert c.get("/api/m/goi", headers=h).json()["iapIos"] is False
        assert c.post("/api/apple/thong-bao", json={"signedPayload": "x"}).status_code == 503
        monkeypatch.setenv("IAP_IOS", "1")
        assert c.get("/api/m/goi", headers=h).json()["sanPham"]["thang"] == "vn.aiilab.aiirob.thang"
        r = c.post("/api/m/goi/iap", json={"signedTransaction": ky(gd())}, headers=h)
        assert r.status_code == 400 and r.json()["error"] == "iap_sai"            # chuỗi giả ⇒ gốc Apple thật từ chối
        assert c.post("/api/m/goi/iap", json={"signedTransaction": "x", "nen": "android"}, headers=h).status_code == 503
        assert c.post("/api/apple/thong-bao", json={"signedPayload": ky({"notificationType": "TEST"})}).status_code == 400


def test_xoa_tai_khoan_go_lien_ket_apple(nha):
    an, bao = nha
    iap_apple.nhan_giao_dich(an, ky(gd(originalTransactionId="goc-xoa", transactionId="z1")), goc=GOC)
    kho.xoa_tk_ph(an)
    assert iap_apple.chu_cua_goc("goc-xoa") is None
    iap_apple.nhan_giao_dich(bao, ky(gd(originalTransactionId="goc-xoa", transactionId="z2")), goc=GOC)   # Apple ID dùng lại được
    assert iap_apple.chu_cua_goc("goc-xoa") == bao


# ---------------------------------------------------------------- thu hồi không bao giờ mất (Codex P1 #192)

def _tb(loai, giao_dich):
    return ky({"notificationType": loai, "data": {"bundleId": "vn.aiilab.aiirob", "signedTransactionInfo": ky(giao_dich)}})


def test_refund_toi_truoc_khi_gan_tai_khoan_jws_mua_cu_khong_duoc_goi(nha):
    """REFUND tới khi app CHƯA gắn giao dịch (trả 200 ⇒ Apple không gửi lại): thu hồi vẫn được giữ; app gửi JWS lúc mua sau đó không có gói."""
    an, _ = nha
    nay = int(time.time() * 1000)
    g = dict(originalTransactionId="goc-hoan-truoc", transactionId="ht1", expiresDate=nay + 300 * NGAY)
    assert iap_apple.xu_ly_thong_bao(_tb("REFUND", gd(**g, revocationDate=nay - 1000)), goc=GOC)["boQua"] == "chua_gan"
    assert iap_apple.nhan_giao_dich(an, ky(gd(**g)), goc=GOC)["conHan"] is False
    assert _het_goi_apple(an)


def test_hoan_tien_xoa_tai_khoan_roi_tai_khoan_moi_gui_jws_cu_khong_duoc_goi(nha):
    """Hoàn tiền → xoá tài khoản (xoá gói + liên kết) → tài khoản khác gửi JWS mua cũ: thu hồi không mất theo tài khoản."""
    an, bao = nha
    nay = int(time.time() * 1000)
    g = dict(originalTransactionId="goc-xoa-hoan", transactionId="xh1", expiresDate=nay + 300 * NGAY)
    mua = ky(gd(**g))
    assert iap_apple.nhan_giao_dich(an, mua, goc=GOC)["conHan"]
    iap_apple.xu_ly_thong_bao(_tb("REFUND", gd(**g, revocationDate=nay - 1000)), goc=GOC)
    kho.xoa_tk_ph(an)
    assert iap_apple.chu_cua_goc("goc-xoa-hoan") is None
    assert iap_apple.nhan_giao_dich(bao, mua, goc=GOC)["conHan"] is False
    assert _het_goi_apple(bao)
    assert kho._co(iap_apple._p_thu_hoi("xh1"))       # bia thu hồi còn sau khi xoá tài khoản


def test_khoa_ghi_goi_apple_dang_giu_thi_bao_ban_khong_ghi_de(nha, monkeypatch):
    """Ghi gói Apple là đọc–sửa–ghi trong khoá theo phụ huynh: request khác đang giữ khoá ⇒ báo bận, không ghi chồng."""
    import luu_tru
    an, _ = nha
    monkeypatch.setattr(luu_tru, "KHOA_CHO_S", 0.2)
    assert luu_tru.dat_neu_chua(f"khoa:iap:{an}", 30)
    with pytest.raises(RuntimeError, match="bận"):
        iap_apple.nhan_giao_dich(an, ky(gd(originalTransactionId="goc-khoa", transactionId="k1")), goc=GOC)
    assert not (iap_apple._doc(iap_apple._p_gd(an)).get("gd") or {}).get("k1")
    luu_tru.bo_tam(f"khoa:iap:{an}")
    assert iap_apple.nhan_giao_dich(an, ky(gd(originalTransactionId="goc-khoa", transactionId="k1")), goc=GOC)["conHan"]


def test_song_song_jws_mua_va_refund_chua_gan_khong_mat_thu_hoi(nha, monkeypatch):
    """Race bằng luồng, ép đúng khe hở: REFUND đọc liên kết lúc app CHƯA gắn; app gắn rồi đọc bia (chưa có) trong khoá; REFUND
    ghi bia. Bản cũ trả «chua_gan» ⇒ app ghi gói không thu hồi = mất hoàn tiền. Nay REFUND đọc lại liên kết sau khi ghi bia ⇒ tự áp."""
    import threading
    an, _ = nha
    nay = int(time.time() * 1000)
    g = dict(originalTransactionId="goc-ss", transactionId="ss1", expiresDate=nay + 300 * NGAY)
    mua, hoan = ky(gd(**g)), _tb("REFUND", gd(**g, revocationDate=nay - 1000))
    that, kq, ts = iap_apple._giu_thu_hoi, [], []
    chu_that, lan_doc = iap_apple.chu_cua_goc, {"n": 0}

    def chu_luc_truoc_khi_gan(goc):                       # REFUND đọc liên kết TRƯỚC khi app gắn (lần đọc đầu trong luồng REFUND)
        if ts and threading.current_thread() is ts[0]:
            lan_doc["n"] += 1
            if lan_doc["n"] == 1:
                return None
        return chu_that(goc)
    monkeypatch.setattr(iap_apple, "chu_cua_goc", chu_luc_truoc_khi_gan)

    def giu_roi_chen_refund(x):
        out = that(x)
        if not x["thu_hoi"] and not ts:                   # app đang giữ khoá, đã đọc bia: REFUND chen vào đúng lúc này
            t = threading.Thread(target=lambda: kq.append(iap_apple.xu_ly_thong_bao(hoan, goc=GOC)))
            ts.append(t)
            t.start()
            t.join(0.5)                                   # REFUND ghi bia xong, đang chờ khoá (hoặc đã bỏ qua nếu có lỗi)
        return out
    monkeypatch.setattr(iap_apple, "_giu_thu_hoi", giu_roi_chen_refund)
    iap_apple.nhan_giao_dich(an, mua, goc=GOC)
    ts[0].join(15)
    assert kq and "den" in kq[0], kq                      # REFUND đã áp vào gói, không «chua_gan»
    assert _het_goi_apple(an)


def test_song_song_nhieu_jws_gia_han_khong_mat_giao_dich(nha):
    """8 lần gia hạn (khác transactionId) gửi lên cùng lúc: đọc–sửa–ghi trong khoá ⇒ đủ 8 giao dịch, hạn = xa nhất."""
    import threading
    an, _ = nha
    nay = int(time.time() * 1000)
    jws = [ky(gd(originalTransactionId="goc-gh", transactionId=f"gh{i}", expiresDate=nay + (30 + i) * NGAY)) for i in range(8)]
    rao, loi = threading.Barrier(8), []

    def chay(j):
        try:
            rao.wait()
            iap_apple.nhan_giao_dich(an, j, goc=GOC)
        except Exception as e:                            # noqa: BLE001
            loi.append(repr(e))
    ts = [threading.Thread(target=chay, args=(j,)) for j in jws]
    for x in ts:
        x.start()
    for x in ts:
        x.join()
    assert not loi, loi
    assert sorted(iap_apple._doc(iap_apple._p_gd(an))["gd"]) == sorted(f"gh{i}" for i in range(8))


# ---------------------------------------------------------------- bậc theo số con (master 21/10)

def _nha_sau_con(ten="Chị Sáu", n=6):
    chu = kho.doc_tk(ma_ph(ten))["hv"]
    ids = [kho.them_ho_so(chu, f"Con{i}")["id"] for i in range(1, n + 1)]
    return chu, ids


def test_bac_goi_apple_con_vuot_bac_khong_duoc_premium(ung_dung):
    """Gói App Store bậc thường (≤ 5 con): con thứ 6 KHÔNG được tính hạn Apple; nhà báo «cần nâng bậc». Mua bậc 6 con ⇒ cả 6 được."""
    chu, ids = _nha_sau_con()
    c = {**tt.cau_hinh(), "bat": True}
    assert iap_apple.bac_cua("vn.aiilab.aiirob.nam", c) == c["so_con_thuong"] == 5 and iap_apple.bac_cua("vn.aiilab.aiirob.nam.c6", c) == 6
    iap_apple.nhan_giao_dich(chu, ky(gd(originalTransactionId="goc-bac", transactionId="b1")), goc=GOC)
    han = iap_apple.han_apple(chu).isoformat()
    assert [tt.trang_thai(i, c)["han"] for i in ids] == [han] * 5 + [""]          # con thứ 6 không có hạn Apple
    g = tt.trang_thai_gd(chu, c)
    assert g["bac_apple"] == 5 and g["can_nang_bac"] is True
    iap_apple.nhan_giao_dich(chu, ky(gd(originalTransactionId="goc-bac", transactionId="b2", productId="vn.aiilab.aiirob.nam.c6")), goc=GOC)
    assert all(tt.trang_thai(i, c)["han"] for i in ids)
    g = tt.trang_thai_gd(chu, c)
    assert g["bac_apple"] == 6 and g["can_nang_bac"] is False


def test_nha_it_con_hon_bac_khong_nhac_va_khong_co_goi_apple_khong_nhac(ung_dung):
    chu, ids = _nha_sau_con("Chị Ba", 3)
    c = {**tt.cau_hinh(), "bat": True}
    assert tt.trang_thai_gd(chu, c)["can_nang_bac"] is False and tt.trang_thai_gd(chu, c)["bac_apple"] is None
    iap_apple.nhan_giao_dich(chu, ky(gd(originalTransactionId="goc-ba", transactionId="ba1")), goc=GOC)
    assert tt.trang_thai_gd(chu, c)["can_nang_bac"] is False
    assert all(tt.trang_thai(i, c)["han"] for i in ids)


def test_api_goi_va_them_con_bao_can_nang_bac(ung_dung, monkeypatch):
    """Máy chủ quyết, app chỉ hiện: GET goi → gd.canNangBac + con.coPremium; POST con (thêm con thứ 7) → canNangBac, KHÔNG chặn thêm con."""
    from test_api_m import _h, _tc
    for k, v in (("SEPAY_WEBHOOK_KEY", "k"), ("SEPAY_SO_TK", "0123456789"), ("SEPAY_NGAN_HANG", "MBBank"), ("SEPAY_TEN_TK", "AIILAB")):
        monkeypatch.setenv(k, v)
    tt.ghi_cau_hinh({"gia_thang": 100_000})
    tt.ghi_cau_hinh({"bat": True})
    with _tc(ung_dung) as c:
        r = c.post("/api/m/dang-ky", json={"ten": "Chị Sáu", "dinhDanh": "sau@gmail.com", "mk": MK}).json()
        h, chu = _h(r["token"]), r["ph"]["id"]
        assert c.post("/api/m/con", json={"ten": "A, B, C, D, E, F"}, headers=h).status_code == 200
        iap_apple.nhan_giao_dich(chu, ky(gd(originalTransactionId="goc-api", transactionId="api1")), goc=GOC)
        # qua hết dùng thử cả nhà (7 ngày) — trong dùng thử con vượt bậc vẫn «dung_thu», chưa thấy được luật bậc
        import datetime as dt
        sau = tt.hom_nay() + dt.timedelta(days=30)
        monkeypatch.setattr(tt, "hom_nay", lambda: sau)
        j = c.get("/api/m/goi", headers=h).json()
        assert j["gd"]["canNangBac"] is True and j["gd"]["bacApple"] == 5
        assert [x["coPremium"] for x in j["con"]][-1] is False and all(x["coPremium"] for x in j["con"][:5])
        r = c.post("/api/m/con", json={"ten": "G"}, headers=h)
        assert r.status_code == 200 and r.json()["moi"][0]["ten"] == "G" and r.json()["canNangBac"] is True


def test_tai_khoan_tu_hoc_co_ho_so_phu_vuot_bac_duoc_nhac_dung_chu_goi(ung_dung):
    """Tài khoản TỰ HỌC (chủ không phải phụ huynh — `kho.ds_ho_so` gồm chính chủ + hồ sơ phụ): hồ sơ vượt bậc mất Premium Apple
    (`thu_tu_con` đếm cả chủ), nên `can_nang_bac` cũng phải đếm như vậy — trước đây chỉ đếm con của phụ huynh, luôn False. Gọi bằng ID
    hồ sơ phụ (hồ sơ đang học) thì lời nhắc vẫn là của NGƯỜI CHỦ gói."""
    chu = kho.hv_thu_cua_gv(kho.tao_gv("Cô Lan"))["id"]
    assert not kho.la_phu_huynh(chu)
    phu = [kho.them_ho_so(chu, f"Phụ{i}")["id"] for i in range(1, 6)]   # chủ + 5 hồ sơ = 6 người học
    assert tt.nguoi_hoc(chu) == [chu, *phu] and tt.thu_tu_con(chu, phu[-1]) == 6
    c = {**tt.cau_hinh(), "bat": True}
    iap_apple.nhan_giao_dich(chu, ky(gd(originalTransactionId="goc-tu-hoc", transactionId="th1")), goc=GOC)   # bậc thường: 5
    assert [bool(tt.trang_thai(i, c)["han"]) for i in phu] == [True] * 4 + [False]                         # hồ sơ thứ 6 mất Premium
    g = tt.trang_thai_gd(chu, c)
    assert (g["bac_apple"], g["can_nang_bac"]) == (5, True)
    g2 = tt.trang_thai_gd(phu[0], c)                                                  # gọi bằng ID hồ sơ phụ
    assert (g2["hv"], g2["bac_apple"], g2["can_nang_bac"]) == (chu, 5, True)
    iap_apple.nhan_giao_dich(chu, ky(gd(originalTransactionId="goc-tu-hoc", transactionId="th2", productId="vn.aiilab.aiirob.nam.c6")), goc=GOC)
    assert tt.trang_thai_gd(chu, c)["can_nang_bac"] is False and all(tt.trang_thai(i, c)["han"] for i in phu)


def test_phu_huynh_goi_bang_id_con_van_nhac_cho_chu(ung_dung):
    chu, ids = _nha_sau_con("Chị Bảy", 6)
    c = {**tt.cau_hinh(), "bat": True}
    iap_apple.nhan_giao_dich(chu, ky(gd(originalTransactionId="goc-bay", transactionId="by1")), goc=GOC)
    g = tt.trang_thai_gd(ids[0], c)
    assert (g["hv"], g["can_nang_bac"]) == (chu, True)
    assert tt.trang_thai_gd(chu, c)["can_nang_bac"] is True
