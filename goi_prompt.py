"""Gói giáo trình "ăn liền" (góp ý Khang 10/10): file có sẵn MASTER PROMPT + prompt từng ngày → nạp là học được ngay.

Mẫu: «Deutsch Sprechen 350 Tage» của anh Lực — Master Prompt rồi 350 ô "Ngày N · …", mỗi ô là một prompt đứng một mình.
Bản gốc bắt người học tự copy ô của ngày đó vào chatbot và tự giữ "thẻ tổng kết" để dán vào hôm sau. Ở AiiRob:
  · máy chủ GIỮ NGUYÊN VĂN từng prompt (không viết lại, không cắt thành nút) và trả cho AI của người học qua MCP;
  · máy chủ nhớ ngày đang học + thẻ tổng kết các buổi trước, AI điền vào các ô «…» thay người học;
  · AI của người học vẫn là thứ duy nhất "thông minh" — máy chủ KHÔNG gọi AI nào (luật #153).

Lưu (đi qua `kho`, chạy được cả tệp lẫn Redis):
  · sản phẩm `san_pham/<ma>.json`: kieu = "goi_prompt", `giaotrinh.nut` = mục lục NHẸ [{id, ten}] (để các chỗ đếm
    `so_nut` / xuất bản / ghim bản chạy y như khoá khác), `goi` = {so_ngay, nguon, tu_khoa, ...};
  · nội dung: `goi/<ma>/master.json`, `goi/<ma>/<n>.json` (một ngày một khoá — cả gói 2,7 MB không nhét vào một
    giá trị Redis, và `ds_san_pham` không phải kéo theo nó);
  · tiến độ: `tien_do/<hv>__<ma>.json`, trường `goi` = {ngay, xa_nhat, the: [...]}.
"""
import json
import re
import time
import zipfile
from xml.etree import ElementTree as ET

import kho

KIEU = "goi_prompt"
THE_GIU = 14            # số thẻ tổng kết gần nhất giữ trong tiến độ (Ngày 7 cần 6 thẻ của tuần, Level Check 4 tuần quyết định)
THE_TRA = 7             # số thẻ trả cho AI ở mỗi lần mở ngày
THE_DAI = 4000          # cắt thẻ quá dài (AI dán nhầm cả buổi)
DONG_TOI_THIEU = 300    # một ô prompt ngày thật dài vài nghìn chữ; dòng "Ngày 7: ADVANCE" trong bảng giải thích thì không

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


# ---------------------------------------------------------------- đọc file

def docx_ra_chu(du_lieu: bytes | str) -> str:
    """.docx → văn bản, mỗi đoạn (kể cả đoạn trong bảng) một dòng, giữ thứ tự. Không cần python-docx."""
    import io
    src = io.BytesIO(du_lieu) if isinstance(du_lieu, (bytes, bytearray)) else du_lieu
    with zipfile.ZipFile(src) as z:
        goc = ET.fromstring(z.read("word/document.xml"))
    dong = []
    for p in goc.iter(_W + "p"):
        chu = []
        for x in p.iter():
            if x.tag == _W + "t" and x.text:
                chu.append(x.text)
            elif x.tag == _W + "tab":
                chu.append("\t")
            elif x.tag in (_W + "br", _W + "cr"):
                chu.append("\n")
        dong.append("".join(chu))
    return "\n".join(dong)


def chu_tu_file(ten: str, du_lieu: bytes) -> str:
    if ten.lower().endswith(".docx") or du_lieu[:2] == b"PK":
        return docx_ra_chu(du_lieu)
    return du_lieu.decode("utf-8-sig", errors="replace")


# ---------------------------------------------------------------- tách gói

# "Ngày 12 · A1 · …", "Day 12: …", "Tag 12 — …", "Buổi 3", "Bài 3. …" — nhưng KHÔNG "Ngày 1–7" (dải ngày trong tiêu đề tuần).
_DAU_NGAY = re.compile(r"^\s*(?:Ngày|Ngay|Day|Tag|Buổi|Buoi|Bài|Lesson|Session)\s+(\d{1,4})(?![\d–\-/])\s*(?:[·:.\-—|]|$)",
                       re.IGNORECASE)
