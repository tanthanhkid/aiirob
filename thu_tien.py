"""Thu tiền theo tháng qua SePay (Thanh 18/10: «làm tính năng thu tiền qua sepay cho aiirob» → «sepay thu dạng
subscription theo tháng»). Chưa chốt giá và tài khoản SePay, nên đây là KHUNG ĐẦY ĐỦ mà mặc định TẮT thu.

Mô hình (Thanh 20/10) — MỘT gói Premium cho cả GIA ĐÌNH, người trả là PHỤ HUYNH (chủ tài khoản; không có vai nào khác).
Giá web 49.000đ/tháng, 490.000đ/năm (app 59.000/590.000); 1–5 con giá thường, từ con thứ 6 mỗi con +20.000đ/tháng (app +25%).
Gói ghi ở `tt_goi/<chủ>.json`; gói cũ theo từng con (`tt_goi/<con>.json`, mô hình trước 20/10) vẫn còn nguyên và được tính:
hạn của một con = max(hạn gói chủ, hạn gói cũ của chính con). Bản ghi không phải hồ sơ con (chỉ còn học viên THỬ của giáo
viên) luôn «mien». Trạng thái của MỘT hồ sơ con (`trang_thai(hv)`) = trạng thái gói của chủ nó, thêm miễn/«trả qua lớp» theo con:

  tat       công tắc «Bật thu tiền» đang tắt ⇒ không chặn ai (mặc định)
  mien      quản trị miễn cho người này, hoặc người này thuộc lớp «trả qua lớp» (trường/quản trị trả)
  hieu_luc  đã trả, còn hạn tới `han`
  dung_thu  chưa trả / hết hạn trả nhưng còn trong thời gian dùng thử
  het_han   hết cả hai ⇒ tool HỌC trong chat bị chặn (báo nhẹ nhàng + link gia hạn); xem tiến độ vẫn được

Dùng thử tính từ `max(ngày tạo người học, ngày bật thu)`: tài khoản có sẵn trên PROD trước khi bật thu không bị chặn ngay
— họ được `an_han_ngay` kể từ ngày bật (mặc định = số ngày dùng thử), người mới được `dung_thu_ngay` từ ngày tạo.

Thanh toán: đơn có mã duy nhất `AIIROB` + 6 ký tự, chuyển khoản VietQR đúng số tiền với nội dung là mã đơn. SePay báo
biến động số dư về `/api/sepay/webhook` (header `Authorization: Apikey <SEPAY_WEBHOOK_KEY>`). Mỗi giao dịch ghi MỘT lần
theo `id` của SePay (SET NX) ⇒ SePay gửi lại không cộng hạn hai lần. Khớp mã đơn trong `code`/nội dung (ngân hàng hay
bỏ dấu cách, chèn chữ ⇒ so trên chuỗi chỉ còn chữ-số viết hoa). Thiếu tiền ⇒ đơn «chờ xử lý», KHÔNG kích hoạt; chuyển
bù đủ (cùng mã) thì kích hoạt. Cộng hạn: tính từ ngày hết hạn hiện tại nếu còn hạn (kể cả còn dùng thử), không thì từ hôm nay.

Máy chủ KHÔNG gọi SePay: ảnh QR là link `qr.sepay.vn` trình duyệt tự tải; tiền về là SePay gọi vào. Tham khảo
`services/crm/src/connectors/sepay.ts` + `payments.service.ts` của Trinity (cùng cách xác thực, cùng luật tìm mã).

Lưu (qua `kho`, chạy được cả tệp JSON lẫn Redis):
  tt_goi/<chu>.json  {hv, han, mien, lich_su[]}            gói GIA ĐÌNH (khoá = id phụ huynh); file theo con = gói cũ
  tt_don/<MÃ>.json   {ma, hv(=chu), chu, so_thang, so_tien, so_con, phu_thu, da_nhan, trang_thai, gd[], ...}
  tt_gd/<id>.json    giao dịch SePay đã nhận (+ trang_thai: moi|khop|thieu|thua|khong_khop|bo_qua|da_xu_ly)
  cau_hinh.json → khoá "thu_tien"
"""
import asyncio
import calendar
import datetime as dt
import hmac
import json
import os
import re
import secrets

import kho
import luu_tru

TIEN_TO = "AIIROB"
THAN_MA = 6                     # AIIROB + 6 ký tự
KY_TU = kho.CHU_MA              # bỏ 0/O, 1/I: đọc qua điện thoại hay nhầm
KY_HAN = (1, 3, 6, 12)
VN = dt.timezone(dt.timedelta(hours=7))

CAU_HINH_MAC_DINH = {
    "bat": False,               # công tắc «Bật thu tiền» — mặc định TẮT
    "bat_luc": "",              # ngày bật lần đầu (YYYY-MM-DD) — mốc ân hạn cho người có sẵn
    "gia_thang": 49_000,        # VND / tháng / GIA ĐÌNH (web); 0 = chưa đặt giá ⇒ trang thanh toán «sắp mở»
    "gia_nam": 490_000,         # VND / 12 tháng (web) — kỳ 12 tháng lấy giá này, không giảm %; 0 ⇒ tính như kỳ khác
    "gia_app_thang": 59_000,    # giá trong app (IAP) — chỉ để hiện cho app, máy chủ không thu
    "gia_app_nam": 590_000,
    "dung_thu_ngay": 7,
    "an_han_ngay": 7,           # người học có TRƯỚC ngày bật thu: được thêm chừng này ngày kể từ ngày bật
    "giam": {"1": 0, "3": 0, "6": 0, "12": 0},     # % giảm theo kỳ
    # Thanh 20/10: phụ huynh có 1–5 con giá bình thường; từ con thứ 6 trở đi mỗi con thu thêm (không có vai riêng)
    "so_con_thuong": 5,         # số con không phụ thu
    "gia_con_them": 20_000,     # VND / con / tháng, từ con thứ (so_con_thuong + 1) — giá web
    "them_app_phan_tram": 25,   # giá trong app (IAP) cao hơn web chừng này % để bù phí hãng ⇒ 25.000đ
}


# ---------------------------------------------------------------- thời gian (giờ Việt Nam; Vercel chạy UTC)

def bay_gio() -> dt.datetime:
    return dt.datetime.now(VN)


