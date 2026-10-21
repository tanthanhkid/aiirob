"""In-App Purchase của Apple (StoreKit 2) cho app AiiRob — Premium GIA ĐÌNH (cùng cách aiicontrol server/lib/iap-apple.ts).

App mua xong gửi `signedTransaction` (JWS) lên `POST /api/m/goi/iap`; máy chủ tự xác minh chữ ký (`apple_jws.py`, không cần khoá API
App Store Connect), kiểm bundle/sản phẩm/hạn rồi ghi hạn vào gói của PHỤ HUYNH. App Store Server Notifications V2 →
`POST /api/apple/thong-bao` (gia hạn, hết hạn, hoàn tiền, thu hồi). Bật bằng env `IAP_IOS=1` (tắt mặc định).

Sản phẩm (một nhóm subscription «AiiRob Premium gia đình»): gói thường cho 1–`so_con_thuong` (5) con; nhà từ 6 con chọn đúng BẬC theo số
con (`.c6` … `.c10`) — giá = giá gói + phụ thu app/con/tháng × số con thêm × số tháng. Chọn bậc cùng nhóm vì ĐƠN GIẢN NHẤT: một lần
mua, Apple tự gia hạn và tự xử lý nâng/hạ bậc khi nhà thêm/bớt con; consumable phụ thu thì phải mua lại tay mỗi tháng và máy chủ phải
đếm tín dụng từng con. Nhà trên 10 con: liên hệ AiiLab (quản trị gia hạn tay). Giá thật đặt trên App Store Connect theo bảng `bang_san_pham()`.

Một originalTransactionId (chuỗi gia hạn của một Apple ID) chỉ gắn MỘT phụ huynh (`iap_lien_ket/<id>.json`, ghi SET NX); nhà khác gửi
cùng chuỗi → 409. Đã hoàn tiền/thu hồi một giao dịch thì KHÔNG BAO GIỜ nới hạn lại (app còn giữ JWS mua cũ, Apple có thể phát lại thông báo
cũ); chưa thu hồi thì hạn chỉ tăng.

Lưu (qua `kho`):
  iap_apple/<chủ>.json      {chu, gd: {transactionId: {pid, goc, het, thu_hoi, moi_truong, luc}}}
  iap_lien_ket/<goc>.json   {chu, luc}
"""
import datetime as dt
import json
import logging
import os

import apple_jws
import kho
import luu_tru

BUNDLE_APP = "vn.aiilab.aiirob"          # mobile/app.json ios.bundleIdentifier
TIEN_TO = "vn.aiilab.aiirob"
CON_TOI_DA_IAP = 10                       # bậc phụ thu cao nhất bán trong app


class LoiIap(ValueError):
    def __init__(self, ma: str, thong_diep: str, http: int = 400):
        super().__init__(thong_diep)
        self.ma, self.thong_diep, self.http = ma, thong_diep, http


def iap_ios_bat() -> bool:
    return os.environ.get("IAP_IOS") == "1"


def _pid(so_thang: int, so_con: int, c: dict) -> str:
    ky = "thang" if so_thang == 1 else "nam"
    return f"{TIEN_TO}.{ky}" if so_con <= c["so_con_thuong"] else f"{TIEN_TO}.{ky}.c{so_con}"


def bang_san_pham(c: dict | None = None) -> list[dict]:
    """Mọi sản phẩm cần tạo trên App Store Connect: {pid, so_thang, so_con (None = 1–5 con), gia}."""
    import thu_tien as tt
    c = c or tt.cau_hinh()
    ds = []
    for so_thang, gia in ((1, c["gia_app_thang"]), (12, c["gia_app_nam"])):
        ds.append({"pid": _pid(so_thang, 0, c), "so_thang": so_thang, "so_con": None, "gia": gia})
        for n in range(c["so_con_thuong"] + 1, CON_TOI_DA_IAP + 1):
            pt = tt.phu_thu(n, c, "app")
            ds.append({"pid": _pid(so_thang, n, c), "so_thang": so_thang, "so_con": n, "gia": gia + pt["tien_thang"] * so_thang})
    return ds