# ô phụ không đánh số, vd "★ A1 · Review Day (dùng khi …)" — ôn tập theo cấp
_DAU_PHU = re.compile(r"^\s*★\s*(.+?)\s*$|^\s*([^\[\s].{0,40}\b(?:Review Day|Ôn tập)\b.*)$", re.IGNORECASE)
_MP_MO = re.compile(r"^\s*=+\s*MASTER PROMPT\b.*=+\s*$", re.IGNORECASE)
_MP_DONG = re.compile(r"^\s*=+\s*END OF MASTER PROMPT\s*=+\s*$", re.IGNORECASE)
_PHAN = re.compile(r"^\s*(?:Phần|Part|Chương)\s+\d+\b", re.IGNORECASE)


def tach(chu: str) -> dict:
    """Văn bản gói → {ten, master, ngay: [{so, ten, text}], phu: [{ten, text}], gioi_thieu, canh_bao: [...]}.

    Không viết lại chữ nào: `master` và `text` của mỗi ngày là nguyên văn các dòng trong file (bỏ khoảng trắng hai đầu).
    Luật tách cố ý đơn giản, nói ra được bằng một câu cho giáo viên: Master Prompt nằm giữa hai dòng
    «=== MASTER PROMPT … ===» và «=== END OF MASTER PROMPT ===» (không có thì là khối dưới tiêu đề "Master Prompt");
    mỗi ngày bắt đầu ở dòng «Ngày N · …» (hoặc Day/Tag/Buổi/Bài N) và hết ở tiêu đề kế tiếp.
    """
    dong = chu.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    canh_bao = []
    ten = next((d.strip() for d in dong if d.strip()), "")

    # Master Prompt
    mo = next((i for i, d in enumerate(dong) if _MP_MO.match(d)), None)
    master, het_mp = "", -1
    if mo is not None:
        dg = next((i for i in range(mo + 1, len(dong)) if _MP_DONG.match(dong[i])), None)
        if dg is None:
            canh_bao.append("Có dòng mở «=== MASTER PROMPT» mà không có dòng đóng «=== END OF MASTER PROMPT ===».")
        else:
            master, het_mp = "\n".join(dong[mo:dg + 1]).strip(), dg
    if not master:
        tieu = next((i for i, d in enumerate(dong) if re.search(r"master prompt", d, re.I) and len(d) < 80), None)
        if tieu is not None:
            cuoi = next((i for i in range(tieu + 1, len(dong)) if _PHAN.match(dong[i]) or _DAU_NGAY.match(dong[i])), len(dong))
            master, het_mp = "\n".join(dong[tieu + 1:cuoi]).strip(), cuoi - 1
    if not master:
        canh_bao.append("Không thấy Master Prompt — mỗi ngày sẽ chỉ có prompt của ngày đó.")

    # các tiêu đề sau Master Prompt: ngày đánh số + ô phụ
    tieu_de = []
    for i in range(het_mp + 1, len(dong)):
        m = _DAU_NGAY.match(dong[i])
        if m:
            tieu_de.append((i, "ngay", int(m.group(1))))
        elif _DAU_PHU.match(dong[i]) and len(dong[i]) < 200:
            tieu_de.append((i, "phu", 0))
    ngay, phu = {}, []
    for k, (i, loai, so) in enumerate(tieu_de):
        het = tieu_de[k + 1][0] if k + 1 < len(tieu_de) else len(dong)
        # khối kết thúc sớm ở tiêu đề "Tuần …" / "Phần …" nằm giữa (không phải nội dung ngày)
        for j in range(i + 1, het):
            if _PHAN.match(dong[j]) or re.match(r"^\s*(?:Tuần|Week|Woche)\s+\d+\s*[·:\-—]", dong[j], re.I):
                het = j
                break
        text = "\n".join(dong[i + 1:het]).strip()
        if len(text) < DONG_TOI_THIEU:
            continue                                    # dòng trong bảng giải thích ("Ngày 7: ADVANCE"), không phải ô prompt
        ten_o = dong[i].strip()
        if loai == "ngay":
            if so in ngay and len(ngay[so]["text"]) >= len(text):
                continue
            ngay[so] = {"so": so, "ten": ten_o, "text": text}
        else:
            phu.append({"ten": ten_o.lstrip("★ ").strip(), "text": text})
    ds = [ngay[k] for k in sorted(ngay)]
    if not ds:
        canh_bao.append("Không tách được ngày nào: mỗi ngày phải bắt đầu bằng dòng «Ngày N · …» (hoặc Day/Tag/Buổi/Bài N).")
    else:
        thieu = sorted(set(range(1, ds[-1]["so"] + 1)) - set(ngay))
        if thieu:
            canh_bao.append(f"Thiếu {len(thieu)} ngày: {', '.join(map(str, thieu[:20]))}{' …' if len(thieu) > 20 else ''}.")
    gioi = "\n".join(dong[:mo if mo is not None else 0]).strip()
    return {"ten": ten, "master": master, "ngay": ds, "phu": phu, "gioi_thieu": gioi[:8000], "canh_bao": canh_bao}


