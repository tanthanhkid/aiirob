"""Chat hỗ trợ trong app phụ huynh AiiRob (kiểu Reception) + hộp thư admin CHUNG nhiều app (AiiRob, AiiControl).

Mỗi phụ huynh một hội thoại với AiiLab: `ho_tro/<chủ>.json` = {id, app, phien_ban, nen, ngon_ngu, kich_hoat, trang_thai, last_at,
admin_xem, ph_xem, tin: [{id, vai, noi_dung, kich_hoat, luc}]}. Vai: ph (phụ huynh) | aiilab (admin) | tu_dong (câu app tự nói
theo kịch bản kích hoạt: bỏ ngang màn gói, hỏi ý kiến, onboarding). Tin chào của kịch bản do app hiện sẵn, chỉ ghi khi phụ huynh trả
lời — hộp thư khỏi rác. Giờ dạng ISO UTC mili giây có «Z» (giống `Date.toISOString()` của app) để so chuỗi được.

Hộp thư admin `/admin/ho-tro` (cookie admin): app «aiirob» đọc kho này; app «aiicontrol» gọi sang máy chủ AiiControl
`/api/admin/ho-tro/*` bằng `Bearer ADMIN_MAT_KHAU` (cùng mật khẩu admin đặt trên Vercel hai dự án). Thiếu mật khẩu ⇒ báo «chưa nối».

Chỉ người của AiiLab trả lời — không có trả lời bằng AI (Thanh 20/10: «ko cần chức năng trả lời AI»).
"""
import asyncio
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


# ---------------------------------------------------------------- phía app

# Mọi hàm ĐỌC–SỬA–GHI hội thoại chạy trong khoá theo hội thoại (Codex P1 #180): app poll 5 giây/lần ghi `ph_xem` trên bản đọc cũ
# từng ghi đè mất tin vừa gửi / vừa trả lời giữa lúc đọc và lúc ghi.
def xem_cua_toi(chu: str, sau: str | None = None) -> dict:
    with luu_tru.khoa(f"ho_tro:{chu}"):
        return _xem_cua_toi(chu, sau)


def _xem_cua_toi(chu: str, sau: str | None = None) -> dict:
    """App mở màn chat / poll tin mới (`sau` = giờ tin cuối app đã có). Đánh dấu phụ huynh đã xem."""
    d = _doc(_p(chu))
    if not d:
        return {"id": None, "trangThai": "mo", "adminXemLuc": None, "tin": []}
    d["ph_xem"] = _gio()
    _ghi(_p(chu), d)
    tin = [t for t in d["tin"] if not sau or t["luc"] > sau]
    return {"id": d["id"], "trangThai": d["trang_thai"],
            "adminXemLuc": d.get("admin_xem"), "tin": [_tin(t) for t in tin]}


def so_chua_doc(chu: str) -> int:
    d = _doc(_p(chu))
    if not d:
        return 0
    moc = d.get("ph_xem") or ""
    return sum(1 for t in d["tin"] if t["vai"] == "aiilab" and t["luc"] > moc)


def _them(d: dict, vai: str, noi_dung: str, kh: str | None) -> dict:
    t = {"id": secrets.token_hex(8), "vai": vai, "noi_dung": noi_dung, "kich_hoat": kh, "luc": _gio()}
    # cùng mili giây thì đẩy lên 1 ms để thứ tự và «sau=» luôn đúng
    if d["tin"] and t["luc"] <= d["tin"][-1]["luc"]:
        cu = dt.datetime.fromisoformat(d["tin"][-1]["luc"].replace("Z", "+00:00")) + dt.timedelta(milliseconds=1)
        t["luc"] = cu.isoformat(timespec="milliseconds").replace("+00:00", "Z")
    d["tin"] = (d["tin"] + [t])[-GIU_TIN:]
    return t


def gui(chu: str, b: dict, ten_dn: str | None = None) -> dict:
    with luu_tru.khoa(f"ho_tro:{chu}"):
        return _gui(chu, b, ten_dn)


def _gui(chu: str, b: dict, ten_dn: str | None = None) -> dict:
    """Phụ huynh gửi tin. `chao` = tin chào của kịch bản (ghi trước tin phụ huynh), `tiep` = câu app tự đáp ngay sau
    (vd hỏi ý kiến → cảm ơn + mời đánh giá)."""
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
    _ghi(_p(chu), d)
    return {"id": d["id"], "tin": [_tin(t) for t in moi]}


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
    with luu_tru.khoa(f"ho_tro:{id_}"):
        return _chi_tiet(id_)


def _chi_tiet(id_: str) -> dict:
    d = _hoi_thoai(id_)
    d["admin_xem"] = _gio()
    _ghi(_p(id_), d)
    return {"id": d["id"], "app": APP, "ten": kho.ten_hv(d["id"]) or "", "email": d.get("ten_dn") or "",
            "trangThai": d["trang_thai"], "kichHoat": d.get("kich_hoat"), "phienBan": d.get("phien_ban"), "nen": d.get("nen"),
            "ngonNgu": d.get("ngon_ngu"), "phXemLuc": d.get("ph_xem"), "tin": [_tin(t) for t in d["tin"]]}


def tra_loi(id_: str, noi_dung: str) -> dict:
    with luu_tru.khoa(f"ho_tro:{id_}"):
        return _tra_loi(id_, noi_dung)


def _tra_loi(id_: str, noi_dung: str) -> dict:
    chu = str(noi_dung or "").strip()[:TOI_DA_CHU]
    if not chu:
        raise LoiHoTro("trong", "Nhập nội dung trả lời")
    d = _hoi_thoai(id_)
    t = _them(d, "aiilab", chu, None)
    d.update(last_at=t["luc"], admin_xem=t["luc"])
    _ghi(_p(id_), d)
    return _tin(t)


def danh_dau_xong(id_: str, xong: bool = True) -> dict:
    with luu_tru.khoa(f"ho_tro:{id_}"):
        return _danh_dau_xong(id_, xong)


def _danh_dau_xong(id_: str, xong: bool = True) -> dict:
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
    hoi-thoai/<id>/tra-loi · hoi-thoai/<id>/xong."""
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
            return JSONResponse(await asyncio.to_thread(chi_tiet, p[1]), headers=h)   # có khoá — không chặn event loop
        if len(p) == 3 and p[0] == "hoi-thoai" and p[2] == "tra-loi" and post:
            return JSONResponse(await asyncio.to_thread(tra_loi, p[1], b.get("noiDung")), headers=h)
        if len(p) == 3 and p[0] == "hoi-thoai" and p[2] == "xong" and post:
            return JSONResponse(await asyncio.to_thread(danh_dau_xong, p[1], b.get("xong") is not False), headers=h)
        raise LoiHoTro("khong_co", "Không có đường này", 404)
    except LoiHoTro as e:
        return JSONResponse({"error": e.ma, "message": e.thong_diep}, e.http, headers=h)
    except RuntimeError as e:                          # luu_tru.khoa: lượt khác đang ghi hội thoại này ⇒ 503 như phía app, không 500
        return JSONResponse({"error": "dang_ban", "message": str(e)}, 503, headers=h)
