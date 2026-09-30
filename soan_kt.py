"""Soạn khoá KIẾN THỨC bằng LLM (qua OpenRouter, ngoài đường nóng) — và dịch nháp phần phải duyệt.

Hai việc, đều qua cổng chặn như `soan.py` của bài luyện nói:
  · `sinh`: Master Prompt + TÀI LIỆU NGUỒN admin dán vào → kịch bản bản 2 (`kien_thuc.kiem`).
    Tài liệu nguồn là chỗ khác biệt lớn nhất: khoá y tế, tài chính phải bám một hướng dẫn cụ thể,
    không bám "hiểu biết chung" của model — hai hướng dẫn huyết áp xếp 135/85 vào hai nhóm khác nhau.
  · `dich`: chỉ dịch những chữ PHẢI duyệt (tên nút, đề + lựa chọn điểm kiểm, thuật ngữ, khối an
    toàn, nhãn mô phỏng). Bản dịch về trạng thái CHỜ DUYỆT; ngôn ngữ chỉ vào `ngon_ngu_ho_tro`
    khi admin bấm duyệt. Kiến thức gốc không dịch sẵn — ChatGPT dịch lúc dạy.
"""
import copy
import json

import kien_thuc
import models
import phuong_phap

TEN_NGON_NGU = {"vi": "tiếng Việt", "en": "tiếng Anh", "ja": "tiếng Nhật", "zh": "tiếng Trung", "ko": "tiếng Hàn",
                "fr": "tiếng Pháp", "de": "tiếng Đức", "es": "tiếng Tây Ban Nha", "th": "tiếng Thái", "km": "tiếng Khmer"}


def _ds_phuong_phap() -> str:
    out = []
    for d in phuong_phap.ds():
        if d.get("chi_kich_ban_1"):
            continue
        out.append(f"- {d['ma']}: {phuong_phap.ten(d, 'vi')} — {d.get('mo_ta', '')} Hợp với: {', '.join(d.get('hop_voi', []))}."
                   + (" CẦN nút có mo_phong." if d.get("can_mo_phong") else ""))
    return "\n".join(out)


