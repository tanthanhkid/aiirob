"""#285 Báo cáo học tập tuần của một con cho Ba Mẹ (`GET /api/m/con/:id/bao-cao`). CHỈ ĐỌC, không gọi AI, mọi gia đình xem được.

Số liệu tuần cộng từ các buổi đã xong của MỌI khoá con được học: tổng kết buổi nói chuyện (`td["noi_chuyen_xong"]`) + buổi xong bằng «Luyện từng
câu mẫu» / ChatGPT và mỗi phần khoá kiến thức, mỗi ngày của gói (`buoi_luyen`, #307);
tuần = Thứ 2 00:00 → Chủ nhật 23:59 giờ Việt Nam. «Điểm tuần này» chỉ gồm điểm của các buổi đó (điểm cộng ở chỗ khác không tính vào, vẫn nằm trong `diemTong`). Số không đo được (phút của buổi luyện, điểm buổi luyện trước #307) thì KHÔNG đoán: không cộng và
đếm vào `buoiThieuPhut` / `buoiThieuDiem`.
«% đúng» = câu nói được / câu của buổi (kết quả cuối). Nói lệch rồi nói lại được vẫn là câu nói được; số lần nói lại hạ mức tự tin và vào «Cần rèn thêm».
Rob không ghi âm, không chấm phát âm ⇒ không có câu nào nói về phát âm."""
from __future__ import annotations

import datetime as dt

import ai_danh_gia
import dao_dien
import goi_prompt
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


def khoa_diem(ban, lan, buoi) -> str:
    """Khoá của `td["diem_luyen"]` (điểm con nhận trong một buổi luyện; ghi ở `hoc_app._ghi_noi`)."""
    return f"{ban or 0}|{int(lan or 0)}|{buoi}"


def _buoi_khac(buoi: int, tong: int, ban: int, lan: int, luc: str, diem: int | None) -> dict:
    """Buổi của khoá không có câu mẫu (kiến thức, gói): không vào «Đúng câu mẫu» và mức tự tin."""
    return {"id": "", "luyen": True, "buoi": buoi, "ban": ban, "lan": lan, "tong": tong, "luc": luc, "giay": None, "diem": diem,
            "soMuc": 0, "soXong": 0, "cauCon": []}


def _buoi_goi(sp: dict, td: dict) -> list[dict]:
    """Gói giáo trình: mỗi ngày ĐẠT đẩy tiến độ đi là một buổi, của mọi lượt học (lượt mang dấu `tien`, `goi_prompt.ghi_ket_qua`).
    Lượt ghi trước khi có dấu: lần đạt đầu của mỗi ngày, bỏ thẻ ôn tập phụ."""
    vt = {f"ngay-{so}": i for i, so in enumerate(goi_prompt.ds_so_ngay(sp), 1)}
    phu = {t.get("luc") for t in (td.get("goi") or {}).get("the") or [] if t.get("phu")}
    da, out = set(), []
    for l in td.get("luot") or []:
        nut = l.get("nut")
        if nut not in vt or not l.get("luc"):
            continue
        if l["tien"] if "tien" in l else l.get("nhan") == "dung" and nut not in da and l["luc"] not in phu:
            da.add(nut)
            out.append(_buoi_khac(vt[nut], len(vt), td.get("ban") or 0, 0, l["luc"], l.get("diem")))
    return out


def _buoi_kien_thuc(gt: dict, td: dict, ban: int, lan: int) -> list[dict]:
    """Khoá kiến thức: mỗi phần đã đạt đủ điểm kiểm là một buổi, `luc` = lúc đạt điểm kiểm cuối cùng còn thiếu (làm lại về sau không đổi ngày)."""
    out = []
    for k, x in enumerate(gt["nut"]):
        tt = (td.get("kt") or {}).get(x["id"]) or {}
        if not dao_dien.nut_xong(x, tt):
            continue
        lx = [l for l in td.get("luot") or [] if l.get("nut") == x["id"] and l.get("kieu") == "diem_kiem" and (l.get("ban") or 0) == ban]
        dau: dict[str, dict] = {}                         # điểm kiểm → lượt đạt đầu tiên; `nop` = số lần nộp của RIÊNG lượt học này
        for l in lx[-int(tt.get("nop") or len(lx) or 1):]:
            if l.get("nhan") == "dung" and l.get("luc"):
                dau.setdefault(l.get("diem_kiem"), l)
        can = [dau[d["id"]] for d in x["diem_kiem"] if d["id"] in dau]
        if can:
            diem = None if any(l.get("diem") is None for l in can) else sum(l["diem"] for l in can)
            out.append(_buoi_khac(k + 1, len(gt["nut"]), ban, lan, max(l["luc"] for l in can), diem))
    return out


