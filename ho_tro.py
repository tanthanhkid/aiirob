"""Chat hỗ trợ trong app phụ huynh AiiRob (kiểu Reception) + hộp thư admin CHUNG nhiều app (AiiRob, AiiControl).

Mỗi phụ huynh một hội thoại với AiiLab: `ho_tro/<chủ>.json` = {id, app, phien_ban, nen, ngon_ngu, kich_hoat, trang_thai, last_at,
admin_xem, ph_xem, tin: [{id, vai, noi_dung, kich_hoat, luc}]}. Vai: ph (phụ huynh) | aiilab (admin) | ai | tu_dong (câu app tự nói
theo kịch bản kích hoạt: bỏ ngang màn gói, hỏi ý kiến, onboarding). Tin chào của kịch bản do app hiện sẵn, chỉ ghi khi phụ huynh trả
lời — hộp thư khỏi rác. Giờ dạng ISO UTC mili giây có «Z» (giống `Date.toISOString()` của app) để so chuỗi được.

Hộp thư admin `/admin/ho-tro` (cookie admin): app «aiirob» đọc kho này; app «aiicontrol» gọi sang máy chủ AiiControl
`/api/admin/ho-tro/*` bằng `Bearer ADMIN_MAT_KHAU` (cùng mật khẩu admin đặt trên Vercel hai dự án). Thiếu mật khẩu ⇒ báo «chưa nối».

Trả lời bằng AI: công tắc trong admin, mặc định TẮT; chỉ chạy khi công tắc bật VÀ có `AI_API_KEY` (dùng chung `ai_danh_gia._goi_ai`,
Gemini Flash-Lite). Tri thức mặc định: `knowledge.md`; admin sửa được, bản sửa lưu ở `ho_tro_cau_hinh.json`.
"""
import datetime as dt
import json
import os
import secrets

import httpx

import kho
import luu_tru

APP = "aiirob"
CAC_APP = ("aiirob", "aiicontrol")
KICH_HOAT = ("cai_dat", "nut_noi", "paywall", "y_kien", "onboarding")
TOI_DA_CHU = 2000
AI_TOI_DA_NGAY = 20
GIU_TIN = 500                                   # giữ 500 tin gần nhất mỗi hội thoại


class LoiHoTro(Exception):
    def __init__(self, ma: str, thong_diep: str, http: int = 400):
        super().__init__(thong_diep)
        self.ma, self.thong_diep, self.http = ma, thong_diep, http


def _gio() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _thu_muc():                                 # hàm: test đổi kho.DU_LIEU lúc chạy
    return kho.DU_LIEU / "ho_tro"


def _p(chu: str):
    return _thu_muc() / f"{kho.an_toan(chu)}.json"


def _p_cau_hinh():
    return kho.DU_LIEU / "ho_tro_cau_hinh.json"


def _doc(p) -> dict | None:
    s = luu_tru.doc(p, kho.DU_LIEU)
    try:
        return json.loads(s) if s else None
    except ValueError:
        return None


def _ghi(p, d: dict):
    luu_tru.ghi(p, kho.DU_LIEU, json.dumps(d, ensure_ascii=False))


def xoa_cua(chu: str) -> bool:
    """Xoá tài khoản phụ huynh thì xoá luôn hội thoại (kho.xoa_tk_ph gọi)."""
    return luu_tru.xoa(_p(chu), kho.DU_LIEU)


def _tin(t: dict) -> dict:
    return {"id": t["id"], "vai": t["vai"], "noiDung": t["noi_dung"], "kichHoat": t.get("kich_hoat"), "luc": t["luc"]}


# ---------------------------------------------------------------- cấu hình + tri thức

def tri_thuc_mac_dinh() -> str:
    try:
        return (kho.HERE / "knowledge.md").read_text(encoding="utf-8")
    except OSError:
        return ""


def cau_hinh() -> dict:
    import ai_danh_gia
    c = _doc(_p_cau_hinh()) or {}
    sua = c.get("tri_thuc") is not None
    return {"aiBat": bool(c.get("ai_bat")), "coKhoaAi": ai_danh_gia.bat(),
            "triThuc": c["tri_thuc"] if sua else tri_thuc_mac_dinh(), "triThucSua": sua}