def hom_nay() -> dt.date:
    return bay_gio().date()


def _ngay(s) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(s)[:10]) if s else None
    except ValueError:
        return None


def cong_thang(d: dt.date, n: int) -> dt.date:
    """Cộng n tháng theo lịch (31/01 + 1 tháng = 28 hoặc 29/02)."""
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def _luc() -> str:
    return bay_gio().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- cấu hình

def cau_hinh() -> dict:
    c = kho.doc_cau_hinh().get("thu_tien") or {}
    out = {**CAU_HINH_MAC_DINH, **{k: v for k, v in c.items() if k in CAU_HINH_MAC_DINH}}
    out["giam"] = {**CAU_HINH_MAC_DINH["giam"], **{str(k): v for k, v in (c.get("giam") or {}).items()}}
    return out


def ghi_cau_hinh(moi: dict) -> dict:
    """Kiểm rồi ghi. Bật lần đầu thì đóng mốc `bat_luc` = hôm nay (mốc ân hạn); tắt rồi bật lại giữ mốc cũ."""
    c = cau_hinh()
    for k, ten in (("gia_thang", "Giá/tháng"), ("gia_nam", "Giá/năm"), ("gia_app_thang", "Giá app/tháng"),
                   ("gia_app_nam", "Giá app/năm")):
        if k in moi:
            g = moi[k]
            if isinstance(g, bool) or not isinstance(g, int) or not 0 <= g <= 100_000_000:
                raise ValueError(f"{ten}: số nguyên VND từ 0 tới 100.000.000")
            c[k] = g
    for k, tran in (("dung_thu_ngay", 365), ("an_han_ngay", 365)):
        if k in moi:
            v = moi[k]
            if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= tran:
                raise ValueError(f"{'Số ngày dùng thử' if k == 'dung_thu_ngay' else 'Số ngày ân hạn'}: số nguyên 0–{tran}")
            c[k] = v
    for k, tran, ten in (("so_con_thuong", 100, "Số con không phụ thu"), ("gia_con_them", 10_000_000, "Phụ thu / con / tháng"),
                         ("them_app_phan_tram", 100, "Giá app cao hơn web (%)")):
        if k in moi:
            v = moi[k]
            if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= tran:
                raise ValueError(f"{ten}: số nguyên 0–{tran:,}".replace(",", "."))
            c[k] = v
    if "giam" in moi:
        g = {}
        for k in map(str, KY_HAN):
            v = (moi["giam"] or {}).get(k, c["giam"].get(k, 0))
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 90:
                raise ValueError(f"Giảm giá kỳ {k} tháng: 0–90 (%)")
            g[k] = int(v) if float(v).is_integer() else float(v)
        c["giam"] = g
    if "bat" in moi:
        bat = bool(moi["bat"])
        if bat and not c["gia_thang"]:
            raise ValueError("Đặt giá/tháng trước khi bật thu tiền")
        if bat and not (ngan_hang() and os.environ.get("SEPAY_WEBHOOK_KEY")):
            raise ValueError("Chưa bật được: máy chủ chưa có tài khoản nhận tiền / khoá webhook SePay "
                             "(SEPAY_SO_TK, SEPAY_NGAN_HANG, SEPAY_WEBHOOK_KEY). Không có thì người học không trả được.")
        if bat and not c["bat_luc"]:
            c["bat_luc"] = hom_nay().isoformat()
        c["bat"] = bat
    kho.ghi_cau_hinh({"thu_tien": c})
    return c


def ngan_hang() -> dict | None:
    """Tài khoản nhận tiền — CHỈ từ biến môi trường (không lưu trong kho, không sửa được từ web). Thiếu ⇒ None."""
    so, nh = (os.environ.get("SEPAY_SO_TK") or "").strip(), (os.environ.get("SEPAY_NGAN_HANG") or "").strip()
    if not (so and nh):
        return None
    return {"so_tk": so, "ngan_hang": nh, "ten_tk": (os.environ.get("SEPAY_TEN_TK") or "").strip()}


def mo_thanh_toan() -> tuple[bool, str]:
    """(trang thanh toán nhận đơn được không, lý do). Cần: có tài khoản nhận (env) + có khoá webhook + có giá."""
    if not ngan_hang():
        return False, "chưa cấu hình tài khoản nhận tiền (SEPAY_SO_TK, SEPAY_NGAN_HANG)"
    if not os.environ.get("SEPAY_WEBHOOK_KEY"):
        return False, "chưa cấu hình khoá webhook SePay (SEPAY_WEBHOOK_KEY)"
    if not cau_hinh()["gia_thang"]:
        return False, "chưa đặt giá"
    return True, "ok"


def gia(so_thang: int, c: dict | None = None) -> int:
    """Số tiền của một kỳ, làm tròn tới 1.000 đ."""
    c = c or cau_hinh()
    if so_thang not in KY_HAN:
        raise ValueError(f"Kỳ: {', '.join(map(str, KY_HAN))} tháng")
    if so_thang == 12 and c.get("gia_nam"):
        return int(round(c["gia_nam"] / 1000.0)) * 1000
    tien = c["gia_thang"] * so_thang * (100 - float(c["giam"].get(str(so_thang), 0))) / 100
    return int(round(tien / 1000.0)) * 1000


def tong_don(so_thang: int, so_con: int, c: dict | None = None) -> int:
    """Số tiền đơn gia đình `so_con` con: giá kỳ + phụ thu (web) × số tháng, làm tròn 1.000 đ."""
    c = c or cau_hinh()
    tien = gia(so_thang, c) + phu_thu(so_con, c, "web")["tien_thang"] * so_thang
    return int(round(tien / 1000.0)) * 1000


def gia_con_them(c: dict | None = None, nen: str = "web") -> int:
    """Phụ thu một con / tháng (từ con thứ so_con_thuong+1). `nen` = "app" ⇒ cộng them_app_phan_tram, làm tròn 1.000 đ."""
    c = c or cau_hinh()
    g = c["gia_con_them"] * (100 + (c["them_app_phan_tram"] if nen == "app" else 0)) / 100
    return int(round(g / 1000.0)) * 1000


