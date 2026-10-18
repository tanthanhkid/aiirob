"""Cách ly hai gia đình (Thanh 18/10 tối duyệt «ok»): kiểm chủ sở hữu TẬP TRUNG ở tầng kho (`kho.con_cua`, `kho.kiem_tk`,
lưới `kho._cong` móc vào `luu_tru`). Hai phụ huynh A (con Na, Bin) và B (con Tí); giáo viên X dạy lớp có Na, giáo viên Y
dạy lớp có Tí; Bin không thuộc lớp nào.

- A không xem/sửa/chọn khoá/đổi mã lớp/xem đơn của con B — qua web, qua từng tool MCP nhận tên/ID con, qua widget chọn con.
- Giáo viên X chỉ ĐỌC con thuộc lớp mình; không thấy Tí (lớp Y) hay Bin (không lớp).
- Đoán ID con nhà khác ⇒ lỗi giống hệt ID không tồn tại.
- Lưới: route bị «quên» kiểm (giả lập bằng monkeypatch) vẫn không đọc/ghi được dữ liệu nhà khác.
- Có răng: `kho.KIEM_CHU = False` ⇒ tấn công thành công (test ngược ngay trong file); và `TEST_TAT_CACH_LY=1 pytest` ⇒ đỏ.
"""
import pytest

import kho
import thu_tien as tt
from test_chatgpt import MK, chay, khach, lay_token, ma_ph, tool, ung_dung  # noqa: F401  (fixture)
from test_thu_tien import _bat, _dang_nhap, _tao_don, app_tt  # noqa: F401  (fixture)

BIA = "hv-zzzzzz"                    # ID đoán bừa, không ai có


def _tc(app):
    from starlette.testclient import TestClient
    return TestClient(app, base_url="https://hoc.example.test")


@pytest.fixture
def hai_nha(ung_dung):
    dn_a, dn_b = ma_ph("Chị An"), ma_ph("Anh Bảo")
    chu_a, chu_b = kho.doc_tk(dn_a)["hv"], kho.doc_tk(dn_b)["hv"]
    na, bin_ = kho.them_ho_so(chu_a, "Na")["id"], kho.them_ho_so(chu_a, "Bin")["id"]
    ti = kho.them_ho_so(chu_b, "Tí")["id"]
    kho.ghi_khoa_chon(ti, "EN-KS")
    kho.ghi_td(ti, "EN-KS", 1, False, {"nut": "n01", "nhan": "dung", "luc": "2026-10-18 10:00:00"})
    kho.ghi_td(na, "EN-T", 1, False, {"nut": "n01", "nhan": "dung", "luc": "2026-10-18 10:00:00"})
    gx, gy = kho.tao_gv("Cô Xuân"), kho.tao_gv("Thầy Yên")
    lx = kho.tao_lop("Lớp X", ["EN-T"], so_cho=10, giao_vien=[gx["ma"]])
    ly = kho.tao_lop("Lớp Y", ["EN-KS"], so_cho=10, giao_vien=[gy["ma"]])
    kho.gan_lop(na, [lx["ma"]])
    kho.gan_lop(ti, [ly["ma"]])
    return {"app": ung_dung, "dn_a": dn_a, "dn_b": dn_b, "chu_a": chu_a, "chu_b": chu_b, "na": na, "bin": bin_,
            "ti": ti, "gx": gx, "gy": gy, "lx": lx, "ly": ly}


def _anh_chup_b(h):
    """Mọi thứ của nhà B mà A có thể muốn đụng — so trước/sau tấn công."""
    ti = h["ti"]
    return (kho.doc_hv(ti), kho.doc_khoa_chon(ti), kho.doc_td(ti, "EN-KS"), kho.doc_td(ti, "EN-T"), kho.doc_quyen(ti),
            kho.ho_so_dang(h["chu_b"]), tt.doc_goi(ti))


# ---------------------------------------------------------------- web: /phu-huynh, onboard

