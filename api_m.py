"""API JSON cho APP DI ĐỘNG phụ huynh AiiRob (Expo) — `/api/m/<đường>`. Hợp đồng đầy đủ: docs/MOBILE.md.

Phiên app = token `oauth.ky(ai, "app", 180 ngày)` gửi qua `Authorization: Bearer`. Máy chủ KHÔNG giữ trạng thái phiên: đăng
xuất là app xoá token; đổi mật khẩu thì token cũ tự hết (dấu `mm` = băm của băm mật khẩu, xem `oauth.dau_tk`).
Mọi truy cập con đi qua cửa cách ly gia đình của tầng kho (`kho.con_cua` / `kho.ds_ho_so`): con nhà khác = 404.
Lỗi: `{"error": <mã>, "message": <câu tiếng Việt>}` + mã HTTP đúng. Khoá JSON camelCase.
Giọng nói AIVE (`giong_noi.py`, #228): đọc to chữ của bài đang học / nghe bé nói — cờ GIONG_NOI_BAT mặc định tắt.
Trò chuyện AI ở S6 và khoá gói (`hoi_thoai.py`, #235): LLM AIVE L1, chỉ Premium; cờ HOI_THOAI_BAT mặc định tắt.
Máy chủ gọi AI ở HAI chỗ (đổi luật «chỉ MCP» — Thanh 20/10/2026): AI nhận xét tuần (`ai_danh_gia.py`, Premium) và gia sư trong trang
học của app (`gia_su.py`, giới hạn lượt theo gói, thiếu khoá thì giả lập). Chấm điểm khi học trong app KHÔNG gọi AI (`hoc_app.py`).
"""
import asyncio
import contextlib
import json
import logging

from starlette.requests import Request
from starlette.responses import JSONResponse, Response

import kho
import luu_tru
import oauth

SONG_APP = 180 * 86400
H = {"Cache-Control": "no-store"}
log = logging.getLogger("api_m")


class Loi(Exception):
    def __init__(self, ma: str, thong_diep: str, http: int = 400):
        self.ma, self.thong_diep, self.http = ma, thong_diep, http


def _json(d, http: int = 200) -> JSONResponse:
    return JSONResponse(d, http, headers=H)


def _tra_loi(e: Loi) -> JSONResponse:
    return _json({"error": e.ma, "message": e.thong_diep}, e.http)


def _ph(tk: dict) -> dict:
    import loi_day
    ten = kho.ten_hv(tk["hv"])
    # `tenGoi` (#280) = tên ngắn cho lời chào, "" khi không đoán được; `ten` = tên tài khoản đầy đủ
    return {"id": tk["hv"], "ten": ten, "tenGoi": loi_day.ten_goi_ph(ten, tk["ten_dang_nhap"]), "tenDangNhap": tk["ten_dang_nhap"]}


def _phien(tk: dict, moi: bool) -> dict:
    ai = {"hv": tk["hv"], "mm": oauth.dau_tk(tk), "tk": tk["ten_dang_nhap"]}
    return {"token": oauth.ky(oauth.ai_cua(ai), "app", SONG_APP), "moi": moi, "ph": _ph(tk)}


def _xac_thuc(req: Request) -> dict:
    """Bearer → danh tính phụ huynh còn hiệu lực (và đặt danh tính cho tầng kho). Giáo viên ⇒ 403."""
    h = req.headers.get("authorization", "")
    tok = h[7:].strip() if h[:7].lower() == "bearer " else ""
    d = oauth.doc(tok, "app") if tok else None
    if not d or not oauth.con_hieu_luc(d):
        raise Loi("chua_dang_nhap", "Phiên đăng nhập đã hết. Đăng nhập lại nhé.", 401)
    ai = oauth.ai_cua(d)
    if ai.get("gv") or not ai.get("hv"):
        raise Loi("giao_vien", "Tài khoản giáo viên dùng trang web /giao-vien", 403)
    oauth.dat_danh_tinh(ai)
    return ai


async def _body(req: Request) -> dict:
    if req.method != "POST":
        return {}
    try:
        d = json.loads((await req.body()) or b"{}")
    except Exception:
        raise Loi("yeu_cau_sai", "Yêu cầu không đúng định dạng JSON")
    if not isinstance(d, dict):
        raise Loi("yeu_cau_sai", "Yêu cầu không đúng định dạng JSON")
    return d


def _s(d: dict, k: str) -> str:
    v = d.get(k)
    return v if isinstance(v, str) else ""


def _con_cua(id_: str, ghi: bool = False) -> dict:
    try:
        return kho.con_cua(id_, ghi=ghi)
    except kho.KhongThay:
        raise Loi("khong_thay", kho.LOI_KHONG_THAY, 404)


def _goi_con(hv: str, c: dict | None = None) -> dict | None:
    """Tóm tắt gói của một con; None khi chưa thu tiền (công tắc tắt / thiếu env) — cùng luật hiện khối gói trên web."""
    import thu_tien as tt
    c = c or tt.cau_hinh()
    if not tt.dang_thu(c):
        return None
    x = tt.trang_thai(hv, c)
    return {"trangThai": x["trang_thai"], "han": x["han"] or None, "den": x["den"] or None, "conNgay": x["con_ngay"],
            "mien": x["mien"]}


def _khoa(d: dict) -> dict:
    return {"ma": d["ma"], "ten": d["ten"], "ngay": d.get("ngay") or 0, "soNgay": d.get("so_ngay") or 0,
            "ngayXong": d.get("ngay_xong") or 0,                 # #292: số ngày / buổi đã xong (thanh tiến độ)
            "daHoc": bool(d.get("da_hoc")), "xong": bool(d.get("xong")), "lanCuoi": d.get("lan_cuoi") or "",
            # #331: môn (nhóm của khoá), độ tuổi, số phút dự kiến mỗi buổi — AiiLab chưa nhập thì None
            "mon": d.get("mon"), "tuoiTu": d.get("tuoi_tu"), "tuoiDen": d.get("tuoi_den"), "phutBuoi": d.get("phut_buoi")}


