"""Đạo diễn của kịch bản kiến thức: SERVER quyết học viên đang ở nút nào và đi tiếp ra sao.

Luật cứng, cùng tinh thần `giai_doan.DieuPhoi` của bài luyện nói: **ChatGPT không tự nhảy
bước.** Nó dạy thế nào tuỳ nó, nhưng nút nào đang mở, qua nút khi nào, đổi phương pháp khi
nào là do đây quyết — dựa trên điểm kiểm chấm ở server, không dựa trên lời model kể lại.

Trạng thái mỗi nút nằm trong tiến độ (`td["kt"][nut_id]`), cùng file với `nut_i`, `luot`,
Leitner của bản web, nên /admin → Tiến độ, Hành trình, sức khoẻ nút đọc được như mọi bài:

    {"dat": ["C1"], "sai_lien": 0, "nop": 3, "pp": "vi_du_mau", "doi_pp": 0}
"""
import kho
import kien_thuc
import phuong_phap

PHEP = {">": lambda a, b: a > b, ">=": lambda a, b: a >= b, "==": lambda a, b: a == b}


def tt_nut(td: dict, nut_id: str) -> dict:
    kt = td.setdefault("kt", {})
    return kt.setdefault(nut_id, {"dat": [], "sai_lien": 0, "nop": 0, "pp": None, "doi_pp": 0})


def _nhin_tt(td: dict, nut_id: str) -> dict:
    """Như `tt_nut` nhưng không ghi gì vào `td` (cho đường chỉ đọc)."""
    return (td.get("kt") or {}).get(nut_id) or {"dat": [], "sai_lien": 0, "nop": 0, "pp": None, "doi_pp": 0}


def nut_xong(nut: dict, tt: dict) -> bool:
    can = {d["id"] for d in nut.get("diem_kiem", [])}
    return bool(can) and can <= set(tt.get("dat", []))


def vi_tri(gt: dict, td: dict, ban: int) -> tuple[int, bool]:
    """(chỉ số nút đang mở, đã xong cả khoá). Khác bản đã ghim thì học lại từ đầu."""
    n = len(gt.get("nut", []))
    if td.get("ban") != ban:
        return 0, False
    if td.get("xong"):
        return n - 1, True
    return max(0, min(td.get("nut_i", 0), n - 1)), False


def buoc(sp: dict, gt: dict, td: dict, ban: int, nut_id: str | None = None) -> dict:
    """Bước học hiện tại. `nut_id` để ôn một nút ĐÃ QUA; nút chưa tới thì không mở."""
    i, xong = vi_tri(gt, td, ban)
    on = False
    if nut_id:
        j, _ = kien_thuc.nut_theo_id(gt, nut_id)
        if j < 0:
            raise ValueError(f"không có nút «{nut_id}»")
        if j > i and not xong:
            raise ValueError(f"nút «{nut_id}» chưa mở; nút đang mở là «{gt['nut'][i]['id']}»")
        on = j < i or xong
        i = j
    nut = gt["nut"][i]
    tt = _nhin_tt(td, nut["id"]) if td.get("ban") == ban else _nhin_tt({}, nut["id"])
    pp_ds = phuong_phap.phuong_phap_cua_nut(sp, nut)
    pp = tt.get("pp") if tt.get("pp") in pp_ds else pp_ds[0]
    return {"i": i, "tong": len(gt["nut"]), "nut": nut, "pp": pp, "pp_ds": pp_ds,
            "da_dat": list(tt.get("dat", [])), "on_tap": on, "xong_khoa": xong,
            "doi_pp": tt.get("doi_pp", 0)}


def _luat_kich(pp: dict, tt: dict) -> dict | None:
    for r in pp.get("luat", []) or []:
        dk = r.get("dieu_kien") or {}
        gia_tri = {"sai_lien_tiep": tt.get("sai_lien", 0), "so_lan_nop": tt.get("nop", 0)}.get(dk.get("truong"))
        ham = PHEP.get(dk.get("phep"))
        if gia_tri is not None and ham and ham(gia_tri, dk.get("tri", 0)):
            return r
    return None