# ---------------------------------------------------------------- lưu / đọc

def la_goi(sp: dict | None) -> bool:
    return bool(sp) and sp.get("kieu") == KIEU


def _p(ma: str, ten: str, ban: int | None = None):
    """`goi/<ma>/b<bản>/<tên>.json` (Codex P1 #157: nội dung gói theo BẢN); `ban` None = tệp không theo bản kiểu cũ."""
    goc = kho.DU_LIEU / "goi" / kho.an_toan(ma)
    return (goc / f"b{int(ban)}" if ban else goc) / f"{ten}.json"


def _cac_ban_doc(ma: str, ban: int | None) -> list[int]:
    """Các bản thử đọc, theo thứ tự: bản người học đang ghim (người gọi không biết thì bản đã xuất bản mới nhất), rồi LÙI dần — xuất
    bản lại mà không nạp gói mới (đổi tên, duyệt lại…) thì bản mới không có thư mục riêng, nội dung là của lần nạp gần nhất trước nó.
    Số bản lớn hơn bản đã xuất bản (học thử của giáo viên — số bản giả 10^7+, hoặc gói chưa xuất bản lần nào) ⇒ bản đang chờ duyệt
    (`b<mới nhất + 1>`) trước, rồi lùi như trên."""
    moi = int((kho.doc_sp(ma) or {}).get("ban") or 0)
    b = int(ban or moi or 1)
    if b > moi:
        b = moi + 1
    return list(range(b, 0, -1))


def _doc_theo_ban(ma: str, ten: str, ban: int | None):
    """Đọc tệp của bản `ban` (lùi về lần nạp gần nhất trước nó); chưa có (gói nạp trước #157) thì tệp không theo bản."""
    for p in [_p(ma, ten, b) for b in _cac_ban_doc(ma, ban)] + [_p(ma, ten)]:
        try:
            return json.loads(kho._doc(p))
        except FileNotFoundError:
            continue
    return None


