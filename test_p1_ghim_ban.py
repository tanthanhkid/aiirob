"""P1 Codex còn mở — vùng ghim bản / nội dung đã xuất bản: #30 SCOPE INHERIT làm mất prompt cũ, #25 đọc bản sống thay ảnh chụp đã ghim
+ không đặt lại trạng thái học khi lên bản mới, #157 gói prompt không theo bản, #27 admin lưu luật nhầm sản phẩm."""
import pathlib

import goi_prompt
import kho
from test_chatgpt import ung_dung  # noqa: F401  (fixture: kho riêng cho mỗi test)
from test_goi_prompt import MAU


def _gt(nhan):
    return {"ten": f"bài {nhan}", "ket": "xong", "nut": [{"id": f"n0{i}", "bot": f"{nhan}-{i}", "muc_tieu": f"{nhan}-{i}",
                                                       "tinh_huong": "t", "chap_nhan": [], "loi_thuong_gap": []} for i in (1, 2, 3)]}


def test_scope_inherit_khong_lam_mat_prompt_cu(ung_dung):
    """#30: khối SCOPE để INHERIT (nhường nhóm) từng được tính là «SCOPE thật» ⇒ chuỗi master_prompt cũ bị bỏ, còn hop_nhat lại bỏ
    qua SCOPE INHERIT ⇒ mất phạm vi bài."""
    sp = {"ma": "EN-S", "master_prompt": "Phạm vi cũ: gọi món ở nhà hàng.",
          "khoi": [{"loai": "SCOPE", "ke_thua": "INHERIT", "noi_dung": "nháp chưa dùng"}]}
    ds, _ghi = kho.khoi_cho(sp)
    scope = [k for k in ds if k["loai"] == "SCOPE"]
    assert scope and scope[0]["noi_dung"] == "Phạm vi cũ: gọi món ở nhà hàng."
    sp["khoi"][0]["ke_thua"] = "OVERRIDE"                            # SCOPE thật thì thay chuỗi cũ như trước
    assert [k["noi_dung"] for k in kho.khoi_cho(sp)[0] if k["loai"] == "SCOPE"] == ["nháp chưa dùng"]


def test_dang_hoc_ban_moi_nhat_van_doc_anh_chup(ung_dung):
    """#25: người đang học dở ĐÚNG bản mới nhất từng nhận bản SỐNG — sửa nút trên sản phẩm đã xuất bản (không tăng bản) đổi bài dưới
    chân họ. Người chưa học vẫn nhận bản sống như cũ."""
    kho.ghi_sp({"ma": "EN-G", "ten": "G", "giaotrinh": _gt("A")})
    kho.xuat_ban("EN-G")
    kho.ghim_ban("be-an", "EN-G", 1)
    kho.ghi_td("be-an", "EN-G", nut_i=1, xong=False)
    d = kho.doc_sp("EN-G")
    d["giaotrinh"]["nut"][1]["muc_tieu"] = "SỬA SAU XUẤT BẢN"
    kho.ghi_sp(d)                                                    # như sua_nut: không tăng bản
    gt, ban, co_moi = kho.giao_trinh_cho("be-an", "EN-G")
    assert ban == 1 and not co_moi and gt["nut"][1]["muc_tieu"] == "A-2"
    assert kho.giao_trinh_cho("be-moi", "EN-G")[0]["nut"][1]["muc_tieu"] == "SỬA SAU XUẤT BẢN"


def test_len_ban_moi_dat_lai_trang_thai_hoc_theo_ban(ung_dung):
    """#25: sang bản mới chỉ đặt lại xong/nut_i — năng lực, hàng đợi Leitner, lỗi hay mắc của id nút bản cũ còn nguyên ⇒ den_han_on
    kích phần ôn trỏ vào nút đã đổi. Nay cất vào `cu[<bản cũ>]` rồi đặt rỗng; lượt (lịch sử) giữ."""
    kho.ghi_sp({"ma": "EN-L", "ten": "L", "giaotrinh": _gt("A")})
    kho.xuat_ban("EN-L")
    kho.ghim_ban("be-an", "EN-L", 1)
    kho.ghi_td("be-an", "EN-L", 3, True, luot={"nut": "n01", "nhan": "sai"})
    kho.cap_nhat_hoc("be-an", "EN-L", "n01", "sai")
    td = kho.doc_td("be-an", "EN-L")
    td["on_tap"] = [{"nut": "n01", "hop": 1, "den_ngay": "2000-01-01"}]
    kho._ghi_json(kho._p_td("be-an", "EN-L"), td)
    assert kho.den_han_on("be-an", "EN-L") == ["n01"]
    d = kho.doc_sp("EN-L")
    d["giaotrinh"] = _gt("B")
    kho.ghi_sp(d)
    kho.xuat_ban("EN-L")
    kho.ghim_ban("be-an", "EN-L", 2)
    td = kho.doc_td("be-an", "EN-L")
    assert td["ban"] == 2 and td["on_tap"] == [] and td["nang_luc"] == {} and kho.den_han_on("be-an", "EN-L") == []
    assert td["cu"]["1"]["on_tap"][0]["nut"] == "n01" and td["luot"], "trạng thái bản cũ được cất, lịch sử lượt giữ"
    # học lại CÙNG bản: không đặt lại
    td["on_tap"] = [{"nut": "n02", "hop": 1, "den_ngay": "2000-01-01"}]
    td["xong"] = True
    kho._ghi_json(kho._p_td("be-an", "EN-L"), td)
    kho.ghi_loat("be-an", "EN-L", 2, [], 0, False)
    assert kho.doc_td("be-an", "EN-L")["on_tap"][0]["nut"] == "n02"