def _dang_hoc(con: dict, ds: list[dict]) -> list[dict]:
    """#275: các khoá con đang học (thứ tự thêm) — KHOA + điểm thưởng của khoá + buổi hiện tại (bài nói: chủ đề, câu con sẽ nói được).
    Khoá trong danh sách mà con không còn được học (gỡ quyền / bỏ xuất bản) thì không hiện."""
    import hoc_app
    import noi_chuyen
    theo = {d["ma"]: d for d in ds}
    diem = hoc_app.diem_khoa(con["id"])
    out = []
    for ma in kho.doc_dang_hoc(con["id"]):
        d = theo.get(ma)
        if d:
            out.append({**_khoa(d), "diem": diem.get(ma, 0), "buoi": noi_chuyen.tom_buoi_khoa(con, ma)})
    return out


def _the_con(con: dict, c_tt: dict | None) -> dict:
    import trang_phu_huynh as tph
    x = tph.tien_do_con(con)
    hien = _khoa(x["hien"]) if x["hien"] else None
    return {"id": con["id"], "ten": con["ten"], "avatar": con.get("avatar") or "",       # #284: "" = chữ cái đầu của tên
            "lop": [{"ma": l["ma"], "ten": l["ten"]} for l in (kho.doc_lop(m) for m in con.get("lop") or []) if l],
            # `chon` / `hien` = khoá học gần nhất (app bản cũ chỉ biết một khoá); `dangHoc` = mọi khoá đang học (#275)
            "chon": x["chon"], "hien": hien, "khoa": [_khoa(d) for d in x["ds"]], "lanCuoi": x["lan_cuoi"],
            "dangHoc": _dang_hoc(con, x["ds"]),
            "cauHoc": tph.cau_hoc(con["ten"], x["hien"]["ten"]) if x["hien"] else None,
            "goi": _goi_con(con["id"], c_tt), "diemThuong": _diem(con["id"])}


def _diem(hv: str) -> int:
    import hoc_app
    return hoc_app.diem_thuong(hv)


# ---------------------------------------------------------------- không cần đăng nhập

def _cau_hinh() -> dict:
    import dang_nhap_mxh
    import thu_tien as tt
    import ai_danh_gia
    import gia_su
    import giong_noi
    return {"oauth": dang_nhap_mxh.ds_bat(), "apple": True, "thuTien": tt.dang_thu(), "web": oauth.goc(), "mcp": oauth.goc() + "/mcp",
            "aiDanhGia": ai_danh_gia.bat(), "giaSu": {"bat": True, "giaLap": gia_su.gia_lap()},
            "giongNoi": {"bat": giong_noi.bat()}}


async def _dang_nhap(req: Request, b: dict) -> JSONResponse:
    ip = oauth.ip_cua(req)
    ten_dn = kho.chuan_ten_dn(_s(b, "dinhDanh"))
    if oauth.bi_khoa(ip, oauth.SAI_MA_IP) or oauth.bi_khoa("tk-ip:" + ip) or oauth.bi_khoa("tk:" + ten_dn):
        raise Loi("qua_nhieu_lan", "Nhập sai nhiều lần. Chờ 15 phút rồi thử lại.", 429)
    tk = kho.dang_nhap_tk(ten_dn, _s(b, "mk"))
    if not tk:
        for k in (ip, "tk-ip:" + ip, "tk:" + ten_dn):
            oauth.ghi_sai(k)
        raise Loi("sai_dang_nhap", "Sai email/số điện thoại hoặc mật khẩu.", 401)
    if tk["vai"] == "giao_vien":
        raise Loi("giao_vien", "Tài khoản giáo viên dùng trang web /giao-vien", 403)
    if not oauth.con_hieu_luc({"hv": tk.get("hv"), "mm": oauth.dau_tk(tk), "tk": tk["ten_dang_nhap"]}):
        raise Loi("bi_khoa", "Tài khoản đang bị khoá.", 403)
    return _json(_phien(tk, False))


async def _dang_ky(req: Request, b: dict) -> JSONResponse:
    """Đường đăng ký một bước của app bản cũ: chỉ còn SĐT. Email phải qua mã (`_dang_ky_email`, #310) — mọi email nhận cùng một câu."""
    if "@" in _s(b, "dinhDanh"):
        log.warning("dang_ky_cu_email")                       # đếm app bản cũ còn dùng; không ghi email
        raise Loi("can_ma_xac_nhan", oauth.CAN_MA_EMAIL)
    tk, ly_do = oauth.dang_ky_tk({"ten": _s(b, "ten"), "dinh_danh": _s(b, "dinhDanh"), "mat_khau": _s(b, "mk")},
                                 oauth.ip_cua(req))
    if not tk:
        raise Loi("dang_ky_loi", ly_do, 429 if "quá nhiều" in ly_do else 400)
    return _json(_phien(tk, True))


async def _dang_ky_email(req: Request, b: dict, buoc: str) -> JSONResponse:
    """#293: `dang-ky/gui-ma {email}` rồi `dang-ky/xac-nhan {email, ma, mk, ten?}`. Đường `dang-ky` cũ chỉ còn nhận SĐT."""
    import dang_ky_email as dk
    try:                                                      # SMTP + PBKDF2 đồng bộ ⇒ chạy trong luồng
        if buoc == "gui-ma":
            return _json(await asyncio.to_thread(dk.gui_ma, _s(b, "email"), oauth.ip_cua(req)))
        return _json(_phien(await asyncio.to_thread(dk.xac_nhan, _s(b, "email"), _s(b, "ma"), _s(b, "mk"), _s(b, "ten")), True))
    except dk.LoiDangKy as e:
        raise Loi(e.ma, e.thong_diep, e.http) from None


async def _oauth_apple(b: dict) -> JSONResponse:
    """Sign in with Apple (iOS): identity token + nonce gốc; máy chủ tự kiểm bằng JWKS công khai của Apple."""
    import dang_nhap_apple
    try:
        tk, moi = dang_nhap_apple.dang_nhap(_s(b, "identityToken")[:4000], _s(b, "nonce")[:200], _s(b, "ten")[:40])
    except ValueError as e:                                   # gồm LoiApple
        raise Loi("apple", str(e), 401)
    if tk.get("trang_thai") != "hoat_dong":
        raise Loi("bi_khoa", "Tài khoản đang bị khoá.", 403)
    return _json(_phien(tk, moi))


async def _oauth_doi(b: dict) -> JSONResponse:
    import dang_nhap_mxh
    ai, moi, ly_do = dang_nhap_mxh.doi_ma_app(_s(b, "ma"), _s(b, "verifier"))
    if not ai:
        raise Loi("ma_sai", ly_do, 401)
    tk = kho.doc_tk(ai["tk"])
    if not tk or tk.get("vai") == "giao_vien":
        raise Loi("ma_sai", "Mã đăng nhập không đúng hoặc đã hết hạn", 401)
    return _json(_phien(tk, moi))


