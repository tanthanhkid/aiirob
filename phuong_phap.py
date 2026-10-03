"""Thư viện PHƯƠNG PHÁP HỌC: dữ liệu, không phải mã.

Mỗi phương pháp là các pha — ý đồ sư phạm, khối trang được dùng, chấm ở đâu — cộng luật
chuyển bước. ChatGPT đọc phương pháp qua `get_step` để biết nên dựng trang thế nào; cổng kiểm
trang (`cong_kiem`) dùng đúng danh sách khối này để chặn trang lạc phương pháp. Admin thêm
phương pháp mới từ các khối có sẵn mà không phải chờ lập trình; thêm KHỐI mới mới cần mã
(widget phải biết vẽ nó).

Tám phương pháp khởi đầu nằm trong mã (`MAC_DINH`). Bản admin sửa lưu ở `kho` và thắng bản
trong mã, nên sửa một phương pháp có sẵn không cần deploy.
"""
import copy
import re

# Khối trang widget vẽ được. `an_toan` và `thong_bao` chỉ server chèn, ChatGPT không gửi.
KHOI = {
    "giai_thich": "Đoạn giải thích ngắn, bám kiến thức gốc (nguon bắt buộc)",
    "bang": "Bảng so sánh hoặc tra cứu (nguon bắt buộc)",
    "buoc_giai": "Lời giải từng bước trên một ví dụ KHÁC số liệu điểm kiểm (nguon bắt buộc)",
    "dien_khuyet": "Bài luyện tập khuyết một bước, học viên tự điền; chấm ngay trong trang, không tính điểm",
    "mo_phong": "Thanh trượt chạy công thức khai trong kịch bản (tham chiếu ref của mo_phong)",
    "tinh_huong": "Tình huống có 2–4 phương án, mỗi phương án có phản hồi; luyện tập",
    "suy_ngam": "Câu hỏi để học viên tự viết suy nghĩ; câu trả lời vào chat",
    "hoi_dap": "Câu hỏi gợi mở kèm vài gợi ý trả lời nhanh; câu trả lời vào chat",
    "the_lat": "Thẻ lật để tự nhớ thuật ngữ, ngưỡng, con số",
    "diem_kiem": "Điểm kiểm của nút (chỉ mang ref, server điền đề và giữ đáp án)",
}
KHOI_SERVER = ("an_toan", "thong_bao")
KHOI_CAN_NGUON = ("giai_thich", "bang", "buoc_giai", "tinh_huong", "the_lat")
CHAM = ("khong", "trong_trang", "chatgpt_rubric", "server")

LUAT_MAC_DINH = [
    {"ma": "doi_phuong_phap_khi_sai_2", "dieu_kien": {"truong": "sai_lien_tiep", "phep": ">=", "tri": 2},
     "hanh_dong": {"kieu": "DOI_PHUONG_PHAP"}},
]

