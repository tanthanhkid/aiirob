"""Số đo của khoá KIẾN THỨC — đọc từ tiến độ (`du_lieu/tien_do`), không từ log, như `so_lieu.py`.

Ba câu hỏi admin cần trả lời được bằng số chứ không bằng cảm giác:
  · Phần nào học viên kẹt? — tỉ lệ qua điểm kiểm NGAY LẦN ĐẦU, số lần nộp trung bình, tỉ lệ bị đổi phương pháp.
  · Phương pháp nào dạy tốt hơn trên CÙNG một phần? — tỉ lệ đúng của các lần nộp theo phương pháp đang dùng.
    Chỉ so được khi cùng phần; so chéo phần là so độ khó của phần, không phải của phương pháp.
  · Học bằng ngôn ngữ nào thì kết quả ra sao? — lệch lớn giữa hai ngôn ngữ ở cùng điểm kiểm thường là
    bản dịch đề có vấn đề, không phải học viên kém.

Mẫu nhỏ thì nói mẫu nhỏ: mỗi con số đi kèm `n`, và dưới `MAU_TOI_THIEU` thì gắn cờ `it_mau` —
hai học viên không nói được phương pháp nào tốt hơn.
"""
from collections import defaultdict

import kho
import kien_thuc
import ngay_hoc

MAU_TOI_THIEU = 5


def _td_tho(ma: str) -> list[dict]:
    """Tiến độ THÔ (có `luot`, `kt`, `bang_chung`) của mọi học viên một khoá — `kho.ds_td` chỉ
    trả bảng tóm tắt. Một lệnh MGET ở chế độ Redis."""
    import json
    out = []
    for _p, chu in kho._doc_het(kho.TIEN_DO):
        try:
            d = json.loads(chu)
        except Exception:
            continue
        if d.get("san_pham") == ma:
            d["hoc_vien"] = kho.an_toan(d.get("hoc_vien") or "")
            if d["hoc_vien"].startswith("thu-"):      # học viên thử của giáo viên (#40): không phải số liệu thật
                continue
            out.append(d)
    return out


def _ti_le(dung: int, tong: int) -> float | None:
    return round(dung / tong, 3) if tong else None