def test_goi_prompt_nap_cho_duyet_khong_doi_noi_dung_ban_dang_day(ung_dung):
    """#157: nạp lại gói (giáo viên không có quyền xuất bản ⇒ chờ duyệt) từng GHI ĐÈ tệp ngày mà người học bản đang chạy đọc."""
    goc = goi_prompt.tach(MAU)
    goi_prompt.luu("DE-B", "Gói", goc)                                # bản 1, xuất bản
    cu = goc["ngay"][0]["text"]
    sua = goi_prompt.tach(MAU.replace("Topic Hallo", "Topic Hallo SỬA"))
    goi_prompt.luu("DE-B", "Gói", sua, xuat_ban=False)                # chờ duyệt
    assert goi_prompt.doc_ngay("DE-B", 1)["text"] == cu, "chưa duyệt: người học vẫn đọc bản đang chạy"
    assert goi_prompt.doc_ngay("DE-B", 1, 1)["text"] == cu
    kho.xuat_ban("DE-B")
    assert "SỬA" in goi_prompt.doc_ngay("DE-B", 1)["text"]            # duyệt rồi: bản 2
    assert goi_prompt.doc_ngay("DE-B", 1, 1)["text"] == cu, "người ghim bản 1 vẫn đọc bản 1"
    # xuất bản lại KHÔNG nạp gói mới (bản 3 không có thư mục riêng) ⇒ đọc lần nạp gần nhất (bản 2), không rơi về rỗng
    kho.xuat_ban("DE-B")
    assert "SỬA" in goi_prompt.doc_ngay("DE-B", 1)["text"] and "SỬA" in goi_prompt.doc_ngay("DE-B", 1, 3)["text"]
    assert goi_prompt.doc_master("DE-B", 3)["text"]
    # học thử giáo viên (số bản giả 10^7+): thấy bản đang chờ duyệt nếu có, không thì bản mới nhất
    assert "SỬA" in goi_prompt.doc_ngay("DE-B", 1, 10 ** 7 + 5)["text"]
    goi_prompt.luu("DE-B", "Gói", goi_prompt.tach(MAU.replace("Topic Hallo", "Topic Hallo CHỜ")), xuat_ban=False)
    assert "CHỜ" in goi_prompt.doc_ngay("DE-B", 1, 10 ** 7 + 5)["text"]
    assert "CHỜ" not in goi_prompt.doc_ngay("DE-B", 1)["text"]
    # gói nạp trước #157 (tệp không theo bản) vẫn đọc được
    kho._ghi_json(kho.DU_LIEU / "goi" / kho.an_toan("DE-CU") / "1.json", {"so": 1, "ten": "Ngày 1", "text": "cũ"})
    kho.ghi_sp({"ma": "DE-CU", "ten": "Cũ", "kieu": goi_prompt.KIEU, "ban": 3})
    assert goi_prompt.doc_ngay("DE-CU", 1)["text"] == "cũ"


def test_admin_luu_luat_chi_cho_san_pham_da_doc_luat():
    """#27: ô soạn luật giữ nguyên khi chuyển sản phẩm ⇒ «Lưu luật» ghi luật của A vào B. Khoá ở client (admin.html)."""
    t = (pathlib.Path(__file__).parent / "admin.html").read_text(encoding="utf-8")
    assert "luatMa = m.ma" in t and "if (luatMa !== sp.ma) return bao(" in t
    assert "sp = m.sp; boLuatLech();" in t
