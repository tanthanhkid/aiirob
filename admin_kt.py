"""Lệnh /ws-admin của khoá KIẾN THỨC, lớp, giáo viên, phương pháp, duyệt trang.

Tách khỏi `server.Admin` cho `server.py` khỏi phình; `Admin.xu_ly` chuyển sang đây mọi lệnh có
tiền tố trong `TIEN_TO`. Mỗi lệnh trả lời MỘT gói có `type` cố định để admin.html vẽ lại.

Hợp đồng lệnh (vào → ra):

  kt_kich_ban_luu {ma, giaotrinh}            → da_luu {sp}          sửa tay cả kịch bản, qua cổng kien_thuc.kiem
  kt_sinh {ma, tai_lieu?}                    → da_sinh {sp}         LLM soạn từ master prompt + tài liệu nguồn
  kt_thieu_dich {ma, lang}                   → kt_thieu_dich {ma, lang, thieu[]}
  kt_dich {ma, lang}                         → da_luu {sp, text}    LLM dịch nháp, ngôn ngữ về «chờ duyệt»
  kt_duyet_ngon_ngu {ma, lang, duyet}        → da_luu {sp, text}    duyệt → vào ngon_ngu_ho_tro (phải xuất bản lại)
  kt_xem_thu {ma, node_id, lang, pp?}        → kt_xem_thu {trang, loi[], canh_bao[]}   trang tự dựng, không LLM
  kt_so_lieu {ma}                            → kt_so_lieu {...so_lieu_kt.tong_hop}
  pp_ds                                      → pp_ds {ds, khoi}
  pp_ghi {pp}  · pp_xoa {ma}                 → pp_ds {ds, khoi, text}
  lop_ds · lop_tao {ten, bai, so_cho, han, giao_vien} · lop_sua {ma, …} → lop_ds {ds, gv, san_pham, text}
  lop_hv {ma}                                → lop_hv {ma, ds}      học viên + tiến độ (so_lieu_kt.tien_do_lop)
  gv_tao {ten} · gv_trang_thai {ma, trang_thai} → lop_ds {…}
  trang_ds                                   → trang_ds {ds}        200 trang gần nhất
  trang_doc {id}                             → trang_doc {trang, trang_day_du}   bản đã điền để vẽ lại trong widget
  bao_loi_ds                                 → bao_loi_ds {ds}
  bao_loi_xong {trang}                       → bao_loi_ds {ds, text}
"""
import time

import cong_kiem
import kho
import kien_thuc
import models
import phuong_phap
import so_lieu_kt
import soan_kt

TIEN_TO = ("kt_", "pp_", "lop_", "gv_", "trang_", "bao_loi_")


def la_lenh(loai: str) -> bool:
    return bool(loai) and loai.startswith(TIEN_TO)


def _loi_ds(ds) -> str:
    return "\n".join("• " + e for e in ds)


async def _gui_lop(a, text=None):
    d = {"type": "lop_ds", "ds": kho.ds_lop(), "gv": kho.ds_gv(),
         "san_pham": [{"ma": x["ma"], "ten": x.get("ten") or x["ma"], "kieu": x.get("kieu")}
                      for x in kho.ds_san_pham()]}
    if text:
        d["text"] = text
    await a.gui(d)


async def _gui_pp(a, text=None):
    d = {"type": "pp_ds", "ds": phuong_phap.ds(), "khoi": phuong_phap.KHOI}
    if text:
        d["text"] = text
    await a.gui(d)


