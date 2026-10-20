"""Góp ý Khang 17/10: tiến độ đếm theo NGÀY (không còn «nút» trước mặt người dùng) + trang /huong-dan onboard 4 vai
với hỏi-đáp soạn sẵn (máy chủ không gọi AI)."""
import re

import goi_prompt
import kho
import mcp_hoc
import ngay_hoc
import trang_huong_dan
from test_chatgpt import chay, hv_cua, khach, lay_token, ma_cua, MK, tool, ung_dung  # noqa: F401  (fixture)
from test_goi_prompt import MAU


def _gt_noi(n: int) -> dict:
    return {"nut": [{"id": f"n{i + 1:02d}", "bot": "x", "muc_tieu": f"Câu {i + 1}", "chap_nhan": [f"cau {i + 1}"]}
                    for i in range(n)]}


def test_ngay_cua_ba_loai_khoa():
    import khuon_buoi
    # luyện nói: một ngày = một buổi của khuôn buổi
    sp = {"ma": "EN-X", "giaotrinh": _gt_noi(13)}
    tong = len(khuon_buoi.chia_buoi(sp["giaotrinh"]))
    assert tong >= 2
    assert ngay_hoc.ngay_cua(sp, {}) == (1, tong)
    assert ngay_hoc.ngay_cua(sp, {"nut_i": 12}) == (tong, tong)
    assert ngay_hoc.ngay_cua(sp, {"nut_i": 0, "xong": True}) == (tong, tong)
    # khoá kiến thức: mỗi phần là một ngày
    kt = {"ma": "KT", "kieu": "kien_thuc", "giaotrinh": {"nut": [{"id": "n01"}, {"id": "n02"}, {"id": "n03"}]}}
    assert ngay_hoc.ngay_cua(kt, {"nut_i": 1}) == (2, 3)
    assert ngay_hoc.ngay_cua(kt, {"nut_i": 9}) == (3, 3)
    # chưa có giáo trình
    assert ngay_hoc.ngay_cua({}, {}) == (0, 0)
    assert ngay_hoc.nhan(0, 0) == "chưa có nội dung" and ngay_hoc.nhan(2, 5) == "Ngày 2/5"


def test_ngay_cua_goi_giao_trinh(ung_dung):
    sp = goi_prompt.luu("DE-NG", "German (thử ngày)", goi_prompt.tach(MAU), tu_khoa=["German"])
    so = goi_prompt.ds_so_ngay(sp)
    assert ngay_hoc.ngay_cua(sp, {}) == (1, len(so))
    assert ngay_hoc.ngay_cua(sp, {"goi": {"ngay": so[-1]}}) == (len(so), len(so))
    # danh sách sản phẩm mang số ngày, /admin hiện «N ngày» thay vì «N nút»
    d = next(x for x in kho.ds_san_pham() if x["ma"] == "DE-NG")
    assert d["so_ngay"] == len(so)


def test_tien_do_noi_theo_ngay(ung_dung):
    """show_progress / open_course nói «ngày N/tổng», không nói «nút», không còn «buổi N/M» / «phần N/M»."""
    ma = ma_cua("Bé Mây")

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            await tool(c, tok, "start_lesson", {"lesson": "EN-KS"})
            o = (await tool(c, tok, "open_course"))["structuredContent"]
            assert o["dang_o"].startswith("ngày ") or o["dang_o"].startswith("đã xong"), o["dang_o"]
            hv = hv_cua(ma)
            td = mcp_hoc.tien_do_cua(hv)
            k = next(x for x in td.khoa if x.ma == "EN-KS")
            assert k.so_ngay >= 1 and 1 <= k.ngay <= k.so_ngay
    chay(f())


def test_huong_dan_ai_khong_noi_nut():
    assert "KHÔNG BAO GIỜ nói chữ «nút»" in mcp_hoc.HUONG_DAN
    assert "/huong-dan" in mcp_hoc.HUONG_DAN


def test_admin_va_widget_het_chu_nut():
    """Chữ «nút» (đơn vị giáo trình) không còn trong chuỗi người dùng thấy ở /admin và trang học. «nút» nghĩa là
    cái nút bấm (nút Lưu, nút đặc) và comment code thì vẫn được."""
    s = open("admin.html", encoding="utf-8").read()
    for dong in s.splitlines():
        t = dong.strip()
        if t.startswith(("/*", "//", "*", "-")) or "nút" not in t.lower():
            continue
        t = re.sub(r"//.*$", "", t)
        t = re.sub(r"/\*.*?\*/", "", t)
        for cum in ("nút đặc", "nút lưu", "nút soạn", "nút ☰", "bằng nút", "các nút"):
            t = t.lower().replace(cum, "")
        assert "nút" not in t, dong.strip()[:160]
    w = open("widget/hoc.html", encoding="utf-8").read()
    assert "hoàn thành nút" not in w and "hoàn thành ngày học này" in w