def test_web_A_khong_xem_khong_sua_con_B(hai_nha):
    h = hai_nha
    truoc = _anh_chup_b(h)
    with _tc(h["app"]) as c:
        _dang_nhap(c, h["dn_a"])
        trang = c.get("/phu-huynh").text
        assert "Na" in trang and "Bin" in trang and "Tí" not in trang and h["ti"] not in trang
        # chọn khoá cho con B
        r_ti = c.post("/phu-huynh", data={"buoc": "chon", "hv": h["ti"], "ma": "EN-T"})
        r_bia = c.post("/phu-huynh", data={"buoc": "chon", "hv": BIA, "ma": "EN-T"})
        assert r_ti.status_code == r_bia.status_code == 400 and kho.LOI_KHONG_THAY in r_ti.text
        assert r_ti.text == r_bia.text                                     # không lộ Tí có tồn tại
        # gắn con B vào lớp (đổi mã lớp của con B) — kể cả bằng mã lớp đúng
        so_cho = kho.doc_lop(h["lx"]["ma"]).get("da_dung", 0)
        r_ti = c.post("/phu-huynh", data={"buoc": "lop", "hv": h["ti"], "ma_lop": h["lx"]["ma"]})
        r_bia = c.post("/phu-huynh", data={"buoc": "lop", "hv": BIA, "ma_lop": h["lx"]["ma"]})
        assert r_ti.status_code == r_bia.status_code == 400 and r_ti.text == r_bia.text
        assert kho.doc_lop(h["lx"]["ma"]).get("da_dung", 0) == so_cho
        # bản ghi chủ tài khoản B cũng không phải «con» của A
        r_bia = c.post("/phu-huynh", data={"buoc": "chon", "hv": BIA, "ma": "EN-T"})
        assert c.post("/phu-huynh", data={"buoc": "chon", "hv": h["chu_b"], "ma": "EN-T"}).text == r_bia.text
        # onboard phụ huynh: bước chọn khoá
        r_ti = c.post("/phu-huynh/bat-dau", data={"buoc": "chon", "hv": h["ti"], "ma": "EN-T"})
        r_bia = c.post("/phu-huynh/bat-dau", data={"buoc": "chon", "hv": BIA, "ma": "EN-T"})
        assert r_ti.status_code == r_bia.status_code == 400 and r_ti.text == r_bia.text
        assert kho.LOI_KHONG_THAY in r_ti.text
        # việc của A với con mình vẫn chạy
        assert c.post("/phu-huynh", data={"buoc": "chon", "hv": h["bin"], "ma": "EN-T"},
                      follow_redirects=False).status_code == 303
    assert kho.doc_khoa_chon(h["bin"]) == "EN-T"
    assert _anh_chup_b(h) == truoc


def test_web_chua_dang_nhap_khong_dung_duoc_gi(hai_nha):
    h = hai_nha
    truoc = _anh_chup_b(h)
    with _tc(h["app"]) as c:
        for buoc in ("chon", "lop"):
            r = c.post("/phu-huynh", data={"buoc": buoc, "hv": h["ti"], "ma": "EN-T", "ma_lop": h["lx"]["ma"]})
            assert r.status_code == 401
    assert _anh_chup_b(h) == truoc


# ---------------------------------------------------------------- thanh toán

def test_thanh_toan_A_khong_tao_khong_xem_don_cua_B(app_tt):
    dn_a, dn_b = ma_ph("Chị An"), ma_ph("Anh Bảo")
    chu_a, chu_b = kho.doc_tk(dn_a)["hv"], kho.doc_tk(dn_b)["hv"]
    na = kho.them_ho_so(chu_a, "Na")["id"]
    ti = kho.them_ho_so(chu_b, "Tí")["id"]
    _bat()
    cb, ca = _tc(app_tt), _tc(app_tt)
    _dang_nhap(cb, dn_b)
    _dang_nhap(ca, dn_a)
    ma_b = _tao_don(cb, ti)
    # xem đơn / hỏi trạng thái đơn của B: 404 y như mã đơn bịa
    for duoi in ("", "/kiem"):
        r_b, r_bia = ca.get(f"/thanh-toan/don/{ma_b}{duoi}"), ca.get(f"/thanh-toan/don/AIIROBZZZZZZ{duoi}")
        assert r_b.status_code == r_bia.status_code == 404 and r_b.text == r_bia.text
    assert "Tí" not in ca.get(f"/thanh-toan?hv={ti}").text                # ?hv= con nhà khác: không hiện
    # tạo đơn cho con B
    n_don = len(tt.ds_don())
    r_ti = ca.post("/thanh-toan", data={"hv": ti, "so_thang": "1"})
    r_bia = ca.post("/thanh-toan", data={"hv": "hv-zzzzzz", "so_thang": "1"})
    assert r_ti.status_code == r_bia.status_code == 400 and kho.LOI_KHONG_THAY in r_ti.text
    assert len(tt.ds_don()) == n_don
    # B vẫn xem được đơn của mình; A trả cho con mình được
    assert cb.get(f"/thanh-toan/don/{ma_b}").status_code == 200
    assert _tao_don(ca, na)
    # chưa đăng nhập
    assert _tc(app_tt).get(f"/thanh-toan/don/{ma_b}/kiem").status_code == 404


