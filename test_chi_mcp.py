"""#153: AiiRob chỉ MCP — chọn giáo trình (web + `select_course`, CÙNG hàm), ôn câu đến hạn (`start_review`),
xếp loại qua MCP (`placement_start` / `placement_answer`, khớp chuỗi), AI người dùng tự chấm buổi
(`submit_session_review`). Mọi tool ghi an toàn khi gửi lại. Đi qua `/mcp` như ChatGPT. KHÔNG gọi mạng."""
import time

import kho
from test_chatgpt import chay, GT2, hv_cua, khach, lay_token, ma_cua, MK, tool, ung_dung  # noqa: F401  (fixture ung_dung)

MOI = {"select_course", "start_review", "placement_start", "placement_answer", "submit_session_review"}


def _sc(r):
    return r.get("structuredContent") or {}


def _chu(r):
    return r["content"][0]["text"]


def test_tool_moi_co_trong_danh_sach_va_dung_chu_thich(ung_dung):
    from test_chatgpt import goi

    async def f():
        ma = ma_cua("An")
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            ds = {t["name"]: t for t in (await goi(c, tok, "tools/list")).json()["result"]["tools"]}
            assert MOI <= set(ds)
            assert ds["start_review"]["annotations"]["readOnlyHint"] is True
            for t in ("select_course", "placement_start", "placement_answer", "submit_session_review"):
                assert ds[t]["annotations"]["idempotentHint"] is True, t
    chay(f())


# ---------------------------------------------------------------- chọn khoá: MCP

def test_select_course_luu_va_start_lesson_khong_tham_so_mo_dung_khoa(ung_dung):
    async def f():
        ma = ma_cua("An")
        hv = hv_cua(ma)
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await tool(c, tok, "select_course", {"lesson": "khach san"})        # tên, bỏ dấu, khớp chứa
            assert not r.get("isError") and _sc(r)["san_pham"]["ma"] == "EN-KS" and _sc(r)["doi"] is True
            assert kho.doc_khoa_chon(hv) == "EN-KS"
            r = await tool(c, tok, "select_course", {"lesson": "EN-KS"})            # chọn lại: không đổi gì
            assert _sc(r)["doi"] is False
            r = await tool(c, tok, "start_lesson", {})
            assert _sc(r)["san_pham"]["ma"] == "EN-KS"
            ds = _sc(await tool(c, tok, "list_lessons"))["bai"]
            assert [b["ma"] for b in ds if b["dang_chon"]] == ["EN-KS"]
            r = await tool(c, tok, "select_course", {"lesson": "EN-NHAP"})          # nháp: không được chọn
            assert r.get("isError") and kho.doc_khoa_chon(hv) == "EN-KS"
            r = await tool(c, tok, "select_course", {"lesson": "EN-T"})
            assert _sc(r)["doi"] is True and _sc(await tool(c, tok, "start_lesson", {}))["san_pham"]["ma"] == "EN-T"
    chay(f())


def test_khoa_chon_bi_go_thi_roi_ve_khoa_gan_nhat(ung_dung):
    async def f():
        ma = ma_cua("An")
        hv = hv_cua(ma)
        kho.ghi_khoa_chon(hv, "EN-NHAP")                        # bản ghi cũ trỏ khoá không còn được học
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await tool(c, tok, "start_lesson", {})
            assert not r.get("isError") and _sc(r)["san_pham"]["ma"] in ("EN-T", "EN-KS")
    chay(f())


# ---------------------------------------------------------------- chọn khoá: web, cùng hàm

def test_trang_chon_khoa_dang_nhap_bang_ma_roi_chon(ung_dung):
    from starlette.testclient import TestClient
    ma = ma_cua("Bé An")
    hv = hv_cua(ma)
    with TestClient(ung_dung, base_url="https://hoc.example.test") as tc:
        r = tc.get("/chon-khoa")
        assert r.status_code == 200 and "Chọn giáo trình" in r.text and "Tên đăng nhập" in r.text
        assert "Mã học viên" not in r.text and "mã lớp" in r.text and 'href="/phu-huynh"' in r.text   # bỏ hẳn mã học viên (18/10)
        assert tc.post("/chon-khoa", data={"buoc": "tk", "ten_dn": ma, "mat_khau": "sai-sai"}).status_code == 400
        r = tc.post("/chon-khoa", data={"buoc": "chon", "ma": "EN-KS"})           # chưa đăng nhập: không chọn được
        assert r.status_code == 401 and kho.doc_khoa_chon(hv) is None
        r = tc.post("/chon-khoa", data={"buoc": "tk", "ten_dn": ma, "mat_khau": MK}, follow_redirects=False)
        assert r.status_code == 303 and "dulich_hv" in r.headers.get("set-cookie", "")
        r = tc.get("/chon-khoa")
        assert "Bé An" in r.text and "Khách sạn" in r.text and "Bài thử" in r.text and "Chưa xuất bản" not in r.text
        r = tc.post("/chon-khoa", data={"buoc": "chon", "ma": "EN-KS"}, follow_redirects=False)
        assert r.status_code == 303 and kho.doc_khoa_chon(hv) == "EN-KS"
        assert "ĐANG CHỌN" in tc.get("/chon-khoa?ok=1").text
        assert tc.post("/chon-khoa", data={"buoc": "chon", "ma": "EN-NHAP"}).status_code == 400
        assert kho.doc_khoa_chon(hv) == "EN-KS"
        # link cũ của trang học giọng nói tới đây, không lộ mã
        r = tc.get("/v/ABCD1234", follow_redirects=False)
        assert r.status_code == 302 and r.headers["location"] == "/chon-khoa"
        assert tc.get("/hoc", follow_redirects=False).headers["location"] == "/chon-khoa"
        tc.post("/chon-khoa", data={"buoc": "thoat"})
        assert "Đăng nhập học viên" in tc.get("/chon-khoa").text

    async def f():                                           # chọn trên web → ChatGPT mở đúng khoá đó
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            assert _sc(await tool(c, tok, "start_lesson", {}))["san_pham"]["ma"] == "EN-KS"
    chay(f())


