"""Kịch bản KIẾN THỨC (schema bản 2): tài chính, y tế… dạy bằng nhiều ngôn ngữ.

Khác bài luyện nói (schema bản 1, mỗi nút là một câu `muc_tieu` phải nói ra) ở chỗ: môn học
là kiến thức, còn ngôn ngữ chỉ là ngôn ngữ DẠY. Mỗi nút có:

    id, ten, muc_tieu_hoc          — mục tiêu đo được
    kien_thuc  [{id: K1, noi_dung, nguon?}]   — nguồn chân lý; ChatGPT diễn đạt lại nhưng không bịa thêm
    diem_kiem  [{id: C1, loai, de, …, dap_an}] — chấm theo MÃ ở server, nên kết quả không đổi theo ngôn ngữ
    thuat_ngu  [{goc, dich: {en: …}}]        — bản dịch đã duyệt; ChatGPT phải dùng đúng
    gioi_han, phuong_phap?, mo_phong?

Chữ nhiều ngôn ngữ là `{"vi": "...", "en": "..."}`; chuỗi trơn nghĩa là ngôn ngữ nguồn của khoá.
Chữ nào phải dịch sẵn và duyệt (đề điểm kiểm, thuật ngữ, khối an toàn) thì thiếu bản dịch là
THIẾU — `chu()` trả None, người gọi quyết định chặn hay không. Kiến thức gốc thì ChatGPT dịch
lúc dạy, nên `chu_hoac_nguon()` rơi về ngôn ngữ nguồn.
"""
import re

import bieu_thuc

LOAI_DIEM_KIEM = ("trac_nghiem", "tinh_so", "sap_xep", "ghep_cap", "dien_cho_trong")
LINH_VUC = ("tai_chinh", "y_te", "khac")
CHINH_SACH_CHUA_DICH = ("chan", "hien_nguon")     # điểm kiểm chưa có bản dịch đã duyệt: ẩn, hay hiện bằng ngôn ngữ nguồn
NGUON_MAC_DINH = "vi"


# ---------------------------------------------------------------- nhận dạng

def la_kien_thuc(sp_hoac_gt: dict | None) -> bool:
    """Sản phẩm (hoặc giáo trình) có phải kịch bản kiến thức không. Sản phẩm cũ không có
    trường `kieu` là bài luyện nói — ba bài tiếng Anh đang chạy không phải sửa gì."""
    if not sp_hoac_gt:
        return False
    if sp_hoac_gt.get("kieu"):
        return sp_hoac_gt["kieu"] == "kien_thuc"
    gt = sp_hoac_gt.get("giaotrinh", sp_hoac_gt) or {}
    return any("diem_kiem" in n for n in gt.get("nut", []) if isinstance(n, dict))


def nguon_cua(sp: dict) -> str:
    return sp.get("ngon_ngu_nguon") or NGUON_MAC_DINH


def ho_tro_cua(sp: dict) -> list[str]:
    ds = [l for l in (sp.get("ngon_ngu_ho_tro") or []) if isinstance(l, str) and l]
    n = nguon_cua(sp)
    return ds if n in ds else [n, *ds]


def da_duyet(sp: dict, lang: str) -> bool:
    """Ngôn ngữ đã được admin DUYỆT bản dịch chưa. Bản dịch nháp (LLM dịch, chưa ai đọc) có
    thể nằm sẵn trong kịch bản, nhưng không được chạm tới học viên: đề dịch sai là chấm oan."""
    return lang == nguon_cua(sp) or lang in (sp.get("ngon_ngu_ho_tro") or [])


def chuan_lang(lang: str | None, sp: dict) -> str:
    """`en-US` → `en`. Trống thì lấy ngôn ngữ nguồn."""
    l = (lang or "").strip().lower().replace("_", "-").split("-")[0]
    return l if re.fullmatch(r"[a-z]{2,3}", l or "") else nguon_cua(sp)


# ---------------------------------------------------------------- chữ theo ngôn ngữ

def chu(x, lang: str, nguon: str) -> str | None:
    """Chữ ở đúng `lang`, hoặc None khi chưa có bản dịch."""
    if x is None:
        return None
    if isinstance(x, str):
        return x if lang == nguon else None
    if isinstance(x, dict):
        v = x.get(lang)
        return v if isinstance(v, str) and v.strip() else None
    return None