# ---------------------------------------------------------------- MCP: từng tool nhận tên/ID con + widget chọn con

def test_mcp_A_khong_cham_toi_con_B(hai_nha):
    h = hai_nha
    truoc = _anh_chup_b(h)

    def _loi(r, ten_dua):
        assert r.get("isError"), r
        return r["content"][0]["text"].replace(ten_dua, "<X>")

    async def f():
        async with khach(h["app"]) as c:
            tok = (await lay_token(c, h["dn_a"]))[0]["access_token"]
            ds = (await tool(c, tok, "list_learners"))["structuredContent"]
            assert sorted(x["ten"] for x in ds["ho_so"]) == ["Bin", "Na"]
            the = await tool(c, tok, "choose_learner")                 # widget thẻ tên: chỉ con nhà mình
            assert "Tí" not in str(the) and h["ti"] not in str(the)
            for ten_dua in (h["ti"], "Tí"):
                # widget bấm thẻ ⇒ switch_learner(name=<id>); người dùng gõ tên ⇒ switch_learner(name=<tên>)
                assert _loi(await tool(c, tok, "switch_learner", {"name": ten_dua}), ten_dua) == \
                    _loi(await tool(c, tok, "switch_learner", {"name": BIA}), BIA)
                for ten, arg in (("start_lesson", {"lesson": "EN-KS"}), ("open_course", {"lesson": "EN-KS"}),
                                 ("select_course", {"lesson": "EN-T"})):
                    a = _loi(await tool(c, tok, ten, {**arg, "learner": ten_dua}), ten_dua)
                    b = _loi(await tool(c, tok, ten, {**arg, "learner": BIA}), BIA)
                    assert a == b, ten
            for ten in ("show_progress", "list_lessons", "get_profile"):
                r = await tool(c, tok, ten)
                assert "Tí" not in str(r) and h["ti"] not in str(r), ten
            # A vẫn học bình thường trên con mình
            r = await tool(c, tok, "select_course", {"lesson": "EN-T", "learner": "Bin"})
            assert not r.get("isError"), r
    chay(f())
    assert kho.doc_khoa_chon(h["bin"]) == "EN-T"
    assert _anh_chup_b(h) == truoc


def test_mcp_chay_duoi_danh_tinh_phu_huynh(hai_nha, monkeypatch):
    """Tool MCP chạy với danh tính tầng kho = phụ huynh chủ token (không phải «hệ thống»): bắt danh tính lúc ghi."""
    h = hai_nha
    thay = []
    goc = kho.ghi_khoa_chon
    monkeypatch.setattr(kho, "ghi_khoa_chon", lambda hv, ma: (thay.append(kho.ai_dang()), goc(hv, ma))[1])

    async def f():
        async with khach(h["app"]) as c:
            tok = (await lay_token(c, h["dn_a"]))[0]["access_token"]
            assert not (await tool(c, tok, "select_course", {"lesson": "EN-KS", "learner": "Na"})).get("isError")
    chay(f())
    assert thay and all(x and x["loai"] == "phu_huynh" and x["chu"] == h["chu_a"] for x in thay)


# ---------------------------------------------------------------- lưới: route «quên» kiểm vẫn bị chặn

def test_luoi_mcp_chan_khi_bo_chon_ho_so_tra_nham_con_nha_khac(hai_nha, monkeypatch):
    """Giả lập lỗi ở tầng trên: bộ chọn hồ sơ trả về con của B. Tool vẫn không đọc/ghi được gì của B."""
    h = hai_nha
    truoc = _anh_chup_b(h)
    monkeypatch.setattr(kho, "ho_so_dang", lambda chu: h["ti"])

    async def f():
        async with khach(h["app"]) as c:
            tok = (await lay_token(c, h["dn_a"]))[0]["access_token"]
            for ten, arg in (("select_course", {"lesson": "EN-T"}), ("show_progress", {}),
                             ("start_lesson", {"lesson": "EN-KS"})):
                r = await tool(c, tok, ten, arg)
                assert r.get("isError") and "Khách sạn" not in str(r.get("structuredContent")), (ten, r)
    chay(f())
    assert _anh_chup_b(h) == truoc