def luu(ma: str, ten: str, goi: dict, tu_khoa: list[str] | None = None, nguon: str = "", tac_gia: dict | None = None,
        cau_dut_ket: str = "", xuat_ban: bool = True) -> dict:
    """Ghi gói thành sản phẩm `ma` → sản phẩm. Tiến độ học viên giữ nguyên (theo số ngày).
    Codex P1 #157: nội dung ghi vào thư mục của BẢN SẮP XUẤT BẢN (`b<bản hiện tại + 1>`), không ghi đè tệp người học bản đang chạy đọc —
    giáo viên không có quyền xuất bản nạp gói (vào hàng chờ duyệt) trước đây đổi ngay nội dung của gói đang dạy."""
    if not goi["ngay"]:
        raise ValueError("Gói không có ngày nào: " + " ".join(goi.get("canh_bao") or []))
    sp = kho.doc_sp(ma) or {"ma": ma}
    ban_moi = int(sp.get("ban") or 0) + 1
    kho._ghi_json(_p(ma, "master", ban_moi), {"text": goi["master"], "gioi_thieu": goi.get("gioi_thieu", ""),
                                              "phu": goi.get("phu") or []})
    for d in goi["ngay"]:
        kho._ghi_json(_p(ma, str(d["so"]), ban_moi), d)
    sp.update({
        "ten": ten, "kieu": KIEU,
        "giaotrinh": {"ten": ten, "nut": [{"id": f"ngay-{d['so']}", "ten": d["ten"]} for d in goi["ngay"]]},
        "goi": {"so_ngay": len(goi["ngay"]), "ngay_cuoi": goi["ngay"][-1]["so"], "so_phu": len(goi.get("phu") or []),
                "nguon": nguon, "do_dai_master": len(goi["master"]), "canh_bao": goi.get("canh_bao") or [],
                "cau_dut_ket": cau_dut_ket.strip()},
        "tu_khoa": [t.strip() for t in (tu_khoa or []) if t.strip()],
    })
    if tac_gia:
        sp.update(tac_gia)
    kho.ghi_sp(sp)
    return kho.xuat_ban(ma) if xuat_ban else sp


def doc_master(ma: str, ban: int | None = None) -> dict:
    """Master prompt + prompt phụ của bản `ban` (người học đang ghim); None = bản đã xuất bản mới nhất."""
    return _doc_theo_ban(ma, "master", ban) or {"text": "", "phu": []}


def doc_ngay(ma: str, so: int, ban: int | None = None) -> dict | None:
    return _doc_theo_ban(ma, str(so), ban)


def ds_so_ngay(sp: dict) -> list[int]:
    return [int(x["id"].split("-", 1)[1]) for x in (sp.get("giaotrinh") or {}).get("nut", [])]


# ---------------------------------------------------------------- tiến độ

def td_goi(td: dict, sp: dict) -> dict:
    """Phần tiến độ của gói: {ngay (đang học), xa_nhat (ngày xa nhất đã mở), the: [thẻ gần nhất trước]}."""
    so = ds_so_ngay(sp)
    g = dict(td.get("goi") or {})
    g.setdefault("ngay", so[0] if so else 1)
    g.setdefault("xa_nhat", g["ngay"])
    g.setdefault("the", [])
    return g


def ngay_ke(sp: dict, so: int) -> int | None:
    ds = ds_so_ngay(sp)
    sau = [x for x in ds if x > so]
    return sau[0] if sau else None


PHU_HAN_S = 12 * 3600      # dấu «đang ôn tập phụ» sống tối đa 12 giờ (như con trỏ phiên #85)


def dat_phu(td: dict, sp: dict, extra: int | None) -> bool:
    """start_lesson của gói: `extra` = đang mở prompt ôn tập phụ số mấy (None = buổi thường). Ghi dấu vào `td["goi"]["phu_dang"]` để
    finish_day KHÔNG đẩy ngày cả khi AI (client cũ, schema trước #157) không gửi `extra` — start_lesson(extra) trả goi.ngay = ngày
    đang học, nên trước đây «qua» buổi Review Day là nhảy luôn sang ngày kế. Trả True khi có đổi (người gọi ghi tiến độ)."""
    g = td_goi(td, sp)
    if extra:
        g["phu_dang"] = {"extra": int(extra), "ngay": g["ngay"], "luc": kho.bay_gio(), "t": time.time()}
    elif "phu_dang" in g:
        g.pop("phu_dang")
    else:
        return False
    td["goi"] = g
    return True