def chu_hoac_nguon(x, lang: str, nguon: str) -> str:
    v = chu(x, lang, nguon)
    if v is not None:
        return v
    return chu(x, nguon, nguon) or ""


def _cac_chu(x) -> list[str]:
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        return [v for v in x.values() if isinstance(v, str)]
    return []


def _co_chu(x, nguon: str) -> bool:
    return bool((chu(x, nguon, nguon) or "").strip())


# ---------------------------------------------------------------- truy xuất

def nut_theo_id(gt: dict, nut_id: str) -> tuple[int, dict | None]:
    for i, n in enumerate(gt.get("nut", [])):
        if n.get("id") == nut_id:
            return i, n
    return -1, None


def diem_kiem_theo_id(nut: dict, dk_id: str) -> dict | None:
    return next((d for d in nut.get("diem_kiem", []) if d.get("id") == dk_id), None)


def mo_phong_theo_id(nut: dict, mp_id: str) -> dict | None:
    return next((m for m in nut.get("mo_phong", []) or [] if m.get("id") == mp_id), None)


# ---------------------------------------------------------------- dịch: phần nào còn thiếu

def _chu_can_dich_cua_dk(d: dict) -> list[tuple[str, object]]:
    out = [(f"{d.get('id')}.de", d.get("de"))]
    for x in d.get("lua_chon", []) or []:
        out.append((f"{d.get('id')}.lua_chon.{x.get('id')}", x.get("noi_dung")))
    for k in ("muc", "trai", "phai"):
        for x in d.get(k, []) or []:
            out.append((f"{d.get('id')}.{k}.{x.get('id')}", x.get("noi_dung")))
    if d.get("don_vi") is not None:
        out.append((f"{d.get('id')}.don_vi", d.get("don_vi")))
    if d.get("giai_thich") is not None:
        out.append((f"{d.get('id')}.giai_thich", d.get("giai_thich")))
    return out


def dk_du_ban_dich(d: dict, lang: str, nguon: str) -> bool:
    """Điểm kiểm đã có đủ bản dịch đã duyệt ở `lang` chưa (đề, lựa chọn, đơn vị…).
    `dien_cho_trong` còn cần đáp án ở đúng ngôn ngữ, vì học viên gõ chữ."""
    if lang == nguon:
        return True
    if any(chu(x, lang, nguon) is None for _, x in _chu_can_dich_cua_dk(d)):
        return False
    if d.get("loai") == "dien_cho_trong":
        da = d.get("dap_an")
        return isinstance(da, dict) and bool(da.get(lang))
    return True


def thieu_ban_dich(sp: dict, gt: dict, lang: str) -> list[str]:
    """Danh sách chỗ còn thiếu bản dịch sang `lang` — cho màn duyệt ở /admin."""
    nguon = nguon_cua(sp)
    if lang == nguon:
        return []
    out = []
    if sp.get("an_toan") and chu(sp["an_toan"], lang, nguon) is None:
        out.append("an_toan")
    for n in gt.get("nut", []):
        nid = n.get("id")
        if chu(n.get("ten"), lang, nguon) is None:
            out.append(f"{nid}.ten")
        for t in n.get("thuat_ngu", []) or []:
            if not (t.get("dich") or {}).get(lang):
                out.append(f"{nid}.thuat_ngu.{t.get('goc')}")
        for d in n.get("diem_kiem", []):
            for duong, x in _chu_can_dich_cua_dk(d):
                if chu(x, lang, nguon) is None:
                    out.append(f"{nid}.{duong}")
            if d.get("loai") == "dien_cho_trong" and not (isinstance(d.get("dap_an"), dict) and d["dap_an"].get(lang)):
                out.append(f"{nid}.{d.get('id')}.dap_an")
        for m in n.get("mo_phong", []) or []:
            for b in m.get("bien", []):
                if chu(b.get("nhan"), lang, nguon) is None:
                    out.append(f"{nid}.mo_phong.{m.get('id')}.{b.get('ten')}")
            for k in m.get("ket_qua", []):
                if chu(k.get("nhan"), lang, nguon) is None:
                    out.append(f"{nid}.mo_phong.{m.get('id')}.{k.get('id')}")
    return out


# ---------------------------------------------------------------- cổng chặn