def phu_thu(so_con: int, c: dict | None = None, nen: str = "web") -> dict:
    """Phụ thu theo số con: {tu_con, so_con_them, gia_con, tien_thang}. 1–so_con_thuong con ⇒ 0 đ."""
    c = c or cau_hinh()
    them = max(0, int(so_con) - c["so_con_thuong"])
    g = gia_con_them(c, nen)
    return {"tu_con": c["so_con_thuong"] + 1, "so_con_them": them, "gia_con": g, "tien_thang": them * g}


def bang_gia(c: dict | None = None) -> list[dict]:
    c = c or cau_hinh()
    return [{"so_thang": n, "so_tien": gia(n, c), "giam": 0 if (n == 12 and c.get("gia_nam")) else c["giam"].get(str(n), 0)}
            for n in KY_HAN] if c["gia_thang"] else []


# ---------------------------------------------------------------- gói của người học

def _p_goi(hv: str):
    return kho.DU_LIEU / "tt_goi" / f"{kho.an_toan(hv)}.json"


def doc_goi(hv: str) -> dict:
    p = _p_goi(hv)
    try:
        return json.loads(kho._doc(p)) if kho._co(p) else {"hv": hv}
    except Exception:
        return {"hv": hv}


def _ghi_goi(d: dict):
    d["sua_luc"] = _luc()
    kho._ghi_json(_p_goi(d["hv"]), d)


def _lop_tra(hv_d: dict, lop_tra: set | None = None) -> str:
    """Mã lớp «trả qua lớp» mà người học thuộc (hồ sơ con xét lớp của chính bé). '' nếu không có."""
    if lop_tra is None:
        lop_tra = {l["ma"] for l in kho.ds_lop() if l.get("tra_qua_lop")}
    return next((m for m in (hv_d.get("lop") or []) if m in lop_tra), "")


def chu_cua(hv: str) -> str:
    """Chủ gói của `hv`: hồ sơ con → phụ huynh của nó; chính phụ huynh → chính nó. Khác (học thử giáo viên, không có) ⇒ ''."""
    d = kho.doc_hv(hv) if hv else None
    if not d:
        return ""
    if d.get("chu"):
        return d["chu"]
    return hv if kho.la_phu_huynh(d) else ""


def _han(goi: dict | None) -> dt.date | None:
    return _ngay((goi or {}).get("han"))


def _han_apple(chu: str, thu_tu: int | None = None, c: dict | None = None) -> dt.date | None:
    """Hạn gói App Store (IAP) của phụ huynh — cộng vào hạn gói gia đình như gói SePay (iap_apple.py). `thu_tu` = con thứ mấy: chỉ tính
    gói Apple có bậc che tới con đó."""
    if not chu:
        return None
    import iap_apple
    return iap_apple.han_apple(chu, thu_tu, c)


def nguoi_hoc(chu: str) -> list[str]:
    """Những người học tính vào BẬC gói App Store của tài khoản `chu`, theo thứ tự che: `kho.ds_ho_so` (phụ huynh: các con; tài khoản
    tự học: chính chủ + hồ sơ phụ). MỘT nguồn cho cả `thu_tu_con` (ai mất Premium) lẫn `can_nang_bac` (ai được nhắc) — trước đây
    `trang_thai_gd` chỉ đếm con của phụ huynh nên tài khoản tự học có hồ sơ phụ vượt bậc mất Premium mà không bao giờ được nhắc."""
    return [h["id"] for h in kho.ds_ho_so(chu)]


def thu_tu_con(chu: str, hv: str) -> int | None:
    """Con `hv` là con thứ mấy (1…) trong nhà `chu` — theo thứ tự hồ sơ (con thêm trước được che trước khi vượt bậc)."""
    ids = nguoi_hoc(chu)
    return ids.index(hv) + 1 if hv in ids else None


def _thu_den(tao: dt.date, c: dict) -> dt.date:
    bat = _ngay(c.get("bat_luc"))
    if bat and tao < bat:                                     # có sẵn trước khi bật thu: ân hạn từ ngày bật
        return bat + dt.timedelta(days=int(c["an_han_ngay"]))
    return max(tao, bat or tao) + dt.timedelta(days=int(c["dung_thu_ngay"]))


def _xet(out: dict, c: dict, han, thu_den: dt.date, mien: bool) -> dict:
    """Từ hạn đã trả + hạn dùng thử → trạng thái (dùng chung cho một con và cho cả nhà)."""
    nay = hom_nay()
    if not c["bat"]:
        return {**out, "trang_thai": "tat", "den": "", "con_ngay": None}
    if mien:
        return {**out, "trang_thai": "mien", "den": "", "con_ngay": None}
    if han and han >= nay:
        den = max(han, thu_den)
        return {**out, "trang_thai": "hieu_luc", "den": den.isoformat(), "con_ngay": (den - nay).days}
    if thu_den >= nay:
        return {**out, "trang_thai": "dung_thu", "den": thu_den.isoformat(), "con_ngay": (thu_den - nay).days}
    den = max(d for d in (han, thu_den) if d)
    return {**out, "trang_thai": "het_han", "den": den.isoformat(), "con_ngay": (den - nay).days}


def trang_thai(hv: str, c: dict | None = None, hv_d: dict | None = None, goi: dict | None = None,
               lop_tra: set | None = None, goi_chu: dict | None = None) -> dict:
    """Trạng thái của MỘT hồ sơ con = gói GIA ĐÌNH của chủ nó. `goi` = gói cũ theo con (nếu có), `goi_chu` = gói của chủ;
    hạn = max hai cái (không làm mất tiền ai đã trả theo mô hình cũ). Các tham số sau `hv` để bảng admin đọc hàng loạt."""
    c = c or cau_hinh()
    hv_d = hv_d if hv_d is not None else (kho.doc_hv(hv) or {})
    goi = goi if goi is not None else doc_goi(hv)
    chu = hv_d.get("chu") or ""
    if chu and goi_chu is None:
        goi_chu = doc_goi(chu)
    goi_chu = goi_chu or {}
    han = max((d for d in (_han(goi), _han(goi_chu), _han_apple(chu, thu_tu_con(chu, hv) if chu else None, c)) if d), default=None)
    # Dùng thử tính theo ngày tạo tài khoản PHỤ HUYNH (một gói cho cả nhà): con thêm sau không mở thêm đợt dùng thử mới.
    tao = _ngay(((kho.doc_hv(chu) or {}) if chu else hv_d).get("tao_luc")) or _ngay(hv_d.get("tao_luc")) or hom_nay()
    thu_den = _thu_den(tao, c)
    mien = bool(goi.get("mien") or goi_chu.get("mien"))
    lt = _lop_tra(hv_d, lop_tra)
    out = {"hv": hv, "han": han.isoformat() if han else "", "dung_thu_den": thu_den.isoformat(), "mien": mien, "lop_tra": lt}
    if c["bat"] and not chu:
        # Bản ghi không phải hồ sơ con = học thử của giáo viên: không chặn.
        return {**out, "trang_thai": "mien", "an_han_hv": True, "den": "", "con_ngay": None}
    return _xet(out, c, han, thu_den, mien or bool(lt))