# ---------------------------------------------------------------- cần đăng nhập

def _toi(ai: dict) -> dict:
    import trang_onboard
    tk = kho.doc_tk(ai["tk"]) if ai.get("tk") else None
    ob = kho.doc_ob(f"hv:{ai['hv']}")
    kn = trang_onboard.da_ket_noi(ob)
    import datetime as dt
    import iap_apple
    han = iap_apple.han_apple(ai["hv"])
    homnay = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date()
    return {"ph": _ph(tk or {"hv": ai["hv"], "ten_dang_nhap": ai.get("tk", "")}),
            "ketNoi": {"daKetNoi": kn, "client": ((ob.get("ket_noi") or {}).get("client") or None) if kn else None},
            "soCon": len(kho.ds_ho_so(ai["hv"])),
            # màn Xoá tài khoản: cách đăng nhập đã liên kết + gói App Store còn hạn (xoá tài khoản KHÔNG huỷ gói Apple — nhắc tự huỷ)
            "lienKet": sorted((tk or {}).get("lien_ket") or {}),
            "goiAppleDen": han.isoformat() if han and han >= homnay else None}


def _them_con(ai: dict, b: dict) -> dict:
    import trang_phu_huynh as tph
    moi, loi = tph.them_con(ai["hv"], _s(b, "ten"))
    if loi and not moi:
        raise Loi("them_con_loi", "; ".join(loi))
    # Không chặn thêm con; nhà vượt bậc gói App Store đang mua thì báo để app nhắc «cần nâng bậc» (master 21/10).
    import thu_tien as tt
    c = tt.cau_hinh()
    gd = tt.trang_thai_gd(ai["hv"], c) if tt.dang_thu(c) else {}
    return {"moi": [{"id": h["id"], "ten": h["ten"]} for h in moi], "loi": loi,
            "canNangBac": bool(gd.get("can_nang_bac")), "bacApple": gd.get("bac_apple")}


def _sua_ho_so(id_: str, b: dict) -> dict:
    """#284 `POST con/:id/ho-so {ten?, avatar?}` — đổi tên Rob gọi con / hình đại diện. Trường vắng mặt = giữ nguyên."""
    _con_cua(id_, ghi=True)
    for k in ("ten", "avatar"):
        if k in b and not isinstance(b[k], str):
            raise Loi("yeu_cau_sai", "Tên và hình đại diện phải là chữ.")
    if "ten" not in b and "avatar" not in b:
        raise Loi("yeu_cau_sai", "Chưa có gì để lưu.")
    try:
        c = kho.sua_ho_so(id_, ten=b.get("ten"), avatar=b.get("avatar"))
    except kho.KhongThay:
        raise Loi("khong_thay", kho.LOI_KHONG_THAY, 404) from None
    except ValueError as e:
        raise Loi("ho_so_sai", str(e)) from None
    return {"ok": True, "con": {"id": c["id"], "ten": c["ten"], "avatar": c.get("avatar") or ""}}


def _chon_khoa(ai: dict, id_: str, b: dict) -> dict:
    """#275: THÊM khoá vào danh sách đang học (đã có thì thôi). Mặc định cũng đặt làm khoá học gần nhất — app bản cũ gọi đường
    này để «đổi khoá» và chỉ đọc `chon` / `hien`; app mới gửi `chiThem: true` để giữ nguyên khoá «Học tiếp»."""
    import mcp_hoc
    _con_cua(id_, ghi=True)
    ma = _s(b, "ma")
    if b.get("chiThem") is True:
        d = next((x for x in mcp_hoc.ds_bai(id_) if x["ma"] == ma), None) if ma else None
        if not d:
            raise Loi("khong_chon_duoc", f"Không có khoá nào mã «{ma}» cho con này." if ma else "Thiếu mã khoá.")
    try:
        if b.get("chiThem") is True:
            kho.them_khoa(id_, d["ma"], gan=False)
            bao = f"Đã thêm khoá «{d['ten']}» ({d['ma']})."
        else:
            d, _doi, bao = mcp_hoc.chon_khoa(id_, ma, nem_loi=True)
            if not d:
                raise Loi("khong_chon_duoc", bao)
    except luu_tru.LoiLuu:                         # #289 đọc danh sách khoá lỗi ⇒ 503 `kho_loi`, chưa ghi gì
        raise
    except RuntimeError:                           # kho._khoa_dh: máy khác đang thêm / ngừng khoá của con này
        raise Loi("dang_ban", "Đang lưu khoá từ máy khác — thử lại sau vài giây nhé.", 503) from None
    return {"ok": True, "bao": bao, "ma": d["ma"], "dangHoc": kho.doc_dang_hoc(id_)}


def _ngung_khoa(ai: dict, id_: str, b: dict) -> dict:
    """#275: bỏ khoá khỏi danh sách đang học. Tiến độ GIỮ NGUYÊN — thêm lại là học tiếp. Khoá không có trong danh sách = không lỗi."""
    _con_cua(id_, ghi=True)
    ma = _s(b, "ma")
    if not ma:
        raise Loi("yeu_cau_sai", "Thiếu mã khoá.")
    try:
        kho.ngung_khoa(id_, ma)
    except luu_tru.LoiLuu:                         # #289
        raise
    except RuntimeError:                           # kho._khoa_dh: máy khác đang thêm / ngừng khoá của con này
        raise Loi("dang_ban", "Đang lưu khoá từ máy khác — thử lại sau vài giây nhé.", 503) from None
    return {"ok": True, "dangHoc": kho.doc_dang_hoc(id_)}


def _ma_khoa_yc(req: Request, b: dict | None) -> str | None:
    """#275: khoá app muốn học — `?khoa=<mã>` (mọi đường học), hoặc `maKhoa` trong thân POST. (Thân `khoa` là khoá chống gửi lại
    của `tra-loi` / `hoi-thoai` / `noi-chuyen` từ trước — KHÔNG phải mã khoá học.)"""
    v = req.query_params.get("khoa")
    if not v and b:
        v = _s(b, "maKhoa")
    v = (v or "").strip()
    return v[:80] or None