def san_pham_cho(so_con: int, c: dict | None = None) -> dict:
    """Mã sản phẩm app nên bán cho nhà có `so_con` con: {thang, nam} (None nếu quá bậc cao nhất)."""
    import thu_tien as tt
    c = c or tt.cau_hinh()
    if so_con > CON_TOI_DA_IAP:
        return {"thang": None, "nam": None}
    return {"thang": _pid(1, so_con, c), "nam": _pid(12, so_con, c)}


def _theo_pid(c: dict | None = None) -> dict:
    return {s["pid"]: s for s in bang_san_pham(c)}


def _ms(v) -> dt.datetime | None:
    try:
        return dt.datetime.fromtimestamp(int(v) / 1000, dt.timezone.utc) if v else None
    except (TypeError, ValueError):
        return None


def doc_giao_dich(jws, goc=None, luc=None) -> dict:
    """Xác minh + đọc một signedTransaction → {pid, so_thang, tx, goc, tu, het, thu_hoi, moi_truong}. Lỗi → LoiIap 400."""
    try:
        p = apple_jws.xac_minh_jws(str(jws or ""), goc=goc, luc=luc)
    except apple_jws.LoiJws as e:
        logging.getLogger(__name__).warning("IAP: JWS bị từ chối — %s", e)   # chi tiết kỹ thuật chỉ vào log, không đưa người dùng
        raise LoiIap("iap_sai", "Apple chưa xác nhận được giao dịch này nên AiiRob chưa ghi gói — không trừ thêm tiền. Bấm «Khôi phục giao "
                             "dịch»; nếu vẫn vậy, nhắn AiiLab ở mục Hỗ trợ.") from None
    if p.get("bundleId") != BUNDLE_APP:
        raise LoiIap("iap_sai", "Giao dịch không thuộc app AiiRob")
    sp = _theo_pid().get(p.get("productId"))
    if not sp:
        raise LoiIap("iap_sai", "Sản phẩm không phải gói AiiRob")
    if p.get("type") and p["type"] != "Auto-Renewable Subscription":
        raise LoiIap("iap_sai", "Gói phải là gói tự gia hạn")
    tu, het = _ms(p.get("purchaseDate")), _ms(p.get("expiresDate"))
    if not p.get("transactionId") or not p.get("originalTransactionId") or not tu or not het:
        raise LoiIap("iap_sai", "Giao dịch thiếu thông tin")
    return {"pid": sp["pid"], "so_thang": sp["so_thang"], "tx": str(p["transactionId"]), "goc": str(p["originalTransactionId"]),
            "tu": tu, "het": het, "thu_hoi": _ms(p.get("revocationDate")), "moi_truong": p.get("environment") or ""}


def _p_gd(chu: str):
    return kho.DU_LIEU / "iap_apple" / f"{kho.an_toan(chu)}.json"


def _p_lk(goc: str):
    return kho.DU_LIEU / "iap_lien_ket" / f"{kho.an_toan(goc)}.json"


def _doc(p) -> dict:
    try:
        return json.loads(kho._doc(p)) if kho._co(p) else {}
    except Exception:
        return {}


def _p_thu_hoi(tx: str):
    return kho.DU_LIEU / "iap_thu_hoi" / f"{kho.an_toan(tx)}.json"


def _giu_thu_hoi(g: dict) -> dict:
    """Thu hồi theo transactionId, KHÔNG gắn phụ huynh (`iap_thu_hoi/<tx>.json`, ghi một lần, `xoa_cua` không xoá) — Codex P1 #192:
    REFUND/REVOKE tới khi app chưa kịp gắn giao dịch từng bị bỏ hẳn, và xoá tài khoản xoá luôn dấu thu hồi ⇒ gửi lại JWS mua cũ (không có
    revocationDate) vào tài khoản mới là được trọn kỳ. Có thu hồi ⇒ ghi bia; không có ⇒ áp bia nếu đã có. → giao dịch đã áp."""
    p = _p_thu_hoi(g["tx"])
    if g["thu_hoi"]:
        luu_tru.ghi_neu_chua(p, kho.DU_LIEU, json.dumps({"thu_hoi": _iso(g["thu_hoi"]), "luc": kho.bay_gio()}))
        return g
    bia = _doc(p).get("thu_hoi")
    return {**g, "thu_hoi": dt.datetime.fromisoformat(bia)} if bia else g