def ap_nop(sp: dict, gt: dict, d: dict, ban: int, nut_id: str, dk_id: str, dung: bool, *,
           lang: str, cach: str, pp_dang: str | None = None, tra_loi=None, can_giup: bool = False) -> dict:
    """Áp một lần nộp điểm kiểm vào tiến độ `d` (sửa tại chỗ) → kết quả cho widget / ChatGPT.

    `can_giup` (#117): học viên nói «không biết» thay vì trả lời. Với đạo diễn đó là MỘT LẦN CHƯA ĐẠT
    (`dung=False`: tăng `sai_lien` và `nop`, nên 2 lần liên tiếp vẫn đổi phương pháp — người bí mà
    cứ giảng theo một cách thì không có lý do gì khá hơn), nhưng lượt được ghi `nhan="can_giup"` chứ
    KHÔNG phải `"sai"`: `so_lieu_kt` bỏ lượt này khỏi tỉ lệ đúng, vì họ không trả lời sai điểm kiểm.

    Gọi bên trong `kho.sua_td` để đọc–sửa–ghi trong một lượt."""
    i, nut = kien_thuc.nut_theo_id(gt, nut_id)
    if nut is None:
        raise ValueError(f"không có nút «{nut_id}»")
    dang, xong_truoc = vi_tri(gt, d, ban)
    if i > dang and not xong_truoc:
        raise ValueError(f"nút «{nut_id}» chưa mở; nút đang mở là «{gt['nut'][dang]['id']}»")
    tt = tt_nut(d, nut_id)
    pp_ds = phuong_phap.phuong_phap_cua_nut(sp, nut)
    pp_ma = tt.get("pp") if tt.get("pp") in pp_ds else (pp_dang if pp_dang in pp_ds else pp_ds[0])
    tt["pp"] = pp_ma
    tt["nop"] = tt.get("nop", 0) + 1
    xong_nut_truoc = nut_xong(nut, tt)

    d["luot"].append({"luc": kho.bay_gio(), "nut": nut_id, "nhan": "dung" if dung else "can_giup" if can_giup else "sai", "ban": ban,
                      "cach": cach, "kieu": "diem_kiem", "diem_kiem": dk_id, "lang": lang,
                      "phuong_phap": pp_ma, **({"tra_loi": tra_loi} if tra_loi is not None else {})})

    hanh_dong, buoc_ke = "o_lai", None
    if dung:
        tt["sai_lien"] = 0
        if dk_id not in tt["dat"]:
            tt["dat"].append(dk_id)
    else:
        tt["sai_lien"] = tt.get("sai_lien", 0) + 1
        kho._ap_hoc(d, nut_id, "sai")

    if dung:
        # Đúng mà nút chưa xong: học viên làm TIẾP điểm kiểm còn lại trên CÙNG trang. Trước 01/10
        # chỗ này trả `o_lai`, ChatGPT hiểu là "giảng lại" và dựng trang mới sau MỖI câu đúng —
        # học viên nộp lại câu đã đạt, vòng lặp không dứt (gặp thật khi giáo viên học thử).
        hanh_dong = "lam_tiep"
    if nut_xong(nut, tt):
        if not xong_nut_truoc:
            kho._ap_hoc(d, nut_id, "dung")
        if i == dang and not xong_truoc:
            if i + 1 >= len(gt["nut"]):
                d["nut_i"], d["xong"] = i, True
                hanh_dong = "xong_khoa"
            else:
                d["nut_i"] = i + 1
                ke = gt["nut"][i + 1]
                hanh_dong = "sang_nut"
                buoc_ke = {"node_id": ke["id"], "tieu_de": kien_thuc.chu_hoac_nguon(ke.get("ten"), lang, kien_thuc.nguon_cua(sp))}
    elif not dung:
        pp = phuong_phap.doc(pp_ma) or {}
        r = _luat_kich(pp, tt)
        if r and (r.get("hanh_dong") or {}).get("kieu") == "DOI_PHUONG_PHAP" and len(pp_ds) > 1:
            tt["pp"] = pp_ds[(pp_ds.index(pp_ma) + 1) % len(pp_ds)]
            tt["sai_lien"] = 0
            tt["doi_pp"] = tt.get("doi_pp", 0) + 1
            hanh_dong = "doi_phuong_phap"
        elif r and (r.get("hanh_dong") or {}).get("kieu") in ("GOI_Y_ON", "DOI_PHUONG_PHAP"):
            hanh_dong = "goi_y_on"
    d["sua_luc"] = kho.bay_gio()
    return {"hanh_dong": hanh_dong, "buoc_ke": buoc_ke, "da_dat": list(tt["dat"]),
            "nut_xong": nut_xong(nut, tt), "phuong_phap": tt["pp"]}