def test_trang_huong_dan_bon_vai(ung_dung):
    from starlette.testclient import TestClient
    with TestClient(ung_dung, base_url="https://hoc.example.test") as tc:
        r = tc.get("/huong-dan")
        assert r.status_code == 200
        h = r.text
        for vai in ("phu-huynh", "giao-vien", "quan-tri"):
            assert f'id="{vai}"' in h
        assert 'id="hoc-vien"' not in h and "/chon-khoa" not in h          # bỏ vai Học viên (Thanh 18/10 tối)
        assert "/mcp-soan" in h and "/mcp" in h and "Đã xong bước này" in h and "Cần giúp?" in h
        assert "nút" not in re.sub(r"<script>.*?</script>|<style>.*?</style>", "", h, flags=re.S).replace("Không thấy nút tạo", "")
        # học trong app là đường chính, ChatGPT/Claude là bước tuỳ chọn đứng sau (Thanh 20/10)
        chu = re.sub(r"<[^>]+>", "", h)                                  # tên hãng bọc icon: so trên chữ đã bỏ thẻ
        assert "Cài app AiiRob" in chu and chu.index("Cài app AiiRob") < chu.index("Học cùng ChatGPT/Claude (tuỳ chọn)")
        assert "Kết nối trợ lý AI trên máy con dùng" not in h
        assert tc.get("/bat-dau", follow_redirects=False).headers["location"] == "/huong-dan"
        # mọi trang dẫn tới hướng dẫn
        assert "/huong-dan" in tc.get("/").text
        assert "/huong-dan#giao-vien" in tc.get("/giao-vien").text


def test_hoi_dap_soan_san_khong_ai():
    tl = trang_huong_dan.tra_loi
    assert "Developer mode" in tl("không thấy nút tạo ứng dụng")
    assert "/mcp" in tl("Kết nối AiiRob vào ChatGPT thế nào?") and "Không bắt buộc" in tl("Kết nối AiiRob vào ChatGPT thế nào?")
    assert "app AiiRob" in tl("Con học ở đâu, có cần ChatGPT không?") and "Hỏi Rob" in tl("con học ở đâu")
    assert "15 phút" in tl("quên mật khẩu rồi")
    assert "/phu-huynh" in tl("nhà có hai bé thì làm sao", "phu-huynh") and "Thêm con" in tl("nhà có hai bé thì làm sao")
    assert "Mã học viên cũ đã bỏ" in tl("mã học viên của mình đâu") and "tài khoản phụ huynh" in tl("con có cần tài khoản riêng không")
    assert "Nhập mã lớp" in tl("có mã lớp thì nhập ở đâu")
    assert "ngày học" in tl("ngày học là gì")
    assert "hotline" in tl("AiiRob không trả lời mình").lower()
    assert tl("thời tiết hôm nay ra sao") == trang_huong_dan.CHU_KHONG_KHOP
    # khớp nguyên từ: «loi» trong «trả lời» không kéo về câu lỗi khi hỏi chuyện khác
    assert tl("trả lời giúp mình về chi phí") != tl("bị lỗi")
    # trang không gọi mạng nào ngoài chính nó (không AI): không fetch / XHR trong script
    h = trang_huong_dan.trang()
    js = re.search(r"<script>(.*?)</script>", h, re.S).group(1)
    assert "fetch(" not in js and "XMLHttpRequest" not in js


def test_trang_phu_huynh_hien_ngay_cua_tung_con(ung_dung):
    """/phu-huynh ghi ngày đang học của từng con (thay trang học viên /chon-khoa đã bỏ 18/10 tối)."""
    from starlette.testclient import TestClient
    ma = ma_cua("Chị Lan")
    with TestClient(ung_dung, base_url="https://hoc.example.test") as tc:
        tc.post("/phu-huynh", data={"buoc": "tk", "ten_dn": ma, "mat_khau": MK})
        tc.post("/phu-huynh", data={"buoc": "chon", "hv": hv_cua(ma), "ma": "EN-T"})
        h = tc.get("/phu-huynh").text
        assert "ngày" in h and "Chào Chị Lan" in h and "/huong-dan#phu-huynh" in h


def test_khung_bat_dau_giao_vien():
    import trang_phu
    gv = {"id": "gv-x", "ma": "GV-X", "ten": "Cô Thử", "quyen": ["soan"]}
    h = trang_phu._bat_dau(gv, [])
    assert "1/6 xong" in h and "Kết nối trợ lý AI" in h and "/huong-dan#giao-vien" in h
