"""Lệnh /ws-admin của khoá KIẾN THỨC, lớp, giáo viên, phương pháp, duyệt trang.

Tách khỏi `server.Admin` cho `server.py` khỏi phình; `Admin.xu_ly` chuyển sang đây mọi lệnh có
tiền tố trong `TIEN_TO`. Mỗi lệnh trả lời MỘT gói có `type` cố định để admin.html vẽ lại.

Hợp đồng lệnh (vào → ra):

VAI TRÒ MỚI (#40): /admin là chỗ XEM và CHỈNH TAY. Soạn và dịch bằng LLM đã chuyển sang ChatGPT /
Claude Code của giáo viên qua `/mcp-soan` (`mcp_soan.py`), nên `kt_sinh`, `kt_dich` và `sinh` (bài luyện
nói) trả lỗi trừ khi đặt `ADMIN_DUNG_LLM=1`.

  kt_kich_ban_luu {ma, giaotrinh}            → da_luu {sp}          sửa tay cả kịch bản, qua cổng kien_thuc.kiem
  kt_sinh {ma, tai_lieu?}                    → da_sinh {sp}         (tắt mặc định) LLM soạn từ master prompt + tài liệu nguồn
  kt_thieu_dich {ma, lang}                   → kt_thieu_dich {ma, lang, thieu[]}
  kt_dich {ma, lang}                         → da_luu {sp, text}    (tắt mặc định) LLM dịch nháp, ngôn ngữ về «chờ duyệt»
  kt_cho_duyet                               → kt_cho_duyet {ds}    khoá giáo viên gửi lên chờ xuất bản (#40)
  kt_tham_dinh {ma}                          → kt_tham_dinh {ma, phien_ban, trang_thai, lich_su, kiem_tu_dong}
  kt_tra_lai {ma, ly_do}                     → kt_cho_duyet {ds, text}   trả khoá chờ duyệt về nháp kèm lý do
  kt_duyet_ngon_ngu {ma, lang, duyet}        → da_luu {sp, text}    duyệt → vào ngon_ngu_ho_tro (phải xuất bản lại)
  kt_xem_thu {ma, node_id, lang, pp?}        → kt_xem_thu {trang, loi[], canh_bao[]}   trang tự dựng, không LLM
  kt_so_lieu {ma}                            → kt_so_lieu {...so_lieu_kt.tong_hop}
  pp_ds                                      → pp_ds {ds, khoi}
  pp_ghi {pp}  · pp_xoa {ma}                 → pp_ds {ds, khoi, text}
  lop_ds · lop_tao {ten, bai, so_cho, han, giao_vien} · lop_sua {ma, …} → lop_ds {ds, gv, san_pham, text}
  lop_hv {ma}                                → lop_hv {ma, ds}      học viên + tiến độ (so_lieu_kt.tien_do_lop)
  gv_tao {ten, quyen?} · gv_trang_thai {ma, trang_thai} · gv_quyen {ma, quyen[]} → lop_ds {…}
  gv_khoa_api {ma, nhan?}                    → lop_ds {…, khoa_moi}  khoá API cho Claude Code, hiện MỘT lần
  gv_thu_hoi_api {ma, jti?}                  → lop_ds {…}           thu hồi một khoá (hoặc tất cả khi không có jti)
  tk_ds                                      → tk_ds {ds, quyen_gv}  tài khoản đăng nhập (#42), KHÔNG kèm băm mật khẩu
  tk_tao {ten_dang_nhap, mat_khau, vai, ten, quyen?, noi_voi?} → tk_ds {…, text}
  tk_doi_mk {ten_dang_nhap, mat_khau}        → tk_ds {…, text}      đặt lại mật khẩu: mọi kết nối cũ chết
  tk_trang_thai {ten_dang_nhap, trang_thai}  → tk_ds {…, text}      hoat_dong | khoa
  trang_ds                                   → trang_ds {ds}        200 trang gần nhất
  trang_doc {id}                             → trang_doc {trang, trang_day_du}   bản đã điền để vẽ lại trong widget
  bao_loi_ds                                 → bao_loi_ds {ds}
  bao_loi_xong {trang}                       → bao_loi_ds {ds, text}
"""
import os
import time

import cong_kiem
import kho
import kien_thuc
import models
import phuong_phap
import so_lieu_kt
import soan_kt
import tham_dinh

TIEN_TO = ("kt_", "pp_", "lop_", "gv_", "trang_", "bao_loi_", "tk_")


def dung_llm() -> bool:
    """/admin còn được gọi LLM soạn/dịch không. Mặc định KHÔNG (#40)."""
    return os.environ.get("ADMIN_DUNG_LLM") == "1"


