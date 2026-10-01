"""Cổng kiểm trang: chỗ giữ lời hứa "ChatGPT sáng tạo nhưng không ra khỏi kịch bản".

ChatGPT soạn trang học dạng JSON (danh sách khối) rồi gọi `render_page`. Trang chỉ tới được
widget khi qua cổng này. Chặn được, bằng luật tất định:

  · nút phải là nút server đang mở (hoặc nút đã qua, để ôn) — ChatGPT không tự nhảy bước;
  · mọi khối thuộc danh sách khối của phương pháp server chọn cho nút;
  · khối điểm kiểm chỉ mang `ref` — đề, lựa chọn do server điền từ bản đã duyệt, đáp án
    KHÔNG BAO GIỜ xuống widget;
  · không khối nào chép đáp án số của điểm kiểm; bài luyện tập không được trùng đáp án đó;
  · mô phỏng chỉ dùng công thức khai trong kịch bản (tham chiếu `ref`, không nhận công thức từ ChatGPT);
  · khối cần nguồn phải ghi mã kiến thức có thật (K1, K2…);
  · số khối, độ dài chữ trong giới hạn;
  · khối an toàn do server chèn đầu trang, ChatGPT không gửi, không sửa.

KHÔNG chặn được: từng câu giải thích có trung thành với kiến thức gốc hay không — máy không
kiểm được mà không gọi thêm LLM. Giảm bằng: kiến thức gốc gửi nguyên văn kèm mã, mỗi khối ghi
`nguon`, mọi trang được lưu để admin duyệt, và nút "Báo nội dung sai" trong widget.
"""
import re
import secrets

import kien_thuc
import phuong_phap

TOI_DA_CHU_MOT_TRUONG = 2000
TOI_DA_CHU_CA_TRANG = 12000
TOI_DA_KHOI = 8


def _dinh_dang_so(x: float) -> list[str]:
    """Các cách viết một đáp án số thường gặp trong chữ: 11.236.000 · 11,236,000 · 11236000;
    111,6 · 111.6. Số nguyên nhỏ (< 1000) không dò — "25" hay "3" xuất hiện tự nhiên trong
    kiến thức (ngưỡng BMI 25), dò là chặn oan."""
    out = []
    if float(x).is_integer():
        n = int(x)
        if abs(n) < 1000:
            return []
        out += [f"{n:,}".replace(",", "."), f"{n:,}", str(n)]
    else:
        s = f"{x:.10g}"
        out += [s, s.replace(".", ",")]
    return out


def _chu_trong(b) -> list[str]:
    if isinstance(b, str):
        return [b]
    if isinstance(b, dict):
        return [s for k, v in b.items() if k not in ("type", "ref", "nguon", "dap_an", "sai_so", "id") for s in _chu_trong(v)]
    if isinstance(b, list):
        return [s for v in b for s in _chu_trong(v)]
    return []


def _chan_cuoi(s: str, mau: str) -> bool:
    return re.search(r"(?<![\d.,])" + re.escape(mau) + r"(?![\d])", s) is not None


