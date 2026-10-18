"""Tài khoản PHỤ HUYNH (Thanh 18/10: «1 phụ huynh 2 ok 3 ko 4 có 5 bỏ hẳn») — trước đó là «một tài khoản nhiều hồ sơ»
(góp ý Khang 10/10, mục 5). Phụ huynh không học, các con học; xem tiến độ trên web không đổi bé đang học trong chat;
giáo viên thấy bé khi quản trị gắn vào lớp; tài khoản cũ có con tự thành phụ huynh mà KHÔNG mất kết nối ChatGPT."""
import goi_prompt
import kho
from test_chatgpt import MK, chay, hv_cua, khach, lay_token, ma_cua, ma_ph, tool, ung_dung  # noqa: F401  (fixture)
from test_goi_prompt import MAU


def _sc(r):
    assert not r.get("isError"), r
    return r["structuredContent"]


def _tc(app):
    from starlette.testclient import TestClient
    return TestClient(app, base_url="https://hoc.example.test")


def test_phu_huynh_khong_hoc_cac_con_hoc_qua_mcp(ung_dung):
    goi_prompt.luu("DE-TEST", "German A1 (thử)", goi_prompt.tach(MAU), tu_khoa=["German"])

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_ph("Chị Lan")))[0]["access_token"]
            ds = _sc(await tool(c, tok, "list_learners"))
            assert ds["ho_so"] == [] and "PHỤ HUYNH" in ds["thong_diep"]
            w = await tool(c, tok, "who_am_i")
            assert w["structuredContent"]["vai"] == "phu_huynh" and "add_learner" in w["content"][0]["text"]
            # phụ huynh không vào được luồng học (câu 3 = không)
            for ten, arg in (("start_lesson", {"lesson": "German"}), ("open_course", {"lesson": "German"}),
                             ("show_progress", {}), ("list_lessons", {}), ("select_course", {"lesson": "EN-KS"})):
                r = await tool(c, tok, ten, arg)
                assert r["isError"] and "PHỤ HUYNH" in r["content"][0]["text"], ten
            # thêm bé Na → đổi sang Na luôn
            ds = _sc(await tool(c, tok, "add_learner", {"name": "Bé Na"}))
            assert ds["dang_hoc"] == "Bé Na" and [h["ten"] for h in ds["ho_so"]] == ["Bé Na"]
            assert (await tool(c, tok, "add_learner", {"name": "be na"}))["isError"]          # trùng tên
            b = _sc(await tool(c, tok, "start_lesson", {"lesson": "German"}))
            assert b["hoc_vien"] == "Bé Na"
            r = await tool(c, tok, "finish_day", {"lesson": "DE-TEST", "day": 1, "passed": True,
                                                  "decision": "DAY DECISION: PASSED (Day 1)", "card": "PASSED Na"})
            assert _sc(r)["ngay_dang_hoc"] == 2
            # thêm bé thứ hai: «Hôm nay ai học?» chỉ hỏi giữa các con, không có phụ huynh
            _sc(await tool(c, tok, "add_learner", {"name": "Bin"}))
            r = await tool(c, tok, "open_course", {"lesson": "German"})
            t = r["content"][0]["text"]
            assert "Tài khoản có 2 hồ sơ (Bin, Bé Na)" in t or "Tài khoản có 2 hồ sơ (Bé Na, Bin)" in t
            assert "Chị Lan" not in t and "Hôm nay ai học?" in t
            assert (await tool(c, tok, "switch_learner", {"name": "Lan"}))["isError"]       # phụ huynh không là người học
            assert _sc(await tool(c, tok, "switch_learner", {"name": "na"}))["dang_hoc"] == "Bé Na"
            o = _sc(await tool(c, tok, "open_course", {"lesson": "German"}))
            assert o["hoc_vien"] == "Bé Na" and "ngày 2/3" in o["dang_o"]
    chay(f())