def _kiem_khoa(id_: str, ma: str, hoc: bool = False) -> None:
    """#275 (chạy trong luồng — có thể chờ khoá kho): khoá `ma` phải nằm trong danh sách đang học của con `id_`, không thì 409
    `khoa_chua_them`. `hoc` = con đang học khoá này ⇒ đặt làm khoá học gần nhất («Học tiếp»)."""
    _con_cua(id_)                                  # con nhà khác = 404 như mọi đường, trước khi đọc danh sách khoá
    if ma not in kho.doc_dang_hoc(id_):
        raise Loi("khoa_chua_them", "Khoá này chưa được thêm cho con — thêm khoá trước nhé.", 409)
    if hoc:
        try:
            kho.dat_khoa_gan(id_, ma)
        except luu_tru.LoiLuu:                     # #289
            raise
        except RuntimeError:                       # kho._khoa_dh: máy khác đang thêm / ngừng khoá
            raise Loi("dang_ban", "Rob đang bận một chút, mở lại sau vài giây nhé.", 503) from None


@contextlib.asynccontextmanager
async def _voi_khoa(id_: str, ma: str | None, hoc: bool = False):
    """Mở đường học của con `id_` theo khoá `ma` (None = khoá học gần nhất như app bản cũ). Contextvar đặt ở đây đi theo vào
    `asyncio.to_thread` bên trong (to_thread chép context)."""
    import hoc_app
    if ma:
        await asyncio.to_thread(_kiem_khoa, id_, ma, hoc)
    with hoc_app.voi_khoa(ma):
        yield


def _bao_cao(id_: str) -> dict:
    """#285 `GET con/:id/bao-cao` — báo cáo tuần cho Ba Mẹ (bao_cao.py), chỉ đọc, không gọi AI."""
    import bao_cao
    x = bao_cao.bao_cao(_con_cua(id_))
    x["tuan"]["onDuoc"] = not _het_han(id_)                          # hết hạn thì `on-cau` từ chối ⇒ app không hiện nút ôn (#329)
    return {**x, "khoa": [{**_khoa(k["d"]), "buoiCuaKhoa": k["buoiCuaKhoa"]} for k in x["khoa"]]}


async def _danh_gia(ai: dict, id_: str, lam_moi: bool) -> dict:
    """AI nhận xét tuần (ngoại lệ máy chủ gọi AI, chỉ Premium — ai_danh_gia.py). GET = bản tuần này (tạo nếu chưa có)."""
    import asyncio
    import ai_danh_gia as ag
    con = _con_cua(id_)
    try:
        return await asyncio.to_thread(ag.danh_gia, ai["hv"], con, lam_moi)
    except ag.LoiAi as e:
        raise Loi(e.ma, str(e), e.status)
    except RuntimeError as e:                      # luu_tru.khoa: request khác đang giữ lượt của nhà này
        raise Loi("dang_ban", str(e), 503)


# ---------------------------------------------------------------- học ngay trong app (hoc_app.py, gia_su.py)

def _het_han(id_: str) -> bool:
    import thu_tien
    return bool(thu_tien.bi_chan(id_))


def _het_han_luc(id_: str) -> str | None:
    """Ngày gói hết hạn ("YYYY-MM-DD") khi đang bị chặn — app nói «Premium hết hạn ngày 30/10» thay vì chỉ «hết hạn»."""
    import thu_tien
    chan = thu_tien.bi_chan(id_)
    return (chan.get("den") or None) if chan else None


def _hoc(ai: dict, id_: str) -> dict:
    """Trang học của một con: khoá, bước đang học (đã bỏ đáp án), điểm thưởng, lượt gia sư."""
    import gia_su
    import hoc_app
    import noi_chuyen
    con = _con_cua(id_)
    het_luc = _het_han_luc(id_)
    het = het_luc is not None or _het_han(id_)
    k = hoc_app.khoa_cua(con["id"]) if not het else None
    try:
        with kho.khoa_td(con["id"]):               # #254: đọc buổi đang dở, dựng buổi mới và ghi trong CÙNG khoá với tra_loi
            khoa, buoc, xong = hoc_app.buoc_cho_app(con, k) if k else (None, None, False)
            muc_tieu = hoc_app.muc_tieu_cho_app(con, k) if k else None
        return {"con": {"id": con["id"], "ten": con["ten"]}, "khoa": khoa, "buoc": buoc, "xongKhoa": xong, "hetHan": het, "hetHanLuc": het_luc,
                "diemThuong": hoc_app.diem_thuong(id_),                             # tổng của con (mọi khoá)
                "diemKhoa": hoc_app.diem_khoa(id_).get(k[0]["ma"], 0) if k else None,   # #291: điểm của khoá đang học
                "giaSu": gia_su.trang_thai(ai["hv"], id_),
                "mucTieuBuoi": muc_tieu,                                          # #245: chế độ nói chuyện với Rob
                "noiChuyen": bool(k) and noi_chuyen.ho_tro(k),                      # #246: khoá có phần nói chuyện rảnh tay
                **(noi_chuyen.cho_trang_hoc(con, k) if k else {})}                 # #249: buổi hiện tại cho trang học + Xong buổi chưa xem
    except luu_tru.LoiLuu:
        raise
    except RuntimeError:                           # kho.khoa_td (#254): buổi đang dở được ghi bởi lượt khác của con này
        raise Loi("dang_ban", "Rob đang bận một chút, mở lại sau vài giây nhé.", 503) from None


def _hoc_tra_loi(ai: dict, id_: str, b: dict) -> dict:
    import hoc_app
    con = _con_cua(id_, ghi=True)
    if _het_han(id_):
        raise Loi("het_han", "Gói học đã hết hạn — tiến độ vẫn giữ nguyên. Xem gói ở mục Cài đặt.", 402)
    try:
        if b.get("hocLai") is True:
            hoc_app.hoc_lai(con)
            return {"ok": True}
        return hoc_app.tra_loi(con, b)
    except hoc_app.LoiHoc as e:
        raise Loi(e.ma, e.thong_diep, e.http) from None
    except luu_tru.LoiLuu:
        raise
    except RuntimeError:                           # kho.khoa_td (#254): lượt khác của con này đang ghi tiến độ
        raise Loi("dang_ban", "Rob đang bận một chút, gửi lại sau vài giây nhé.", 503) from None