def chu_cua_goc(goc: str) -> str | None:
    return _doc(_p_lk(goc)).get("chu")


def _iso(d: dt.datetime | None) -> str:
    return d.isoformat() if d else ""


def ghi_apple(chu: str, g: dict) -> dt.datetime:
    """Ghi/cập nhật một giao dịch vào gói Apple của phụ huynh `chu` → hạn sau khi ghi.
    Đã thu hồi → giữ nguyên; bản mới có thu hồi → hạn = min(cũ, lúc thu hồi); chưa thu hồi → hạn = max(cũ, mới).
    Đọc–sửa–ghi trong khoá theo phụ huynh (Codex P1 #192: JWS cũ gửi lên cùng lúc với thông báo REFUND từng ghi đè mất thu hồi)."""
    with luu_tru.khoa(f"iap:{chu}"):
        return _ghi_apple(chu, _giu_thu_hoi(g))           # đọc bia TRONG khoá: thông báo REFUND song song không lọt khe


def _ghi_apple(chu: str, g: dict) -> dt.datetime:
    p = _p_gd(chu)
    d = _doc(p) or {"chu": chu, "gd": {}}
    cu = d["gd"].get(g["tx"])
    moi_het = min(g["het"], g["thu_hoi"]) if g["thu_hoi"] else g["het"]
    if cu and cu.get("thu_hoi"):
        het = dt.datetime.fromisoformat(cu["het"])
    else:
        cu_het = dt.datetime.fromisoformat(cu["het"]) if cu else None
        het = (min(cu_het, moi_het) if g["thu_hoi"] else max(cu_het, moi_het)) if cu_het else moi_het
        d["gd"][g["tx"]] = {"pid": g["pid"], "goc": g["goc"], "het": _iso(het), "thu_hoi": _iso(g["thu_hoi"]),
                            "moi_truong": g["moi_truong"], "luc": kho.bay_gio()}
        kho._ghi_json(p, d)
    return het


def bac_cua(pid: str, c: dict | None = None) -> int:
    """Bậc của một sản phẩm App Store = số con TỐI ĐA nó che (gói thường: `so_con_thuong`, gói «.c<N>»: N)."""
    import thu_tien as tt
    c = c or tt.cau_hinh()
    return (_theo_pid(c).get(pid) or {}).get("so_con") or int(c["so_con_thuong"])


def han_apple(chu: str, thu_tu: int | None = None, c: dict | None = None) -> dt.date | None:
    """Ngày hết hạn xa nhất của các gói App Store của phụ huynh (giờ VN) — thu_tien cộng vào hạn gói. `thu_tu` = con thứ mấy (1…) trong
    nhà: chỉ tính giao dịch có BẬC ≥ thu_tu (master 21/10: con vượt bậc đã mua không hưởng Premium Apple — server quyết, app chỉ hiện).
    Không truyền `thu_tu` = mọi giao dịch (hạn gói của cả nhà, như trước)."""
    ds = [dt.datetime.fromisoformat(x["het"]) for x in (_doc(_p_gd(chu)).get("gd") or {}).values()
          if x.get("het") and (thu_tu is None or bac_cua(x.get("pid") or "", c) >= thu_tu)]
    if not ds:
        return None
    return max(ds).astimezone(dt.timezone(dt.timedelta(hours=7))).date()