def trang_thai_gd(chu: str, c: dict | None = None, chu_d: dict | None = None, goi_map: dict | None = None,
                  con_ids: list | None = None) -> dict:
    """Trạng thái gói GIA ĐÌNH của phụ huynh `chu`: hạn = max(gói chủ, gói cũ của từng con); dùng thử tính từ ngày tạo tài
    khoản phụ huynh. (Miễn/«trả qua lớp» theo từng con nằm ở `trang_thai(con)`, không ở đây.)"""
    c = c or cau_hinh()
    chu_d = chu_d if chu_d is not None else (kho.doc_hv(chu) or {})
    if chu_d.get("chu"):
        # Được gọi bằng ID một hồ sơ con (vd hồ sơ đang học): gói và lời nhắc nâng bậc thuộc NGƯỜI CHỦ gói, không thuộc hồ sơ.
        chu, chu_d, con_ids = chu_d["chu"], kho.doc_hv(chu_d["chu"]) or {}, None
    if con_ids is None:
        con_ids = [h["id"] for h in kho.ds_ho_so(chu)] if kho.la_phu_huynh(chu_d) else []

    def goi_cua(i):
        return goi_map.get(i, {}) if goi_map is not None else doc_goi(i)
    han = max((d for d in (*(_han(goi_cua(i)) for i in [chu, *con_ids]), _han_apple(chu)) if d), default=None)
    thu_den = _thu_den(_ngay(chu_d.get("tao_luc")) or hom_nay(), c)
    mien = bool(goi_cua(chu).get("mien"))
    out = {"hv": chu, "han": han.isoformat() if han else "", "dung_thu_den": thu_den.isoformat(), "mien": mien}
    # Gói App Store theo BẬC số con: nhà đã nhiều con hơn bậc đang mua ⇒ con vượt bậc không hưởng Premium Apple (trang_thai từng con);
    # báo «cần nâng bậc» cho màn Gói / lúc thêm con. Không chặn thêm con (master 21/10).
    import iap_apple
    bac = iap_apple.bac_apple(chu, c) if chu else None
    so_hoc = len(con_ids) if kho.la_phu_huynh(chu_d) else len(nguoi_hoc(chu)) if chu else 0
    out["bac_apple"], out["can_nang_bac"] = bac, bool(bac and so_hoc > bac)
    return _xet(out, c, han, thu_den, mien)


def dang_thu(c: dict | None = None) -> bool:
    """Đang thu thật: công tắc bật VÀ máy chủ nhận được tiền. Thiếu env (vd. bị gỡ sau khi bật) thì KHÔNG chặn ai —
    chặn người học khi họ không có đường trả là lỗi tệ nhất có thể."""
    return bool((c or cau_hinh())["bat"]) and mo_thanh_toan()[0]


def bi_chan(hv: str) -> dict | None:
    """Trạng thái nếu người học này BỊ CHẶN học (hết hạn khi đang thu), không thì None."""
    c = cau_hinh()
    if not dang_thu(c):
        return None
    tt = trang_thai(hv, c)
    return tt if tt["trang_thai"] == "het_han" else None


KHOA_HET_S = 30          # khoá tự hết hạn nếu tiến trình chết giữa chừng (Vercel cắt hàm) — không kẹt vĩnh viễn
KHOA_CHO_S = 10          # chờ tối đa để lấy khoá; quá thì báo bận (webhook trả 5xx, SePay gửi lại)


def _khoa(ten: str):
    """Khoá đọc–sửa–ghi đơn/gói (Codex P1 #165: hai giao dịch cùng một đơn, hay hai đơn cùng một gia đình, tới cùng lúc thì mỗi bên đọc bản
    cũ rồi ghi đè nhau). Dùng CHUNG `luu_tru.khoa` (token chủ, so-và-xoá khi nhả); tiền tố `tt_khoa:` và hằng ở module này giữ như cũ.
    Không lấy được trong `KHOA_CHO_S` ⇒ RuntimeError — `nhan_gd` để bản ghi giao dịch thử lại được ngay."""
    return luu_tru.khoa(ten, tien_to="tt_khoa:", cho_s=KHOA_CHO_S, het_s=KHOA_HET_S)


def cong_han(hv: str, so_thang: int = 0, den_ngay: str = "", nguon: str = "", ghi_chu: str = "", mot_lan: bool = False) -> dict:
    """Cộng `so_thang` tháng cho gói GIA ĐÌNH (tính từ ngày hết hạn hiện tại nếu còn hạn — kể cả còn dùng thử, kể cả gói cũ
    của một con — không thì từ hôm nay), hoặc đặt thẳng `den_ngay` (quản trị gia hạn tay). `hv` = phụ huynh hoặc một con
    của họ; luôn ghi vào gói của CHỦ. Ghi lịch sử. → gói mới.
    Đọc–sửa–ghi trong khoá theo chủ (hai đơn cùng lúc không mất một lần cộng). `mot_lan`: lịch sử đã có đúng `nguon` (vd «don:<mã>»)
    thì KHÔNG cộng nữa — kích hoạt đơn chạy lại sau khi chết giữa chừng vẫn chỉ cộng một lần."""
    chu = chu_cua(hv)
    if not chu:
        raise ValueError("Không có tài khoản phụ huynh này")
    with _khoa(f"goi:{chu}"):
        return _cong_han(chu, so_thang, den_ngay, nguon, ghi_chu, mot_lan)