def _on_cau(id_: str, b: dict, tra_loi: bool) -> dict:
    """#329 ôn lại các câu con nói sai (on_cau.py): mở lượt ôn / chấm một câu. Không đụng buổi đang học."""
    import hoc_app
    import on_cau
    con = _con_cua(id_, ghi=True)
    if _het_han(id_):
        raise Loi("het_han", "Gói học đã hết hạn — tiến độ vẫn giữ nguyên. Xem gói ở mục Cài đặt.", 402)
    try:
        return on_cau.tra_loi(con, b) if tra_loi else on_cau.mo(con, b)
    except hoc_app.LoiHoc as e:
        raise Loi(e.ma, e.thong_diep, e.http) from None
    except luu_tru.LoiLuu:
        raise
    except RuntimeError:                           # kho.khoa_td (#254)
        raise Loi("dang_ban", "Rob đang bận một chút, gửi lại sau vài giây nhé.", 503) from None


async def _hoc_hoi(ai: dict, id_: str, b: dict) -> dict:
    import asyncio
    import gia_su
    con = _con_cua(id_, ghi=True)
    if _het_han(id_):
        raise Loi("het_han", "Gói học đã hết hạn — tiến độ vẫn giữ nguyên. Xem gói ở mục Cài đặt.", 402)
    try:
        return await asyncio.to_thread(gia_su.hoi, ai["hv"], con, _s(b, "noiDung"))
    except gia_su.LoiGiaSu as e:
        raise Loi(e.ma, e.thong_diep, e.http) from None


def _hoc_hoi_thoai(ai: dict, id_: str, b: dict) -> dict:
    """Một lượt trò chuyện AI (hoi_thoai.py) — Premium kiểm ở máy chủ."""
    import hoi_thoai
    con = _con_cua(id_, ghi=True)
    if _het_han(id_):
        raise Loi("het_han", "Gói học đã hết hạn — tiến độ vẫn giữ nguyên. Xem gói ở mục Cài đặt.", 402)
    try:
        return hoi_thoai.noi(ai["hv"], con, b)
    except hoi_thoai.LoiHoiThoai as e:
        raise Loi(e.ma, e.thong_diep, e.http) from None
    except luu_tru.LoiLuu:
        raise
    except RuntimeError as e:                      # luu_tru.khoa: lượt khác của con này đang ghi
        log.warning("hội thoại bận: %s", type(e).__name__)
        raise Loi("dang_ban", "Rob đang bận một chút, gửi lại sau vài giây nhé.", 503) from None


def _hoc_giao_vien(ai: dict, id_: str, b: dict) -> dict:
    """Rob giảng bài ở trang học rảnh tay (giao_vien.py, #318). Mọi gói; không ghi tiến độ."""
    import giao_vien
    con = _con_cua(id_, ghi=True)
    if _het_han(id_):
        raise Loi("het_han", "Gói học đã hết hạn — tiến độ vẫn giữ nguyên. Xem gói ở mục Cài đặt.", 402)
    try:
        return giao_vien.noi(ai["hv"], con, b)
    except giao_vien.LoiGiaoVien as e:
        raise Loi(e.ma, e.thong_diep, e.http) from None
    except luu_tru.LoiLuu:
        raise
    except RuntimeError as e:                      # luu_tru.khoa: lượt khác của con này đang chạy
        log.warning("giáo viên bận: %s", type(e).__name__)
        raise Loi("dang_ban", "Rob đang bận một chút, nói lại sau vài giây nhé.", 503) from None


def _hoc_noi_chuyen(ai: dict, id_: str, b: dict | None) -> dict:
    """Nói chuyện với Rob (noi_chuyen.py, #246): GET trạng thái buổi / POST một lượt nói. Mọi gói dùng được; hết hạn gói thì chặn như trang học."""
    import noi_chuyen
    con = _con_cua(id_, ghi=True)                  # GET cũng ghi (chốt danh sách mục tiêu lúc mở buổi)
    if _het_han(id_):
        raise Loi("het_han", "Gói học đã hết hạn — tiến độ vẫn giữ nguyên. Xem gói ở mục Cài đặt.", 402)
    try:
        return noi_chuyen.trang_thai(con) if b is None else noi_chuyen.noi(con, b, ai["hv"])
    except noi_chuyen.LoiNoiChuyen as e:
        raise Loi(e.ma, e.thong_diep, e.http) from None
    except luu_tru.LoiLuu:
        raise
    except RuntimeError as e:                      # luu_tru.khoa: lượt khác của con này đang ghi
        log.warning("nói chuyện bận: %s", type(e).__name__)
        raise Loi("dang_ban", "Rob đang bận một chút, nói lại sau vài giây nhé.", 503) from None


def _hoc_xong_buoi(ai: dict, id_: str, b: dict | None) -> dict:
    """#249 màn Xong buổi / Xong cả khoá: GET tổng kết buổi nói chuyện gần nhất; POST {buoi} đánh dấu đã xem."""
    import noi_chuyen
    con = _con_cua(id_, ghi=b is not None)
    try:
        if b is None:
            return noi_chuyen.xong_buoi(con)
        if not isinstance(b.get("buoi"), int) or isinstance(b.get("buoi"), bool):
            raise Loi("yeu_cau_sai", "Thiếu số buổi.", 400)
        return noi_chuyen.da_xem(con, b["buoi"])
    except noi_chuyen.LoiNoiChuyen as e:
        raise Loi(e.ma, e.thong_diep, e.http) from None
    except luu_tru.LoiLuu:
        raise
    except RuntimeError as e:                      # luu_tru.khoa: lượt khác của con này đang ghi
        log.warning("xong buổi bận: %s", type(e).__name__)
        raise Loi("dang_ban", "Rob đang bận một chút, thử lại sau vài giây nhé.", 503) from None


def _buoi_noi(ai: dict, id_: str, ma: str | None) -> dict:
    """#251 Hồ sơ con: danh sách buổi nói chuyện với Rob đã xong / trang một buổi (Rob nhận xét cho Ba Mẹ — L1 đọc bản chữ lời con,
    không ghi âm). Xem được cả khi gói hết hạn (chỉ đọc lại buổi đã học, không gọi L1)."""
    import noi_chuyen
    con = _con_cua(id_, ghi=ma is not None)        # trang một buổi ghi nhận xét vừa viết (tệp nx_buoi riêng)
    try:
        # gói hết hạn: vẫn đọc được buổi cũ, nhưng không gọi L1 viết nhận xét mới (chỉ bản đã lưu / dựng sẵn)
        return noi_chuyen.ds_buoi(con) if ma is None else noi_chuyen.chi_tiet_buoi(con, ma, ai["hv"], goi_l1=not _het_han(id_))
    except noi_chuyen.LoiNoiChuyen as e:
        raise Loi(e.ma, e.thong_diep, e.http) from None
    except luu_tru.LoiLuu:
        raise
    except RuntimeError as e:                      # luu_tru.khoa: lượt khác của con này đang ghi
        log.warning("buổi nói chuyện bận: %s", type(e).__name__)
        raise Loi("dang_ban", "Rob đang bận một chút, thử lại sau vài giây nhé.", 503) from None