def kiem_trang(sp: dict, buoc: dict, lang: str, blocks: list[dict], hv_da_dat: list[str],
               canh_bao_thuat_ngu: bool = True) -> tuple[dict | None, list[str], list[str]]:
    """→ (trang đã điền cho widget | None, lỗi, cảnh báo). Có lỗi thì trang là None và ChatGPT
    nhận danh sách lỗi để tự sửa rồi gửi lại.

    `canh_bao_thuat_ngu=False` cho trang xem thử MÁY dựng ở /admin: nó in nguyên kiến thức gốc
    bằng ngôn ngữ nguồn (ChatGPT mới là bên dịch lời giảng), nên cảnh báo "thuật ngữ nên viết là…"
    ở đó là cảnh báo oan."""
    nguon = kien_thuc.nguon_cua(sp)
    nut = buoc["nut"]
    pp = phuong_phap.doc(buoc["pp"]) or phuong_phap.doc("vi_du_mau")
    duoc = phuong_phap.khoi_duoc_dung(pp)
    toi_da = (pp.get("gioi_han_trang") or {}).get("so_khoi_toi_da", TOI_DA_KHOI)
    kid = {k["id"] for k in nut.get("kien_thuc", [])}
    dk_theo = {d["id"]: d for d in nut.get("diem_kiem", [])}
    mp_theo = {m["id"]: m for m in nut.get("mo_phong", []) or []}
    chinh_sach = sp.get("diem_kiem_chua_dich") or "chan"
    loi, canh_bao = [], []

    if not blocks:
        loi.append("trang rỗng: cần ít nhất một khối")
    if len(blocks) > toi_da:
        loi.append(f"trang có {len(blocks)} khối, phương pháp «{buoc['pp']}» cho tối đa {toi_da}")

    # đáp án số của mọi điểm kiểm trong nút — để dò chép lộ và bài luyện trùng số
    so_dap_an = {d["id"]: float(d["dap_an"]) for d in nut.get("diem_kiem", []) if d.get("loai") == "tinh_so"}
    tong_chu = 0
    ref_da_gap = set()
    for i, b in enumerate(blocks):
        t, ten = b.get("type"), f"khối {i + 1} ({b.get('type')})"
        if t in phuong_phap.KHOI_SERVER:
            loi.append(f"{ten}: khối này do server chèn, không gửi")
            continue
        if t not in phuong_phap.KHOI:
            loi.append(f"{ten}: loại khối không có (có: {', '.join(phuong_phap.KHOI)})")
            continue
        if t not in duoc:
            loi.append(f"{ten}: không thuộc phương pháp «{phuong_phap.ten(pp, 'vi')}» — được dùng: {', '.join(duoc)}")
        ng = b.get("nguon") or []
        if t in phuong_phap.KHOI_CAN_NGUON and not ng:
            loi.append(f"{ten}: cần «nguon» là các mã kiến thức gốc đã dùng ({', '.join(sorted(kid))})")
        la = [x for x in ng if x not in kid]
        if la:
            loi.append(f"{ten}: mã kiến thức {la} không có trong nút (có: {', '.join(sorted(kid))})")
        chu = _chu_trong(b)
        for s in chu:
            if len(s) > TOI_DA_CHU_MOT_TRUONG:
                loi.append(f"{ten}: một đoạn chữ dài {len(s)} ký tự, tối đa {TOI_DA_CHU_MOT_TRUONG}")
        tong_chu += sum(len(s) for s in chu)
        if t != "diem_kiem":
            for did, v in so_dap_an.items():
                if any(_chan_cuoi(s, m) for s in chu for m in _dinh_dang_so(v)):
                    loi.append(f"{ten}: để lộ đáp án của điểm kiểm {did} — ví dụ phải dùng số liệu khác")

        if t == "diem_kiem":
            ref = b.get("ref")
            if ref not in dk_theo:
                loi.append(f"{ten}: điểm kiểm «{ref}» không có trong nút (có: {', '.join(dk_theo)})")
            elif ref in ref_da_gap:
                loi.append(f"{ten}: điểm kiểm «{ref}» xuất hiện hai lần")
            ref_da_gap.add(ref)
        elif t == "mo_phong":
            ref = b.get("ref")
            m = mp_theo.get(ref)
            if not m:
                loi.append(f"{ten}: mô phỏng «{ref}» không có trong kịch bản của nút"
                           + (f" (có: {', '.join(mp_theo)})" if mp_theo else " — nút này không khai mô phỏng nào"))
            else:
                bien = {x["ten"]: x for x in m.get("bien", [])}
                for k, v in (b.get("gia_tri_dau") or {}).items():
                    if k not in bien:
                        loi.append(f"{ten}: biến «{k}» không có trong mô phỏng (có: {', '.join(bien)})")
                    elif not (bien[k]["min"] <= v <= bien[k]["max"]):
                        loi.append(f"{ten}: {k} = {v} ngoài khoảng {bien[k]['min']}–{bien[k]['max']}")
        elif t == "dien_khuyet":
            da = b.get("dap_an")
            if da is None or (isinstance(da, str) and not da.strip()):
                loi.append(f"{ten}: bài luyện tập cần «dap_an» để widget chấm ngay")
            elif isinstance(da, (int, float)) and not isinstance(da, bool):
                for did, v in so_dap_an.items():
                    if abs(float(da) - v) <= max(1e-9, abs(v) * 1e-9):
                        loi.append(f"{ten}: bài luyện tập trùng đáp án điểm kiểm {did} — dùng số liệu khác")
            if (b.get("sai_so") or 0) < 0:
                loi.append(f"{ten}: sai_so không được âm")
        elif t == "tinh_huong":
            lc = b.get("lua_chon") or []
            if not 2 <= len(lc) <= 4:
                loi.append(f"{ten}: cần 2–4 phương án")
            if not any(x.get("hop_ly") for x in lc):
                loi.append(f"{ten}: cần ít nhất một phương án hợp lý")
        elif t == "bang":
            cot, dong = b.get("cot") or [], b.get("dong") or []
            if not cot or len(cot) > 8 or not dong or len(dong) > 20:
                loi.append(f"{ten}: bảng cần 1–8 cột và 1–20 dòng")
            elif any(len(r) != len(cot) for r in dong):
                loi.append(f"{ten}: mỗi dòng phải có đúng {len(cot)} ô")
        elif t == "the_lat" and not 1 <= len(b.get("the") or []) <= 12:
            loi.append(f"{ten}: cần 1–12 thẻ")
        elif t == "buoc_giai" and not 1 <= len(b.get("buoc") or []) <= 10:
            loi.append(f"{ten}: cần 1–10 bước")
        elif t == "hoi_dap" and len(b.get("goi_y") or []) > 4:
            loi.append(f"{ten}: tối đa 4 gợi ý trả lời nhanh")
    if tong_chu > TOI_DA_CHU_CA_TRANG:
        loi.append(f"trang dài {tong_chu} ký tự, tối đa {TOI_DA_CHU_CA_TRANG} — tách thành hai trang")

    # thuật ngữ: học bằng ngôn ngữ khác nguồn mà vẫn để nguyên thuật ngữ gốc
    duyet = kien_thuc.da_duyet(sp, lang)
    if lang != nguon and duyet and canh_bao_thuat_ngu:
        toan_van = " ".join(s for b in blocks for s in _chu_trong(b)).casefold()
        for t in kien_thuc.thuat_ngu_theo(nut, lang, nguon):
            if t["goc"].casefold() in toan_van and t["dich"].casefold() not in toan_van:
                canh_bao.append(f"thuật ngữ «{t['goc']}» nên viết là «{t['dich']}» (bản dịch đã duyệt)")
    if loi:
        return None, loi, canh_bao

    ra = []
    if sp.get("an_toan"):
        an = kien_thuc.chu(sp["an_toan"], lang, nguon) if duyet else None
        if an is None:
            an = kien_thuc.chu_hoac_nguon(sp["an_toan"], nguon, nguon)
            canh_bao.append(f"khối an toàn chưa có bản dịch đã duyệt sang «{lang}», đang hiện bằng «{nguon}»")
        ra.append({"type": "an_toan", "noi_dung": an, "server": True})
    for i, b in enumerate(blocks):
        t = b["type"]
        if t == "diem_kiem":
            d = dk_theo[b["ref"]]
            if duyet and kien_thuc.dk_du_ban_dich(d, lang, nguon):
                ra.append({"type": "diem_kiem", **kien_thuc.dk_cho_hoc_vien(d, lang, nguon)})
            elif chinh_sach == "hien_nguon" and d.get("loai") != "dien_cho_trong":
                ra.append({"type": "thong_bao", "noi_dung": _chua_dich(lang, nguon, hien=True)})
                ra.append({"type": "diem_kiem", **kien_thuc.dk_cho_hoc_vien(d, nguon, nguon)})
                canh_bao.append(f"điểm kiểm {d['id']} chưa có bản dịch đã duyệt sang «{lang}»: hiện bằng «{nguon}»")
            else:
                ra.append({"type": "thong_bao", "noi_dung": _chua_dich(lang, nguon, hien=False)})
                canh_bao.append(f"điểm kiểm {d['id']} chưa có bản dịch đã duyệt sang «{lang}» nên đã ẩn; "
                                f"dạy bằng lời, hoặc mời học viên chuyển sang: {', '.join(kien_thuc.ho_tro_cua(sp))}")
        elif t == "mo_phong":
            m = kien_thuc.mo_phong_cho_hoc_vien(mp_theo[b["ref"]], lang, nguon)
            for x in m["bien"]:
                if x["ten"] in (b.get("gia_tri_dau") or {}):
                    x["gia_tri"] = b["gia_tri_dau"][x["ten"]]
            ra.append({"type": "mo_phong", **m, "tieu_de": b.get("tieu_de") or m.get("tieu_de"),
                       "loi_dan": b.get("loi_dan")})
        elif t == "dien_khuyet":
            ra.append({**b, "id": b.get("id") or f"b{i + 1}"})
        else:
            ra.append(dict(b))

    trang = {
        "id": "pg_" + secrets.token_hex(6),
        "lesson": sp["ma"], "node_id": nut["id"], "lang": lang,
        "tieu_de": kien_thuc.chu_hoac_nguon(nut.get("ten"), lang if duyet else nguon, nguon),
        "khoa": sp.get("ten") or sp["ma"],
        "linh_vuc": sp.get("linh_vuc") if sp.get("linh_vuc") in kien_thuc.LINH_VUC else "khac",
        "phuong_phap": {"ma": pp["ma"], "ten": phuong_phap.ten(pp, lang)},
        "thuat_ngu": kien_thuc.thuat_ngu_theo(nut, lang, nguon) if duyet else [],
        "da_dat": list(hv_da_dat),
        "blocks": ra,
    }
    return trang, [], canh_bao