def trang_xem_thu(sp: dict, gt: dict, node_id: str, lang: str, pp_ma: str | None):
    """Trang dựng MÁY từ kịch bản (không gọi LLM) để admin xem widget sẽ vẽ điểm kiểm, mô phỏng,
    khối an toàn ra sao ở từng ngôn ngữ. Lời giảng thật do ChatGPT viết lúc dạy."""
    i, nut = kien_thuc.nut_theo_id(gt, node_id)
    if not nut:
        raise ValueError(f"không có nút «{node_id}»")
    ds_pp = phuong_phap.phuong_phap_cua_nut(sp, nut)
    pp_ma = pp_ma if pp_ma in phuong_phap.ma_co() else ds_pp[0]
    pp = phuong_phap.doc(pp_ma)
    duoc = phuong_phap.khoi_duoc_dung(pp)
    nguon = kien_thuc.nguon_cua(sp)
    lang_chu = lang if kien_thuc.da_duyet(sp, lang) else nguon
    blocks = []
    if "giai_thich" in duoc:
        for k in nut.get("kien_thuc", [])[:3]:
            blocks.append({"type": "giai_thich", "noi_dung": kien_thuc.chu_hoac_nguon(k.get("noi_dung"), lang_chu, nguon),
                           "nguon": [k["id"]]})
    if "mo_phong" in duoc:
        for m in nut.get("mo_phong", []) or []:
            blocks.append({"type": "mo_phong", "ref": m["id"]})
    if "the_lat" in duoc and nut.get("thuat_ngu"):
        blocks.append({"type": "the_lat", "nguon": [nut["kien_thuc"][0]["id"]],
                       "the": [{"mat_truoc": t["goc"], "mat_sau": (t.get("dich") or {}).get(lang) or "…"}
                               for t in nut["thuat_ngu"][:6]]})
    if "diem_kiem" in duoc:
        for d in nut.get("diem_kiem", []):
            blocks.append({"type": "diem_kiem", "ref": d["id"]})
    toi_da = (pp.get("gioi_han_trang") or {}).get("so_khoi_toi_da", cong_kiem.TOI_DA_KHOI)
    blocks = blocks[-toi_da:] if len(blocks) > toi_da else blocks
    buoc = {"i": i, "tong": len(gt["nut"]), "nut": nut, "pp": pp_ma, "pp_ds": ds_pp, "da_dat": [],
            "on_tap": False, "xong_khoa": False, "doi_pp": 0}
    return cong_kiem.kiem_trang(sp, buoc, lang, blocks, [], canh_bao_thuat_ngu=False)


