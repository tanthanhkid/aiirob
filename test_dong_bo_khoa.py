"""Khoá đang chọn đồng bộ giữa web /phu-huynh (trước 18/10 tối: /chon-khoa) và chat (Khang 17/10, sheet kiểm thử TC05/07/08/10/11/13)."""
import goi_prompt
import kho
import mcp_hoc
from test_chatgpt import chay, hv_cua, khach, lay_token, ma_cua, MK, tool, ung_dung  # noqa: F401  (fixture)
from test_goi_prompt import MAU


def _sc(r):
    assert not r.get("isError"), r
    return r["structuredContent"]


def test_chon_trong_chat_thi_web_thay_va_nguoc_lai(ung_dung):
    """TC13 + ghi chú TC08: chọn khoá bằng câu chat (start_lesson có lesson) ghi cùng bản ghi với /chon-khoa;
    chọn trên web thì open_course / show_progress không tham số theo khoá đó, không theo khoá học gần nhất."""
    from starlette.testclient import TestClient
    goi_prompt.luu("DE-TEST", "German A1 (thử)", goi_prompt.tach(MAU), tu_khoa=["German"])
    ma = ma_cua("Chị Hoa")
    hv = hv_cua(ma)

    async def chat_chon_german():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            assert _sc(await tool(c, tok, "start_lesson", {"lesson": "German"}))["san_pham"]["ma"] == "DE-TEST"
    chay(chat_chon_german())
    assert kho.doc_khoa_chon(hv) == "DE-TEST"

    with TestClient(ung_dung, base_url="https://hoc.example.test") as tc:
        tc.post("/phu-huynh", data={"buoc": "tk", "ten_dn": ma, "mat_khau": MK})
        r = tc.get("/phu-huynh").text
        i = r.index('class="chon dang"')                                    # thẻ khoá đang chọn của con
        assert "German A1 (thử)" in r[i:i + 300] and "ĐANG HỌC" in r[i:i + 400]   # web hiện đúng khoá vừa chọn trong chat
        assert tc.post("/phu-huynh", data={"buoc": "chon", "hv": hv, "ma": "EN-KS"}, follow_redirects=False).status_code == 303

    async def chat_hoi_toi_dau():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            # «Mình học tới đâu rồi?» — German là khoá học gần nhất, nhưng khoá đang chọn (web) là Khách sạn
            o = _sc(await tool(c, tok, "open_course"))
            assert o["san_pham"]["ma"] == "EN-KS"
            r = await tool(c, tok, "show_progress")
            assert "Khoá đang chọn: " + kho.doc_sp("EN-KS")["ten"] in r["content"][0]["text"]
            ds = _sc(await tool(c, tok, "list_lessons"))["bai"]
            assert [b["ma"] for b in ds if b["dang_chon"]] == ["EN-KS"]
            # open_course chỉ xem, không đổi khoá đang chọn
            await tool(c, tok, "open_course", {"lesson": "German"})
            assert kho.doc_khoa_chon(hv) == "EN-KS"
    chay(chat_hoi_toi_dau())