def tong_hop(ma: str) -> dict:
    sp = kho.doc_sp(ma)
    if not sp or not kien_thuc.la_kien_thuc(sp):
        raise ValueError(f"«{ma}» không phải khoá kiến thức")
    gt = sp.get("giaotrinh") or {}
    nguon = kien_thuc.nguon_cua(sp)
    ds_td = _td_tho(ma)

    theo_nut = {n["id"]: {"id": n["id"], "ten": kien_thuc.chu_hoac_nguon(n.get("ten"), nguon, nguon),
                          "toi": 0, "xong": 0, "doi_pp": 0,
                          "diem_kiem": {d["id"]: {"id": d["id"], "loai": d["loai"], "nop": 0, "dung": 0,
                                                  "hv_nop": 0, "dung_lan_dau": 0, "can_giup": 0} for d in n.get("diem_kiem", [])}}
                for n in gt.get("nut", [])}
    theo_pp = defaultdict(lambda: defaultdict(lambda: {"nop": 0, "dung": 0}))     # nút → pp → đếm
    theo_lang = defaultdict(lambda: {"hv": set(), "nop": 0, "dung": 0})
    bang_chung = {"tong": 0, "dat": 0}
    hv_hoat_dong = 0

    for td in ds_td:
        luot = [l for l in td.get("luot", []) if l.get("kieu") == "diem_kiem"]
        if luot:
            hv_hoat_dong += 1
        hv = td.get("hoc_vien")
        kt = td.get("kt") or {}
        for nid, tt in kt.items():
            if nid in theo_nut:
                theo_nut[nid]["toi"] += 1
                theo_nut[nid]["doi_pp"] += 1 if tt.get("doi_pp") else 0
                can = set(theo_nut[nid]["diem_kiem"])
                if can and can <= set(tt.get("dat", [])):
                    theo_nut[nid]["xong"] += 1
        lan_dau = {}
        for l in luot:
            nid, did = l.get("nut"), l.get("diem_kiem")
            if nid not in theo_nut or did not in theo_nut[nid]["diem_kiem"]:
                continue
            c = theo_nut[nid]["diem_kiem"][did]
            if l.get("nhan") == "can_giup":       # #117: «con không biết» không phải đáp án sai → không vào tỉ lệ đúng
                c["can_giup"] = c.get("can_giup", 0) + 1
                continue
            dung = l.get("nhan") == "dung"
            c["nop"] += 1
            c["dung"] += dung
            if (nid, did) not in lan_dau:
                lan_dau[(nid, did)] = dung
            pp = l.get("phuong_phap") or "?"
            theo_pp[nid][pp]["nop"] += 1
            theo_pp[nid][pp]["dung"] += dung
            lg = l.get("lang") or nguon
            theo_lang[lg]["hv"].add(hv)
            theo_lang[lg]["nop"] += 1
            theo_lang[lg]["dung"] += dung
        for (nid, did), dung in lan_dau.items():
            c = theo_nut[nid]["diem_kiem"][did]
            c["hv_nop"] += 1
            c["dung_lan_dau"] += dung
        for b in td.get("bang_chung") or []:
            bang_chung["tong"] += 1
            bang_chung["dat"] += bool(b.get("dat"))

    nut_ra = []
    for n in theo_nut.values():
        dks = []
        for c in n["diem_kiem"].values():
            dks.append({**c, "ti_le_dung": _ti_le(c["dung"], c["nop"]),
                        "ti_le_dung_lan_dau": _ti_le(c["dung_lan_dau"], c["hv_nop"]),
                        "nop_tb": round(c["nop"] / c["hv_nop"], 2) if c["hv_nop"] else None,
                        "it_mau": c["hv_nop"] < MAU_TOI_THIEU})
        pp = [{"phuong_phap": k, "nop": v["nop"], "ti_le_dung": _ti_le(v["dung"], v["nop"]),
               "it_mau": v["nop"] < MAU_TOI_THIEU} for k, v in sorted(theo_pp[n["id"]].items())]
        nut_ra.append({**{k: n[k] for k in ("id", "ten", "toi", "xong", "doi_pp")},
                       "ti_le_xong": _ti_le(n["xong"], n["toi"]), "diem_kiem": dks, "theo_phuong_phap": pp})
    lang_ra = [{"lang": k, "hoc_vien": len(v["hv"]), "nop": v["nop"], "ti_le_dung": _ti_le(v["dung"], v["nop"]),
                "it_mau": len(v["hv"]) < MAU_TOI_THIEU} for k, v in sorted(theo_lang.items())]
    return {"ma": ma, "hoc_vien": hv_hoat_dong, "nut": nut_ra, "theo_ngon_ngu": lang_ra,
            "bang_chung": bang_chung, "mau_toi_thieu": MAU_TOI_THIEU}


def tien_do_lop(ma_lop: str) -> list[dict]:
    """Bảng cho giáo viên: mỗi học viên của lớp × mỗi khoá kiến thức của lớp — đang ở phần nào,
    đạt bao nhiêu điểm kiểm, lần cuối hoạt động. KHÔNG có mã học viên."""
    lop = kho.doc_lop(ma_lop)
    if not lop:
        return []
    ma_bai = [d["ma"] for d in kho.ds_san_pham(chi_xuat_ban=True)] if lop["bai"] == "tat_ca" else lop["bai"]
    out = []
    for hv in kho.hv_cua_lop(ma_lop):
        dong = {"hoc_vien": hv.get("ten"), "ngon_ngu": hv.get("ngon_ngu"), "khoa": []}
        for ma in ma_bai:
            sp = kho.doc_sp(ma)
            if not sp:
                continue
            td = kho.doc_td(hv["id"], ma)
            gt = sp.get("giaotrinh") or {}
            tong_dk = sum(len(n.get("diem_kiem", [])) for n in gt.get("nut", [])) if kien_thuc.la_kien_thuc(sp) else 0
            dat = sum(len(v.get("dat", [])) for v in (td.get("kt") or {}).values())
            dong["khoa"].append({"ma": ma, "ten": sp.get("ten") or ma, "nut_i": td.get("nut_i", 0),
                                 "so_nut": len(gt.get("nut", [])), "xong": bool(td.get("xong")),
                                 "diem_kiem_dat": dat, "diem_kiem_tong": tong_dk,
                                 "lan_cuoi": td.get("sua_luc", "") if td.get("luot") else ""})
            dong["khoa"][-1]["ngay"], dong["khoa"][-1]["so_ngay"] = ngay_hoc.ngay_cua(sp, td)
        out.append(dong)
    return out