def _cong_han(chu: str, so_thang: int, den_ngay: str, nguon: str, ghi_chu: str, mot_lan: bool) -> dict:
    goi = doc_goi(chu)
    if mot_lan and nguon and any(x.get("nguon") == nguon for x in goi.get("lich_su") or []):
        return goi
    cu = _ngay(goi.get("han"))
    if den_ngay:
        moi = _ngay(den_ngay)
        if not moi:
            raise ValueError("Ngày hết hạn không hợp lệ (YYYY-MM-DD)")
    else:
        if so_thang not in range(1, 37):
            raise ValueError("Số tháng 1–36")
        tt = trang_thai_gd(chu, {**cau_hinh(), "bat": True})              # tính như đang bật để biết hạn thật
        goc = max(hom_nay(), _ngay(tt["den"]) or hom_nay()) if tt["trang_thai"] in ("hieu_luc", "dung_thu") else hom_nay()
        moi = cong_thang(goc, so_thang)
    goi["hv"] = chu
    goi["han"] = moi.isoformat()
    goi.setdefault("lich_su", []).append({"luc": _luc(), "tu": cu.isoformat() if cu else "", "den": goi["han"],
                                          "so_thang": so_thang or None, "nguon": nguon, "ghi_chu": ghi_chu[:200]})
    goi["lich_su"] = goi["lich_su"][-50:]
    _ghi_goi(goi)
    return goi


def dat_mien(hv: str, mien: bool, ghi_chu: str = "") -> dict:
    goi = doc_goi(hv)
    goi["mien"] = bool(mien)
    goi.setdefault("lich_su", []).append({"luc": _luc(), "nguon": "quan_tri", "ghi_chu": ("miễn phí" if mien else "bỏ miễn")
                                          + (f" — {ghi_chu[:160]}" if ghi_chu else "")})
    _ghi_goi(goi)
    return goi


def dat_lop_tra(ma_lop: str, bat: bool) -> dict:
    """Cờ «trả qua lớp / miễn phí» của một lớp (trường hoặc quản trị trả) — mọi người học thuộc lớp được miễn."""
    lop = kho.doc_lop(ma_lop)
    if not lop:
        raise ValueError("Không có lớp này")
    lop["tra_qua_lop"] = bool(bat)
    lop["sua_luc"] = kho.bay_gio()
    kho._ghi_json(kho._p_lop(lop["ma"]), lop)
    return lop


def nguoi_hoc_cua(chu: str) -> list[dict]:
    """Những người học mà tài khoản `chu` trả tiền cho: các con của phụ huynh."""
    return kho.ds_ho_so(chu) if kho.la_phu_huynh(chu) else []


# ---------------------------------------------------------------- đơn

def _p_don(ma: str):
    return kho.DU_LIEU / "tt_don" / f"{ma}.json"


def doc_don(ma: str) -> dict | None:
    ma = chuan_ma(ma)
    if not re.fullmatch(TIEN_TO + f"[{KY_TU}]{{{THAN_MA}}}", ma):
        return None
    p = _p_don(ma)
    try:
        d = json.loads(kho._doc(p)) if kho._co(p) else None
    except Exception:
        return None
    if d:
        kho.kiem_tk(d.get("chu"))          # cách ly gia đình: đơn nhà khác = đơn không có (KhongThay)
    return d


def _ghi_don(d: dict):
    d["sua_luc"] = _luc()
    kho._ghi_json(_p_don(d["ma"]), d)


def chuan_ma(s: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper())


def tao_don(chu: str, so_thang: int) -> dict:
    """Đơn gói GIA ĐÌNH mới của phụ huynh `chu` (tài khoản ĐANG ĐĂNG NHẬP — `kho.kiem_tk`). Số tiền = giá kỳ + phụ thu
    từ con thứ 6 × số tháng (theo số con hiện tại)."""
    mo, ly_do = mo_thanh_toan()
    if not mo:
        raise ValueError("Thanh toán sắp mở — " + ly_do)
    kho.kiem_tk(chu)                                 # cửa chung cách ly gia đình — tài khoản khác ⇒ KhongThay
    if chu_cua(chu) != chu:
        raise ValueError("Chỉ phụ huynh mới mua gói")
    so_con = len(kho.ds_ho_so(chu))
    if not so_con:
        raise ValueError("Thêm tên các con ở trang phụ huynh trước")
    c = cau_hinh()
    tien = tong_don(so_thang, so_con, c)
    for _ in range(20):
        ma = TIEN_TO + "".join(secrets.choice(KY_TU) for _ in range(THAN_MA))
        if luu_tru.ghi_neu_chua(_p_don(ma), kho.DU_LIEU, "{}"):          # giữ chỗ mã: hai đơn không trùng mã
            break
    else:
        raise RuntimeError("không sinh được mã đơn")
    d = {"ma": ma, "hv": chu, "chu": chu, "ten": kho.ten_hv(chu), "so_thang": so_thang, "so_tien": tien, "so_con": so_con,
         "phu_thu": phu_thu(so_con, c, "web")["tien_thang"] * so_thang, "da_nhan": 0,
         "trang_thai": "cho", "gd": [], "tao_luc": _luc()}
    _ghi_don(d)
    return d


def ds_don(gioi_han: int = 300) -> list[dict]:
    out = []
    for _p, s in kho._doc_het(kho.DU_LIEU / "tt_don"):
        try:
            d = json.loads(s)
        except Exception:
            continue
        if d.get("ma"):
            out.append(d)
    return sorted(out, key=lambda d: d.get("tao_luc", ""), reverse=True)[:gioi_han]


def ds_gd(gioi_han: int = 300) -> list[dict]:
    out = []
    for _p, s in kho._doc_het(kho.DU_LIEU / "tt_gd"):
        try:
            out.append(json.loads(s))
        except Exception:
            continue
    return sorted(out, key=lambda d: d.get("nhan_luc", ""), reverse=True)[:gioi_han]


def thong_tin_ck(don: dict) -> dict:
    """Nội dung chuyển khoản + link ảnh QR VietQR (qr.sepay.vn — trình duyệt tải, máy chủ không gọi)."""
    from urllib.parse import urlencode
    nh = ngan_hang() or {}
    qr = ("https://qr.sepay.vn/img?" + urlencode({"acc": nh["so_tk"], "bank": nh["ngan_hang"], "amount": don["so_tien"],
                                                 "des": don["ma"]})) if nh else ""
    return {**nh, "noi_dung": don["ma"], "so_tien": don["so_tien"], "qr": qr}