def prompt_sinh(master: str, tai_lieu: str, so_nut: int, nguon: str, linh_vuc: str,
                loi_lan_truoc: list[str] | None = None) -> str:
    vet = ""
    if loi_lan_truoc:
        vet = ("\n\nBẢN TRƯỚC BỊ TỪ CHỐI vì các lỗi sau. Sửa hết rồi trả lại bản ĐẦY ĐỦ:\n"
               + "\n".join(f"- {e}" for e in loi_lan_truoc))
    ten_nn = TEN_NGON_NGU.get(nguon, nguon)
    return f"""Bạn soạn kịch bản cho một khoá học KIẾN THỨC (lĩnh vực: {linh_vuc}), dạy qua ChatGPT.
Mọi chữ viết bằng {ten_nn}. Môn học là kiến thức chuyên môn, KHÔNG phải học ngoại ngữ.

MASTER PROMPT của khoá (phạm vi, đối tượng, giọng):
\"\"\"
{master}
\"\"\"

TÀI LIỆU NGUỒN (nguồn chân lý DUY NHẤT về số liệu, ngưỡng, quy định — không lấy từ hiểu biết riêng):
\"\"\"
{tai_lieu or "(không có tài liệu nguồn — chỉ dùng kiến thức phổ thông, chắc chắn, không gây tranh cãi)"}
\"\"\"

Thư viện phương pháp học có sẵn (gán 1–3 mã phù hợp cho mỗi nút, thứ tự ưu tiên):
{_ds_phuong_phap()}

Soạn ĐÚNG {so_nut} nút, trả về JSON đúng cấu trúc (không thêm khoá khác):
{{
 "ten": "tên khoá",
 "ket": "lời chúc mừng khi xong khoá, 1–2 câu",
 "nut": [
  {{
   "id": "n01",
   "ten": "tên phần, ngắn",
   "muc_tieu_hoc": "mục tiêu đo được, bắt đầu bằng động từ (tính được, xếp được, giải thích được…)",
   "kien_thuc": [{{"id": "K1", "noi_dung": "một mệnh đề kiến thức, đủ ý, tự đứng", "nguon": "tên tài liệu nguồn nếu có"}}],
   "thuat_ngu": [{{"goc": "thuật ngữ chuyên môn", "dich": {{}}}}],
   "gioi_han": "điều không được nói/làm ở phần này",
   "phuong_phap": ["mã phương pháp"],
   "mo_phong": [{{"id": "ten_ngan", "tieu_de": "…",
                 "bien": [{{"ten": "P", "nhan": "…", "min": 0, "max": 100, "buoc": 1, "mac_dinh": 10, "don_vi": "…"}}],
                 "ket_qua": [{{"id": "kq", "nhan": "…", "bieu_thuc": "P*2", "lam_tron": 0, "don_vi": "…"}}]}}],
   "diem_kiem": [
     {{"id": "C1", "loai": "trac_nghiem", "de": "…", "lua_chon": [{{"id": "a", "noi_dung": "…"}}, {{"id": "b", "noi_dung": "…"}}], "dap_an": "a", "giai_thich": "vì sao"}},
     {{"id": "C2", "loai": "tinh_so", "de": "…", "dap_an": 123.4, "sai_so": 0.1, "don_vi": "…", "giai_thich": "phép tính"}},
     {{"id": "C3", "loai": "sap_xep", "de": "…", "muc": [{{"id": "a", "noi_dung": "…"}}, {{"id": "b", "noi_dung": "…"}}], "dap_an": ["a", "b"]}},
     {{"id": "C4", "loai": "ghep_cap", "de": "…", "trai": [{{"id": "t1", "noi_dung": "…"}}], "phai": [{{"id": "p1", "noi_dung": "…"}}], "dap_an": {{"t1": "p1"}}}},
     {{"id": "C5", "loai": "dien_cho_trong", "de": "câu có ___ ở chỗ trống", "dap_an": {{"{nguon}": ["đáp án chấp nhận"]}}}}
   ]
  }}
 ]
}}

RÀNG BUỘC — sai một điều là cả kịch bản bị từ chối:
1. id nút n01, n02… liên tiếp; mã kiến thức K1, K2… và điểm kiểm C1, C2… đánh lại từ 1 trong mỗi nút.
2. Mỗi nút 2–5 mục kien_thuc, mỗi mục MỘT mệnh đề đúng theo tài liệu nguồn. Số liệu, ngưỡng phải chép đúng nguồn.
3. Mỗi nút 1–3 điểm kiểm, kiểm đúng mục tiêu học, dùng NHIỀU loại khác nhau trong cả khoá. Đáp án phải suy ra được
   từ kien_thuc của chính nút đó. trac_nghiem: 3–4 lựa chọn, đáp án là mã có trong lua_chon (nhiều đáp án thì dùng
   danh sách). tinh_so: đáp án là SỐ, kèm sai_so hợp lý. sap_xep: dap_an dùng mỗi mã của muc đúng một lần.
   ghep_cap: dap_an ghép MỌI mục trái. dien_cho_trong: đề có ___, dap_an theo ngôn ngữ.
4. mo_phong CHỈ khi phần đó có công thức thật; bieu_thuc chỉ dùng số, tên biến đã khai, + - * / ^ và ngoặc
   (luỹ thừa là ^, KHÔNG dùng **, không gọi hàm). Không có công thức thì bỏ hẳn khoá mo_phong và không gán
   phương pháp mo_phong.
5. thuat_ngu: 2–5 thuật ngữ chuyên môn của nút, "dich" để {{}} (dịch ở bước sau).
6. Khoá y tế: không chẩn đoán, không kê thuốc; gioi_han phải nói rõ. Khoá tài chính: không khuyên sản phẩm cụ thể.
7. Chữ thuần: không markdown, không emoji.{vet}"""


def _kiem_them(gt: dict) -> list[str]:
    """Lỗi mà `kien_thuc.kiem` không bắt vì nó cho phép (kịch bản sửa tay có thể khác), nhưng
    bản LLM sinh thì không được: thiếu phương pháp, gán mo_phong cho nút không có mô phỏng."""
    loi = []
    for n in gt.get("nut", []) if isinstance(gt, dict) else []:
        pp = n.get("phuong_phap") or []
        if not pp:
            loi.append(f"{n.get('id')}: chưa gán phương pháp")
        if "mo_phong" in pp and not n.get("mo_phong"):
            loi.append(f"{n.get('id')}: gán phương pháp mo_phong mà không khai mo_phong")
    return loi