def phu_dang(g: dict, so: int) -> int | None:
    """Prompt ôn tập phụ đang mở (dấu của start_lesson) nếu nó mở đúng ngày `so` và chưa quá hạn."""
    p = g.get("phu_dang") or {}
    if p.get("extra") and p.get("ngay") == so and time.time() - float(p.get("t") or 0) < PHU_HAN_S:
        return int(p["extra"])
    return None


@kho.khoa_theo_con
def ghi_ket_qua(hv: str, sp: dict, so: int, qua: bool, quyet_dinh: str, the: str, dut_ket: str,
                extra: int | None = None, diem: int | None = None) -> dict:
    """Nộp kết quả một buổi → tiến độ gói mới. CHỈ buổi của ngày đang học + qua mới đẩy sang ngày kế; học lại
    ngày cũ (ôn) chỉ ghi thẻ. Gửi trùng (cùng ngày, cùng thẻ) không ghi thêm — ChatGPT có thể gọi lại tool ghi.
    Buổi ôn tập phụ (`extra` ≥ 1, hoặc `extra` None mà còn dấu `phu_dang` start_lesson để lại — AI cũ không gửi `extra`) chỉ ghi
    thẻ, không đẩy ngày, rồi bỏ dấu. `extra=0` = chắc chắn buổi thường (học trong app), không đụng dấu.
    Lượt mang `tien` = buổi này xong một ngày mới (báo cáo tuần đếm theo dấu này, #307); `diem` = điểm app cộng cho buổi, ghi khi `tien`."""
    td = kho.doc_td(hv, sp["ma"])
    g = td_goi(td, sp)
    phu = phu_dang(g, so) if extra is None else extra
    if phu:
        g.pop("phu_dang", None)
    the = (the or "").strip()[:THE_DAI]
    muc = {"ngay": so, "qua": bool(qua), "quyet_dinh": (quyet_dinh or "").strip()[:80], "the": the,
           "dut_ket": (dut_ket or "").strip()[:1500], "luc": kho.bay_gio()}
    if phu:
        muc["phu"] = phu
    trung = g["the"] and g["the"][-1]["ngay"] == so and g["the"][-1]["the"] == the
    if not trung:
        g["the"] = (g["the"] + [muc])[-THE_GIU:]
    moi = g["ngay"]
    tien = bool(qua and so == g["ngay"] and not trung and not phu and not td.get("xong"))
    if qua and so == g["ngay"] and not trung and not phu:
        ke = ngay_ke(sp, so)
        if ke is None:
            td["xong"] = True
        else:
            moi = ke
    g["ngay"], g["xa_nhat"] = moi, max(g["xa_nhat"], moi)
    td["goi"] = g
    td["nut_i"] = max(0, ds_so_ngay(sp).index(moi)) if moi in ds_so_ngay(sp) else 0
    td["ban"] = td.get("ban") or sp.get("ban") or 1
    if not trung:
        td.setdefault("luot", []).append({"nut": f"ngay-{so}", "nhan": "dung" if qua else "sai",
                                          "nguoi": f"[{muc['quyet_dinh'] or ('PASSED' if qua else 'REPEAT')}]",
                                          "luc": muc["luc"], "cach": "chatgpt-goi", "tien": tien,
                                          **({"diem": diem} if tien and diem is not None else {})})
    td["sua_luc"] = kho.bay_gio()
    kho._ghi_td(hv, sp["ma"], td)
    return td


@kho.khoa_theo_con
def hoc_lai_tu_dau(hv: str, sp: dict) -> dict:
    """«Học lại từ đầu»: về ngày đầu, GIỮ lịch sử thẻ (xem lại được), bỏ cờ xong."""
    td = kho.doc_td(hv, sp["ma"])
    g = td_goi(td, sp)
    g["ngay"] = ds_so_ngay(sp)[0]
    td["goi"], td["xong"], td["nut_i"], td["sua_luc"] = g, False, 0, kho.bay_gio()
    kho._ghi_td(hv, sp["ma"], td)
    return td