def test_trang_chon_khoa_tai_khoan_mat_khau_va_chan_giao_vien(ung_dung):
    from starlette.testclient import TestClient
    hv = kho.tao_tk("lan", "mat-khau-1", "hoc_vien", "Chị Lan")["hv"]
    kho.tao_tk("nam", "mat-khau-2", "giao_vien", "Thầy Nam")
    with TestClient(ung_dung, base_url="https://hoc.example.test") as tc:
        assert tc.post("/chon-khoa", data={"buoc": "tk", "ten_dn": "lan", "mat_khau": "sai"}).status_code == 400
        # giáo viên vào nhầm cửa học viên: mật khẩu đúng thì tự chuyển sang /giao-vien (Thanh 18/10), không đặt cookie học viên
        r = tc.post("/chon-khoa", data={"buoc": "tk", "ten_dn": "nam", "mat_khau": "mat-khau-2"}, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/giao-vien?nham=1" and "dulich_gv" in r.headers.get("set-cookie", "")
        assert "đã chuyển bạn sang trang giáo viên" in tc.get("/giao-vien?nham=1").text
        r = tc.post("/chon-khoa", data={"buoc": "tk", "ten_dn": "lan", "mat_khau": "mat-khau-1"}, follow_redirects=False)
        assert r.status_code == 303
        tc.post("/chon-khoa", data={"buoc": "chon", "ma": "EN-T"})
        assert kho.doc_khoa_chon(hv) == "EN-T"


# ---------------------------------------------------------------- ôn câu đến hạn

def _den_han(hv, ma, nut):
    d = kho.doc_td(hv, ma)
    d["on_tap"] = [{"nut": nut, "hop": 1, "den_ngay": time.strftime("%Y-%m-%d")}]
    kho._ghi_json(kho._p_td(hv, ma), d)


def test_start_review_cham_va_luu_khong_doi_cho_dang_hoc(ung_dung):
    async def f():
        ma = ma_cua("An")
        hv = hv_cua(ma)
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await tool(c, tok, "start_review", {"lesson": "EN-T"})
            assert not r.get("isError") and _sc(r)["so_cau"] == 0          # chưa học gì: không có câu đến hạn
            await tool(c, tok, "start_lesson", {"lesson": "EN-T"})
            await tool(c, tok, "save_progress", {"lesson": "EN-T", "attempts": [
                {"node_id": "n01", "learner_said": "A table for two, please."},
                {"node_id": "n02", "learner_said": "The menu, please."}]})
            td = kho.doc_td(hv, "EN-T")
            assert td["xong"] is True
            _den_han(hv, "EN-T", "n01")
            r = await tool(c, tok, "start_review", {"lesson": "EN-T"})
            nut = _sc(r)["nut"]
            assert [x["id"] for x in nut] == ["n01~on"] and nut[0]["muc_tieu"] == GT2["nut"][0]["muc_tieu"]
            k = await tool(c, tok, "check_answer", {"lesson": "EN-T", "node_id": "n01~on",
                                                     "learner_said": "A table for two, please."})
            assert _sc(k)["ket_qua"] == "dung" and "không nằm trong buổi" not in _chu(k)
            tham = {"lesson": "EN-T", "idempotency_key": "on-12345678",
                    "attempts": [{"node_id": "n01~on", "learner_said": "A table for two, please."}]}
            s = await tool(c, tok, "save_progress", tham)
            assert _sc(s)["trung_lap"] is False and _sc(s)["so_luot_moi"] == 1
            td2 = kho.doc_td(hv, "EN-T")
            assert td2["xong"] is True and td2["nut_i"] == td["nut_i"]        # ôn không kéo khoá về đầu
            assert td2["luot"][-1]["on_tap"] is True and td2["luot"][-1]["nut"] == "n01"
            assert "n01" not in kho.den_han_on(hv, "EN-T")                     # Leitner đã đẩy hạn ôn đi
            s = await tool(c, tok, "save_progress", tham)                     # gửi lại: không ghi đôi
            assert _sc(s)["trung_lap"] is True and len(kho.doc_td(hv, "EN-T")["luot"]) == len(td2["luot"])
            r = await tool(c, tok, "start_review", {"lesson": "EN-T"})
            assert _sc(r)["so_cau"] == 0 and _sc(r)["lan_on_ke"]
    chay(f())


# ---------------------------------------------------------------- xếp loại qua MCP

def _cau_dung(cau):
    return cau["muc_tieu"]


def test_placement_qua_mcp_khop_chuoi_va_gui_lai_an_toan(ung_dung):
    async def f():
        ma = ma_cua("An")
        hv = hv_cua(ma)
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await tool(c, tok, "placement_answer", {"question_id": "x0", "learner_said": "hi"})
            assert r.get("isError")                                            # chưa mở
            r = await tool(c, tok, "placement_start", {})
            cau = _sc(r)["cau_hoi"]
            assert _sc(r)["trang_thai"] == "dang_lam" and cau["question_id"] == "x0" and cau["muc_tieu"] in cau["bot"]
            r2 = await tool(c, tok, "placement_start", {})                     # gọi lại: tiếp đúng câu dở
            assert _sc(r2)["cau_hoi"]["question_id"] == "x0" and _sc(r2)["cau_hoi"]["muc_tieu"] == cau["muc_tieu"]
            r = await tool(c, tok, "placement_answer", {"question_id": "x0", "learner_said": "con không biết"})
            assert _sc(r)["ket_qua_cau_truoc"] == "sai"
            r_dup = await tool(c, tok, "placement_answer", {"question_id": "x0", "learner_said": _cau_dung(cau)})
            assert _sc(r_dup)["trung_lap"] is True and kho.doc_xep_loai(hv)["buoc"] == 1
            for _ in range(20):
                if _sc(r)["trang_thai"] == "xong":
                    break
                cau = _sc(r)["cau_hoi"]
                r = await tool(c, tok, "placement_answer", {"question_id": cau["question_id"],
                                                            "learner_said": _cau_dung(cau)})
            kl = _sc(r)["ket_luan"]
            assert _sc(r)["trang_thai"] == "xong" and kl["khuyen_nghi"] in ("EN-T", "EN-KS")
            assert "select_course" in _chu(r)
            st = kho.doc_xep_loai(hv)
            assert st["ket_luan"]["bac_dat"] and len(st["lich_su"]) == st["buoc"]
            r = await tool(c, tok, "placement_answer", {"question_id": "x1", "learner_said": "x"})   # xong rồi: trả kết luận
            assert _sc(r)["trang_thai"] == "xong" and _sc(r)["trung_lap"] is True
            r = await tool(c, tok, "placement_start", {"restart": True})
            assert _sc(r)["trang_thai"] == "dang_lam" and kho.doc_xep_loai(hv)["buoc"] == 0
    chay(f())


def test_placement_khong_co_khoa_noi_thi_loi_thuong(ung_dung):
    async def f():
        for d in kho.ds_san_pham():
            kho.xoa_sp(d["ma"])
        ma = ma_cua("An")
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await tool(c, tok, "placement_start", {})
            assert r.get("isError") and "xếp loại" in _chu(r)
    chay(f())


# ---------------------------------------------------------------- AI người dùng tự chấm buổi

def test_submit_session_review_tinh_diem_va_khong_ghi_doi(ung_dung):
    async def f():
        ma = ma_cua("An")
        hv = hv_cua(ma)
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            r = await tool(c, tok, "start_lesson", {"lesson": "EN-T"})
            assert _sc(r)["rubric"]["tieu_chi"][0]["ma"] == "dung_mau"
            thieu = await tool(c, tok, "submit_session_review", {
                "lesson": "EN-T", "comment": "Tốt.", "criteria": [{"code": "dung_mau", "score": 80, "evidence": "x"}]})
            assert thieu.get("isError") and "tu_luc" in _chu(thieu)
            tham = {"lesson": "EN-T", "comment": "Bạn nói «A table for two, please» rất rõ.",
                    "to_practice": ["âm cuối s"],
                    "criteria": [{"code": "dung_mau", "score": 90, "evidence": "A table for two, please."},
                                 {"code": "tu_luc", "score": 50, "evidence": "cần nhắc 2 lần"},
                                 {"code": "tham_gia", "score": 70, "evidence": "trả lời mọi câu"}]}
            r = await tool(c, tok, "submit_session_review", tham)
            assert _sc(r) == {"tong": 72, "dat": True, "nguong_dat": 60, "trung_lap": False}   # 36 + 15 + 21
            r = await tool(c, tok, "submit_session_review", tham)
            assert _sc(r)["trung_lap"] is True
            diem = kho.doc_td(hv, "EN-T")["diem"]
            assert len(diem) == 1 and diem[0]["tong"] == 72 and diem[0]["nguon"] == "ai_nguoi_dung"
            assert diem[0]["tieu_chi"]["dung_mau"]["dan_chung"] == "A table for two, please."
            td = _sc(await tool(c, tok, "show_progress"))
            assert next(k for k in td["khoa"] if k["ma"] == "EN-T")["diem_gan_nhat"] == 72
    chay(f())
