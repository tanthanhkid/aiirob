"""#285 Báo cáo học tập tuần của một con cho Ba Mẹ (`GET /api/m/con/:id/bao-cao`). CHỈ ĐỌC, không gọi AI, mọi gia đình xem được.

Số liệu tuần cộng từ tổng kết các buổi nói chuyện đã xong (`td["noi_chuyen_xong"]`) của MỌI khoá con được học; tuần = Thứ 2 00:00 → Chủ nhật
23:59 giờ Việt Nam. «Điểm tuần này» chỉ gồm điểm của các buổi đó (điểm cộng ở chỗ khác không tính vào, vẫn nằm trong `diemTong`).
Rob không ghi âm, không chấm phát âm ⇒ không có câu nào nói về phát âm."""
from __future__ import annotations

import datetime as dt

import ai_danh_gia
import hoc_app
import kho
import khuon_buoi
import loi_day
import noi_chuyen as nc

TOI_DA_DONG = 2                                        # số câu ở «Điểm tốt» / «Cần rèn thêm»


def tuan_nay(luc: dt.datetime | None = None) -> tuple[str, str]:
    """(Thứ 2, Thứ 2 tuần sau) dạng ngày ISO, giờ Việt Nam — so thẳng với `luc` ("YYYY-MM-DD HH:MM:SS", giờ Việt Nam) của tổng kết buổi."""
    d = (luc or ai_danh_gia._bay_gio()).astimezone(ai_danh_gia.VN).date()
    t2 = d - dt.timedelta(days=d.weekday())
    return t2.isoformat(), (t2 + dt.timedelta(days=7)).isoformat()


def tu_tin(so_xong: int, so_muc: int, vuong: int) -> str | None:
    """Nhãn mức tự tin theo quy tắc (không AI). `vuong` = số câu con phải nói lại hoặc cần Rob gợi ý."""
    if so_muc <= 0:
        return None
    ty = so_xong / so_muc
    if ty >= 0.85:
        return "Rất tự tin" if vuong * 4 <= so_muc else "Tự tin"
    return "Tự tin" if ty >= 0.6 else "Cần luyện thêm"


def _cau_con(tk: dict) -> list[dict]:
    return [c for c in tk["cauCon"] if isinstance(c, dict)] if isinstance(tk.get("cauCon"), list) else []


def _vuong(c: dict) -> bool:
    return bool(int(c.get("noiLai") or 0) or c.get("goiY") or c.get("boQua") or not c.get("xong"))


def _nhan_xet(con: dict, sp: dict, tk: dict, ten: str) -> dict:
    cc = _cau_con(tk)
    cau = lambda loc: [nc.dien(c.get("cau") or "", ten) for c in cc if c.get("cau") and loc(c)][:TOI_DA_DONG]  # noqa: E731
    ai = nc._doc_nx_tep(con["id"], tk["id"]).get("chu") if tk.get("id") else None        # bản L1 đã viết khi Ba Mẹ mở trang buổi; không gọi mới
    return {"khoa": sp.get("ten") or "", "buoi": tk.get("buoi"), "chu": ai.replace("{ten}", ten or "con") if ai else nc._nx_mau(tk, ten),
            "diemTot": cau(lambda c: not _vuong(c)), "canRen": cau(_vuong), "baMeThu": nc.dien(tk.get("baMeThu") or "", ten)}


def _buoi_cua_khoa(con: dict, sp: dict, td: dict) -> list[dict] | None:
    """Mọi buổi của một bài nói + trạng thái. Khoá loại khác / khuôn soạn sẵn ⇒ None (app hiện «Buổi x/y» như thẻ khoá)."""
    import mcp_hoc
    if hoc_app.loai_cua(sp) != "noi":
        return None
    gt, ban, _ = kho.giao_trinh_cho(con["id"], sp["ma"])
    if not gt or not gt.get("nut") or khuon_buoi.co_khuon_san(gt):
        return None
    i0, xong = mcp_hoc._vi_tri(td, ban, len(gt["nut"]))
    dang = khuon_buoi.buoi_cua(gt, i0)
    diem = {x.get("buoi"): int(x.get("diem") or 0) for x in td.get("noi_chuyen_xong") or []      # chỉ lượt học hiện tại của khoá
            if (x.get("ban") or 0) == (ban or 0) and int(x.get("lan") or 0) == int(td.get("lan_hoc") or 0)}
    out = []
    for k in range(len(khuon_buoi.chia_buoi(gt))):
        tt = "xong" if xong or k < dang else "sap-hoc" if k == dang else "chua-mo"
        out.append({"so": k + 1, "chuDe": nc._chu_de(gt, k), "trangThai": tt, "diem": diem.get(k + 1) if tt == "xong" else None})
    return out


def bao_cao(con: dict, luc: dt.datetime | None = None) -> dict:
    import trang_phu_huynh as tph
    tu, sau = tuan_nay(luc)
    ten = loi_day.ten_goi(con.get("ten") or "")
    x = tph.tien_do_con(con)
    dang = kho.doc_dang_hoc(con["id"])
    trong_tuan, khoa = [], {}
    for d in x["ds"]:
        if not d.get("da_hoc") and d["ma"] not in dang:
            continue
        sp, td = kho.doc_sp(d["ma"]) or {}, kho.doc_td(con["id"], d["ma"])
        trong_tuan += [(tk, sp) for tk in td.get("noi_chuyen_xong") or [] if tu <= (tk.get("luc") or "")[:10] < sau]
        if sp and d["ma"] in dang:
            khoa[d["ma"]] = {"d": d, "buoiCuaKhoa": _buoi_cua_khoa(con, sp, td)}
    trong_tuan.sort(key=lambda t: t[0].get("luc") or "")
    tom = [nc._tom_buoi({"id": "", **tk}) for tk, _ in trong_tuan]
    so_xong, so_muc = sum(b["soXong"] for b in tom), sum(b["soMuc"] for b in tom)
    return {
        "tuan": {"tu": tu, "den": (dt.date.fromisoformat(sau) - dt.timedelta(days=1)).isoformat(), "soBuoi": len(tom),
                 "buoi": tom[0]["buoi"] if len(tom) == 1 else None, "diem": sum(b["diem"] for b in tom), "diemTong": hoc_app.diem_thuong(con["id"]),
                 "soXong": so_xong, "soMuc": so_muc, "phut": sum(b["phut"] for b in tom),
                 "tuTin": tu_tin(so_xong, so_muc, sum(1 for tk, _ in trong_tuan for c in _cau_con(tk) if _vuong(c)))},
        "nhanXet": _nhan_xet(con, trong_tuan[-1][1], trong_tuan[-1][0], ten) if trong_tuan else None,
        "chon": x["chon"], "khoa": [khoa[m] for m in dang if m in khoa]}
