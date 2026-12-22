"""Tài khoản PHỤ HUYNH (Thanh 18/10: «1 phụ huynh 2 ok 3 ko 4 có 5 bỏ hẳn») — trước đó là «một tài khoản nhiều hồ sơ»
(góp ý Khang 10/10, mục 5). Phụ huynh không học, các con học; xem tiến độ trên web không đổi bé đang học trong chat;
giáo viên thấy bé khi quản trị gắn vào lớp; tài khoản cũ có con tự thành phụ huynh mà KHÔNG mất kết nối ChatGPT."""
import pytest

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
            assert "Chị Lan" not in t and "choose_learner" in t
            assert (await tool(c, tok, "switch_learner", {"name": "Lan"}))["isError"]       # phụ huynh không là người học
            assert _sc(await tool(c, tok, "switch_learner", {"name": "na"}))["dang_hoc"] == "Bé Na"
            o = _sc(await tool(c, tok, "open_course", {"lesson": "German"}))
            assert o["hoc_vien"] == "Bé Na" and "ngày 2/3" in o["dang_o"]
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


def test_trang_phu_huynh_xem_moi_con_khong_doi_be_dang_hoc(ung_dung):
    """Lỗi 1 (Thanh 18/10): xem tiến độ một con trên web từng đổi luôn bé đang học trong ChatGPT (`chon_ho_so`)."""
    dn = ma_ph("Chị Hoa")
    chu = hv_cua(dn)
    with _tc(ung_dung) as tc:
        r = tc.get("/phu-huynh")
        assert "Phụ huynh đăng nhập" in r.text and 'href="/chon-khoa"' not in r.text and "Tôi là giáo viên" in r.text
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
        # link cũ trang học viên → trang phụ huynh
        r = tc.get("/chon-khoa", follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/phu-huynh"


def test_vao_nham_cua_tu_chuyen(ung_dung):
    """Phụ huynh đăng nhập ở cửa giáo viên (mật khẩu đúng) → sang trang phụ huynh; /dang-nhap chỉ còn phụ huynh + lối nhỏ giáo viên."""
    ph = ma_ph("Mẹ Tôm")
    with _tc(ung_dung) as tc:
        r = tc.get("/dang-nhap").text
        assert "Phụ huynh đăng nhập" in r and 'href="/giao-vien">Tôi là giáo viên' in r and "Học viên" not in r
        r = tc.post("/giao-vien", data={"ten_dn": ph, "mat_khau": MK}, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/phu-huynh?nham=1"
        assert tc.get("/dang-nhap", follow_redirects=False).headers["location"] == "/phu-huynh"   # đã đăng nhập
        tc.post("/phu-huynh", data={"buoc": "thoat"})
        r = tc.post("/giao-vien", data={"ten_dn": ph, "mat_khau": "sai-sai"}, follow_redirects=False)
        assert r.status_code == 401 and "Sai tên đăng nhập hoặc mật khẩu" in r.text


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
    hv = hv_cua(ma_cua("Anh Ba"))                              # con duy nhất của một tài khoản phụ huynh khác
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


# ---------------------------------------------------------------- #306: một cách so tên cho thêm con và sửa hồ sơ

@pytest.fixture
def nha(ung_dung):  # noqa: F811
    return kho.dang_ky_ph("Chị An", "0912345678", MK)["hv"]


@pytest.mark.parametrize("co,them", [("Na", "Nà"), ("Na", "bé Na"), ("Na", "Bé  Nà"), ("Na", "  na  "), ("Na", "EM NA"), ("bé Nà", "Na"),
                                     ("bé Nà", "bé Na"), ("bạn Đăng", "cậu dang")])
def test_ten_con_gan_trung_bi_chan_va_neu_ten_da_co(nha, co, them):
    kho.them_ho_so(nha, co)
    with pytest.raises(ValueError, match=f"^Đã có hồ sơ «{co}»$"):
        kho.them_ho_so(nha, them)
    bin_ = kho.them_ho_so(nha, "Bin")
    with pytest.raises(ValueError, match=f"^Đã có hồ sơ «{co}»$"):
        kho.sua_ho_so(bin_["id"], ten=them)
    assert [h["ten"] for h in kho.ds_ho_so(nha)] == [co, "Bin"]


def test_ten_con_khac_that_thi_duoc_va_nha_khac_khong_anh_huong(nha):
    for t in ("Na", "Na Na", "Nam", "Bé", "Em", "Bé Bi"):
        kho.them_ho_so(nha, t)
    kho.them_ho_so(kho.dang_ky_ph("Anh Ba", "0912345679", MK)["hv"], "bé Na")


def test_ho_so_gan_trung_da_co_tu_truoc_van_sua_duoc(nha):
    na, be = kho.them_ho_so(nha, "Na"), kho.them_ho_so(nha, "Tí")
    kho._ghi_json(kho._p_hv(be["id"]), {**kho.doc_hv(be["id"]), "ten": "bé Nà"})            # cặp tạo trước #306
    assert kho.sua_ho_so(be["id"], ten="bé Nà", avatar="⭐")["avatar"] == "⭐"
    with pytest.raises(ValueError, match="«Na»"):
        kho.sua_ho_so(be["id"], ten="na")
    with pytest.raises(ValueError, match="«bé Nà»"):
        kho.sua_ho_so(na["id"], ten="Bé Na")