TAT_LLM = ("Soạn và dịch bằng AI đã chuyển sang ChatGPT / Claude Code của giáo viên (cổng /mcp-soan), "
           "không tốn token của hệ thống. Ở đây chỉ xem và chỉnh tay. Cần bật lại: đặt ADMIN_DUNG_LLM=1.")


def la_lenh(loai: str) -> bool:
    return bool(loai) and loai.startswith(TIEN_TO)


def _loi_ds(ds) -> str:
    return "\n".join("• " + e for e in ds)


async def _gui_lop(a, text=None, **them):
    d = {"type": "lop_ds", "ds": kho.ds_lop(), "gv": kho.ds_gv(), "quyen_gv": kho.QUYEN_GV, **them,
         "san_pham": [{"ma": x["ma"], "ten": x.get("ten") or x["ma"], "kieu": x.get("kieu")}
                      for x in kho.ds_san_pham()]}
    if text:
        d["text"] = text
    await a.gui(d)


async def _gui_cho_duyet(a, text=None):
    ds = []
    for d in kho.ds_san_pham():
        if d.get("trang_thai") != kho.CHO_DUYET:
            continue
        sp = kho.doc_sp(d["ma"]) or {}
        tt = tham_dinh.trang_thai(sp) if (sp.get("giaotrinh") or {}).get("nut") else {"dat": False, "ly_do": "chưa có kịch bản"}
        ds.append({**d, "gui_duyet": sp.get("gui_duyet"), "tham_dinh_dat": tt["dat"], "tham_dinh_ly_do": tt["ly_do"],
                   "tham_dinh_cuoi": tt.get("lan_cuoi")})
    out = {"type": "kt_cho_duyet", "ds": ds}
    if text:
        out["text"] = text
    await a.gui(out)


async def _gui_tk(a, text=None):
    ds = []
    for d in kho.ds_tk():
        if d.get("hv"):
            d["ten"] = kho.ten_hv(d["hv"])
        elif d.get("gv"):
            g = kho.doc_gv_id(d["gv"]) or {}
            d["ten"], d["quyen"] = g.get("ten"), g.get("quyen") or []
        ds.append(d)
    out = {"type": "tk_ds", "ds": ds, "quyen_gv": kho.QUYEN_GV}
    if text:
        out["text"] = text
    await a.gui(out)


