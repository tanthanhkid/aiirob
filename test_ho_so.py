"""Một tài khoản nhiều hồ sơ học viên (góp ý Khang 10/10, mục 5): phụ huynh một đăng nhập, mỗi con tiến độ riêng."""
import goi_prompt
import kho
from test_chatgpt import chay, khach, lay_token, ma_cua, tool, ung_dung  # noqa: F401  (fixture)
from test_goi_prompt import MAU


def _sc(r):
    assert not r.get("isError"), r
    return r["structuredContent"]


def test_ho_so_tach_tien_do_qua_mcp(ung_dung):
    goi_prompt.luu("DE-TEST", "German A1 (thử)", goi_prompt.tach(MAU), tu_khoa=["German"])

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Chị Lan")))[0]["access_token"]
            ds = _sc(await tool(c, tok, "list_learners"))
            assert [h["ten"] for h in ds["ho_so"]] == ["Chị Lan"] and ds["ho_so"][0]["chu_tai_khoan"]
            # một hồ sơ: không nhắc hỏi «ai học»
            r = await tool(c, tok, "open_course", {"lesson": "German"})
            assert "hồ sơ" not in r["content"][0]["text"]
            # thêm bé Na → đổi sang Na luôn
            ds = _sc(await tool(c, tok, "add_learner", {"name": "Bé Na"}))
            assert ds["dang_hoc"] == "Bé Na" and len(ds["ho_so"]) == 2
            assert (await tool(c, tok, "add_learner", {"name": "be na"}))["isError"]          # trùng tên
            b = _sc(await tool(c, tok, "start_lesson", {"lesson": "German"}))
            assert b["hoc_vien"] == "Bé Na"
            r = await tool(c, tok, "finish_day", {"lesson": "DE-TEST", "day": 1, "passed": True,
                                                  "decision": "DAY DECISION: PASSED (Day 1)", "card": "PASSED Na"})
            assert _sc(r)["ngay_dang_hoc"] == 2
            # đổi về mẹ: khoá German chưa học, tên là mẹ; có nhắc hỏi ai học
            ds = _sc(await tool(c, tok, "switch_learner", {"name": "Lan"}))
            assert ds["dang_hoc"] == "Chị Lan"
            r = await tool(c, tok, "open_course", {"lesson": "German"})
            o = _sc(r)
            assert o["hoc_vien"] == "Chị Lan" and not o["da_hoc"] and [x["ma"] for x in o["lua_chon"]] == ["hoc_tiep"]
            assert "Tài khoản có 2 hồ sơ" in r["content"][0]["text"] and "Hôm nay ai học?" in r["content"][0]["text"]
            w = await tool(c, tok, "who_am_i")
            assert "Chị Lan" in w["content"][0]["text"] and "2 hồ sơ" in w["content"][0]["text"]
            # gọi theo tên ngắn «na» → về Na, vẫn ngày 2
            assert _sc(await tool(c, tok, "switch_learner", {"name": "na"}))["dang_hoc"] == "Bé Na"
            o = _sc(await tool(c, tok, "open_course", {"lesson": "German"}))
            assert o["hoc_vien"] == "Bé Na" and "ngày 2/3" in o["dang_o"]
            # không có hồ sơ «Tí»: báo lỗi kèm danh sách, không tự tạo
            r = await tool(c, tok, "switch_learner", {"name": "Tí"})
            assert r["isError"] and "Bé Na" in r["content"][0]["text"] and "add_learner" in r["content"][0]["text"]
            assert len(_sc(await tool(c, tok, "list_learners"))["ho_so"]) == 2
    chay(f())


def test_ho_so_dung_chung_quyen_cua_chu(ung_dung):
    chu = kho.tao_hv("Anh Minh")
    na = kho.them_ho_so(chu["id"], "Bé Bông")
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
    assert b["chu_ten"] == "Anh Minh"


def test_ho_so_tren_trang_chon_khoa(ung_dung):
    from starlette.testclient import TestClient
    ma = ma_cua("Chị Hoa")
    chu = kho.hv_tu_ma(ma)[0]
    with TestClient(ung_dung, base_url="https://hoc.example.test") as tc:
        tc.post("/chon-khoa", data={"buoc": "ma", "ma": ma})
        r = tc.get("/chon-khoa")
        assert "Ai đang học?" in r.text and "Thêm người học" in r.text
        r = tc.post("/chon-khoa", data={"buoc": "them_ho_so", "ten": "Bé Tôm"}, follow_redirects=False)
        assert r.status_code == 303
        tom = kho.ho_so_dang(chu)
        assert tom != chu and kho.ten_hv(tom) == "Bé Tôm"
        r = tc.get("/chon-khoa?hs=1")
        assert "Đang học: Bé Tôm" in r.text and "Đổi sang «Chị Hoa»" in r.text
        tc.post("/chon-khoa", data={"buoc": "chon", "ma": "EN-KS"})
        assert kho.doc_khoa_chon(tom) == "EN-KS" and kho.doc_khoa_chon(chu) is None          # khoá chọn theo hồ sơ
        tc.post("/chon-khoa", data={"buoc": "ho_so", "hv": chu})
        assert kho.ho_so_dang(chu) == chu
        assert tc.post("/chon-khoa", data={"buoc": "ho_so", "hv": "hv-khac"}).status_code == 400   # không thuộc tài khoản


def test_learner_xem_khong_doi_va_hoc_thi_doi(ung_dung):
    goi_prompt.luu("DE-TEST", "German A1 (thử)", goi_prompt.tach(MAU), tu_khoa=["German"])

    async def f():
        async with khach(ung_dung) as c:
            ma = ma_cua("Mẹ Thu")
            chu = kho.hv_tu_ma(ma)[0]
            tok = (await lay_token(c, ma))[0]["access_token"]
            # một hồ sơ: tên lạ trong learner bị bỏ qua (học viên tự xưng tên)
            assert _sc(await tool(c, tok, "open_course", {"lesson": "German", "learner": "Thu"}))["hoc_vien"] == "Mẹ Thu"
            await tool(c, tok, "add_learner", {"name": "Bin"})
            await tool(c, tok, "add_learner", {"name": "Na"})                       # đang ở Na
            b = _sc(await tool(c, tok, "start_lesson", {"lesson": "German", "learner": "Bin"}))
            assert b["hoc_vien"] == "Bin" and kho.ten_hv(kho.ho_so_dang(chu)) == "Bin"   # học thì đổi hẳn
            await tool(c, tok, "finish_day", {"lesson": "DE-TEST", "day": 1, "passed": True,
                                              "decision": "DAY DECISION: PASSED (Day 1)", "card": "PASSED Bin"})
            r = await tool(c, tok, "open_course", {"lesson": "German", "learner": "Na"})   # «Na học tới đâu?»
            o = _sc(r)
            assert o["hoc_vien"] == "Na" and not o["da_hoc"] and r["content"][0]["text"].startswith("[Hồ sơ đang học: Na")
            assert kho.ten_hv(kho.ho_so_dang(chu)) == "Bin"                             # chỉ xem: không đổi
            o = _sc(await tool(c, tok, "open_course", {"lesson": "German"}))
            assert o["hoc_vien"] == "Bin" and "ngày 2/3" in o["dang_o"]
            r = await tool(c, tok, "open_course", {"lesson": "German", "learner": "Tí"})
            assert r["isError"] and "Bin" in r["content"][0]["text"]
    chay(f())