# ---------------------------------------------------------------- webhook SePay

def kiem_khoa(header: str | None) -> bool:
    """`Authorization: Apikey <khoá>` — so thời gian hằng; chưa đặt SEPAY_WEBHOOK_KEY thì luôn sai (không nhận gì)."""
    khoa = os.environ.get("SEPAY_WEBHOOK_KEY") or ""
    m = re.fullmatch(r"\s*apikey\s+(\S+)\s*", header or "", re.I)
    return bool(khoa and m) and hmac.compare_digest(m.group(1).encode(), khoa.encode())


def doc_gd(body) -> dict | None:
    """Payload SePay → giao dịch chuẩn hoá, sai dạng ⇒ None. Tên trường theo docs.sepay.vn/tich-hop-webhooks.html."""
    if not isinstance(body, dict):
        return None
    try:
        i, tien = int(body.get("id")), float(body.get("transferAmount"))
    except (TypeError, ValueError):
        return None
    if i <= 0 or tien < 0 or body.get("transferType") not in ("in", "out"):
        return None

    def s(k, n):
        v = body.get(k)
        return "" if v is None else str(v)[:n]
    return {"id": i, "gateway": s("gateway", 60), "transactionDate": s("transactionDate", 40),
            "accountNumber": s("accountNumber", 40), "code": s("code", 60), "content": s("content", 500),
            "transferType": body["transferType"], "transferAmount": int(round(tien)),
            "referenceCode": s("referenceCode", 100), "description": s("description", 500)}


def tim_ma(gd: dict) -> list[str]:
    """Mã đơn có trong giao dịch: `code` SePay đã tách (khi khai tiền tố AIIROB trên SePay), rồi nội dung/mô tả.
    Ngân hàng hay bỏ dấu cách/gạch, chèn chữ trước sau ⇒ so trên chuỗi chỉ còn chữ-số viết hoa."""
    out = []
    re_ma = re.compile(TIEN_TO + f"[{KY_TU}]{{{THAN_MA}}}")
    for src in (gd.get("code"), gd.get("content"), gd.get("description")):
        for m in re_ma.findall(chuan_ma(src or "")):
            if m not in out:
                out.append(m)
    return out


def _p_gd(i) -> "kho.pathlib.Path":
    return kho.DU_LIEU / "tt_gd" / f"{int(i)}.json"


def _ghi_gd(gd: dict):
    kho._ghi_json(_p_gd(gd["id"]), gd)


def nhan_gd(gd: dict) -> dict:
    """Xử lý MỘT giao dịch đã xác thực. Idempotent theo `id`: lần đầu ghi bằng SET NX; gửi lại mà lần trước đã xong ⇒
    `trung`; lần trước dở dang (trang_thai «moi» — chết giữa chừng) ⇒ xử lý tiếp. → {ket_qua, ma_don?}."""
    ban_ghi = {**gd, "trang_thai": "moi", "nhan_luc": _luc()}
    if not luu_tru.ghi_neu_chua(_p_gd(gd["id"]), kho.DU_LIEU, json.dumps(ban_ghi, ensure_ascii=False)):
        try:
            cu = json.loads(kho._doc(_p_gd(gd["id"])))
        except Exception:
            cu = {}
        if cu.get("trang_thai") != "moi":
            return {"ket_qua": "trung", "trang_thai": cu.get("trang_thai")}
        try:
            tuoi = (bay_gio().replace(tzinfo=None) - dt.datetime.fromisoformat(cu["nhan_luc"])).total_seconds()
        except (KeyError, TypeError, ValueError):
            tuoi = 1e9
        if tuoi < 60:                       # request khác đang xử lý đúng giao dịch này (SePay gửi trùng song song)
            return {"ket_qua": "trung", "trang_thai": "moi"}
        ban_ghi = cu
    try:
        return _khop(ban_ghi)
    except RuntimeError:
        # Bận khoá (request khác đang ghi cùng đơn/gói): webhook trả lỗi để SePay gửi lại — đặt lùi giờ nhận để lần gửi lại đó xử lý
        # NGAY, không bị coi là «request song song đang làm» (dưới 60 s ⇒ «trung» ⇒ 200 ⇒ khoản tiền không bao giờ được áp; Codex #211).
        _ghi_gd({**ban_ghi, "trang_thai": "moi", "nhan_luc": "2000-01-01T00:00:00"})
        raise


def _khop(g: dict) -> dict:
    if g["transferType"] != "in":
        g["trang_thai"] = "bo_qua"
        _ghi_gd(g)
        return {"ket_qua": "bo_qua"}
    don = None
    for ma in tim_ma(g):
        don = doc_don(ma)
        if don:
            break
    if not don or don.get("trang_thai") == "huy":
        g["trang_thai"] = "khong_khop"
        _ghi_gd(g)
        return {"ket_qua": "khong_khop"}
    return ap_vao_don(g, don)


def ap_vao_don(g: dict, don: dict, ghi_chu: str = "") -> dict:
    """Ghi tiền giao dịch `g` vào đơn. Đủ tiền (cộng dồn các lần chuyển) ⇒ kích hoạt MỘT lần; thiếu ⇒ chờ xử lý;
    đơn đã kích hoạt mà lại có tiền ⇒ `thua` (chuyển trùng — quản trị hoàn tiền tay).
    Trong khoá theo đơn, và ĐỌC LẠI đơn trong khoá: `don` truyền vào có thể đã cũ (đọc trước khi giao dịch song song ghi)."""
    with _khoa(f"don:{don['ma']}"):
        return _ap_vao_don(g, doc_don(don["ma"]) or don, ghi_chu)