def _kiem_dk(d: dict, nid: str, nguon: str) -> list[str]:
    loi, did, loai = [], d.get("id"), d.get("loai")
    ten = f"{nid}.{did}"
    if loai not in LOAI_DIEM_KIEM:
        return [f"{ten}: loại điểm kiểm «{loai}» không có (chỉ có {', '.join(LOAI_DIEM_KIEM)})"]
    if not _co_chu(d.get("de"), nguon):
        loi.append(f"{ten}: thiếu đề ở ngôn ngữ nguồn «{nguon}»")
    da = d.get("dap_an")

    def _ds_id(k, toi_thieu):
        ds = d.get(k) or []
        ids = [x.get("id") for x in ds if isinstance(x, dict)]
        if len(ids) < toi_thieu:
            loi.append(f"{ten}: «{k}» cần ít nhất {toi_thieu} mục")
        if len(set(ids)) != len(ids) or any(not i for i in ids):
            loi.append(f"{ten}: mã trong «{k}» phải có và không trùng")
        for x in ds:
            if not _co_chu(x.get("noi_dung"), nguon):
                loi.append(f"{ten}: mục «{x.get('id')}» của «{k}» thiếu nội dung ở ngôn ngữ nguồn")
        return ids

    if loai == "trac_nghiem":
        ids = _ds_id("lua_chon", 2)
        dung = da if isinstance(da, list) else [da]
        if not dung or any(x not in ids for x in dung):
            loi.append(f"{ten}: đáp án {da!r} không nằm trong các lựa chọn {ids}")
        if isinstance(da, list) and len(set(da)) != len(da):
            loi.append(f"{ten}: đáp án bị lặp")
    elif loai == "tinh_so":
        if not isinstance(da, (int, float)) or isinstance(da, bool):
            loi.append(f"{ten}: đáp án của tinh_so phải là số, đang là {da!r}")
        ss = d.get("sai_so", 0)
        if not isinstance(ss, (int, float)) or ss < 0:
            loi.append(f"{ten}: sai_so phải là số không âm")
        ssp = d.get("sai_so_phan_tram")
        if ssp is not None and (not isinstance(ssp, (int, float)) or not 0 <= ssp <= 50):
            loi.append(f"{ten}: sai_so_phan_tram phải trong 0–50")
    elif loai == "sap_xep":
        ids = _ds_id("muc", 2)
        cac = [da] + list(d.get("dap_an_khac") or [])
        for x in cac:
            if not isinstance(x, list) or sorted(x) != sorted(ids):
                loi.append(f"{ten}: thứ tự {x!r} phải dùng đúng mỗi mã của «muc» một lần")
    elif loai == "ghep_cap":
        trai, phai = _ds_id("trai", 2), _ds_id("phai", 2)
        if not isinstance(da, dict) or sorted(da) != sorted(trai):
            loi.append(f"{ten}: đáp án phải ghép MỌI mục trái {trai}")
        elif any(v not in phai for v in da.values()):
            loi.append(f"{ten}: đáp án trỏ tới mục phải không có")
    elif loai == "dien_cho_trong":
        cac_de = _cac_chu(d.get("de"))
        if not cac_de or any(s.count("___") != 1 for s in cac_de):
            loi.append(f"{ten}: đề điền chỗ trống phải có ĐÚNG MỘT «___» ở mọi ngôn ngữ (widget và server chấm một chỗ trống)")
        nhan = da.get(nguon) if isinstance(da, dict) else da
        if not isinstance(nhan, list) or not nhan or not all(isinstance(s, str) and s.strip() for s in nhan):
            loi.append(f"{ten}: đáp án điền chỗ trống là danh sách chữ chấp nhận (theo ngôn ngữ)")
    return loi