def luu_cau_hinh(ai_bat=None, tri_thuc=..., ) -> dict:
    import ai_danh_gia
    c = _doc(_p_cau_hinh()) or {}
    if ai_bat is not None:
        if ai_bat and not ai_danh_gia.bat():
            raise LoiHoTro("chua_co_khoa", "Chưa có AI_API_KEY trên máy chủ — chưa bật được trả lời bằng AI", 409)
        c["ai_bat"] = bool(ai_bat)
    if tri_thuc is not ...:
        c["tri_thuc"] = None if tri_thuc is None else str(tri_thuc)[:20000]
    _ghi(_p_cau_hinh(), c)
    return cau_hinh()


# ---------------------------------------------------------------- phía app

def xem_cua_toi(chu: str, sau: str | None = None) -> dict:
    """App mở màn chat / poll tin mới (`sau` = giờ tin cuối app đã có). Đánh dấu phụ huynh đã xem."""
    import ai_danh_gia
    d = _doc(_p(chu))
    if not d:
        return {"id": None, "trangThai": "mo", "aiLamViec": False, "adminXemLuc": None, "tin": []}
    d["ph_xem"] = _gio()
    _ghi(_p(chu), d)
    tin = [t for t in d["tin"] if not sau or t["luc"] > sau]
    return {"id": d["id"], "trangThai": d["trang_thai"], "aiLamViec": cau_hinh()["aiBat"] and ai_danh_gia.bat(),
            "adminXemLuc": d.get("admin_xem"), "tin": [_tin(t) for t in tin]}


def so_chua_doc(chu: str) -> int:
    d = _doc(_p(chu))
    if not d:
        return 0
    moc = d.get("ph_xem") or ""
    return sum(1 for t in d["tin"] if t["vai"] in ("aiilab", "ai") and t["luc"] > moc)


def _them(d: dict, vai: str, noi_dung: str, kh: str | None) -> dict:
    t = {"id": secrets.token_hex(8), "vai": vai, "noi_dung": noi_dung, "kich_hoat": kh, "luc": _gio()}
    # cùng mili giây thì đẩy lên 1 ms để thứ tự và «sau=» luôn đúng
    if d["tin"] and t["luc"] <= d["tin"][-1]["luc"]:
        cu = dt.datetime.fromisoformat(d["tin"][-1]["luc"].replace("Z", "+00:00")) + dt.timedelta(milliseconds=1)
        t["luc"] = cu.isoformat(timespec="milliseconds").replace("+00:00", "Z")
    d["tin"] = (d["tin"] + [t])[-GIU_TIN:]
    return t


def gui(chu: str, b: dict, goi_ai=None, ten_dn: str | None = None) -> dict:
    """Phụ huynh gửi tin. `chao` = tin chào của kịch bản (ghi trước tin phụ huynh), `tiep` = câu app tự đáp ngay sau
    (vd hỏi ý kiến → cảm ơn + mời đánh giá); có `tiep` thì AI không chen vào."""
    noi_dung = str(b.get("noiDung") or "").strip()[:TOI_DA_CHU]
    if not noi_dung:
        raise LoiHoTro("trong", "Nhập nội dung tin nhắn")
    kh = b.get("kichHoat") if b.get("kichHoat") in KICH_HOAT else None
    meta = {k: (str(b.get(n) or "")[:20] or None) for k, n in (("phien_ban", "phienBan"), ("nen", "nen"), ("ngon_ngu", "ngonNgu"))}
    d = _doc(_p(chu)) or {"id": chu, "app": APP, "trang_thai": "mo", "tin": [], "tao_luc": _gio(), "kich_hoat": kh, **meta}
    moi = []
    chao = str(b.get("chao") or "").strip()[:500]
    tiep = str(b.get("tiep") or "").strip()[:500]
    if chao and kh:
        moi.append(_them(d, "tu_dong", chao, kh))
    moi.append(_them(d, "ph", noi_dung, kh))
    if tiep and kh:
        moi.append(_them(d, "tu_dong", tiep, kh))
    d.update({k: v for k, v in meta.items() if v})
    if ten_dn:
        d["ten_dn"] = ten_dn
    if kh:
        d["kich_hoat"] = kh
    d.update(trang_thai="mo", last_at=moi[-1]["luc"], ph_xem=moi[-1]["luc"])
    if not (tiep and kh):
        try:
            t = _tra_loi_ai(d, goi_ai)
            if t:
                moi.append(t)
                d["last_at"] = t["luc"]
        except Exception:                       # AI lỗi thì im lặng — AiiLab trả lời tay
            pass
    _ghi(_p(chu), d)
    return {"id": d["id"], "tin": [_tin(t) for t in moi]}