async def _xu_ly_tk(a, m, loai):
    ten_dn = kho.chuan_ten_dn(m.get("ten_dang_nhap") or "")
    try:
        if loai == "tk_ds":
            return await _gui_tk(a)
        if loai == "tk_tao":
            d = kho.tao_tk(ten_dn, m.get("mat_khau") or "", m.get("vai") or "", m.get("ten") or ten_dn,
                           m.get("quyen") if m.get("vai") == "giao_vien" else None, m.get("noi_voi") or None)
            a.log("TAI_KHOAN", "tạo", d["ten_dang_nhap"], d["vai"])      # không ghi mật khẩu
            return await _gui_tk(a, f"Đã tạo tài khoản «{d['ten_dang_nhap']}» ({'giáo viên' if d['vai'] == 'giao_vien' else 'học viên'}).")
        if loai == "tk_doi_mk":
            d = kho.doi_mk_tk(ten_dn, m.get("mat_khau") or "")
            if not d:
                return await a.gui({"type": "loi", "text": "Không có tài khoản này"})
            a.log("TAI_KHOAN", "đổi mật khẩu", ten_dn)
            return await _gui_tk(a, f"Đã đặt lại mật khẩu «{ten_dn}». Các kết nối cũ phải đăng nhập lại.")
        if loai == "tk_trang_thai":
            d = kho.dat_trang_thai_tk(ten_dn, m.get("trang_thai") or "")
            if not d:
                return await a.gui({"type": "loi", "text": "Không có tài khoản này / trạng thái sai"})
            return await _gui_tk(a, f"Đã khoá tài khoản «{ten_dn}» — không đăng nhập được nữa." if d["trang_thai"] == "khoa"
                                 else f"Đã mở lại tài khoản «{ten_dn}».")
    except ValueError as e:
        return await a.gui({"type": "loi", "text": str(e)})
    return await a.gui({"type": "loi", "text": f"Lệnh «{loai}» không có"})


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

    if loai in ("kt_sinh", "kt_dich") and not dung_llm():
        return await a.gui({"type": "loi", "text": TAT_LLM})

    if loai == "kt_cho_duyet":
        return await _gui_cho_duyet(a)
    if loai == "kt_tham_dinh":
        sp = kho.doc_sp(m.get("ma") or "")
        if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
            return await a.gui({"type": "loi", "text": "Khoá chưa có kịch bản"})
        loi, canh = tham_dinh.kiem_tu_dong(sp)
        return await a.gui({"type": "kt_tham_dinh", "ma": sp["ma"], "phien_ban": tham_dinh.phien_ban(sp),
                            "trang_thai": tham_dinh.trang_thai(sp), "lich_su": sp.get("tham_dinh") or [],
                            "kiem_tu_dong": {"loi": loi, "canh_bao": canh}, "tieu_chi": tham_dinh.tieu_chi_cua(sp),
                            "gui_duyet": sp.get("gui_duyet"), "tra_lai": sp.get("tra_lai")})
    if loai == "kt_tra_lai":
        sp = kho.doc_sp(m.get("ma") or "")
        if not sp:
            return await a.gui({"type": "loi", "text": "Không có khoá này"})
        ly_do = (m.get("ly_do") or "").strip()
        if not ly_do:
            return await a.gui({"type": "loi", "text": "Ghi lý do trả lại để giáo viên biết sửa gì"})
        sp["trang_thai"] = kho.NHAP
        sp["tra_lai"] = {"ly_do": ly_do[:1000], "luc": kho.bay_gio()}
        kho.ghi_sp(sp)
        a.log("KT", sp["ma"], "trả lại", ly_do[:80])
        return await _gui_cho_duyet(a, f"Đã trả «{sp['ma']}» về nháp. Giáo viên thấy lý do trong get_course.")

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
        ma = (m.get("pp") or {}).get("ma") if isinstance(m.get("pp"), dict) else None
        if m.get("moi") and ma in phuong_phap.ma_co():
            # «+ Phương pháp mới» trùng mã từng ĐÈ MẤT phương pháp gốc thành bản 1 pha; sửa bản có sẵn đi đường «sửa».
            return await a.gui({"type": "loi", "text": f"Đã có phương pháp mã «{ma}». Chọn mã khác, "
                                                       "hoặc mở nó ở danh sách để sửa."})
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
    if loai == "gv_quyen":
        try:
            d = kho.dat_quyen_gv(m.get("ma") or "", m.get("quyen") or [])
        except ValueError as e:
            return await a.gui({"type": "loi", "text": str(e)})
        if not d:
            return await a.gui({"type": "loi", "text": "Không có giáo viên này"})
        a.log("GIAO_VIEN", "quyền", d["ten"], ",".join(d["quyen"]) or "không")
        return await _gui_lop(a, f"Đã lưu quyền của «{d['ten']}»")
    if loai == "gv_khoa_api":
        import oauth
        gv = kho.doc_gv(m.get("ma") or "")
        if not gv:
            return await a.gui({"type": "loi", "text": "Không có giáo viên này"})
        try:
            khoa = oauth.cap_khoa_api(gv, m.get("nhan") or "Claude Code")
        except (KeyError, RuntimeError) as e:          # chạy máy chưa cấu hình BASE_URL/BI_MAT
            return await a.gui({"type": "loi", "text": f"Chưa cấu hình OAuth (BASE_URL, BI_MAT): {e}"})
        a.log("GIAO_VIEN", "tạo khoá API", gv["ten"])     # không ghi khoá vào log
        return await _gui_lop(a, f"Đã tạo khoá API cho «{gv['ten']}». Chép ngay — không hiện lại.",
                              khoa_moi={"ma": gv["ma"], "khoa": khoa, "url": oauth.resource_soan()})
    if loai == "gv_thu_hoi_api":
        d = kho.thu_hoi_khoa_api(m.get("ma") or "", m.get("jti"))
        if not d:
            return await a.gui({"type": "loi", "text": "Không có giáo viên này"})
        return await _gui_lop(a, f"Đã thu hồi khoá API của «{d['ten']}»")
    if loai == "gv_tao":
        try:
            d = kho.tao_gv(m.get("ten") or "", m.get("quyen"))
        except ValueError as e:
            return await a.gui({"type": "loi", "text": str(e)})
        a.log("GIAO_VIEN", "tạo", d["ten"])
        return await _gui_lop(a, f"Đã tạo giáo viên «{d['ten']}». Mã đăng nhập /giao-vien: {d['ma']}")
    if loai == "gv_trang_thai":
        d = kho.dat_trang_thai_gv(m.get("ma") or "", m.get("trang_thai") or "")
        if not d:
            return await a.gui({"type": "loi", "text": "Không có giáo viên này"})
        return await _gui_lop(a, f"Đã cập nhật «{d['ten']}»")

    # ---- tài khoản đăng nhập (#42) ----------------------------------------
    if loai.startswith("tk_"):
        return await _xu_ly_tk(a, m, loai)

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
