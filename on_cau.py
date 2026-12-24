"""#329 Ôn lại đúng những câu con nói sai, mở từ Báo cáo học tập (`POST /api/m/con/:id/on-cau`, `…/on-cau/tra-loi`).

Lượt ôn đứng RIÊNG: không đụng `buoi_dang`, `nut_i`, số buổi, điểm thưởng, `sua_luc`. Mỗi câu trả lời ghi một lượt `on_tap` với `cach` = `CACH` (báo cáo và
thời gian luyện bỏ qua lượt này) và cập nhật Leitner như buổi ôn. Hai ô riêng trong tiến độ của khoá:
  · `on_cau` {id câu: số lần chưa đúng trong lượt ôn đang mở}
  · `da_on`  {id câu: giờ ôn đúng ngay lần đầu} ⇒ câu rời danh sách nên ôn tới khi con lại vướng ở một buổi sau đó.
Chấm khớp chuỗi `mcp_hoc.cham`, không gọi AI."""
from __future__ import annotations

import hoc_app
import kho
import khuon_buoi
import loi_day

TOI_DA = 5
CACH = "app-on"


def khoa_on_duoc(hv: str) -> set[str] | None:
    """Khoá con đang học (ôn được). None = con chưa từng chọn khoá (học qua ChatGPT từ trước) ⇒ mọi khoá con được học."""
    return set(kho.doc_dang_hoc(hv)) if kho.co_dang_hoc(hv) else None


def _tim(con: dict, muc: list[tuple[str, str]]) -> list[tuple[dict, int, int, dict]]:
    """[(mã khoá, id câu)] → [(sp, bản, chỉ số, câu)] của các câu còn ôn được. Khoá con không được học ⇒ từ chối cả yêu cầu; khoá đã ngừng,
    câu không còn trong giáo trình ⇒ bỏ câu đó."""
    import mcp_hoc
    duoc = {d["ma"] for d in mcp_hoc.ds_bai(con["id"])}
    if any(ma not in duoc for ma, _ in muc):
        raise hoc_app.LoiHoc("khong_duoc_hoc", "Con chưa được học khoá này.", 403)
    dang = khoa_on_duoc(con["id"])
    gt_cua: dict[str, tuple] = {}
    out = []
    for ma, id_ in muc:
        if dang is not None and ma not in dang:
            continue
        if ma not in gt_cua:
            gt_cua[ma] = (kho.doc_sp(ma), *kho.giao_trinh_cho(con["id"], ma)[:2])
        sp, gt, ban = gt_cua[ma]
        if not sp or not gt or hoc_app.loai_cua(sp) != "noi":
            continue
        i = next((j for j, x in enumerate(gt.get("nut") or []) if x["id"] == id_), None)
        if i is not None:
            out.append((sp, ban, i, gt["nut"][i]))
    return out


def _muc(x) -> tuple[str, str]:
    ma, id_ = (x.get("ma"), x.get("id")) if isinstance(x, dict) else (None, None)
    if not (isinstance(ma, str) and isinstance(id_, str) and 0 < len(ma) <= 80 and 0 < len(id_) <= 80):
        raise hoc_app.LoiHoc("yeu_cau_sai", "Yêu cầu thiếu câu cần ôn.")
    return ma, id_


def mo(con: dict, body: dict) -> dict:
    """{cau:[{ma, id}]} → {cau:[bước luyện nói + {ma, id}]}, tối đa `TOI_DA` câu, giữ thứ tự gửi lên. Mở lại thì đếm lần sai từ đầu."""
    ds = body.get("cau")
    if not isinstance(ds, list) or not ds or len(ds) > TOI_DA:
        raise hoc_app.LoiHoc("yeu_cau_sai", f"Mỗi lần ôn từ 1 tới {TOI_DA} câu.")
    hv, ten = con["id"], loi_day.ten_goi(con.get("ten") or "")
    cau = _tim(con, list(dict.fromkeys(_muc(x) for x in ds)))
    for ma in {sp["ma"] for sp, *_ in cau}:
        _dat_lai(hv, ma, [x["id"] for sp, _, _, x in cau if sp["ma"] == ma])
    out = []
    for vt, (sp, _, i, x) in enumerate(cau):
        xh, _ = hoc_app._xh(sp)
        nut = khuon_buoi._ban_sao(x, i, "on", "S3", f"Ôn lại câu đã học: {x['muc_tieu']} {xh['hoc_vien'].capitalize()} nói lại nhé.")
        b = hoc_app._buoc_noi({"gt": {"nut": [nut], "buoi": {"so": 0, "tong": 0}}, "i": 0}, sp.get("ten") or "", sp["ma"], ten)
        out.append({**b, "viTri": vt, "tong": len(cau), "ma": sp["ma"], "id": x["id"]})
    return {"cau": out}