def prompt_ho_tro(tri_thuc: str, tin: list[dict]) -> str:
    ls = "\n".join(f"{t['vai']}: {t['noi_dung']}" for t in tin)
    return (
        "Bạn là nhân viên hỗ trợ của AiiLab cho app AiiRob (phụ huynh chọn khoá học cho con, con học cùng AI của gia đình).\n"
        "Chỉ trả lời dựa trên TRI THỨC dưới đây; không chắc thì nói AiiLab sẽ kiểm tra và trả lời sớm. Ngắn gọn (tối đa 4 câu), "
        "lịch sự, gọi người dùng là \"anh/chị\". Trả lời bằng đúng ngôn ngữ tin cuối của phụ huynh. Không hứa giảm giá, không xin mật khẩu.\n\n"
        f"TRI THỨC:\n{tri_thuc}\n\nHỘI THOẠI (ph = phụ huynh):\n{ls}\naiilab:")


def _tra_loi_ai(d: dict, goi_ai=None) -> dict | None:
    import ai_danh_gia
    c = cau_hinh()
    if not c["aiBat"] or not ai_danh_gia.bat():
        return None
    moc = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    if sum(1 for t in d["tin"] if t["vai"] == "ai" and t["luc"] > moc) >= AI_TOI_DA_NGAY:
        return None
    chu, _model = (goi_ai or ai_danh_gia._goi_ai)(prompt_ho_tro(c["triThuc"], d["tin"][-12:]))
    return _them(d, "ai", chu, None)


# ---------------------------------------------------------------- phía admin (app «aiirob»)

def ds_hoi_thoai(trang_thai: str | None = None) -> list[dict]:
    kq = []
    for _p_, s in kho._doc_het(_thu_muc()):
        try:
            d = json.loads(s or "")
        except ValueError:
            continue
        if trang_thai and d.get("trang_thai") != trang_thai:
            continue
        moc = d.get("admin_xem") or ""
        kq.append({"id": d["id"], "app": APP, "ten": kho.ten_hv(d["id"]) or "", "email": d.get("ten_dn") or "",
                   "trangThai": d.get("trang_thai", "mo"), "kichHoat": d.get("kich_hoat"), "phienBan": d.get("phien_ban"),
                   "nen": d.get("nen"), "ngonNgu": d.get("ngon_ngu"), "cuoi": (d["tin"][-1]["noi_dung"] if d["tin"] else ""),
                   "chuaDoc": sum(1 for t in d["tin"] if t["vai"] == "ph" and t["luc"] > moc), "luc": d.get("last_at")})
    return sorted(kq, key=lambda x: x["luc"] or "", reverse=True)[:200]


def _hoi_thoai(id_: str) -> dict:
    d = _doc(_p(id_))
    if not d:
        raise LoiHoTro("khong_thay", "Không thấy hội thoại", 404)
    return d


def chi_tiet(id_: str) -> dict:
    d = _hoi_thoai(id_)
    d["admin_xem"] = _gio()
    _ghi(_p(id_), d)
    return {"id": d["id"], "app": APP, "ten": kho.ten_hv(d["id"]) or "", "email": d.get("ten_dn") or "",
            "trangThai": d["trang_thai"], "kichHoat": d.get("kich_hoat"), "phienBan": d.get("phien_ban"), "nen": d.get("nen"),
            "ngonNgu": d.get("ngon_ngu"), "phXemLuc": d.get("ph_xem"), "tin": [_tin(t) for t in d["tin"]]}