def _kiem_mo_phong(m: dict, nid: str, nguon: str) -> list[str]:
    loi, ten = [], f"{nid}.mo_phong.{m.get('id')}"
    if not m.get("id"):
        return [f"{nid}: mô phỏng thiếu id"]
    bien = m.get("bien") or []
    ten_bien = [b.get("ten") for b in bien]
    if not bien:
        loi.append(f"{ten}: cần ít nhất một biến")
    for b in bien:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", b.get("ten") or ""):
            loi.append(f"{ten}: tên biến «{b.get('ten')}» không hợp lệ")
            continue
        try:
            lo, hi, buoc, gt = (float(b[k]) for k in ("min", "max", "buoc", "mac_dinh"))
        except (KeyError, TypeError, ValueError):
            loi.append(f"{ten}.{b.get('ten')}: cần min, max, buoc, mac_dinh là số")
            continue
        if not (lo < hi and buoc > 0 and lo <= gt <= hi):
            loi.append(f"{ten}.{b.get('ten')}: cần min < max, buoc > 0, min ≤ mac_dinh ≤ max")
        if not _co_chu(b.get("nhan"), nguon):
            loi.append(f"{ten}.{b.get('ten')}: thiếu nhãn")
    if len(set(ten_bien)) != len(ten_bien):
        loi.append(f"{ten}: tên biến bị trùng")
    kq = m.get("ket_qua") or []
    if not kq:
        loi.append(f"{ten}: cần ít nhất một kết quả")
    mac_dinh = {b["ten"]: b.get("mac_dinh", 0) for b in bien if b.get("ten")}
    for k in kq:
        try:
            la = bieu_thuc.ten_bien(k.get("bieu_thuc") or "") - set(ten_bien)
            if la:
                loi.append(f"{ten}.{k.get('id')}: biểu thức dùng biến chưa khai {sorted(la)}")
            else:
                bieu_thuc.tinh(k["bieu_thuc"], mac_dinh)
        except bieu_thuc.LoiBieuThuc as e:
            loi.append(f"{ten}.{k.get('id')}: {e}")
        if not _co_chu(k.get("nhan"), nguon):
            loi.append(f"{ten}.{k.get('id')}: thiếu nhãn")
    return loi


def kiem(gt, nguon: str = NGUON_MAC_DINH, phuong_phap_co: set[str] | None = None) -> list[str]:
    """Danh sách lỗi của một kịch bản kiến thức. Rỗng = xuất bản được.

    Cổng này đứng ở cả lúc sinh, lúc sửa tay và lúc xuất bản — như `soan.kiem` của bài luyện
    nói. Điểm kiểm sai (đáp án không nằm trong lựa chọn) là lỗi TỆ NHẤT có thể: học viên làm
    đúng mà bị chấm sai, và không ai thấy vì trang vẫn vẽ bình thường.
    """
    if not isinstance(gt, dict) or not isinstance(gt.get("nut"), list) or not gt["nut"]:
        return ["kịch bản phải có danh sách «nut» không rỗng"]
    loi, ids = [], []
    for i, n in enumerate(gt["nut"], 1):
        if not isinstance(n, dict):
            loi.append(f"nút thứ {i} không phải đối tượng")
            continue
        nid = n.get("id") or f"#{i}"
        ids.append(n.get("id"))
        if not re.fullmatch(r"n\d{2,}", n.get("id") or ""):
            loi.append(f"{nid}: id phải dạng n01, n02…")
        if not _co_chu(n.get("ten"), nguon):
            loi.append(f"{nid}: thiếu tên nút")
        if not _co_chu(n.get("muc_tieu_hoc"), nguon):
            loi.append(f"{nid}: thiếu mục tiêu học")
        kt = n.get("kien_thuc") or []
        kid = [k.get("id") for k in kt if isinstance(k, dict)]
        if not kt:
            loi.append(f"{nid}: cần ít nhất một mục kiến thức gốc")
        if len(set(kid)) != len(kid) or any(not re.fullmatch(r"K\d+", k or "") for k in kid):
            loi.append(f"{nid}: mã kiến thức phải dạng K1, K2… và không trùng")
        for k in kt:
            if not _co_chu(k.get("noi_dung"), nguon):
                loi.append(f"{nid}.{k.get('id')}: thiếu nội dung")
        dk = n.get("diem_kiem") or []
        did = [d.get("id") for d in dk if isinstance(d, dict)]
        if not dk:
            loi.append(f"{nid}: cần ít nhất một điểm kiểm — không có thì không biết học viên đã nắm bài chưa")
        if len(set(did)) != len(did) or any(not re.fullmatch(r"C\d+", d or "") for d in did):
            loi.append(f"{nid}: mã điểm kiểm phải dạng C1, C2… và không trùng")
        for d in dk:
            loi += _kiem_dk(d, nid, nguon)
        for t in n.get("thuat_ngu", []) or []:
            if not (t.get("goc") or "").strip() or not isinstance(t.get("dich", {}), dict):
                loi.append(f"{nid}: thuật ngữ cần «goc» và «dich» dạng {{ngôn ngữ: chữ}}")
        mp = n.get("mo_phong") or []
        if len({m.get("id") for m in mp}) != len(mp):
            loi.append(f"{nid}: mã mô phỏng bị trùng")
        for m in mp:
            loi += _kiem_mo_phong(m, nid, nguon)
        if phuong_phap_co is not None:
            for p in n.get("phuong_phap") or []:
                if p not in phuong_phap_co:
                    loi.append(f"{nid}: phương pháp «{p}» không có trong thư viện")
    if len(set(ids)) != len(ids):
        loi.append("id nút bị trùng")
    return loi