def test_nhieu_ho_so_mot_lan_va_chon_khoa_tung_nguoi(ung_dung):
    """TC07: «mua cho hai con là bé Na và bé Bin» tạo hai hồ sơ một lần; TC08: gán khoá riêng từng người không đổi
    người đang học; TC11: hồ sơ mới không kế thừa gì. Từ 18/10 đây là tài khoản PHỤ HUYNH: phụ huynh không học."""
    from test_chatgpt import ma_ph
    goi_prompt.luu("DE-TEST", "German A1 (thử)", goi_prompt.tach(MAU), tu_khoa=["German"])
    ma = ma_ph("Anh Tuấn")
    chu = hv_cua(ma)

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await tool(c, tok, "start_lesson", {"lesson": "German"})          # phụ huynh chưa có con: không học được
            assert r["isError"] and "PHỤ HUYNH" in r["content"][0]["text"] and "add_learner" in r["content"][0]["text"]
            r = await tool(c, tok, "add_learner", {"name": "bé Na và bé Bin"})
            ds = _sc(r)
            assert [h["ten"] for h in ds["ho_so"]] == ["bé Na", "bé Bin"]           # phụ huynh không nằm trong danh sách học
            assert ds["dang_hoc"] == "bé Na" and "choose_learner" in r["content"][0]["text"]
            # gán khoá riêng: Na → Khách sạn, Bin → German; người đang học vẫn là Na
            r = await tool(c, tok, "select_course", {"lesson": "EN-KS", "learner": "Na"})
            assert "bé Na" in r["content"][0]["text"]
            r = await tool(c, tok, "select_course", {"lesson": "German", "learner": "Bin"})
            assert 'start_lesson(learner="bé Bin")' in r["content"][0]["text"]
            assert kho.ten_hv(kho.ho_so_dang(chu)) == "bé Na"
            na, bin_ = [h["id"] for h in kho.ds_ho_so(chu)]
            assert kho.doc_khoa_chon(na) == "EN-KS" and kho.doc_khoa_chon(bin_) == "DE-TEST"
            assert kho.doc_khoa_chon(chu) is None
            o = _sc(await tool(c, tok, "open_course", {"learner": "Bin"}))
            assert o["hoc_vien"] == "bé Bin" and o["san_pham"]["ma"] == "DE-TEST" and not o["da_hoc"]
            # thêm lại tên đã có: báo, không tạo trùng; tên mới vẫn được tạo
            r = await tool(c, tok, "add_learner", {"name": "Na, Cốm"})
            assert not r.get("isError") and "Cốm" in r["content"][0]["text"] and "không thêm được" in r["content"][0]["text"]
            assert len(kho.ds_ho_so(chu)) == 3
            # phụ huynh không đổi sang chính mình để học được
            r = await tool(c, tok, "switch_learner", {"name": "Tuấn"})
            assert r["isError"]
    chay(f())
    for h in kho.ds_ho_so(chu):
        td = kho.doc_td(h["id"], "DE-TEST")
        assert not td.get("luot") and not goi_prompt.td_goi(td, kho.doc_sp("DE-TEST"))["the"]


def test_tach_ten():
    assert mcp_hoc.tach_ten("bé Na và bé Bin") == ["bé Na", "bé Bin"]
    assert mcp_hoc.tach_ten("Na, Bin; Cốm") == ["Na", "Bin", "Cốm"]
    assert mcp_hoc.tach_ten("Trà Vân") == ["Trà Vân"]
    assert mcp_hoc.tach_ten("Na, na") == ["Na"]


def test_huong_dan_dieu_huong_dut_ket_va_ho_so():
    """TC05 (đưa 3 lựa chọn, không vào thẳng), TC10 (câu đúc kết mở, không liệt kê hộ), TC07 (tạo nhiều hồ sơ)."""
    import pathlib
    h = mcp_hoc.HUONG_DAN
    assert "KHÔNG tự vào bài trước khi học viên chọn" in h and "KHÔNG tự liệt kê lại" in h
    assert "add_learner(name=" in h and "select_course(lesson, learner=" in h
    assert "KHOÁ ĐANG CHỌN" in h and "/phu-huynh" in h and "/chon-khoa" not in h
    assert h.startswith("MỞ ĐẦU MỌI CUỘC TRÒ CHUYỆN") and "choose_learner" in h
    sk = (pathlib.Path(__file__).parent / "chatgpt" / "plugin" / "skills" / "hoc-theo-khoa" / "SKILL.md").read_text("utf-8")
    assert "open_course" in sk and "DỪNG chờ học viên chọn" in sk and "KHÔNG tự liệt kê lại" in sk
    assert 'add_learner(name="Na, Bin")' in sk and "learner=<tên>" in sk