@kho.khoa_theo_con
def _dat_lai(hv: str, ma: str, ids: list[str]) -> None:
    d = kho.doc_td(hv, ma)
    cu = d.get("on_cau") or {}
    if any(i in cu for i in ids):
        d["on_cau"] = {k: v for k, v in cu.items() if k not in ids}
        kho._ghi_td(hv, ma, d)


@kho.khoa_theo_con
def _ghi(hv: str, ma: str, luot: dict, khoa: str | None) -> None:
    """Một lượt ôn. Gửi lại cùng `khoa` (mất mạng sau khi máy chủ đã ghi) thì không ghi lần hai."""
    d = kho.doc_td(hv, ma)
    if khoa and khoa in (d.get("khoa_da_ghi") or []):
        return
    d["luot"].append(luot)
    kho._ap_hoc(d, luot["nut"], luot["nhan"])
    sai = d.get("on_cau") or {}
    if luot["nhan"] != "dung":
        d["on_cau"] = {**sai, luot["nut"]: int(sai.get(luot["nut"]) or 0) + 1}
    elif not sai.get(luot["nut"]):
        d["da_on"] = {**(d.get("da_on") or {}), luot["nut"]: luot["luc"]}
    if khoa:
        d["khoa_da_ghi"] = ((d.get("khoa_da_ghi") or []) + [khoa])[-50:]
    kho._ghi_td(hv, ma, d)


def tra_loi(con: dict, body: dict) -> dict:
    """{ma, id, traLoi, khoa?} → kết quả chấm như `tra-loi` của buổi học, không điểm thưởng."""
    import mcp_hoc
    muc = _muc(body)
    tl = body.get("traLoi") if isinstance(body.get("traLoi"), str) else ""
    if not tl.strip():
        raise hoc_app.LoiHoc("thieu_tra_loi", "Gõ câu trả lời trước đã nhé.")
    khoa = body.get("khoa") if isinstance(body.get("khoa"), str) and 8 <= len(body["khoa"]) <= 80 else None
    cau = _tim(con, [muc])
    if not cau:
        raise hoc_app.LoiHoc("khong_con_cau", "Câu này không còn trong khoá con đang học.", 409)
    sp, ban, i, x = cau[0]
    c = mcp_hoc.cham(tl, x)
    dung = c["ket_qua"] == "dung"
    _ghi(con["id"], sp["ma"], {"luc": kho.bay_gio(), "nut": x["id"], "nguoi": tl[:300], "nhan": c["ket_qua"], "ban": ban, "cach": CACH,
                               "giong": c["diem"], "on_tap": True}, khoa)
    xh, _ = hoc_app._xh(sp)
    goi = {} if dung else loi_day.goi_y_sai(tl, x, xh)
    khen = hoc_app._dien(hoc_app._mot(x.get("khen")), loi_day.ten_goi(con.get("ten") or "")) or loi_day.khen(x, i, xh) if dung else None
    kq = {"dung": dung, "diem": c["diem"], "ganDung": bool(c.get("gan_dung")), "goiY": goi.get("goi_y") or None,
          "moiNoiLai": goi.get("moi_noi_lai") or None, "khen": khen, "giaiThich": None}
    hoc_app._nho_phan_hoi(con, kq)
    return kq


def cau_doc(con: dict, ck: str) -> str:
    """Câu mẫu để đọc to (`giong/doc` nguon «on_mau», `checkpointId` = «<mã khoá>|<id câu>»), ô {ten} đọc ví dụ trung tính."""
    import o_bien
    ma, _, id_ = (ck or "").partition("|")
    cau = _tim(con, [_muc({"ma": ma, "id": id_})])
    mau = (cau[0][3].get("muc_tieu") or "") if cau else ""
    return o_bien.doc_to(mau) if o_bien.co_bien(mau) else mau