def _hoc_lich_su(ai: dict, id_: str) -> dict:
    import gia_su
    import hoc_app
    con = _con_cua(id_)
    k = hoc_app.khoa_cua(id_)
    tin = gia_su.tin_cho_app(gia_su.lich_su(id_, k[0]["ma"])) if k else []
    return {"tin": tin, **gia_su.trang_thai(ai["hv"], con["id"])}


def _vao_lop(req: Request, ai: dict, id_: str, b: dict) -> dict:
    ip, ma = oauth.ip_cua(req), _s(b, "maLop")
    if oauth.bi_khoa(ip, oauth.SAI_MA_IP):
        raise Loi("qua_nhieu_lan", "Nhập sai nhiều lần. Chờ 15 phút rồi thử lại.", 429)
    con, ly_do = kho.con_vao_lop(ai["hv"], id_, ma)
    if not con:
        if ly_do == kho.LOI_KHONG_THAY:
            raise Loi("khong_thay", ly_do, 404)
        if ly_do == "Mã lớp không đúng":
            oauth.ghi_sai(ip, "lop:" + kho.chuan_ma(ma))
            raise Loi("ma_lop_sai", ly_do)
        raise Loi("lop_khong_vao_duoc", ly_do)
    return {"ok": True}


def _goi(ai: dict) -> dict:
    """Gói Premium GIA ĐÌNH (20/10): một gói cho cả nhà. `conHan` mỗi con = hạn gói gia đình (giữ cho app cũ)."""
    import thu_tien as tt
    c = tt.cau_hinh()
    co = tt.dang_thu(c)
    ds = kho.ds_ho_so(ai["hv"])
    pt = tt.phu_thu(len(ds), c, "app")
    gd = tt.trang_thai_gd(ai["hv"], c) if co else None
    import iap_apple
    return {"thuTien": co,
            # IAP iOS (iap_apple.py, env IAP_IOS=1): mã sản phẩm App Store đúng bậc số con của nhà này (None = quá bậc, liên hệ AiiLab)
            "iapIos": iap_apple.iap_ios_bat(), "sanPham": iap_apple.san_pham_cho(len(ds), c),
            "giaWeb": {"thang": c["gia_thang"], "nam": c["gia_nam"]},
            "giaApp": {"thang": c["gia_app_thang"], "nam": c["gia_app_nam"]},
            "gd": {"trangThai": gd["trang_thai"], "han": gd["han"] or None, "den": gd["den"] or None,
                   "conNgay": gd["con_ngay"], "mien": gd["mien"],
                   # gói App Store theo bậc số con: nhà nhiều con hơn bậc đang mua ⇒ con vượt bậc chưa có Premium, cần mua bậc cao hơn
                   "bacApple": gd.get("bac_apple"), "canNangBac": bool(gd.get("can_nang_bac"))} if gd else None,
            # phụ huynh từ con thứ 6: mỗi con thêm gia_con/tháng (giá app); app chỉ hiện khi thuTien
            "phuThu": {"tuCon": pt["tu_con"], "giaCon": pt["gia_con"], "soConThem": pt["so_con_them"], "tienThang": pt["tien_thang"]},
            "goi": [{"soThang": g["so_thang"], "soTien": g["so_tien"], "giam": g["giam"]} for g in tt.bang_gia(c)] if co else [],
            "con": [{"id": h["id"], "ten": h["ten"], **(_con_goi(h["id"], c) if co else {"conHan": None, "coPremium": None})} for h in ds]}


def _con_goi(hv: str, c: dict) -> dict:
    """Hạn + có Premium của MỘT con (con vượt bậc gói App Store thì không — server quyết, app chỉ hiện)."""
    import thu_tien as tt
    t = tt.trang_thai(hv, c)
    return {"conHan": t["han"] or None, "coPremium": t["trang_thai"] in ("hieu_luc", "dung_thu", "mien")}


def _goi_iap(ai: dict, b: dict) -> dict:
    """iOS (StoreKit 2): `{signedTransaction}` sau khi mua hoặc «Khôi phục giao dịch» — máy chủ tự xác minh JWS (iap_apple.py).
    Google Play chưa làm; chưa bật (IAP_IOS≠1) → 503."""
    import iap_apple
    if b.get("nen") == "android" or not iap_apple.iap_ios_bat():
        raise Loi("chua_bat", "Thanh toán trong ứng dụng chưa mở", 503)
    try:
        r = iap_apple.nhan_giao_dich(ai["hv"], b.get("signedTransaction"))
    except iap_apple.LoiIap as e:
        raise Loi(e.ma, e.thong_diep, e.http) from None
    return {**r, "goiGd": _goi(ai)["gd"]}


async def apple_thong_bao(req: Request):
    """POST /api/apple/thong-bao {signedPayload} — App Store Server Notifications V2 (khai URL ở App Store Connect cho cả Production và
    Sandbox). Chưa bật IAP_IOS → 503 để Apple gửi lại sau."""
    import iap_apple
    if not iap_apple.iap_ios_bat():
        return _tra_loi(Loi("chua_bat", "IAP iOS chưa bật", 503))
    try:
        b = await _body(req)
        return _json(await asyncio.to_thread(iap_apple.xu_ly_thong_bao, b.get("signedPayload")))
    except iap_apple.LoiIap as e:
        return _tra_loi(Loi(e.ma, e.thong_diep, e.http))
    except Loi as e:
        return _tra_loi(e)


def _xoa_tai_khoan(ai: dict, b: dict) -> dict:
    if b.get("dongY") is not True:
        raise Loi("can_dong_y", "Cần xác nhận đồng ý xoá tài khoản (dongY: true)")
    r = kho.xoa_tk_ph(ai["hv"])
    return {"ok": True, "daXoa": {"con": r["con"]}}


# ---------------------------------------------------------------- giọng nói AIVE (giong_noi.py, #228)