async def xu_ly(a, m: dict):
    """`a` là `server.Admin` (có `gui`, `log`)."""
    loai = m.get("type")

    # ---- kịch bản kiến thức ---------------------------------------------
    if loai == "kt_kich_ban_luu":
        sp = kho.doc_sp(m.get("ma") or "")
        if not sp:
            return await a.gui({"type": "loi", "text": "Không có khoá này"})
        gt = m.get("giaotrinh")
        loi = kien_thuc.kiem(gt, kien_thuc.nguon_cua(sp), phuong_phap.ma_co())
        if loi:
            return await a.gui({"type": "loi", "text": "Kịch bản chưa hợp lệ:\n" + _loi_ds(loi)})
        sp["giaotrinh"], sp["kieu"], sp["so_nut"] = gt, "kien_thuc", len(gt["nut"])
        sp["trang_thai"] = kho.NHAP
        a.log("KT", sp["ma"], "sửa tay kịch bản", f"{len(gt['nut'])} nút")
        return await a.gui({"type": "da_luu", "sp": kho.ghi_sp(sp), "text": "Đã lưu kịch bản (về nháp, xuất bản lại để học viên thấy)"})

    if loai == "kt_sinh":
        sp = kho.doc_sp(m.get("ma") or "")
        if not sp:
            return await a.gui({"type": "loi", "text": "Không có khoá này"})
        hn, _chu = kho.khoi_cho(sp)
        import khoi
        master = khoi.thanh_van(hn)
        if not master.strip():
            return await a.gui({"type": "loi", "text": "Master prompt còn trống"})
        if m.get("tai_lieu") is not None:
            sp["tai_lieu"] = m["tai_lieu"]
        await a.gui({"type": "dang", "text": f"Đang soạn kịch bản kiến thức bằng {models.SOAN_MODEL}…"})
        t0 = time.monotonic()
        try:
            gt = await soan_kt.sinh(master, sp.get("tai_lieu") or "", int(sp.get("so_nut") or 4),
                                    kien_thuc.nguon_cua(sp), sp.get("linh_vuc") or "khac", log=a.log,
                                    bao=lambda t: a.gui({"type": "dang", "text": t}))
        except Exception as e:
            a.log("KT", sp["ma"], f"sinh HỎNG sau {(time.monotonic() - t0) * 1000:.0f} ms", str(e)[:300])
            return await a.gui({"type": "loi", "text": str(e)})
        sp["giaotrinh"], sp["kieu"], sp["so_nut"], sp["trang_thai"] = gt, "kien_thuc", len(gt["nut"]), kho.NHAP
        # soạn lại thì bản dịch cũ không còn khớp: các ngôn ngữ đã duyệt phải duyệt lại
        sp["ngon_ngu_ho_tro"] = [kien_thuc.nguon_cua(sp)]
        sp["ban_dich"] = {}
        a.log("KT", sp["ma"], f"sinh xong {(time.monotonic() - t0) * 1000:.0f} ms", f"{len(gt['nut'])} nút")
        return await a.gui({"type": "da_sinh", "sp": kho.ghi_sp(sp)})

    if loai == "kt_thieu_dich":
        sp = kho.doc_sp(m.get("ma") or "")
        if not sp:
            return await a.gui({"type": "loi", "text": "Không có khoá này"})
        return await a.gui({"type": "kt_thieu_dich", "ma": sp["ma"], "lang": m.get("lang"),
                            "thieu": kien_thuc.thieu_ban_dich(sp, sp.get("giaotrinh") or {}, m.get("lang") or "")})

    if loai == "kt_dich":
        sp = kho.doc_sp(m.get("ma") or "")
        lang = (m.get("lang") or "").strip().lower()
        if not sp or not kien_thuc.la_kien_thuc(sp):
            return await a.gui({"type": "loi", "text": "Không có khoá kiến thức này"})
        await a.gui({"type": "dang", "text": f"Đang dịch nháp sang «{lang}»…"})
        try:
            moi, bang, thieu = await soan_kt.dich(sp, lang, log=a.log)
        except Exception as e:
            return await a.gui({"type": "loi", "text": f"Dịch hỏng: {e}"})
        moi.setdefault("ban_dich", {})[lang] = {"trang_thai": "cho_duyet", "luc": kho.bay_gio(),
                                                "so_chuoi": len(bang), "thieu": thieu}
        # bản dịch nháp KHÔNG tự vào ngon_ngu_ho_tro: phải có người đọc và bấm duyệt
        moi["ngon_ngu_ho_tro"] = [l for l in (moi.get("ngon_ngu_ho_tro") or []) if l != lang]
        moi["trang_thai"] = kho.NHAP
        a.log("KT", sp["ma"], f"dịch nháp {lang}", f"{len(bang)} chuỗi", f"thiếu {len(thieu)}")
        return await a.gui({"type": "da_luu", "sp": kho.ghi_sp(moi),
                            "text": f"Đã dịch nháp {len(bang)} chuỗi sang «{lang}». Đọc lại rồi bấm Duyệt."})

    if loai == "kt_duyet_ngon_ngu":
        sp = kho.doc_sp(m.get("ma") or "")
        lang = (m.get("lang") or "").strip().lower()
        if not sp:
            return await a.gui({"type": "loi", "text": "Không có khoá này"})
        ds = [l for l in (sp.get("ngon_ngu_ho_tro") or []) if l != lang]
        if m.get("duyet", True):
            thieu = kien_thuc.thieu_ban_dich(sp, sp.get("giaotrinh") or {}, lang)
            if thieu:
                return await a.gui({"type": "loi", "text": f"Còn {len(thieu)} chỗ chưa dịch sang «{lang}»:\n"
                                                         + _loi_ds(thieu[:15])})
            ds.append(lang)
        sp["ngon_ngu_ho_tro"] = ds
        sp.setdefault("ban_dich", {}).setdefault(lang, {})["trang_thai"] = "da_duyet" if m.get("duyet", True) else "cho_duyet"
        a.log("KT", sp["ma"], "duyệt" if m.get("duyet", True) else "bỏ duyệt", lang)
        return await a.gui({"type": "da_luu", "sp": kho.ghi_sp(sp),
                            "text": (f"Đã duyệt «{lang}». Xuất bản lại để học viên nhận bản dịch."
                                     if m.get("duyet", True) else f"Đã bỏ duyệt «{lang}».")})

    if loai == "kt_xem_thu":
        sp = kho.doc_sp(m.get("ma") or "")
        if not sp or not kien_thuc.la_kien_thuc(sp):
            return await a.gui({"type": "loi", "text": "Không có khoá kiến thức này"})
        try:
            trang, loi, cb = trang_xem_thu(sp, sp["giaotrinh"], m.get("node_id") or "",
                                           kien_thuc.chuan_lang(m.get("lang"), sp), m.get("pp"))
        except ValueError as e:
            return await a.gui({"type": "loi", "text": str(e)})
        return await a.gui({"type": "kt_xem_thu", "trang": trang, "loi": loi, "canh_bao": cb})

    if loai == "kt_so_lieu":
        try:
            return await a.gui({"type": "kt_so_lieu", **so_lieu_kt.tong_hop(m.get("ma") or "")})
        except ValueError as e:
            return await a.gui({"type": "loi", "text": str(e)})

    # ---- thư viện phương pháp -------------------------------------------
    if loai == "pp_ds":
        return await _gui_pp(a)
    if loai == "pp_ghi":
        try:
            d = phuong_phap.ghi(m.get("pp") or {})
        except ValueError as e:
            return await a.gui({"type": "loi", "text": "Phương pháp chưa hợp lệ:\n" + str(e).replace("; ", "\n")})
        a.log("PP", "ghi", d["ma"])
        return await _gui_pp(a, f"Đã lưu phương pháp «{d['ma']}»")
    if loai == "pp_xoa":
        co = phuong_phap.xoa(m.get("ma") or "")
        a.log("PP", "xoá", m.get("ma"))
        return await _gui_pp(a, ("Đã xoá bản sửa, quay về bản gốc" if m.get("ma") in phuong_phap.MAC_DINH
                                 else "Đã xoá phương pháp") if co else "Không có bản sửa nào để xoá")

    # ---- lớp, giáo viên ---------------------------------------------------
    if loai == "lop_ds":
        return await _gui_lop(a)
    if loai == "lop_tao":
        try:
            d = kho.tao_lop(m.get("ten") or "", m.get("bai") or [], int(m.get("so_cho") or 0),
                            m.get("han") or "", m.get("giao_vien") or [])
        except (ValueError, TypeError) as e:
            return await a.gui({"type": "loi", "text": str(e)})
        a.log("LOP", "tạo", d["ten"])                   # không ghi chính mã lớp vào log
        return await _gui_lop(a, f"Đã tạo lớp «{d['ten']}». Gửi mã lớp cho học viên.")
    if loai == "lop_sua":
        try:
            d = kho.sua_lop(m.get("ma") or "", **{k: m.get(k) for k in ("ten", "bai", "so_cho", "han", "trang_thai", "giao_vien")})
        except (ValueError, TypeError) as e:
            return await a.gui({"type": "loi", "text": str(e)})
        if not d:
            return await a.gui({"type": "loi", "text": "Không có lớp này"})
        return await _gui_lop(a, f"Đã lưu lớp «{d['ten']}»")
    if loai == "lop_hv":
        return await a.gui({"type": "lop_hv", "ma": m.get("ma"), "ds": so_lieu_kt.tien_do_lop(m.get("ma") or "")})
    if loai == "gv_tao":
        try:
            d = kho.tao_gv(m.get("ten") or "")
        except ValueError as e:
            return await a.gui({"type": "loi", "text": str(e)})
        a.log("GIAO_VIEN", "tạo", d["ten"])
        return await _gui_lop(a, f"Đã tạo giáo viên «{d['ten']}». Mã đăng nhập /giao-vien: {d['ma']}")
    if loai == "gv_trang_thai":
        d = kho.dat_trang_thai_gv(m.get("ma") or "", m.get("trang_thai") or "")
        if not d:
            return await a.gui({"type": "loi", "text": "Không có giáo viên này"})
        return await _gui_lop(a, f"Đã cập nhật «{d['ten']}»")

    # ---- duyệt trang ChatGPT dựng, báo lỗi ------------------------------
    if loai == "trang_ds":
        return await a.gui({"type": "trang_ds", "ds": kho.trang_gan_day()})
    if loai == "trang_doc":
        t = kho.doc_trang(m.get("id") or "")
        day_du = None
        if t:
            t = {**t, "hv_ten": kho.ten_hv(t.get("hv") or "")}
            t.pop("hv", None)                         # đủ để duyệt nội dung; khỏi đưa ID đi xa hơn cần
            # dựng lại bản đã điền (đề điểm kiểm, mô phỏng, khối an toàn) để khung xem thử vẽ đúng
            # trang học viên đã thấy — theo đúng bản kịch bản học viên được ghim lúc đó
            sp = kho.doc_sp(t.get("lesson") or "")
            anh = kho.doc_ban(t.get("lesson") or "", t.get("ban") or 0) if sp else None
            gt = (anh or {}).get("giaotrinh") or (sp or {}).get("giaotrinh")
            if sp and gt:
                i, nut = kien_thuc.nut_theo_id(gt, t.get("node_id") or "")
                if nut:
                    buoc = {"i": i, "tong": len(gt["nut"]), "nut": nut, "pp": t.get("phuong_phap") or "vi_du_mau",
                            "pp_ds": [], "da_dat": [], "on_tap": False, "xong_khoa": False, "doi_pp": 0}
                    day_du, _loi, _cb = cong_kiem.kiem_trang(sp, buoc, t.get("lang") or "vi", t.get("blocks") or [], [])
                    if day_du:
                        day_du["id"] = t["id"]
        return await a.gui({"type": "trang_doc", "trang": t, "trang_day_du": day_du})
    if loai == "bao_loi_ds":
        return await a.gui({"type": "bao_loi_ds", "ds": kho.ds_bao_loi()})
    if loai == "bao_loi_xong":
        kho.xong_bao_loi(m.get("trang") or "")
        return await a.gui({"type": "bao_loi_ds", "ds": kho.ds_bao_loi(), "text": "Đã đánh dấu đã xử lý"})

    return await a.gui({"type": "loi", "text": f"Lệnh «{loai}» không có"})