MAC_DINH = {
    "vi_du_mau": {
        "ten": {"vi": "Ví dụ mẫu rồi tự làm", "en": "Worked example, then practice"},
        "mo_ta": "Cho xem lời giải từng bước, rồi để học viên tự làm bài khuyết một bước, cuối cùng là điểm kiểm.",
        "hop_voi": ["tính toán", "tra bảng", "quy trình"],
        "pha": [
            {"ma": "xem_mau", "y_do": "Giải từng bước trên số liệu KHÁC điểm kiểm", "khoi": ["giai_thich", "bang", "buoc_giai"], "cham": "khong"},
            {"ma": "tu_lam", "y_do": "Học viên tự làm bài khuyết một bước", "khoi": ["dien_khuyet"], "cham": "trong_trang"},
            {"ma": "kiem", "y_do": "Điểm kiểm của nút", "khoi": ["diem_kiem"], "cham": "server", "bat_buoc": True},
        ],
    },
    "mo_phong": {
        "ten": {"vi": "Mô phỏng khám phá", "en": "Explore a simulation"},
        "mo_ta": "Học viên đoán trước, kéo thử mô phỏng, tự rút ra quy luật, rồi làm điểm kiểm.",
        "hop_voi": ["quan hệ nhân quả có công thức"],
        "can_mo_phong": True,
        "pha": [
            {"ma": "du_doan", "y_do": "Hỏi học viên đoán trước kết quả", "khoi": ["giai_thich", "hoi_dap"], "cham": "khong"},
            {"ma": "thu", "y_do": "Kéo thử mô phỏng của kịch bản", "khoi": ["mo_phong"], "cham": "khong"},
            {"ma": "rut_ra", "y_do": "Học viên tự nói ra quy luật", "khoi": ["suy_ngam"], "cham": "chatgpt_rubric"},
            {"ma": "kiem", "y_do": "Điểm kiểm của nút", "khoi": ["diem_kiem"], "cham": "server", "bat_buoc": True},
        ],
    },
    "tinh_huong": {
        "ten": {"vi": "Tình huống rẽ nhánh", "en": "Branching case"},
        "mo_ta": "Đặt học viên vào một tình huống thật, để họ chọn và thấy hậu quả của lựa chọn, rồi làm điểm kiểm.",
        "hop_voi": ["tư vấn", "xử trí", "ra quyết định"],
        "pha": [
            {"ma": "tinh_huong", "y_do": "Một tình huống gần đời thường, 2–4 phương án có phản hồi", "khoi": ["giai_thich", "tinh_huong", "bang"], "cham": "trong_trang"},
            {"ma": "kiem", "y_do": "Điểm kiểm của nút", "khoi": ["diem_kiem"], "cham": "server", "bat_buoc": True},
        ],
    },
    "hoi_dan_dat": {
        "ten": {"vi": "Hỏi dẫn dắt", "en": "Guided questioning"},
        "mo_ta": "Đặt câu hỏi gợi mở để học viên tự suy luận ra kiến thức, rồi chốt lại và làm điểm kiểm.",
        "hop_voi": ["khái niệm", "nguyên nhân"],
        "pha": [
            {"ma": "goi_mo", "y_do": "Một hai câu hỏi gợi mở, chưa nói đáp án", "khoi": ["hoi_dap"], "cham": "khong"},
            {"ma": "chot", "y_do": "Chốt kiến thức sau khi học viên đã trả lời", "khoi": ["giai_thich", "bang"], "cham": "khong"},
            {"ma": "kiem", "y_do": "Điểm kiểm của nút", "khoi": ["diem_kiem"], "cham": "server", "bat_buoc": True},
        ],
    },
    "giang_lai": {
        "ten": {"vi": "Giảng lại cho mình", "en": "Teach it back"},
        "mo_ta": "Học viên tự giải thích lại bằng lời của mình; ChatGPT đối chiếu với kiến thức gốc và bổ sung chỗ thiếu.",
        "hop_voi": ["kiểm hiểu sâu"],
        "pha": [
            {"ma": "on", "y_do": "Tóm tắt thật ngắn", "khoi": ["giai_thich", "the_lat"], "cham": "khong"},
            {"ma": "giang_lai", "y_do": "Học viên giảng lại; nhận xét theo kiến thức gốc, ghi bằng chứng", "khoi": ["suy_ngam"], "cham": "chatgpt_rubric"},
            {"ma": "kiem", "y_do": "Điểm kiểm của nút", "khoi": ["diem_kiem"], "cham": "server", "bat_buoc": True},
        ],
    },
    "on_gian_cach": {
        "ten": {"vi": "Ôn giãn cách", "en": "Spaced review"},
        "mo_ta": "Thẻ lật để tự nhớ những gì phải thuộc, rồi điểm kiểm.",
        "hop_voi": ["thuật ngữ", "ngưỡng", "con số cần nhớ"],
        "pha": [
            {"ma": "the", "y_do": "Thẻ lật từ kiến thức gốc và thuật ngữ", "khoi": ["the_lat"], "cham": "trong_trang"},
            {"ma": "kiem", "y_do": "Điểm kiểm của nút", "khoi": ["diem_kiem"], "cham": "server", "bat_buoc": True},
        ],
    },
    "khuon_buoi_hoc": {
        "ten": {"vi": "Khuôn buổi học 8 giai đoạn", "en": "Eight-stage lesson frame"},
        "mo_ta": "Khuôn của FRD thu gọn trong một nút: gợi nhớ, giới thiệu, luyện có hướng dẫn, kiểm tra nắm bài (bắt buộc), tổng kết.",
        "hop_voi": ["buổi học đầy đủ"],
        "pha": [
            {"ma": "S2", "y_do": "Khởi động, gợi nhớ", "khoi": ["hoi_dap", "the_lat"], "cham": "khong"},
            {"ma": "S4", "y_do": "Giới thiệu kiến thức mới", "khoi": ["giai_thich", "bang"], "cham": "khong"},
            {"ma": "S5", "y_do": "Luyện có hướng dẫn", "khoi": ["buoc_giai", "dien_khuyet", "tinh_huong"], "cham": "trong_trang"},
            {"ma": "S7", "y_do": "Kiểm tra nắm bài — không bao giờ bỏ", "khoi": ["diem_kiem"], "cham": "server", "bat_buoc": True},
            {"ma": "S8", "y_do": "Tổng kết và xem trước", "khoi": ["giai_thich"], "cham": "khong"},
        ],
    },
    "luyen_noi": {
        "ten": {"vi": "Luyện nói theo mẫu", "en": "Speak the model sentence"},
        "mo_ta": "Bài luyện nói kiểu cũ: mỗi nút một câu mẫu, chấm khớp chuỗi (kịch bản bản 1). Dùng qua start_lesson / check_answer, không dựng trang.",
        "hop_voi": ["luyện nói ngoại ngữ"],
        "chi_kich_ban_1": True,
        "pha": [{"ma": "noi", "y_do": "Đọc mẫu, học viên nói, chấm khớp chuỗi", "khoi": [], "cham": "server", "bat_buoc": True}],
        "luat": [],
    },
}