def test_luoi_web_chan_khi_danh_sach_con_bi_lan(hai_nha, monkeypatch):
    """Giả lập lỗi: danh sách con của A lẫn con của B. Trang không render dữ liệu của B (lỗi thay vì lộ)."""
    h = hai_nha
    goc = kho.ds_ho_so
    monkeypatch.setattr(kho, "ds_ho_so", lambda chu: goc(chu) + ([kho.doc_hv(h["ti"])] if chu == h["chu_a"] else []))
    from starlette.testclient import TestClient
    with TestClient(h["app"], base_url="https://hoc.example.test", raise_server_exceptions=False) as c:
        _dang_nhap(c, h["dn_a"])
        r = c.get("/phu-huynh")
        assert r.status_code == 500 and "Tí" not in r.text and "Khách sạn" not in r.text


# ---------------------------------------------------------------- giáo viên

def test_giao_vien_chi_doc_con_trong_lop_minh(hai_nha):
    h = hai_nha
    with _tc(h["app"]) as c:
        r = c.post("/giao-vien", data={"ma": h["gx"]["ma"]}, follow_redirects=False)
        assert r.status_code == 303
        t = c.get("/giao-vien").text
        assert "Lớp X" in t and "Na" in t
        assert "Tí" not in t and "Bin" not in t and "Lớp Y" not in t
    with kho.voi_ai(kho.giao_vien(h["gx"]["id"])):
        assert kho.con_cua(h["na"])["id"] == h["na"]
        assert kho.doc_td(h["na"], "EN-T")["nut_i"] == 1
        for hv in (h["ti"], h["bin"], BIA, h["chu_a"]):
            with pytest.raises(kho.KhongThay) as e:
                kho.con_cua(hv)
            assert str(e.value) == kho.LOI_KHONG_THAY
        for hv in (h["ti"], h["bin"]):
            with pytest.raises(kho.KhongThay):
                kho.doc_td(hv, "EN-KS")
        with pytest.raises(kho.KhongThay):                       # giáo viên chỉ ĐỌC tiến độ con
            kho.con_cua(h["na"], ghi=True)
        with pytest.raises(kho.KhongThay):
            kho.ghi_khoa_chon(h["na"], "EN-KS")
        with pytest.raises(kho.KhongThay):
            kho.ghi_td(h["na"], "EN-T", 0, False)
        thu = kho.hv_thu_cua_gv(h["gx"])                          # học thử của chính mình: đọc/ghi được
        kho.ghi_khoa_chon(thu["id"], "EN-T")
        assert kho.doc_khoa_chon(thu["id"]) == "EN-T"
    with kho.voi_ai(kho.giao_vien(h["gy"]["id"])):
        assert kho.con_cua(h["ti"])["id"] == h["ti"]
        with pytest.raises(kho.KhongThay):
            kho.doc_td(h["na"], "EN-T")


def test_quan_tri_thay_tat_ca_vo_danh_khong_thay_gi(hai_nha):
    h = hai_nha
    with kho.voi_ai(kho.quan_tri()):
        for hv in (h["na"], h["bin"], h["ti"]):
            assert kho.con_cua(hv, ghi=True)["id"] == hv
        kho.ghi_khoa_chon(h["ti"], "EN-T")
    with kho.voi_ai(kho.an_danh()):
        for hv in (h["na"], h["ti"]):
            with pytest.raises(kho.KhongThay):
                kho.con_cua(hv)
            with pytest.raises(kho.KhongThay):
                kho.doc_td(hv, "EN-T")
    with kho.voi_ai(kho.phu_huynh(h["chu_a"])):
        with pytest.raises(kho.KhongThay):
            kho.kiem_tk(h["chu_b"])
        kho.kiem_tk(h["chu_a"])


# ---------------------------------------------------------------- có răng

def test_tat_kiem_thi_tan_cong_thanh_cong(hai_nha, monkeypatch):
    """Test ngược: tắt lớp kiểm (`kho.KIEM_CHU = False`) ⇒ A đổi được khoá của con B qua web. Chứng minh chính lớp kiểm
    tập trung — không phải chỗ nào khác — đang chặn."""
    h = hai_nha
    monkeypatch.setattr(kho, "KIEM_CHU", False)
    with _tc(h["app"]) as c:
        _dang_nhap(c, h["dn_a"])
        r = c.post("/phu-huynh", data={"buoc": "chon", "hv": h["ti"], "ma": "EN-T"}, follow_redirects=False)
        assert r.status_code == 303
    assert kho.doc_khoa_chon(h["ti"]) == "EN-T"                       # LỘ: khoá của con B đã bị A đổi