def buoi_luyen(ma: str, td: dict) -> list[dict]:
    """Các buổi của lượt học hiện tại đã xong mà KHÔNG có tổng kết nói chuyện (luyện từng câu, ChatGPT/Claude), dạng như tổng kết: `luc` = giờ câu mới
    cuối cùng được nói đúng, lấy từ lượt đã ghi. `giay` / `diem` None = không đo được. Buổi không có lượt đúng nào thì không biết ngày ⇒ bỏ.
    Mọi loại khoá: bài nói (khuôn 8 giai đoạn soạn sẵn = cả khoá một buổi), kiến thức (mỗi phần), gói (mỗi ngày) — như `ngay_hoc.ngay_cua`."""
    ban, lan = td.get("ban") or 0, int(td.get("lan_hoc") or 0)
    sp = kho.doc_sp(ma) if ban else None
    if not sp:
        return []
    loai = hoc_app.loai_cua(sp)
    if loai == "goi":
        return _buoi_goi(sp, td)
    gt = (kho.doc_ban(ma, ban) or sp).get("giaotrinh") or {}
    if not gt.get("nut"):
        return []
    if loai == "kien_thuc":
        return _buoi_kien_thuc(gt, td, ban, lan)
    da_noi = {x.get("buoi") for x in td.get("noi_chuyen_xong") or [] if (x.get("ban") or 0) == ban and int(x.get("lan") or 0) == lan}
    luot: dict[str, list[dict]] = {}
    for l in td.get("luot") or []:
        if (l.get("ban") or 0) == ban and not l.get("on_tap") and l.get("luc"):
            luot.setdefault(l.get("nut"), []).append(l)
    ds, out = khuon_buoi.chia_buoi(gt), []
    for k, (tu, den) in enumerate(ds):
        if k + 1 in da_noi or not (td.get("xong") or int(td.get("nut_i") or 0) >= den):
            continue
        cau, luc, noi_chuyen = [], "", False
        for x in gt["nut"][tu:den]:
            lx = luot.get(x["id"]) or []
            cuoi = next((i for i in range(len(lx) - 1, -1, -1) if lx[i].get("nhan") == "dung"), None)
            lai = 0                                       # số lần chưa đúng ngay trước lần đúng cuối (không lẫn lượt học khoá trước)
            while cuoi is not None and lai < cuoi and lx[cuoi - lai - 1].get("nhan") != "dung":
                lai += 1
            if cuoi is not None:
                luc = max(luc, lx[cuoi]["luc"])
                noi_chuyen |= lx[cuoi].get("cach") == "app-noi-chuyen"
            cau.append({"cau": x.get("muc_tieu") or "", "xong": cuoi is not None, "boQua": False, "noiLai": lai, "goiY": False})
        if not luc:
            continue
        # một phần buổi nói chuyện với Rob thì điểm nằm hai nơi ⇒ không cộng được chắc chắn
        diem = None if noi_chuyen else (td.get("diem_luyen") or {}).get(khoa_diem(ban, lan, k + 1))
        out.append({"id": "", "luyen": True, "buoi": k + 1, "ban": ban, "lan": lan, "tong": len(ds), "luc": luc, "giay": None, "diem": diem,
                    "soMuc": len(cau), "soXong": sum(1 for c in cau if c["xong"]), "cauCon": cau})
    return out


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
    diem = {x.get("buoi"): None if x.get("diem") is None and x.get("luyen") else int(x.get("diem") or 0)      # chỉ lượt học hiện tại của khoá
            for x in [*(td.get("noi_chuyen_xong") or []), *buoi_luyen(sp["ma"], td)]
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
        trong_tuan += [(tk, sp) for tk in [*(td.get("noi_chuyen_xong") or []), *(td.get("luyen_xong") or []), *buoi_luyen(d["ma"], td)]
                       if tu <= (tk.get("luc") or "")[:10] < sau]
        if sp and d["ma"] in dang:
            khoa[d["ma"]] = {"d": d, "buoiCuaKhoa": _buoi_cua_khoa(con, sp, td)}
    trong_tuan.sort(key=lambda t: t[0].get("luc") or "")
    tom = [nc._tom_buoi({"id": "", **tk}) for tk, _ in trong_tuan]
    noi = [t for t in trong_tuan if not t[0].get("luyen")]                      # chỉ buổi nói chuyện có Rob nhận xét
    thieu = lambda k: sum(1 for tk, _ in trong_tuan if tk.get("luyen") and tk.get(k) is None)  # noqa: E731
    so_xong, so_muc = sum(b["soXong"] for b in tom), sum(b["soMuc"] for b in tom)
    return {
        "tuan": {"tu": tu, "den": (dt.date.fromisoformat(sau) - dt.timedelta(days=1)).isoformat(), "soBuoi": len(tom),
                 "buoi": tom[0]["buoi"] if len(tom) == 1 else None, "diem": sum(b["diem"] for b in tom), "diemTong": hoc_app.diem_thuong(con["id"]),
                 "soXong": so_xong, "soMuc": so_muc, "phut": sum(b["phut"] for b, (tk, _) in zip(tom, trong_tuan) if not tk.get("luyen")),
                 "buoiThieuPhut": thieu("giay"), "buoiThieuDiem": thieu("diem"),
                 "tuTin": tu_tin(so_xong, so_muc, sum(1 for tk, _ in trong_tuan for c in _cau_con(tk) if _vuong(c)))},
        "nhanXet": _nhan_xet(con, noi[-1][1], noi[-1][0], ten) if noi else None,
        "chon": x["chon"], "khoa": [khoa[m] for m in dang if m in khoa]}
