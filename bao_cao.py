"""#285 Báo cáo học tập tuần của một con cho Ba Mẹ (`GET /api/m/con/:id/bao-cao`). CHỈ ĐỌC, không gọi AI, mọi gia đình xem được.

Số liệu tuần cộng từ các buổi đã xong của MỌI khoá con được học: tổng kết buổi nói chuyện (`td["noi_chuyen_xong"]`) + buổi xong bằng «Luyện từng
câu mẫu» / ChatGPT và mỗi phần khoá kiến thức, mỗi ngày của gói (`buoi_luyen`, #307);
tuần = Thứ 2 00:00 → Chủ nhật 23:59 giờ Việt Nam. «Điểm tuần này» chỉ gồm điểm của các buổi đó (điểm cộng ở chỗ khác không tính vào, vẫn nằm trong `diemTong`). Số không đo được (phút của buổi luyện, điểm buổi luyện trước #307) thì KHÔNG đoán: không cộng và
đếm vào `buoiThieuPhut` / `buoiThieuDiem`. Phút của buổi luyện (#324) ước tính từ giờ các lượt đã ghi (`_giay_luyen`).
«% đúng» = câu nói được / câu của buổi (kết quả cuối). Nói lệch rồi nói lại được vẫn là câu nói được; số lần nói lại hạ mức tự tin và vào «Cần rèn thêm».
«Đúng lần đầu» (#324) = câu xong mà không vướng gì (`_vuong`); `cauOn` = câu còn vướng ở lần học GẦN NHẤT của câu đó trong tuần.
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

TOI_DA_ON = 5                                          # số câu ở «Câu con nên ôn»
NGHI_LUYEN = 300                                       # hai lượt cách nhau quá 5 phút = con nghỉ, không cộng vào thời gian luyện
GIAY_IT_NHAT = 30                                      # cộng được ít hơn thế này thì coi như không đo được (chưa tròn nổi một phút)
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
    if vuong * 2 >= so_muc:                               # #324: từ một nửa số câu bị vướng
        return "Cần luyện thêm"
    ty = so_xong / so_muc
    if ty >= 0.85:
        return "Rất tự tin" if vuong * 4 <= so_muc else "Tự tin"
    return "Tự tin" if ty >= 0.6 else "Cần luyện thêm"


def _cau_con(tk: dict) -> list[dict]:
    return [c for c in tk["cauCon"] if isinstance(c, dict)] if isinstance(tk.get("cauCon"), list) else []


def _vuong(c: dict) -> bool:
    return bool(int(c.get("noiLai") or 0) or c.get("sai") or c.get("goiY") or c.get("boQua") or not c.get("xong"))


def _can_on(tk: dict, c: dict) -> bool:
    """Câu cần ôn: vướng lúc học, hoặc nằm trong `canOn` của kết luận buổi (câu sai ở phần kiểm tra, #349) — để danh sách ôn khớp kết luận."""
    return _vuong(c) or (c.get("id") or "").split("~", 1)[0] in (tk.get("canOn") or [])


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
    out = []
    for k, (_, den) in enumerate(khuon_buoi.chia_buoi(gt)):
        if k + 1 in da_noi or not (td.get("xong") or int(td.get("nut_i") or 0) >= den):
            continue
        if b := mot_buoi_luyen(gt, td, ban, lan, k):
            out.append(b)
    return out


def _giay_luyen(luot: list[dict], so: int, dau: int, cuoi: int) -> int | None:
    """Ước tính thời gian luyện buổi `so` từ giờ các lượt `luot[dau..cuoi]`, nới ra các lượt ôn cùng buổi nằm liền hai đầu (câu ôn đầu buổi, ôn lại
    cuối buổi — lượt mang `buoi`). Khoảng nghỉ dài hơn `NGHI_LUYEN` không cộng. None = không đủ dữ liệu."""
    cung = lambda l: l.get("on_tap") and l.get("buoi") == so  # noqa: E731
    while dau > 0 and cung(luot[dau - 1]):
        dau -= 1
    while cuoi + 1 < len(luot) and cung(luot[cuoi + 1]):
        cuoi += 1
    try:
        gio = [dt.datetime.fromisoformat(l["luc"]) for l in luot[dau:cuoi + 1]]
    except ValueError:
        return None
    tong = sum(g for a, b in zip(gio, gio[1:]) if 0 < (g := int((b - a).total_seconds())) <= NGHI_LUYEN)
    return tong if tong >= GIAY_IT_NHAT else None


def mot_buoi_luyen(gt: dict, td: dict, ban: int, lan: int, k: int, luc: str = "") -> dict | None:
    """Tổng kết buổi `k` (0-based) của bài nói, dựng từ các lượt đã ghi — MỘT cách tính cho báo cáo tuần và màn Xong buổi.
    `luc` = giờ xong buổi khi người gọi biết chắc; không có thì lấy lượt đúng cuối, không có lượt đúng nào ⇒ None."""
    ds = khuon_buoi.chia_buoi(gt)
    khoa = khoa_diem(ban, lan, k + 1)
    # chỉ lượt của lần học này: sau «Học lại từ đầu», và sau lần trước của chính buổi này (buổi có câu bỏ qua thì học lại cả buổi)
    tu_luot = max(int(td.get("luot_tu") or 0), int((td.get("luyen_tu") or {}).get(khoa) or 0))
    luot = [l for l in (td.get("luot") or [])[tu_luot:] if (l.get("ban") or 0) == ban and l.get("luc") and l.get("cach") != "app-on"]   # bỏ lượt ôn riêng (#329)
    # câu đã luyện đúng thì lượt nói chuyện của nó thuộc tổng kết nói chuyện, không đè số liệu luyện: buổi còn câu ôn thì hai màn cùng mở buổi này (#326)
    da_luyen = {l.get("nut") for l in luot if l.get("nhan") == "dung" and not l.get("on_tap") and l.get("cach") != "app-noi-chuyen"}
    luot = [l for l in luot if l.get("cach") != "app-noi-chuyen" or l.get("nut") not in da_luyen]
    theo: dict[str, list[int]] = {}
    for i, l in enumerate(luot):
        if not l.get("on_tap"):
            theo.setdefault(l.get("nut"), []).append(i)
    cau, xong_luc, noi_chuyen, dung = [], "", False, []
    for x in gt["nut"][slice(*ds[k])]:
        vt = theo.get(x["id"]) or []
        cuoi = next((j for j in range(len(vt) - 1, -1, -1) if luot[vt[j]].get("nhan") == "dung"), None)
        het = len(vt) if cuoi is None else cuoi
        lai = 0                                           # số lần chưa đúng ngay trước lần đúng cuối; câu bỏ qua: mọi lần chưa đúng
        while lai < het and luot[vt[het - lai - 1]].get("nhan") != "dung":
            lai += 1
        dung += vt[het - lai:het + 1]
        if cuoi is not None:
            xong_luc = max(xong_luc, luot[vt[cuoi]]["luc"])
            noi_chuyen |= luot[vt[cuoi]].get("cach") == "app-noi-chuyen"
        cau.append({"id": x["id"], "cau": x.get("muc_tieu") or "", "xong": cuoi is not None, "boQua": cuoi is None, "noiLai": lai, "goiY": False})
    if not (luc or xong_luc):
        return None
    # một phần buổi nói chuyện với Rob thì điểm nằm hai nơi ⇒ không cộng được chắc chắn
    diem = None if noi_chuyen else (td.get("diem_luyen") or {}).get(khoa)
    return {"id": "", "luyen": True, "buoi": k + 1, "ban": ban, "lan": lan, "tong": len(ds), "luc": luc or xong_luc,
            "giay": _giay_luyen(luot, k + 1, min(dung), max(dung)) if dung else None, "diem": diem,
            "soMuc": len(cau), "soXong": sum(1 for c in cau if c["xong"]), "cauCon": cau}


def dung_lan_dau(cc: list[dict]) -> int:
    return sum(1 for c in cc if not _vuong(c))


def cau_on(ds: list[tuple[dict, str]], ten: str, toi_da: int = TOI_DA_ON, con_on=None) -> list[dict]:
    """Câu con nên ôn từ các buổi `ds` = [(tổng kết, mã khoá)] xếp cũ → mới. Một câu gặp ở nhiều buổi thì lấy lần gần nhất: đã nói đúng ngay thì thôi.
    Sai nhiều đứng trước. `con_on(mã khoá, id câu, giờ xong buổi)` = câu còn ôn được và chưa ôn xong từ sau buổi đó (#329)."""
    gan: dict[tuple, dict] = {}
    for tk, ma in ds:
        for c in _cau_con(tk):
            id_ = (c.get("id") or "").split("~", 1)[0]     # câu ôn đầu buổi nói chuyện mang id «<gốc>~on»
            if c.get("cau"):
                gan.pop((ma, c["cau"]), None)              # tổng kết luyện ghi trước #324 không có id: cùng câu thì bản mới thay
                gan[(ma, id_ or c["cau"])] = {**c, "id": id_, "ma": ma, "luc": tk.get("luc") or "", "canOn": _can_on(tk, c)}
    on = sorted((c for c in gan.values() if c["canOn"] and (con_on is None or con_on(ma=c["ma"], id_=c["id"], luc=c["luc"]))), key=lambda c: -int(c.get("noiLai") or 0))
    return [{"cau": nc.dien(c["cau"], ten), "noiLai": int(c.get("noiLai") or 0), "ma": c["ma"], "id": c["id"]} for c in on[:toi_da]]


def _nhan_xet(con: dict, sp: dict, tk: dict, ten: str) -> dict:
    cc = _cau_con(tk)
    cau = lambda loc: [nc.dien(c.get("cau") or "", ten) for c in cc if c.get("cau") and loc(c)][:TOI_DA_DONG]  # noqa: E731
    ai = nc._doc_nx_tep(con["id"], tk["id"]).get("chu") if tk.get("id") else None        # bản L1 đã viết khi Ba Mẹ mở trang buổi; không gọi mới
    return {"khoa": sp.get("ten") or "", "buoi": tk.get("buoi"), "chu": nc.chu_nhan_xet(tk, ten, ai), "ketLuan": nc.ket_luan(tk, ten),
            "diemTot": cau(lambda c: not _can_on(tk, c)), "canRen": cau(lambda c: _can_on(tk, c)), "baMeThu": nc.dien(tk.get("baMeThu") or "", ten)}


def _buoi_cua_khoa(con: dict, sp: dict, td: dict) -> list[dict] | None:
    """Mọi buổi của một bài nói + trạng thái. Khoá loại khác / khuôn soạn sẵn ⇒ None (app hiện «Buổi x/y» như thẻ khoá)."""
    import mcp_hoc
    if hoc_app.loai_cua(sp) != "noi":
        return None
    gt, ban, _ = kho.giao_trinh_cho(con["id"], sp["ma"])
    if not gt or not gt.get("nut") or khuon_buoi.co_khuon_san(gt):
        return None
    i0, xong = mcp_hoc._vi_tri(td, ban, len(gt["nut"]))
    dang = khuon_buoi.so_buoi_dang(gt, td, ban, i0) - 1     # cùng số buổi với thẻ khoá (#326)
    diem = {x.get("buoi"): None if x.get("diem") is None and x.get("luyen") else int(x.get("diem") or 0)      # chỉ lượt học hiện tại của khoá
            for x in [*(td.get("noi_chuyen_xong") or []), *buoi_luyen(sp["ma"], td)]
            if (x.get("ban") or 0) == (ban or 0) and int(x.get("lan") or 0) == int(td.get("lan_hoc") or 0)}
    out = []
    for k in range(len(khuon_buoi.chia_buoi(gt))):
        tt = "xong" if xong or k < dang else "sap-hoc" if k == dang else "chua-mo"
        out.append({"so": k + 1, "chuDe": nc._chu_de(gt, k), "trangThai": tt, "diem": diem.get(k + 1) if tt == "xong" else None})
    return out


def _loc_on(con: dict, td_cua: dict[str, dict]):
    """Bộ lọc câu nên ôn: khoá con còn học, câu còn trong giáo trình, chưa ôn đúng ngay lần đầu kể từ buổi con vướng."""
    import on_cau
    dang = on_cau.khoa_on_duoc(con["id"])
    ids: dict[str, set] = {}

    def con_on(ma: str, id_: str, luc: str) -> bool:
        if dang is not None and ma not in dang:
            return False
        if ma not in ids:
            ids[ma] = {x["id"] for x in (kho.giao_trinh_cho(con["id"], ma)[0] or {}).get("nut") or []}
        return id_ in ids[ma] and ((td_cua[ma].get("da_on") or {}).get(id_) or "") < luc
    return con_on


def bao_cao(con: dict, luc: dt.datetime | None = None) -> dict:
    import trang_phu_huynh as tph
    tu, sau = tuan_nay(luc)
    ten = loi_day.ten_goi(con.get("ten") or "")
    x = tph.tien_do_con(con)
    dang = kho.doc_dang_hoc(con["id"])
    trong_tuan, khoa, td_cua = [], {}, {}
    for d in x["ds"]:
        if not d.get("da_hoc") and d["ma"] not in dang:
            continue
        sp, td = kho.doc_sp(d["ma"]) or {}, kho.doc_td(con["id"], d["ma"])
        td_cua[d["ma"]] = td
        trong_tuan += [(tk, sp) for tk in [*(td.get("luyen_xong") or []), *(td.get("noi_chuyen_xong") or []), *buoi_luyen(d["ma"], td)]
                       if tu <= (tk.get("luc") or "")[:10] < sau]
        if sp and d["ma"] in dang:
            khoa[d["ma"]] = {"d": d, "buoiCuaKhoa": _buoi_cua_khoa(con, sp, td)}
    trong_tuan.sort(key=lambda t: t[0].get("luc") or "")
    tom = [nc._tom_buoi({"id": "", **tk}) for tk, _ in trong_tuan]
    noi = [t for t in trong_tuan if not t[0].get("luyen")]                      # chỉ buổi nói chuyện có Rob nhận xét
    co_cau = all(_cau_con(tk) or not tk.get("soMuc") for tk, _ in trong_tuan)    # tổng kết cũ không ghi từng câu ⇒ không biết, không đoán
    thieu = lambda k: sum(1 for tk, _ in trong_tuan if tk.get("luyen") and tk.get(k) is None)  # noqa: E731
    so_xong, so_muc = sum(b["soXong"] for b in tom), sum(b["soMuc"] for b in tom)
    return {
        "tuan": {"tu": tu, "den": (dt.date.fromisoformat(sau) - dt.timedelta(days=1)).isoformat(), "soBuoi": len(tom),
                 "buoi": tom[0]["buoi"] if len(tom) == 1 else None, "diem": sum(b["diem"] for b in tom), "diemTong": hoc_app.diem_thuong(con["id"]),
                 "soXong": so_xong, "soMuc": so_muc, "phut": sum(b["phut"] for b, (tk, _) in zip(tom, trong_tuan) if not tk.get("luyen") or tk.get("giay") is not None),
                 "buoiThieuPhut": thieu("giay"), "buoiThieuDiem": thieu("diem"),
                 "dungLanDau": sum(dung_lan_dau(_cau_con(tk)) for tk, _ in trong_tuan) if co_cau else None,
                 "cauOn": cau_on([(tk, sp.get("ma") or "") for tk, sp in trong_tuan], ten, con_on=_loc_on(con, td_cua)),
                 "onDuoc": True,                                              # #329: máy chủ có đường ôn câu ⇒ app hiện nút «Ôn N câu này»
                 "tuTin": tu_tin(so_xong, so_muc, sum(1 for tk, _ in trong_tuan for c in _cau_con(tk) if _vuong(c)))},
        "nhanXet": _nhan_xet(con, noi[-1][1], noi[-1][0], ten) if noi else None,
        "chon": x["chon"], "khoa": [khoa[m] for m in dang if m in khoa]}