# ---------------------------------------------------------------- chữ gửi cho ChatGPT (không đáp án)

def dk_cho_hoc_vien(d: dict, lang: str, nguon: str) -> dict:
    """Điểm kiểm đã điền chữ theo `lang`, KHÔNG có đáp án. Gọi khi đã biết có bản dịch."""
    out = {"ref": d["id"], "loai": d["loai"], "de": chu_hoac_nguon(d.get("de"), lang, nguon)}
    if d["loai"] == "trac_nghiem":
        out["nhieu_dap_an"] = isinstance(d.get("dap_an"), list)
        out["lua_chon"] = [{"id": x["id"], "noi_dung": chu_hoac_nguon(x.get("noi_dung"), lang, nguon)}
                           for x in d.get("lua_chon", [])]
    elif d["loai"] == "tinh_so":
        if d.get("don_vi") is not None:
            out["don_vi"] = chu_hoac_nguon(d.get("don_vi"), lang, nguon)
    elif d["loai"] == "sap_xep":
        muc = [{"id": x["id"], "noi_dung": chu_hoac_nguon(x.get("noi_dung"), lang, nguon)} for x in d.get("muc", [])]
        out["muc"] = _xao(muc, d.get("dap_an") or [])
    elif d["loai"] == "ghep_cap":
        for k in ("trai", "phai"):
            out[k] = [{"id": x["id"], "noi_dung": chu_hoac_nguon(x.get("noi_dung"), lang, nguon)} for x in d.get(k, [])]
    return out


def _xao(muc: list[dict], dung: list[str]) -> list[dict]:
    """Xáo tất định: đảo thứ tự rồi xoay một bước — không bao giờ trùng thứ tự đúng khi có
    từ hai mục (vẽ sẵn thứ tự đúng thì điểm kiểm sắp xếp thành cho không)."""
    if len(muc) < 2:
        return muc
    ra = list(reversed(muc))
    ra = ra[1:] + ra[:1]
    if [m["id"] for m in ra] == list(dung):
        ra = ra[1:] + ra[:1]
    return ra


def mo_phong_cho_hoc_vien(m: dict, lang: str, nguon: str) -> dict:
    return {"ref": m["id"], "tieu_de": chu_hoac_nguon(m.get("tieu_de"), lang, nguon) or None,
            "bien": [{"ten": b["ten"], "nhan": chu_hoac_nguon(b.get("nhan"), lang, nguon),
                      "min": b["min"], "max": b["max"], "buoc": b["buoc"], "gia_tri": b["mac_dinh"],
                      **({"don_vi": chu_hoac_nguon(b["don_vi"], lang, nguon)} if b.get("don_vi") else {})}
                     for b in m.get("bien", [])],
            "ket_qua": [{"id": k["id"], "nhan": chu_hoac_nguon(k.get("nhan"), lang, nguon),
                         "bieu_thuc": k["bieu_thuc"], "lam_tron": k.get("lam_tron", 0),
                         **({"don_vi": chu_hoac_nguon(k["don_vi"], lang, nguon)} if k.get("don_vi") else {})}
                        for k in m.get("ket_qua", [])]}


def thuat_ngu_theo(nut: dict, lang: str, nguon: str) -> list[dict]:
    out = []
    for t in nut.get("thuat_ngu", []) or []:
        dich = t["goc"] if lang == nguon else (t.get("dich") or {}).get(lang)
        if dich:
            out.append({"goc": t["goc"], "dich": dich})
    return out