def test_hoc_vien_khong_them_nguoi_hoc(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Anh Minh")))[0]["access_token"]
            ds = _sc(await tool(c, tok, "list_learners"))
            assert [h["ten"] for h in ds["ho_so"]] == ["Anh Minh"]
            r = await tool(c, tok, "add_learner", {"name": "Bé Bông"})
            assert r["isError"] and "HỌC VIÊN" in r["content"][0]["text"] and "phụ huynh" in r["content"][0]["text"]
            assert (await tool(c, tok, "who_am_i"))["structuredContent"]["vai"] == "hoc_vien"
    chay(f())


def test_ho_so_dung_chung_quyen_cua_chu(ung_dung):
    chu = kho.tao_hv("Anh Minh")
    na = kho.them_ho_so(chu["id"], "Bé Bông")
    assert kho.la_phu_huynh(chu["id"])                                              # có con ⇒ phụ huynh
    kho.ghi_cau_hinh({**kho.doc_cau_hinh(), "siet_quyen": True})
    assert not kho.co_quyen(na["id"], "EN-KS")[0]
    kho.ghi_quyen(chu["id"], [{"ma": "EN-KS", "trang_thai": "hoat_dong"}])
    assert kho.co_quyen(na["id"], "EN-KS")[0] and not kho.co_quyen(na["id"], "EN-T")[0]
    assert "ma" not in na and kho.ds_ho_so(na["id"]) == [kho.doc_hv(na["id"])]      # hồ sơ con không có mã riêng
    try:
        kho.them_ho_so(na["id"], "Cháu")
        assert False, "hồ sơ con không được thêm hồ sơ"
    except ValueError:
        pass
    b = next(d for d in kho.bang_hv() if d["id"] == na["id"])
    assert b["chu_ten"] == "Anh Minh" and not b["phu_huynh"]
    assert next(d for d in kho.bang_hv() if d["id"] == chu["id"])["phu_huynh"]


def test_chuyen_tai_khoan_cu_co_con_thanh_phu_huynh_khong_mat_ket_noi(ung_dung):
    """Tài khoản trước 18/10: vai «hoc_vien», bản ghi có `ho_so` nhưng chưa có cờ. Token ChatGPT cấp TRƯỚC khi chuyển
    vẫn dùng được sau khi chuyển (không đổi ID, không đổi mật khẩu ⇒ dấu `dau_tk` giữ nguyên)."""
    dn = ma_cua("Chị Hoa")
    chu = hv_cua(dn)
    na = kho.them_ho_so(chu, "Bé Na")
    d = kho.doc_hv(chu)
    d.pop("phu_huynh")                                         # giả dữ liệu cũ: chưa có cờ, tài khoản vẫn ghi «hoc_vien»
    kho._ghi_json(kho._p_hv(chu), d)
    tk = kho.doc_tk(dn)
    tk["vai"] = "hoc_vien"
    kho._ghi_json(kho._p_tk(dn), tk)
    cu = ma_cua("Anh Một")                                     # tài khoản cũ không con: vẫn là học viên
    ob_con = ma_cua("Mẹ Bống")                                 # chưa thêm bé nhưng onboard đã chọn «cho con học»
    kho.sua_ob(f"hv:{hv_cua(ob_con)}", ai_hoc="con")
    d = kho.doc_hv(hv_cua(ob_con))
    d.pop("phu_huynh", None)
    kho._ghi_json(kho._p_hv(hv_cua(ob_con)), d)
    assert kho.la_phu_huynh(chu)                               # luật lười: có con là phụ huynh, kể cả trước khi chuyển

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, dn))[0]["access_token"]
            assert _sc(await tool(c, tok, "list_learners"))["ho_so"][0]["ten"] == "Bé Na"
            ra = kho.chuyen_phu_huynh()
            assert set(ra) == {chu, hv_cua(ob_con)}
            assert kho.doc_tk(dn)["vai"] == "phu_huynh" and kho.doc_hv(chu)["phu_huynh"] is True
            assert kho.doc_tk(cu)["vai"] == "hoc_vien" and not kho.la_phu_huynh(hv_cua(cu))
            assert kho.chuyen_phu_huynh() == []                # chạy lại vô hại
            import oauth
            oauth._MA_RAM.clear()
            r = await tool(c, tok, "list_learners")             # token cũ vẫn chạy: không bị đá ra
            assert not r.get("isError") and [h["id"] for h in r["structuredContent"]["ho_so"]] == [na["id"]]
            assert kho.ho_so_dang(chu) == na["id"]
    chay(f())