def _ap_vao_don(g: dict, don: dict, ghi_chu: str) -> dict:
    if don.get("trang_thai") == "huy":
        # Đơn bị huỷ trong lúc giao dịch này chờ khoá (`_khop` kiểm «huy» TRƯỚC khoá, trên bản đọc cũ): không kích hoạt đơn đã huỷ —
        # giao dịch vào hàng «không khớp» như khi đơn đã huỷ từ trước, quản trị gắn tay / hoàn tiền.
        g["trang_thai"] = "khong_khop"
        _ghi_gd(g)
        return {"ket_qua": "khong_khop"}
    g["ma_don"] = don["ma"]
    if g["id"] in (don.get("gd") or []):                  # đã tính vào đơn này rồi (xử lý lại sau lỗi)
        g["trang_thai"] = "khop" if don["trang_thai"] == "da_tra" else "thieu"
        _ghi_gd(g)
        return {"ket_qua": g["trang_thai"], "ma_don": don["ma"]}
    if don["trang_thai"] == "da_tra":
        g["trang_thai"] = "thua"
        _ghi_gd(g)
        return {"ket_qua": "thua", "ma_don": don["ma"]}
    don.setdefault("gd", []).append(g["id"])
    don["da_nhan"] = int(don.get("da_nhan") or 0) + int(g["transferAmount"])
    if don["da_nhan"] < don["so_tien"]:
        don["trang_thai"] = "cho_xu_ly"
        _ghi_don(don)
        g["trang_thai"] = "thieu"
        _ghi_gd(g)
        return {"ket_qua": "thieu", "ma_don": don["ma"]}
    return _kich_hoat(don, g, ghi_chu)


def _kich_hoat(don: dict, g: dict | None, ghi_chu: str = "") -> dict:
    # Cộng hạn MỘT lần cho mỗi đơn, theo NGUỒN «don:<mã>» trong lịch sử gói (cong_han mot_lan, trong khoá theo chủ) — Codex P1 #165:
    # trước đây cờ tt_kich ghi TRƯỚC khi cộng, chết giữa hai bước thì lần SePay gửi lại thấy cờ, bỏ qua cộng hạn mà vẫn ghi «đã trả».
    # Cờ tt_kich nay ghi SAU khi cộng xong (đơn cũ hơn 50 lần gia hạn, lịch sử đã cắt bớt, vẫn được nó chặn).
    p_kich = kho.DU_LIEU / "tt_kich" / f"{don['ma']}.json"
    if not kho._co(p_kich):
        goi = cong_han(don["hv"], don["so_thang"], nguon=f"don:{don['ma']}", ghi_chu=ghi_chu, mot_lan=True)
        don["han_moi"] = goi["han"]
        luu_tru.ghi_neu_chua(p_kich, kho.DU_LIEU, json.dumps({"luc": _luc()}))
    don["trang_thai"], don["tra_luc"] = "da_tra", _luc()
    if ghi_chu:
        don["ghi_chu"] = ghi_chu[:200]
    _ghi_don(don)
    if g is not None:
        g["trang_thai"] = "khop"
        _ghi_gd(g)
    return {"ket_qua": "khop", "ma_don": don["ma"], "han": don.get("han_moi")}


# ---------------------------------------------------------------- quản trị xử lý tay

def kich_hoat_tay(ma_don: str, ghi_chu: str = "") -> dict:
    """Quản trị chấp nhận đơn (vd. thiếu vài nghìn phí ngân hàng) ⇒ kích hoạt như đã đủ tiền. Cùng khoá theo đơn với webhook."""
    with _khoa(f"don:{chuan_ma(ma_don)}"):
        return _kich_hoat_tay(ma_don, ghi_chu)


def _kich_hoat_tay(ma_don: str, ghi_chu: str) -> dict:
    don = doc_don(ma_don)
    if not don:
        raise ValueError("Không có đơn này")
    if don["trang_thai"] == "da_tra":
        raise ValueError("Đơn đã kích hoạt")
    if don["trang_thai"] == "huy":
        raise ValueError("Đơn đã huỷ")
    return _kich_hoat(don, None, ghi_chu or "quản trị kích hoạt tay")


def gan_gd(gd_id: int, ma_don: str) -> dict:
    """Giao dịch không khớp (khách ghi sai nội dung) → quản trị gắn vào đơn đúng."""
    p = _p_gd(gd_id)
    if not kho._co(p):
        raise ValueError("Không có giao dịch này")
    g = json.loads(kho._doc(p))
    if g.get("trang_thai") not in ("khong_khop", "moi"):
        raise ValueError("Chỉ gắn được giao dịch chưa khớp")
    don = doc_don(ma_don)
    if not don or don["trang_thai"] == "huy":
        raise ValueError("Không có đơn này (hoặc đơn đã huỷ)")
    return ap_vao_don(g, don, ghi_chu="quản trị gắn tay")


def danh_dau_gd(gd_id: int, ghi_chu: str = "") -> dict:
    """Đánh dấu giao dịch đã xử lý ngoài hệ thống (hoàn tiền, không phải tiền học…)."""
    p = _p_gd(gd_id)
    if not kho._co(p):
        raise ValueError("Không có giao dịch này")
    g = json.loads(kho._doc(p))
    g["trang_thai"], g["ghi_chu"], g["xu_ly_luc"] = "da_xu_ly", (ghi_chu or "")[:200], _luc()
    _ghi_gd(g)
    return g


def huy_don(ma_don: str) -> dict:
    """Quản trị huỷ đơn chưa trả. Cùng khoá theo đơn với webhook và ĐỌC LẠI trong khoá: trước đây đọc–sửa–ghi không khoá, nên huỷ đúng
    lúc tiền về thì bản «huy» (đọc trước khi webhook ghi «da_tra») ghi đè đơn vừa kích hoạt — gói đã cộng mà đơn hiện «đã huỷ»."""
    with _khoa(f"don:{chuan_ma(ma_don)}"):
        return _huy_don(ma_don)


def _huy_don(ma_don: str) -> dict:
    don = doc_don(ma_don)
    if not don:
        raise ValueError("Không có đơn này")
    if don["trang_thai"] == "da_tra":
        raise ValueError("Đơn đã kích hoạt, không huỷ được")
    don["trang_thai"] = "huy"
    _ghi_don(don)
    return don


# ---------------------------------------------------------------- bảng cho /admin