def tra_loi(id_: str, noi_dung: str) -> dict:
    chu = str(noi_dung or "").strip()[:TOI_DA_CHU]
    if not chu:
        raise LoiHoTro("trong", "Nhập nội dung trả lời")
    d = _hoi_thoai(id_)
    t = _them(d, "aiilab", chu, None)
    d.update(last_at=t["luc"], admin_xem=t["luc"])
    _ghi(_p(id_), d)
    return _tin(t)


def danh_dau_xong(id_: str, xong: bool = True) -> dict:
    d = _hoi_thoai(id_)
    d["trang_thai"] = "xong" if xong else "mo"
    _ghi(_p(id_), d)
    return {"ok": True}


# ---------------------------------------------------------------- hộp thư chung: gọi sang AiiControl

def _aiic() -> tuple[str, str]:
    return ((os.environ.get("AIICONTROL_URL") or "https://aiicontrol.aiilab.vn").rstrip("/"),
            (os.environ.get("ADMIN_MAT_KHAU") or "").strip())


def goi_aiicontrol(phuong: str, duong: str, body: dict | None = None, tham_so: dict | None = None):
    goc, mk = _aiic()
    if not mk:
        raise LoiHoTro("chua_noi", "Chưa nối hộp thư AiiControl: đặt ADMIN_MAT_KHAU giống nhau trên Vercel hai dự án", 503)
    try:
        r = httpx.request(phuong, f"{goc}/api/admin/ho-tro/{duong}", params=tham_so, json=body, timeout=15,
                          headers={"authorization": f"Bearer {mk}"})
    except httpx.HTTPError:
        raise LoiHoTro("aiic_loi", "Không gọi được máy chủ AiiControl — thử lại sau", 502) from None
    j = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if r.status_code >= 400:
        raise LoiHoTro(j.get("error", "aiic_loi"), j.get("message", f"AiiControl trả lỗi {r.status_code}"), r.status_code)
    return j


async def api_admin(req):
    """`/admin/ho-tro/api/<app>/<đường>` (server.py kiểm cookie admin trước). Đường: ds · hoi-thoai/<id> ·
    hoi-thoai/<id>/tra-loi · hoi-thoai/<id>/xong · cau-hinh."""
    from starlette.responses import JSONResponse
    h = {"Cache-Control": "no-store"}
    try:
        app = req.path_params["app"]
        p = [x for x in req.path_params.get("duong", "").split("/") if x]
        post = req.method == "POST"
        b = {}
        if post:
            try:
                b = await req.json() or {}
            except ValueError:
                b = {}
        if app not in CAC_APP:
            raise LoiHoTro("khong_co", "Không có app này", 404)
        if app == "aiicontrol":
            q = dict(req.query_params)
            return JSONResponse(goi_aiicontrol(req.method, "/".join(p), b if post else None, q or None), headers=h)
        tt = req.query_params.get("trangThai") or None
        if p == ["ds"] and not post:
            return JSONResponse({"app": APP, "ds": ds_hoi_thoai(tt)}, headers=h)
        if len(p) == 2 and p[0] == "hoi-thoai" and not post:
            return JSONResponse(chi_tiet(p[1]), headers=h)
        if len(p) == 3 and p[0] == "hoi-thoai" and p[2] == "tra-loi" and post:
            return JSONResponse(tra_loi(p[1], b.get("noiDung")), headers=h)
        if len(p) == 3 and p[0] == "hoi-thoai" and p[2] == "xong" and post:
            return JSONResponse(danh_dau_xong(p[1], b.get("xong") is not False), headers=h)
        if p == ["cau-hinh"]:
            if post:
                return JSONResponse(luu_cau_hinh(b.get("aiBat"), b["triThuc"] if "triThuc" in b else ...), headers=h)
            return JSONResponse(cau_hinh(), headers=h)
        raise LoiHoTro("khong_co", "Không có đường này", 404)
    except LoiHoTro as e:
        return JSONResponse({"error": e.ma, "message": e.thong_diep}, e.http, headers=h)