def _p(ma: str):
    import kho
    return kho.DU_LIEU / "phuong_phap" / f"{kho.an_toan(ma)}.json"


def kiem(d: dict) -> list[str]:
    """Lỗi của một phương pháp. Rỗng = dùng được."""
    loi = []
    if not isinstance(d, dict):
        return ["phương pháp phải là đối tượng"]
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,40}", d.get("ma") or ""):
        loi.append("mã phương pháp: chữ thường không dấu, số, gạch dưới (vd. vi_du_mau)")
    ten = d.get("ten")
    if not (isinstance(ten, dict) and (ten.get("vi") or "").strip()):
        loi.append("phương pháp cần có tên tiếng Việt (điền ô «Tên» bản tiếng Việt)")
    pha = d.get("pha")
    if not isinstance(pha, list) or not pha:
        return loi + ["cần ít nhất một pha"]
    ma_pha = [p.get("ma") for p in pha if isinstance(p, dict)]
    if len(set(ma_pha)) != len(ma_pha) or any(not m for m in ma_pha):
        loi.append("mã pha phải có và không trùng")
    for p in pha:
        for k in p.get("khoi", []):
            if k not in KHOI:
                loi.append(f"pha «{p.get('ma')}»: khối «{k}» không có (có: {', '.join(KHOI)})")
        if p.get("cham", "khong") not in CHAM:
            loi.append(f"pha «{p.get('ma')}»: cách chấm «{p.get('cham')}» không có (có: {', '.join(CHAM)})")
    if not d.get("chi_kich_ban_1"):
        # Không có pha kiểm ở server thì học viên đi hết nút mà không ai biết đã nắm bài chưa
        # — đúng lý do BR-12 cấm bỏ S7.
        if not any(p.get("bat_buoc") and "diem_kiem" in p.get("khoi", []) for p in pha):
            loi.append("cần một pha bắt buộc có khối «diem_kiem»")
    for r in d.get("luat", []) or []:
        if (r.get("hanh_dong") or {}).get("kieu") not in ("DOI_PHUONG_PHAP", "GOI_Y_ON"):
            loi.append(f"luật «{r.get('ma')}»: hành động chỉ có DOI_PHUONG_PHAP hoặc GOI_Y_ON")
        dk = r.get("dieu_kien") or {}
        if dk.get("truong") not in ("sai_lien_tiep", "so_lan_nop") or dk.get("phep") not in (">", ">=", "=="):
            loi.append(f"luật «{r.get('ma')}»: điều kiện chỉ nhận truong sai_lien_tiep/so_lan_nop, phep > >= ==")
    return loi