def bang_nguoi_hoc() -> list[dict]:
    """Mọi GIA ĐÌNH (phụ huynh có con) kèm trạng thái gói. Đọc hàng loạt: một lần MGET mỗi loại. `hv` = id phụ huynh."""
    c = cau_hinh()
    goi = {}
    for _p, s in kho._doc_het(kho.DU_LIEU / "tt_goi"):
        try:
            d = json.loads(s)
            goi[d["hv"]] = d
        except Exception:
            continue
    ds = kho.ds_hv()
    con_cua_chu: dict[str, list[str]] = {}
    for d in ds:
        if d.get("chu") and d.get("trang_thai") == "hoat_dong":
            con_cua_chu.setdefault(d["chu"], []).append(d["id"])
    out = []
    for d in ds:
        if d.get("chu") or d.get("trang_thai") != "hoat_dong" or not kho.la_phu_huynh(d) or not con_cua_chu.get(d["id"]):
            continue                                                   # chỉ phụ huynh đã có con
        ids = con_cua_chu[d["id"]]
        tt = trang_thai_gd(d["id"], c, d, goi, ids)
        pt = phu_thu(len(ids), c)
        out.append({**tt, "ten": d.get("ten") or d["id"], "chu_ten": "", "so_con": len(ids), "phu_thu_thang": pt["tien_thang"],
                    "con": [kho.ten_hv(i) for i in ids]})
    return out


async def xu_ly_admin(a, m: dict):
    """Lệnh /ws-admin tiền tố `tt_` (server.Admin chuyển sang). Mọi lệnh trả `tt_ds` (vẽ lại cả tab) hoặc `loi`.

      tt_ds                                       → tt_ds {cau_hinh, mo, ly_do, ngan_hang, bang_gia, nguoi_hoc, don, gd, lop}
      tt_cau_hinh {gia_thang?, gia_nam?, gia_app_thang?, gia_app_nam?, dung_thu_ngay?, an_han_ngay?, giam?, bat?, so_con_thuong?, gia_con_them?, them_app_phan_tram?}
      tt_gia_han {hv(phụ huynh), so_thang? | den_ngay?, ghi_chu?}     gia hạn tay gói gia đình
      tt_mien {hv(phụ huynh hoặc con), mien, ghi_chu?}   miễn phí cho cả nhà (hv = phụ huynh) hoặc một con
      tt_lop_tra {ma, bat}                         cờ «trả qua lớp / miễn phí» của lớp
      tt_kich_hoat {ma, ghi_chu?}                  chấp nhận đơn thiếu tiền
      tt_gan_gd {id, ma}                           gắn giao dịch không khớp vào đơn
      tt_xong_gd {id, ghi_chu?}                    đánh dấu giao dịch đã xử lý ngoài hệ thống
      tt_huy_don {ma}
    """
    loai = m.get("type")
    if loai not in ("tt_ds", "tt_cau_hinh", "tt_gia_han", "tt_mien", "tt_lop_tra", "tt_kich_hoat", "tt_gan_gd", "tt_xong_gd", "tt_huy_don"):
        return await a.gui({"type": "loi", "text": f"Lệnh lạ: {loai}"})
    try:
        # Lệnh có khoá đơn/gói (chờ tới KHOA_CHO_S bằng time.sleep) ⇒ chạy trong luồng, không chặn event loop của cả máy chủ.
        text, bang = await asyncio.to_thread(_lenh_admin, loai, m)
    except (ValueError, TypeError, RuntimeError) as e:
        return await a.gui({"type": "loi", "text": str(e)})
    await a.gui(bang)


def _lenh_admin(loai: str, m: dict) -> tuple[str, dict]:
    text = ""
    if loai == "tt_cau_hinh":
        ghi_cau_hinh({k: m[k] for k in ("gia_thang", "gia_nam", "gia_app_thang", "gia_app_nam", "dung_thu_ngay", "an_han_ngay", "giam", "bat",
                                        "so_con_thuong", "gia_con_them", "them_app_phan_tram") if k in m})
        text = "Đã lưu cấu hình thu tiền."
    elif loai == "tt_gia_han":
        g = cong_han(str(m.get("hv", "")), int(m.get("so_thang") or 0), str(m.get("den_ngay") or ""),
                     nguon="quan_tri", ghi_chu=str(m.get("ghi_chu") or ""))
        text = f"Đã gia hạn gói gia đình {kho.ten_hv(g['hv'])} tới {g['han']}."
    elif loai == "tt_mien":
        dat_mien(str(m.get("hv", "")), bool(m.get("mien")), str(m.get("ghi_chu") or ""))
        text = "Đã cập nhật miễn phí."
    elif loai == "tt_lop_tra":
        l = dat_lop_tra(str(m.get("ma", "")), bool(m.get("bat")))
        text = f"Lớp {l.get('ten') or l['ma']}: {'trả qua lớp — người học được miễn' if l['tra_qua_lop'] else 'người học tự trả'}."
    elif loai == "tt_kich_hoat":
        r = kich_hoat_tay(str(m.get("ma", "")), str(m.get("ghi_chu") or ""))
        text = f"Đã kích hoạt đơn {r['ma_don']}."
    elif loai == "tt_gan_gd":
        r = gan_gd(int(m.get("id")), str(m.get("ma", "")))
        text = {"khop": "Đã gắn và kích hoạt.", "thieu": "Đã gắn — đơn vẫn thiếu tiền, chờ xử lý."}.get(r["ket_qua"], "Đã gắn.")
    elif loai == "tt_xong_gd":
        danh_dau_gd(int(m.get("id")), str(m.get("ghi_chu") or ""))
        text = "Đã đánh dấu giao dịch đã xử lý."
    elif loai == "tt_huy_don":
        huy_don(str(m.get("ma", "")))
        text = "Đã huỷ đơn."
    return text, bang_admin(text)


def bang_admin(text: str = "") -> dict:
    c = cau_hinh()
    mo, ly_do = mo_thanh_toan()
    nh = ngan_hang()
    return {"type": "tt_ds", "cau_hinh": c, "mo": mo, "ly_do": ly_do, "khoa_webhook": bool(os.environ.get("SEPAY_WEBHOOK_KEY")),
            "ngan_hang": nh, "bang_gia": bang_gia(c), "nguoi_hoc": bang_nguoi_hoc(), "don": ds_don(), "gd": ds_gd(),
            "lop": [{"ma": l["ma"], "ten": l.get("ten") or l["ma"], "tra_qua_lop": bool(l.get("tra_qua_lop"))} for l in kho.ds_lop()],
            "webhook": (os.environ.get("BASE_URL") or "").rstrip("/") + "/api/sepay/webhook", **({"text": text} if text else {})}