def _chua_dich(lang: str, nguon: str, hien: bool) -> str:
    if lang == "vi":
        return ("Đề dưới đây chưa có bản dịch đã duyệt sang ngôn ngữ của bạn nên hiện bằng tiếng gốc."
                if hien else "Điểm kiểm này chưa có bản dịch đã duyệt sang ngôn ngữ của bạn nên tạm ẩn.")
    return ("The checkpoint below has no approved translation into your language yet, so it is shown in the original language."
            if hien else "This checkpoint has no approved translation into your language yet, so it is hidden for now.")


def tom_tat_chu(trang: dict) -> str:
    """Bản chữ của trang cho client không vẽ được widget (và cho ChatGPT đọc lại)."""
    dong = [f"{trang['tieu_de']} — {trang['phuong_phap']['ten']}"]
    for b in trang["blocks"]:
        t = b["type"]
        if t in ("an_toan", "thong_bao", "giai_thich"):
            dong.append(b.get("noi_dung", ""))
        elif t == "diem_kiem":
            s = f"[{b['ref']}] {b['de']}"
            if b.get("lua_chon"):
                s += " " + " ".join(f"({x['id']}) {x['noi_dung']}" for x in b["lua_chon"])
            if b.get("muc"):
                s += " " + " ".join(f"({x['id']}) {x['noi_dung']}" for x in b["muc"])
            if b.get("trai"):
                s += " " + "; ".join(f"{x['id']}: {x['noi_dung']}" for x in b["trai"]) + " → " + \
                     "; ".join(f"{x['id']}: {x['noi_dung']}" for x in b["phai"])
            dong.append(s)
        elif t == "buoc_giai":
            dong.append(b.get("de", "") + " " + " ".join(f"{j + 1}) {x}" for j, x in enumerate(b.get("buoc", []))))
        elif t in ("suy_ngam", "hoi_dap"):
            dong.append(b.get("cau_hoi", ""))
        elif t == "tinh_huong":
            dong.append(b.get("mo_ta", ""))
    return "\n".join(x for x in dong if x)