def doc(ma: str) -> dict | None:
    """Phương pháp theo mã: bản admin sửa (trong kho) thắng bản trong mã."""
    import json
    import kho
    p = _p(ma)
    if kho._co(p):
        try:
            d = json.loads(kho._doc(p))
            return {**d, "ma": ma}
        except Exception:
            pass
    if ma in MAC_DINH:
        return {"ma": ma, "luat": copy.deepcopy(LUAT_MAC_DINH), **copy.deepcopy(MAC_DINH[ma])}
    return None


def ds() -> list[dict]:
    import json
    import kho
    out = {m: {"ma": m, "luat": copy.deepcopy(LUAT_MAC_DINH), **copy.deepcopy(d), "nguon": "mac_dinh"}
           for m, d in MAC_DINH.items()}
    thu_muc = kho.DU_LIEU / "phuong_phap"
    for p, chu in kho._doc_het(thu_muc):
        try:
            d = json.loads(chu)
        except Exception:
            continue
        d["ma"] = p.stem
        d["nguon"] = "da_sua" if p.stem in MAC_DINH else "admin"
        out[p.stem] = d
    return sorted(out.values(), key=lambda d: (d.get("nguon") == "admin", d["ma"]))


def ghi(d: dict) -> dict:
    loi = kiem(d)
    if loi:
        raise ValueError("; ".join(loi))
    import kho
    d = {k: v for k, v in d.items() if k != "nguon"}
    d.setdefault("luat", copy.deepcopy(LUAT_MAC_DINH))
    kho._ghi_json(_p(d["ma"]), d)
    return d


def xoa(ma: str) -> bool:
    """Xoá bản admin. Phương pháp trong mã thì quay về bản gốc."""
    import kho
    return kho._xoa(_p(ma))


def ma_co() -> set[str]:
    return {d["ma"] for d in ds()}


def khoi_duoc_dung(pp: dict) -> list[str]:
    out = []
    for p in pp.get("pha", []):
        for k in p.get("khoi", []):
            if k not in out:
                out.append(k)
    return out


def ten(pp: dict, lang: str) -> str:
    t = pp.get("ten") or {}
    return t.get(lang) or t.get("en") or t.get("vi") or pp.get("ma", "")


def phuong_phap_cua_nut(sp: dict, nut: dict) -> list[str]:
    """Các phương pháp nút này được dùng, theo thứ tự ưu tiên: khai ở nút, rồi mặc định của
    khoá, rồi `vi_du_mau`. Bỏ các mã không còn trong thư viện, và bỏ `mo_phong` khi nút
    không khai mô phỏng nào (phương pháp đó không có gì để kéo)."""
    co = ma_co()
    ds_ = list(nut.get("phuong_phap") or []) or [sp.get("phuong_phap_mac_dinh") or "vi_du_mau"]
    out = []
    for m in ds_:
        pp = doc(m) if m in co else None
        if not pp or pp.get("chi_kich_ban_1"):
            continue
        if pp.get("can_mo_phong") and not nut.get("mo_phong"):
            continue
        out.append(m)
    return out or ["vi_du_mau"]