async def sinh(master: str, tai_lieu: str, so_nut: int, nguon: str = "vi", linh_vuc: str = "khac",
               log=print, bao=None) -> dict:
    """→ kịch bản đã qua cổng. Thử lại đúng một lần kèm danh sách lỗi; hỏng nữa thì raise."""
    loi = None
    for lan in (1, 2):
        log("SOAN_KT", f"lần {lan}", models.SOAN_MODEL, f"{so_nut} nút", linh_vuc)
        if lan == 2 and bao:
            await bao(f"Bản đầu không đạt ({len(loi)} lỗi) — đang soạn lại lần hai…")
        raw = await models.llm_soan(prompt_sinh(master, tai_lieu, so_nut, nguon, linh_vuc, loi), max_tokens=16384)
        try:
            gt = _doc_json(raw)
        except Exception as e:
            loi = [f"JSON không parse được: {e}"]
            log("SOAN_KT", f"lần {lan} hỏng", loi[0])
            continue
        loi = kien_thuc.kiem(gt, nguon, phuong_phap.ma_co()) + _kiem_them(gt)
        if not loi:
            log("SOAN_KT", "ĐẠT", f"{len(gt['nut'])} nút", f"«{gt.get('ten', '')}»")
            return gt
        log("SOAN_KT", f"lần {lan} bị từ chối", f"{len(loi)} lỗi", "; ".join(loi[:4]))
    raise ValueError("Kịch bản sinh ra không đạt:\n" + "\n".join(f"• {e}" for e in loi))


# ---------------------------------------------------------------- dịch nháp

def can_dich(sp: dict, gt: dict, lang: str) -> dict:
    """Bảng {đường_dẫn: chữ gốc} của mọi chữ phải dịch mà `lang` còn thiếu."""
    nguon = kien_thuc.nguon_cua(sp)
    out = {}

    def them(duong, x):
        if kien_thuc.chu(x, lang, nguon) is None and kien_thuc.chu(x, nguon, nguon):
            out[duong] = kien_thuc.chu(x, nguon, nguon)

    if sp.get("an_toan"):
        them("an_toan", sp["an_toan"])
    them("ten", gt.get("ten"))
    them("ket", gt.get("ket"))
    for i, n in enumerate(gt.get("nut", [])):
        p = f"nut.{i}"
        them(f"{p}.ten", n.get("ten"))
        them(f"{p}.muc_tieu_hoc", n.get("muc_tieu_hoc"))
        for j, t in enumerate(n.get("thuat_ngu", []) or []):
            if not (t.get("dich") or {}).get(lang):
                out[f"{p}.thuat_ngu.{j}"] = t["goc"]
        for j, d in enumerate(n.get("diem_kiem", [])):
            q = f"{p}.diem_kiem.{j}"
            them(f"{q}.de", d.get("de"))
            if d.get("giai_thich"):
                them(f"{q}.giai_thich", d["giai_thich"])
            if d.get("don_vi"):
                them(f"{q}.don_vi", d["don_vi"])
            for k in ("lua_chon", "muc", "trai", "phai"):
                for h, x in enumerate(d.get(k, []) or []):
                    them(f"{q}.{k}.{h}.noi_dung", x.get("noi_dung"))
            if d.get("loai") == "dien_cho_trong" and not (isinstance(d.get("dap_an"), dict) and d["dap_an"].get(lang)):
                da = d["dap_an"].get(nguon) if isinstance(d.get("dap_an"), dict) else d.get("dap_an")
                out[f"{q}.dap_an"] = " | ".join(da or [])
        for j, m in enumerate(n.get("mo_phong", []) or []):
            q = f"{p}.mo_phong.{j}"
            if m.get("tieu_de"):
                them(f"{q}.tieu_de", m["tieu_de"])
            for h, b in enumerate(m.get("bien", [])):
                them(f"{q}.bien.{h}.nhan", b.get("nhan"))
                if b.get("don_vi"):
                    them(f"{q}.bien.{h}.don_vi", b["don_vi"])
            for h, k in enumerate(m.get("ket_qua", [])):
                them(f"{q}.ket_qua.{h}.nhan", k.get("nhan"))
                if k.get("don_vi"):
                    them(f"{q}.ket_qua.{h}.don_vi", k["don_vi"])
    return out