async def _than_am(req: Request, tran: int) -> bytes:
    """Thân request dạng byte, dừng đọc khi vượt `tran` (không nạp cả tệp lớn vào RAM)."""
    try:
        if int(req.headers.get("content-length") or 0) > tran:
            raise Loi("am_qua_dai", "Đoạn ghi âm dài quá — nói ngắn lại nhé.", 413)
    except ValueError:
        pass
    buf = bytearray()
    async for x in req.stream():
        buf += x
        if len(buf) > tran:
            raise Loi("am_qua_dai", "Đoạn ghi âm dài quá — nói ngắn lại nhé.", 413)
    return bytes(buf)


async def _giong(req: Request, ai: dict, p: list[str]) -> JSONResponse:
    import giong_noi as gn
    try:
        if p == ["giong", "doc"] and req.method == "POST":
            b = await _body(req)
            # app KHÔNG gửi câu: máy chủ lấy câu từ bước con đang học (con nhà khác = 404), lời Rob đã bỏ tên thật của con
            gn._kiem_bat()
            con = _con_cua(_s(b, "conId"))
            ht = _s(b, "nguon") in ("hoi_thoai", "giao_vien")          # câu AI gần như không lặp ⇒ cache ngắn
            async with _voi_khoa(con["id"], _ma_khoa_yc(req, b)):     # #275: câu của đúng khoá con đang học trên màn này
                chu = await asyncio.to_thread(gn.chu_cua_bai, con, _s(b, "nguon"),
                                              _s(b, "tinId" if ht or _s(b, "nguon") == "noi_chuyen" else "checkpointId"))
                san = None if _s(b, "nguon") != "noi_chuyen" else await asyncio.to_thread(gn.phan_san, con, _s(b, "tinId"))
            if san is not None:                                       # #244: câu có chữ con vừa nói
                r = await asyncio.to_thread(gn.doc_rieng, ai["hv"], chu, san, oauth.ip_cua(req))
            else:
                r = await asyncio.to_thread(gn.doc, ai["hv"], chu, oauth.ip_cua(req), gn.CACHE_TTL_HT if ht else gn.CACHE_TTL)
            return _json({"url": f"{oauth.goc()}/api/m/giong/am/{r['hash']}.mp3", "cache": r["cache"]})
        if p == ["giong", "nghe"] and req.method == "POST":
            gn._kiem_bat()                       # tắt thì khỏi đọc thân
            du_lieu = await _than_am(req, gn.TOI_DA_AM)
            return _json(await asyncio.to_thread(gn.nghe, ai["hv"], du_lieu, req.headers.get("content-type", ""),
                                                 req.query_params.get("ngonNgu") or "vi", oauth.ip_cua(req)))
    except gn.LoiGiong as e:
        raise Loi(e.ma, e.thong_diep, e.http) from None
    raise Loi("khong_co_duong", "Không có đường này", 404)


def _am_giong(req: Request, ten: str) -> Response:
    """GET/HEAD /api/m/giong/am/<hmac>.mp3 — chỉ phát bản đã sinh (cache). Không cần token để trình phát tải thẳng URL; tên là HMAC(BI_MAT)
    nên người ngoài không tự tính được từ câu. Hỗ trợ `Range` (AVPlayer trên iOS hỏi `bytes=0-1` trước khi phát)."""
    import giong_noi as gn
    b = gn.am(ten[:-4]) if ten.endswith(".mp3") else None
    if not b:
        raise Loi("khong_thay", "Không có bản đọc này", 404)
    n = len(b)
    h = {"Cache-Control": "private, max-age=86400", "Accept-Ranges": "bytes"}
    st, dau, cuoi = 200, 0, n - 1
    rg = req.headers.get("range", "")
    if rg.startswith("bytes=") and "," not in rg:
        a, _, z = rg[6:].strip().partition("-")
        try:
            if a:
                dau, cuoi = int(a), (min(int(z), n - 1) if z else n - 1)
            elif z:
                dau, cuoi = max(0, n - int(z)), n - 1
            ok = 0 <= dau <= cuoi < n
        except ValueError:
            ok = False
        if not ok:
            return Response(b"", 416, headers={**h, "Content-Range": f"bytes */{n}"})
        st = 206
        h["Content-Range"] = f"bytes {dau}-{cuoi}/{n}"
    phan = b[dau:cuoi + 1]
    h["Content-Length"] = str(len(phan))
    return Response(b"" if req.method == "HEAD" else phan, st, media_type="audio/mpeg", headers=h)