def test_trang_phu_huynh_xem_moi_con_khong_doi_be_dang_hoc(ung_dung):
    """Lỗi 1 (Thanh 18/10): xem tiến độ một con trên web từng đổi luôn bé đang học trong ChatGPT (`chon_ho_so`)."""
    dn = ma_ph("Chị Hoa")
    chu = hv_cua(dn)
    with _tc(ung_dung) as tc:
        r = tc.get("/phu-huynh")
        assert "Đăng nhập phụ huynh" in r.text and 'href="/chon-khoa"' in r.text
        r = tc.post("/phu-huynh", data={"buoc": "tk", "ten_dn": dn, "mat_khau": MK}, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/phu-huynh"
        assert "Chưa có con nào" in tc.get("/phu-huynh").text
        r = tc.post("/phu-huynh", data={"buoc": "them_con", "ten": "Na, Bin"}, follow_redirects=False)
        assert r.status_code == 303
        na, bin_ = kho.ds_ho_so(chu)
        kho.chon_ho_so(chu, na["id"])                          # trong ChatGPT, Na đang học
        tc.post("/phu-huynh", data={"buoc": "chon", "hv": bin_["id"], "ma": "EN-KS"})
        tc.post("/phu-huynh", data={"buoc": "chon", "hv": na["id"], "ma": "EN-T"})
        assert kho.doc_khoa_chon(bin_["id"]) == "EN-KS" and kho.doc_khoa_chon(na["id"]) == "EN-T"
        assert kho.ho_so_dang(chu) == na["id"]                 # chọn khoá cho Bin KHÔNG đổi bé đang học
        h = tc.get("/phu-huynh?ok=1").text
        assert "Chào Chị Hoa" in h and "Các con" in h and h.count('class="the the-con"') == 2
        assert "Chép câu học cho Na" in h and "Chép câu học cho Bin" in h and "Khách sạn" in h and "Bài thử" in h
        assert "hôm nay Bin học khoá «Khách sạn»" in h                 # câu mang tên bé ⇒ AI tự chuyển hồ sơ
        assert kho.ho_so_dang(chu) == na["id"]                 # xem cũng không đổi
        assert tc.post("/phu-huynh", data={"buoc": "chon", "hv": chu, "ma": "EN-KS"}).status_code == 400   # không phải con
        assert tc.post("/phu-huynh", data={"buoc": "chon", "hv": "hv-khac", "ma": "EN-KS"}).status_code == 400
        # phụ huynh mở trang học viên → tự chuyển sang trang phụ huynh
        r = tc.get("/chon-khoa", follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/phu-huynh?nham=1"
        assert "đã chuyển bạn sang trang phụ huynh" in tc.get("/phu-huynh?nham=1").text


def test_vao_nham_cua_tu_chuyen(ung_dung):
    """Câu 2 = ok: đăng nhập nhầm cửa (mật khẩu đúng) thì sang đúng trang của vai đó, không báo lỗi."""
    hv, ph = ma_cua("Bé Tôm"), ma_ph("Mẹ Tôm")
    with _tc(ung_dung) as tc:
        r = tc.post("/chon-khoa", data={"buoc": "tk", "ten_dn": ph, "mat_khau": MK}, follow_redirects=False)
        assert r.headers["location"] == "/phu-huynh?nham=1"
        tc.post("/phu-huynh", data={"buoc": "thoat"})
        r = tc.post("/phu-huynh", data={"buoc": "tk", "ten_dn": hv, "mat_khau": MK}, follow_redirects=False)
        assert r.headers["location"] == "/chon-khoa?nham=1"
        assert "đã chuyển bạn sang trang học viên" in tc.get("/chon-khoa?nham=1").text
        assert tc.get("/phu-huynh", follow_redirects=False).headers["location"] == "/chon-khoa?nham=1"
        tc.post("/chon-khoa", data={"buoc": "thoat"})
        r = tc.post("/giao-vien", data={"ten_dn": ph, "mat_khau": MK}, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/phu-huynh?nham=1"
        r = tc.post("/giao-vien", data={"ten_dn": ph, "mat_khau": "sai-sai"}, follow_redirects=False)
        assert r.status_code == 401 and "Sai tên đăng nhập hoặc mật khẩu" in r.text
        r = tc.get("/dang-nhap").text                           # màn «Bạn là…» 3 thẻ, mỗi thẻ một câu
        for ten, mo, duong in (("Học viên", "Tôi tự học trong ChatGPT hoặc Claude.", "/chon-khoa"),
                               ("Phụ huynh", "Tôi cho con học và muốn xem con học tới đâu.", "/phu-huynh"),
                               ("Giáo viên", "Tôi soạn khoá và theo dõi lớp.", "/giao-vien")):
            assert f"<b>{ten}</b><small>{mo}</small>" in r and f'href="{duong}"' in r


def test_giao_vien_thay_con_cua_phu_huynh_khi_quan_tri_gan_lop(ung_dung):
    """Lỗi 2 + câu 4 = có: giáo viên không thấy bé trong tài khoản gia đình / tài khoản quản trị tạo, vì chỉ người tự vào
    bằng mã lớp mới có `lop`. Nay quản trị gắn học viên hoặc hồ sơ con vào lớp ⇒ giáo viên lớp đó thấy tiến độ."""
    import so_lieu_kt
    import trang_phu
    gv = kho.tao_gv("Cô Hoa")
    lop = kho.tao_lop("Lớp tiếng Anh", ["EN-KS"], so_cho=10, giao_vien=[gv["ma"]])
    kho.tao_lop("Lớp khác", ["EN-T"], so_cho=10)
    chu = hv_cua(ma_ph("Mẹ Na"))
    na = kho.them_ho_so(chu, "Bé Na")
    hv = hv_cua(ma_cua("Anh Ba"))                              # học viên do quản trị tạo, không vào bằng mã lớp
    assert so_lieu_kt.tien_do_lop(lop["ma"]) == []
    assert "Bé Na" not in trang_phu.gv_trang(kho.doc_gv(gv["ma"]))
    try:
        kho.gan_lop(chu, [lop["ma"]])
        assert False, "phụ huynh không phải người học"
    except ValueError:
        pass
    kho.gan_lop(na["id"], [lop["ma"]])
    kho.gan_lop(hv, [lop["ma"].lower().replace("-", "")])     # mã gõ thường / không gạch vẫn nhận
    ten = [d["hoc_vien"] for d in so_lieu_kt.tien_do_lop(lop["ma"])]
    assert sorted(ten) == ["Anh Ba", "Bé Na"]
    t = trang_phu.gv_trang(kho.doc_gv(gv["ma"]))
    assert "Bé Na" in t and "Anh Ba" in t and "Mẹ Na" not in t
    kho.gan_lop(na["id"], [])                                  # bỏ gắn: giáo viên thôi thấy
    assert [d["hoc_vien"] for d in so_lieu_kt.tien_do_lop(lop["ma"])] == ["Anh Ba"]
    try:
        kho.gan_lop(hv, ["ZZZZ-ZZZZ"])
        assert False
    except ValueError:
        pass