def bac_apple(chu: str, c: dict | None = None, luc: dt.datetime | None = None) -> int | None:
    """Bậc cao nhất trong các gói App Store CÒN HẠN của phụ huynh (None = không có gói Apple còn hạn)."""
    bay = luc or dt.datetime.now(dt.timezone.utc)
    ds = [bac_cua(x.get("pid") or "", c) for x in (_doc(_p_gd(chu)).get("gd") or {}).values()
          if x.get("het") and dt.datetime.fromisoformat(x["het"]) > bay]
    return max(ds) if ds else None


def nhan_giao_dich(chu: str, jws, goc=None, luc=None) -> dict:
    """App gửi lên sau khi mua hoặc «Khôi phục giao dịch». → {pid, den, conHan, moiTruong}."""
    g = doc_giao_dich(jws, goc=goc, luc=luc)
    luu_tru.ghi_neu_chua(_p_lk(g["goc"]), kho.DU_LIEU, json.dumps({"chu": chu, "luc": kho.bay_gio()}))
    if chu_cua_goc(g["goc"]) != chu:
        raise LoiIap("iap_da_gan", "Gói App Store này đang dùng cho một tài khoản AiiRob khác", 409)
    het = ghi_apple(chu, g)
    bay = luc or dt.datetime.now(dt.timezone.utc)
    return {"pid": g["pid"], "den": het.isoformat(), "conHan": het > bay, "moiTruong": g["moi_truong"]}


def xu_ly_thong_bao(signed_payload, goc=None, luc=None) -> dict:
    """App Store Server Notifications V2. Xác minh signedPayload VÀ signedTransactionInfo bên trong cùng cách; chuỗi chưa gắn phụ huynh
    nào (app chưa kịp gửi) → chỉ giữ thu hồi (nếu có) vào iap_thu_hoi, app gửi sau vẫn ghi đúng."""
    try:
        tb = apple_jws.xac_minh_jws(str(signed_payload or ""), goc=goc, luc=luc)
    except apple_jws.LoiJws as e:
        raise LoiIap("iap_sai", f"Thông báo không hợp lệ: {e}") from None
    loai = tb.get("notificationType") or ""
    if loai == "TEST":
        return {"ok": True, "loai": "TEST"}
    data = tb.get("data") or {}
    if data.get("bundleId") != BUNDLE_APP:
        raise LoiIap("iap_sai", "Thông báo không thuộc app AiiRob")
    if not data.get("signedTransactionInfo"):
        return {"ok": True, "loai": loai, "boQua": "khong_co_giao_dich"}
    g = doc_giao_dich(data["signedTransactionInfo"], goc=goc, luc=luc)
    chu = chu_cua_goc(g["goc"])
    if not chu:
        _giu_thu_hoi(g)   # chưa gắn phụ huynh: vẫn GIỮ thu hồi — app gắn sau bằng JWS mua cũ cũng không được nới hạn
        # Đọc lại liên kết SAU khi ghi bia: app gắn song song (ghi liên kết trước, đọc bia sau) mà đọc bia trước lúc ta ghi thì
        # liên kết của nó chắc chắn đã có ở đây ⇒ ta tự áp thu hồi vào gói (trong khoá) — không bên nào bỏ sót.
        chu = chu_cua_goc(g["goc"])
        if not chu:
            return {"ok": True, "loai": loai, "boQua": "chua_gan"}
    return {"ok": True, "loai": loai, "den": ghi_apple(chu, g).isoformat()}


def xoa_cua(chu: str) -> int:
    """Xoá tài khoản phụ huynh: xoá gói Apple + gỡ liên kết originalTransactionId (để Apple ID đó dùng lại cho tài khoản mới).
    CỐ Ý không xoá `iap_thu_hoi/` (chỉ mã giao dịch + giờ thu hồi, không tên/email/phụ huynh): xoá thì giao dịch đã hoàn tiền mở lại được."""
    n = 0
    for gd in (_doc(_p_gd(chu)).get("gd") or {}).values():
        if gd.get("goc") and chu_cua_goc(gd["goc"]) == chu:
            n += bool(kho._xoa(_p_lk(gd["goc"])))
    n += bool(kho._xoa(_p_gd(chu)))
    return n