async def api(req: Request):
    try:
        duong = req.path_params.get("duong", "").strip("/")
        p = duong.split("/") if duong else []
        get, post = req.method == "GET", req.method == "POST"
        if len(p) >= 3 and p[:2] == ["giong", "am"] and req.method in ("GET", "HEAD"):
            return _am_giong(req, "/".join(p[2:]))
        if not (get or post):
            raise Loi("sai_phuong_thuc", "Phương thức không hỗ trợ", 405)
        # --- không cần đăng nhập
        if p == ["cau-hinh"] and get:
            return _json(_cau_hinh())
        if p == ["dang-nhap"] and post:
            return await _dang_nhap(req, await _body(req))
        if p == ["dang-ky"] and post:
            return await _dang_ky(req, await _body(req))
        if len(p) == 2 and p[0] == "dang-ky" and p[1] in ("gui-ma", "xac-nhan") and post:
            return await _dang_ky_email(req, await _body(req), p[1])
        if p == ["oauth", "doi"] and post:
            return await _oauth_doi(await _body(req))
        if p == ["oauth", "apple"] and post:
            return await _oauth_apple(await _body(req))
        # --- cần đăng nhập
        ai = _xac_thuc(req)
        if p and p[0] == "giong":
            return await _giong(req, ai, p)
        if p == ["toi"] and get:
            return _json(_toi(ai))
        if p == ["gia-dinh"] and get:
            import thu_tien as tt
            c = tt.cau_hinh()
            return _json({"con": [_the_con(h, c) for h in kho.ds_ho_so(ai["hv"])]})
        if p == ["con"] and post:
            return _json(_them_con(ai, await _body(req)))
        if len(p) == 3 and p[0] == "con" and post and p[2] == "khoa":
            return _json(await asyncio.to_thread(_chon_khoa, ai, p[1], await _body(req)))     # khoá kho (#275) chờ bằng sleep
        if p[:1] == ["con"] and p[2:] == ["khoa", "ngung"] and len(p) == 4 and post:
            return _json(await asyncio.to_thread(_ngung_khoa, ai, p[1], await _body(req)))
        if len(p) == 3 and p[0] == "con" and post and p[2] == "ho-so":
            return _json(await asyncio.to_thread(_sua_ho_so, p[1], await _body(req)))
        if len(p) == 3 and p[0] == "con" and post and p[2] == "lop":
            return _json(_vao_lop(req, ai, p[1], await _body(req)))
        if len(p) >= 3 and p[0] == "con" and p[2] in ("hoc", "buoi-noi"):
            b0 = (await _body(req)) if post else None
            async with _voi_khoa(p[1], _ma_khoa_yc(req, b0), hoc=p[2] == "hoc" and (p[3:] == [] or (post and p[3:] in (["tra-loi"], ["noi-chuyen"])))):
                return await _duong_hoc(req, ai, p, get, post, b0)
        if len(p) == 3 and p[0] == "con" and get and p[2] == "bao-cao":
            return _json(await asyncio.to_thread(_bao_cao, p[1]))
        if p[:1] == ["con"] and p[2:] in (["on-cau"], ["on-cau", "tra-loi"]) and post:
            return _json(await asyncio.to_thread(_on_cau, p[1], await _body(req), len(p) == 4))
        if len(p) == 3 and p[0] == "con" and p[2] == "danh-gia":
            return _json(await _danh_gia(ai, p[1], post and bool((await _body(req)).get("lamMoi"))))
        if len(p) == 3 and p[0] == "con" and p[2] == "aiigrow":      # liên kết AiiGrow (aiigrow_webhook.py)
            return _json(_aiigrow(p[1], (await _body(req)) if post else None))
        if p and p[0] == "ho-tro":                       # chat hỗ trợ (ho_tro.py)
            import ho_tro
            try:
                if p == ["ho-tro"] and get:
                    # ho_tro đọc–sửa–ghi trong luu_tru.khoa (chờ tối đa KHOA_CHO_S bằng time.sleep) ⇒ chạy trong luồng, không chặn loop
                    return _json(await asyncio.to_thread(ho_tro.xem_cua_toi, ai["hv"], req.query_params.get("sau") or None))
                if p == ["ho-tro", "chua-doc"] and get:
                    return _json({"n": ho_tro.so_chua_doc(ai["hv"])})
                if p == ["ho-tro", "gui"] and post:
                    b = await _body(req)
                    return _json(await asyncio.to_thread(ho_tro.gui, ai["hv"], b, ten_dn=ai.get("tk")))
            except ho_tro.LoiHoTro as e:
                raise Loi(e.ma, e.thong_diep, e.http) from None
            except RuntimeError as e:                  # luu_tru.khoa: lượt khác đang ghi hội thoại này
                raise Loi("dang_ban", str(e), 503) from None
        if p == ["goi"] and get:
            return _json(_goi(ai))
        if p == ["goi", "iap"] and post:
            b = await _body(req)
            return _json(await asyncio.to_thread(_goi_iap, ai, b))          # có khoá (luu_tru.khoa) — không chặn event loop
        if p == ["dang-xuat"] and post:
            return _json({"ok": True})
        if p == ["xoa-tai-khoan"] and post:
            return _json(_xoa_tai_khoan(ai, await _body(req)))
        raise Loi("khong_co_duong", "Không có đường này", 404)
    except Loi as e:
        return _tra_loi(e)
    except (luu_tru.LoiLuu, OSError):                  # Redis/đĩa lỗi (master #213 điểm 2: OSError từng ra 500) ⇒ 503 để thử lại
        return _json({"error": "kho_loi", "message": "Kho dữ liệu tạm lỗi. Thử lại sau ít phút."}, 503)


async def _duong_hoc(req: Request, ai: dict, p: list[str], get: bool, post: bool, b: dict | None):
    """`con/:id/hoc*` và `con/:id/buoi-noi*` — đã ở trong `_voi_khoa` (#275)."""
    if p[2] == "hoc":
        if len(p) == 3 and get:
            return _json(await asyncio.to_thread(_hoc, ai, p[1]))     # có thể chờ khoá tiến độ (#254) ⇒ không chặn event loop
        if p[3:] == ["tra-loi"] and post:
            # sync (kho + webhook AiiGrow khi xong buổi/phần) ⇒ thread, không chặn event loop (PR #224)
            return _json(await asyncio.to_thread(_hoc_tra_loi, ai, p[1], b))
        if p[3:] == ["hoi-thoai"] and post:
            return _json(await asyncio.to_thread(_hoc_hoi_thoai, ai, p[1], b))
        if p[3:] == ["giao-vien"] and post:
            return _json(await asyncio.to_thread(_hoc_giao_vien, ai, p[1], b))
        if p[3:] == ["noi-chuyen"] and (get or post):
            return _json(await asyncio.to_thread(_hoc_noi_chuyen, ai, p[1], b))
        if p[3:] == ["xong-buoi"] and (get or post):
            return _json(await asyncio.to_thread(_hoc_xong_buoi, ai, p[1], b))
        if p[3:] == ["hoi"] and post:
            return _json(await _hoc_hoi(ai, p[1], b))
        if p[3:] == ["hoi"] and get:
            return _json(_hoc_lich_su(ai, p[1]))
    elif len(p) in (3, 4) and get:                  # #251 Rob nhận xét buổi cho Ba Mẹ
        return _json(await asyncio.to_thread(_buoi_noi, ai, p[1], p[3] if len(p) == 4 else None))
    raise Loi("khong_co_duong", "Không có đường này", 404)

# ---------------------------------------------------------------- liên kết AiiGrow (app thưởng của Ba Mẹ)

def _aiigrow(id_: str, b: dict | None) -> dict:
    """GET → {ma: mã đã lưu | null}; POST {ma} → lưu «<mã gia đình>.<mã con>» (ma rỗng = bỏ liên kết). Con nhà khác = 404."""
    import aiigrow_webhook as aw
    if b is None:
        _con_cua(id_)
        return {"ma": aw.lien_ket(id_)}
    _con_cua(id_, ghi=True)
    try:
        return {"ma": aw.dat_lien_ket(id_, b.get("ma") if isinstance(b.get("ma"), str) else "")}
    except kho.KhongThay:
        raise Loi("khong_thay", kho.LOI_KHONG_THAY, 404) from None
    except ValueError as e:
        raise Loi("ma_sai", str(e)) from None