def _dat(goc: dict, duong: str, lang: str, nguon: str, chu: str):
    """Ghi bản dịch vào đúng chỗ, đổi chuỗi trơn thành {nguon: …, lang: …}."""
    phan = duong.split(".")
    cha = goc
    for k in phan[:-1]:
        cha = cha[int(k)] if isinstance(cha, list) else cha[k]
    cuoi = phan[-1]
    if len(phan) >= 2 and phan[-2] == "thuat_ngu":   # nut.i.thuat_ngu.j → dich[lang]
        t = cha[int(cuoi)]
        t.setdefault("dich", {})[lang] = chu
        return
    if cuoi == "dap_an":                             # dien_cho_trong: nhiều đáp án ngăn bởi |
        cu = cha.get("dap_an")
        d = cu if isinstance(cu, dict) else {nguon: cu or []}
        d[lang] = [s.strip() for s in chu.split("|") if s.strip()]
        cha["dap_an"] = d
        return
    key = int(cuoi) if isinstance(cha, list) else cuoi
    cu = cha[key]
    d = dict(cu) if isinstance(cu, dict) else {nguon: cu}
    d[lang] = chu
    cha[key] = d


def _doc_json(raw: str) -> dict:
    t = (raw or "").strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        t = t.rsplit("```", 1)[0]
    if not t:
        raise ValueError("phản hồi rỗng")
    try:
        d = json.loads(t)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON không đọc được: {e}") from e
    if not isinstance(d, dict):
        raise ValueError("JSON không phải object")
    return d


def prompt_dich(bang: dict, nguon: str, lang: str, linh_vuc: str) -> str:
    return f"""Dịch các chuỗi sau từ {TEN_NGON_NGU.get(nguon, nguon)} sang {TEN_NGON_NGU.get(lang, lang)} cho một khoá học
lĩnh vực {linh_vuc}. Thuật ngữ chuyên môn dùng từ CHUẨN của ngành bằng ngôn ngữ đích, không dịch từng chữ. Giữ nguyên
số liệu, đơn vị đo quốc tế (mmHg, mg/dL, kg), ký hiệu ___ và dấu | (ngăn các đáp án chấp nhận). Tiền đồng Việt Nam
ghi là VND. Trả về JSON đúng các khoá đã cho, giá trị là bản dịch, không thêm khoá khác.

{json.dumps(bang, ensure_ascii=False, indent=1)}"""


async def dich(sp: dict, lang: str, log=print) -> tuple[dict, dict, list[str]]:
    """→ (sản phẩm đã gắn bản dịch nháp, bảng đã dịch, các khoá còn thiếu). Không ghi kho."""
    gt = sp.get("giaotrinh") or {}
    nguon = kien_thuc.nguon_cua(sp)
    if lang == nguon:
        raise ValueError("Ngôn ngữ đích trùng ngôn ngữ nguồn")
    bang = can_dich(sp, gt, lang)
    if not bang:
        return sp, {}, []
    log("DICH", sp["ma"], f"{nguon}→{lang}", f"{len(bang)} chuỗi", models.SOAN_MODEL)
    kq = None
    for lan in (1, 2):
        # Đo 30/09: cùng một prompt, một lần về RỖNG (finish STOP, 0 ký tự), lần sau về đủ 71 chuỗi
        # sau 41 s. Thử lại một lần; hai lần rỗng liền thì báo lỗi thật.
        raw = await models.llm_soan(prompt_dich(bang, nguon, lang, sp.get("linh_vuc") or "khac"), max_tokens=16384)
        try:
            kq = _doc_json(raw)
            break
        except ValueError as e:
            log("DICH", sp["ma"], f"lần {lan} hỏng", str(e)[:200])
    if kq is None:
        raise ValueError("Model dịch trả về rỗng hoặc không phải JSON hai lần liền — thử lại sau")
    moi = copy.deepcopy(sp)
    goc = {"an_toan": moi.get("an_toan"), **moi["giaotrinh"]}
    for duong, chu in kq.items():
        if duong in bang and isinstance(chu, str) and chu.strip():
            _dat(goc, duong, lang, nguon, chu.strip())
    moi["an_toan"] = goc.pop("an_toan")
    moi["giaotrinh"] = goc
    thieu = [k for k in bang if k not in kq]
    return moi, kq, thieu
