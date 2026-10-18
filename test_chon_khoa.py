"""Chọn khoá theo TÊN + khuôn buổi 8 giai đoạn qua MCP (Sprint 1, góp ý Khang 05/10; docs/khuon-buoi.md, Nhóm C).

Đi qua `/mcp` đúng như ChatGPT: list_lessons → start_lesson(lesson=tên) → check_answer(id buổi) → save_progress."""
import pathlib

import kho
import loi_day
from test_chatgpt import chay, hv_cua, khach, lay_token, ma_cua, MK, tool, ung_dung  # noqa: F401  (fixture ung_dung)

RE = pathlib.Path(__file__).parent


def _nut(i, cau, **them):
    return {"id": f"n{i:02d}", "tinh_huong": "tình huống", "bot": f"Nói: {cau}", "muc_tieu": cau, **them}


CAU6 = ["Hello.", "Good morning.", "Thank you.", "I am fine.", "See you.", "Nice to meet you."]
GT_CD = {"ten": "Theo chủ đề", "ket": "Hết khoá.", "nut": [          # chủ đề không bị cắt ngang: 2 + 3 + 1 → 3 buổi
    _nut(1, CAU6[0], chu_de="A"), _nut(2, CAU6[1], chu_de="A"),
    _nut(3, CAU6[2], chu_de="B"), _nut(4, CAU6[3], chu_de="B"), _nut(5, CAU6[4], chu_de="B"),
    _nut(6, CAU6[5], chu_de="C")]}
GT_SAN = {"ten": "Khuôn sẵn", "ket": "Xong.", "nut": [
    _nut(1, "Hello.", giai_doan="S1"), _nut(2, "Good morning.", giai_doan="S4"), _nut(3, "Thank you.", giai_doan="S5"),
    _nut(4, "I am fine.", giai_doan="S5"), _nut(5, "See you.", giai_doan="S7"), _nut(6, "Goodbye.", giai_doan="S8")]}
GT_PHANG = {"ten": "Phẳng", "ket": "Hết.", "nut": [_nut(i + 1, c) for i, c in enumerate(CAU6)]}      # 6 câu → 2 buổi


def _them_khoa():
    for ma, ten, gt in [("EN-CD", "Tiếng Anh theo chủ đề", GT_CD), ("EN-SAN", "Tiếng Anh B1–B2 cho người đi làm", GT_SAN),
                        ("EN-PHANG", "Giao tiếp cơ bản", GT_PHANG)]:
        kho.ghi_sp({"ma": ma, "ten": ten, "giaotrinh": gt})
        kho.xuat_ban(ma)


# ---------------------------------------------------------------- thuần: khớp mã / tên

DS = [{"ma": "EN-DL", "ten": "Tiếng Anh du lịch"}, {"ma": "EN-B1", "ten": "Tiếng Anh B1–B2 cho người đi làm"},
      {"ma": "TC-1", "ten": "Tài chính cá nhân"}]


def test_chon_khoa_ma_ten_bo_dau_khop_chua():
    ma = lambda q: [d["ma"] for d in loi_day.chon_khoa(DS, q)]
    assert ma("EN-DL") == ma("en-dl") == ["EN-DL"]
    assert ma("TIẾNG ANH DU LỊCH") == ma("tieng anh du lich") == ["EN-DL"]
    assert ma("du lich") == ["EN-DL"] and ma("tài chính") == ma("tai chinh") == ["TC-1"]
    assert ma("người đi làm") == ["EN-B1"] and ma("b1 b2") == ["EN-B1"]
    assert ma("tiếng anh") == ["EN-DL", "EN-B1"]                    # nhiều khoá khớp → mơ hồ
    assert ma("đầu tư") == [] and ma("") == [] and ma("   ") == []
    assert loi_day.liet_ke_khoa(DS).startswith("1. Tiếng Anh du lịch (EN-DL); 2. ")


# ---------------------------------------------------------------- list_lessons: đủ khoá, số buổi

def test_list_lessons_du_khoa_so_buoi_va_buoi_hien_tai(ung_dung):
    _them_khoa()

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Bé An")))[0]["access_token"]
            r = await tool(c, tok, "list_lessons")
            bai = {d["ma"]: d for d in r["structuredContent"]["bai"]}
            assert set(bai) == {"EN-T", "EN-KS", "EN-CD", "EN-SAN", "EN-PHANG"}
            assert {m: (d["so_buoi"], d["buoi_hien_tai"]) for m, d in bai.items()} == {
                "EN-T": (1, 0), "EN-KS": (1, 0), "EN-CD": (3, 0), "EN-SAN": (1, 0), "EN-PHANG": (2, 0)}
            txt = r["content"][0]["text"]
            for i, d in enumerate(r["structuredContent"]["bai"], 1):    # ĐỦ mọi khoá, đánh số, đúng «Tên (mã) — buổi x/y»
                assert f"{i}. {d['ten']} ({d['ma']}) — buổi 1/{d['so_buoi']}" in txt
            assert "Có 5 khoá" in txt
            # học xong buổi 1 của EN-PHANG (câu 1–4) → đang ở buổi 2/2
            luot = [{"node_id": f"n{i:02d}", "learner_said": CAU6[i - 1]} for i in range(1, 5)]
            await tool(c, tok, "save_progress", {"lesson": "EN-PHANG", "attempts": luot})
            bai = {d["ma"]: d for d in (await tool(c, tok, "list_lessons"))["structuredContent"]["bai"]}
            assert (bai["EN-PHANG"]["so_buoi"], bai["EN-PHANG"]["buoi_hien_tai"]) == (2, 2)
            assert bai["EN-PHANG"]["nut_i"] == 4
            # học dở chủ đề B (câu 3) → buổi 2/3
            await tool(c, tok, "save_progress", {"lesson": "EN-CD", "attempts": [
                {"node_id": "n01", "learner_said": CAU6[0]}, {"node_id": "n02", "learner_said": CAU6[1]}]})
            bai = {d["ma"]: d for d in (await tool(c, tok, "list_lessons"))["structuredContent"]["bai"]}
            assert (bai["EN-CD"]["so_buoi"], bai["EN-CD"]["buoi_hien_tai"]) == (3, 2)
            assert "EN-CD) — buổi 2/3" in (await tool(c, tok, "list_lessons"))["content"][0]["text"]
            ts = {t["name"]: t for t in (await __import__("test_chatgpt").goi(c, tok, "tools/list")).json()["result"]["tools"]}
            sch = __import__("json").dumps(ts["list_lessons"]["outputSchema"])
            assert "so_buoi" in sch and "buoi_hien_tai" in sch
            assert "READ OUT EVERY" in ts["list_lessons"]["description"]
    chay(f())


# ---------------------------------------------------------------- start_lesson: lesson = mã HOẶC tên

def test_start_lesson_theo_ten_mo_ho_va_khong_khop(ung_dung):
    _them_khoa()

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Bé An")))[0]["access_token"]
            # tên đủ dấu / không dấu / viết hoa / chứa
            for q in ("Tiếng Anh B1–B2 cho người đi làm", "tieng anh b1", "NGƯỜI ĐI LÀM", "en-san", "EN-SAN"):
                b = (await tool(c, tok, "start_lesson", {"lesson": q}))["structuredContent"]
                assert b["san_pham"]["ma"] == "EN-SAN", q
            # check_answer / save_progress cũng nhận tên (cùng cửa)
            k = await tool(c, tok, "check_answer", {"lesson": "giao tiep co ban", "node_id": "n01", "learner_said": "Hello"})
            assert not k["isError"] and k["structuredContent"]["ket_qua"] == "dung"
            # nhiều khoá khớp → lỗi THƯỜNG (không đòi đăng nhập lại) liệt kê các khoá khớp
            e = await tool(c, tok, "start_lesson", {"lesson": "tiếng anh"})
            assert e["isError"] and "_meta" not in e
            t = e["content"][0]["text"]
            assert "EN-CD" in t and "EN-SAN" in t and "Bài thử" not in t and "Khách sạn" not in t
            # không khớp → liệt kê TẤT CẢ khoá được học (không có bài nháp)
            e = await tool(c, tok, "start_lesson", {"lesson": "đầu tư chứng khoán"})
            assert e["isError"] and "_meta" not in e
            t = e["content"][0]["text"]
            for ten in ("Bài thử (EN-T)", "Khách sạn (EN-KS)", "Tiếng Anh theo chủ đề (EN-CD)",
                        "Tiếng Anh B1–B2 cho người đi làm (EN-SAN)", "Giao tiếp cơ bản (EN-PHANG)"):
                assert ten in t, ten
            assert "EN-NHAP" not in t and "Chưa xuất bản" not in t
            # bài có tồn tại nhưng không được học (nháp): lỗi liệt kê khoá được học, không lộ nháp
            e = await tool(c, tok, "start_lesson", {"lesson": "EN-NHAP"})
            assert e["isError"] and "EN-KS" in e["content"][0]["text"]
            ts = {t["name"]: t for t in (await __import__("test_chatgpt").goi(c, tok, "tools/list")).json()["result"]["tools"]}
            assert "NAME" in ts["start_lesson"]["inputSchema"]["properties"]["lesson"]["description"]
    chay(f())


# ---------------------------------------------------------------- khuôn buổi: luật, id buổi, tiến độ

def test_start_lesson_buoi_cach_day_va_nut_cua_buoi(ung_dung):
    _them_khoa()

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Bé An")))[0]["access_token"]
            r = await tool(c, tok, "start_lesson", {"lesson": "Giao tiep co ban"})
            b = r["structuredContent"]
            assert b["buoi"] == {"so": 1, "tong": 2, "tu": 0, "den": 4, "het_khoa": False} and b["vi_tri"] == 0
            ids = [x["id"] for x in b["nut"]]
            assert ids == ["chao", "tu-moi", "n01", "n02", "n03", "n04", "n04~mo", "n01~kiem", "n04~kiem", "tong-ket"]
            assert [x["vai"] for x in b["nut"]][:3] == ["chao", "tu_moi", "moi"]
            assert b["ket"] == "Xong buổi 1/2! Buổi sau mình học tiếp nhé."
            cd = b["cach_day"]
            assert "KHUÔN BUỔI 1/2" in cd and "ĐÚNG THỨ TỰ" in cd and "ĐỌC LẠI" in cd and "ÔN LẠI" in cd
            assert "KHÔNG tự sang phần mới" in cd and "BUỔI SAU" in cd
            tt = r["content"][0]["text"]
            assert "buổi 1/2" in tt and "node_id=chao" in tt and "hết S8" in tt
            # buổi cuối: nói lời kết khoá
            await tool(c, tok, "save_progress", {"lesson": "EN-PHANG", "attempts": [
                {"node_id": f"n{i:02d}", "learner_said": CAU6[i - 1]} for i in range(1, 5)]})
            b = (await tool(c, tok, "start_lesson", {"lesson": "EN-PHANG"}))["structuredContent"]
            assert b["buoi"] == {"so": 2, "tong": 2, "tu": 4, "den": 6, "het_khoa": True} and b["ket"] == "Hết."
            assert [x["id"] for x in b["nut"]][:3] == ["chao", "n04~goi_nho", "tu-moi"]
            assert "buổi CUỐI" in b["cach_day"]
            # khoá soạn sẵn theo khuôn: một buổi trọn vẹn, giữ nguyên nút
            b = (await tool(c, tok, "start_lesson", {"lesson": "EN-SAN"}))["structuredContent"]
            assert [x["id"] for x in b["nut"]] == [f"n{i:02d}" for i in range(1, 7)]
            assert b["buoi"] == {"so": 1, "tong": 1, "tu": 0, "den": 6, "het_khoa": True}
    chay(f())


def test_check_answer_id_buoi_con_tro_chi_theo_nut_moi_va_save_quy_goc(ung_dung):
    _them_khoa()

    async def f():
        async with khach(ung_dung) as c:
            ma = ma_cua("Bé An")
            tok = (await lay_token(c, ma))[0]["access_token"]
            hv = hv_cua(ma)
            await tool(c, tok, "start_lesson", {"lesson": "EN-PHANG"})
            ban = kho.doc_sp("EN-PHANG")["ban"]

            async def ca(nid, noi):
                r = await tool(c, tok, "check_answer", {"lesson": "EN-PHANG", "node_id": nid, "learner_said": noi})
                assert not r["isError"], r
                return r["structuredContent"]
            # nút tổng hợp chấm được, con trỏ không nhích
            assert (await ca("chao", "I'm ready!"))["ket_qua"] == "dung"
            assert (await ca("chao", "I am ready"))["ket_qua"] == "dung"        # chap_nhan
            assert (await ca("chao", "banana"))["ket_qua"] == "sai"
            k = await ca("tu-moi", "Hello")
            assert k["ket_qua"] == "dung" and k["node_id_ke"] == "n01" and k["nut_ke"]["giai_doan"] == "S5"
            assert kho.doc_con_tro(hv, "EN-PHANG", ban) == 0
            # câu mới nhích đúng 1; bản sao ôn (n01~kiem) KHÔNG nhích, vẫn chấm như n01
            assert (await ca("n01", "Hello"))["luu_ngay"] is False
            assert kho.doc_con_tro(hv, "EN-PHANG", ban) == 1
            assert (await ca("n01~kiem", "Hello"))["ket_qua"] == "dung"
            assert kho.doc_con_tro(hv, "EN-PHANG", ban) == 1
            assert (await ca("n04~mo", "banana"))["ket_qua"] == "sai"            # sai có gợi ý, chạy với mọi nút
            sai = await ca("n04~kiem", "I was fine")
            assert sai["goi_y"] and sai["moi_noi_lai"] and sai["node_id_ke"] == "n04~kiem"
            assert (await ca("n01~kiem", "Hello"))["khen"]
            # save: id buổi quy về gốc; tổng hợp bị bỏ; bản sao ôn không làm nhích tiến độ
            s = (await tool(c, tok, "save_progress", {"lesson": "EN-PHANG", "attempts": [
                {"node_id": "chao", "learner_said": "I'm ready!"}, {"node_id": "tu-moi", "learner_said": "Hello"},
                {"node_id": "n04~kiem", "learner_said": "I am fine"}]}))["structuredContent"]
            assert s["so_luot_moi"] == 1 and s["vi_tri_tiep"] == 0 and not s["xong"]
            td = kho.doc_td(hv, "EN-PHANG")
            assert [(l["nut"], l["nhan"]) for l in td["luot"]] == [("n04", "dung")] and td["nut_i"] == 0
            assert set(td["nang_luc"]) == {"n04"} and all(x["nut"] == "n04" for x in td["on_tap"])   # Leitner theo id gốc
            s = (await tool(c, tok, "save_progress", {"lesson": "EN-PHANG", "attempts": [
                {"node_id": "n01", "learner_said": "Hello"}, {"node_id": "n02", "learner_said": "Good morning"},
                {"node_id": "n03~on", "learner_said": "Thank you"}]}))["structuredContent"]
            assert s["vi_tri_tiep"] == 2 and s["so_luot_moi"] == 3               # n03~on ghi lượt nhưng không nhích
            # xong khoá chỉ khi tới cuối giáo trình gốc: hết buổi 1 chưa phải xong
            s = (await tool(c, tok, "save_progress", {"lesson": "EN-PHANG", "attempts": [
                {"node_id": f"n{i:02d}", "learner_said": CAU6[i - 1]} for i in (3, 4)]}))["structuredContent"]
            assert s["vi_tri_tiep"] == 4 and s["xong"] is False
            s = (await tool(c, tok, "save_progress", {"lesson": "EN-PHANG", "attempts": [
                {"node_id": f"n{i:02d}", "learner_said": CAU6[i - 1]} for i in (5, 6)]}))["structuredContent"]
            assert s["xong"] is True
    chay(f())


def test_check_answer_het_buoi_va_luu_ngay_cuoi_buoi(ung_dung):
    _them_khoa()

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Bé An")))[0]["access_token"]
            await tool(c, tok, "start_lesson", {"lesson": "EN-PHANG"})

            async def ca(nid, noi):
                return await tool(c, tok, "check_answer", {"lesson": "EN-PHANG", "node_id": nid, "learner_said": noi})
            kq = [(await ca(f"n0{i}", CAU6[i - 1]))["structuredContent"]["luu_ngay"] for i in (1, 2, 3, 4)]
            assert kq == [False, False, True, True]                # 3 câu mới chưa lưu; rồi câu mới CUỐI của buổi
            r = await ca("n04", "I am fine")
            assert "S7/S8" in r["content"][0]["text"] and r["structuredContent"]["node_id_ke"] == "n04~mo"
            assert r["structuredContent"]["het_bai"] is False
            for nid, noi in [("n04~mo", "I am fine"), ("n01~kiem", "Hello"), ("n04~kiem", "I am fine")]:
                assert (await ca(nid, noi))["structuredContent"]["luu_ngay"] is False
            r = await ca("tong-ket", "See you next time!")
            k = r["structuredContent"]
            assert k["het_bai"] and k["luu_ngay"] and not k["het_khoa"] and k["nut_ke"] is None and k["node_id_ke"] == ""
            assert "HẾT BUỔI 1/2" in r["content"][0]["text"] and "buổi 2/2" in r["content"][0]["text"]
            # save sớm (ngay câu mới cuối) rồi mới làm S7/S8: tong-ket vẫn là hết buổi 1, KHÔNG hết khoá
            await tool(c, tok, "save_progress", {"lesson": "EN-PHANG", "attempts": [
                {"node_id": f"n0{i}", "learner_said": CAU6[i - 1]} for i in (1, 2, 3, 4)]})
            k = (await ca("tong-ket", "See you next time!"))["structuredContent"]
            assert k["het_bai"] and not k["het_khoa"]
            k = (await ca("n01~kiem", "Hello"))["structuredContent"]
            assert k["node_id_ke"] == "n04~kiem"
            # buổi 2 (cuối): hết S8 là hết khoá
            b = (await tool(c, tok, "start_lesson", {"lesson": "EN-PHANG"}))["structuredContent"]
            assert b["buoi"]["so"] == 2
            for nid, i in (("n05", 4), ("n06", 5)):
                assert (await ca(nid, CAU6[i]))["structuredContent"]["ket_qua"] == "dung"
            k = (await ca("tong-ket", "See you next time!"))["structuredContent"]
            assert k["het_bai"] and k["het_khoa"]
    chay(f())


def test_khoa_theo_khuon_san_luu_ngay_o_cuoi(ung_dung):
    _them_khoa()

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Bé An")))[0]["access_token"]
            await tool(c, tok, "start_lesson", {"lesson": "EN-SAN"})
            ds = ["Hello", "Good morning", "Thank you", "I am fine", "See you", "Goodbye"]
            r = [await tool(c, tok, "check_answer", {"lesson": "EN-SAN", "node_id": f"n0{i + 1}", "learner_said": ds[i]})
                 for i in range(6)]
            sc = [x["structuredContent"] for x in r]
            assert [x["luu_ngay"] for x in sc] == [False, False, True, True, True, True]
            assert sc[-1]["het_bai"] and sc[-1]["het_khoa"] and sc[-1]["node_id_ke"] == ""
    chay(f())


# ---------------------------------------------------------------- chữ hướng dẫn: chọn khoá + không bịa

def test_huong_dan_goi_y_va_skill_noi_ve_chon_khoa():
    import goi_y
    import mcp_hoc
    import mcp_soan
    for t in (mcp_hoc.HUONG_DAN, mcp_soan.HUONG_DAN):
        assert "list_lessons" in t and "ĐỦ tên" in t
        assert "bịa" in t and "bớt" in t
    assert "start_lesson(lesson=<tên hoặc mã>)" in mcp_soan.HUONG_DAN
    # học viên nói tên khoá → open_course đưa lựa chọn trước (Khang 17/10 TC05), không vào thẳng bài
    assert "mục ĐIỀU HƯỚNG (open_course)" in mcp_hoc.HUONG_DAN
    assert "S1..S8" in mcp_soan.HUONG_DAN and "hết S8" in mcp_hoc.HUONG_DAN
    assert "ĐỦ tên" in goi_y.CHON_KHOA and "open_course(lesson=<tên hoặc mã>)" in goi_y.CHON_KHOA
    for ten in ("hoc-theo-khoa", "soan-khoa"):
        sk = (RE / "chatgpt" / "plugin" / "skills" / ten / "SKILL.md").read_text(encoding="utf-8")
        assert "list_lessons" in sk and "ĐỦ" in sk and "không" in sk and "start_lesson" in sk and "tên" in sk
    hoc = (RE / "chatgpt" / "plugin" / "skills" / "hoc-theo-khoa" / "SKILL.md").read_text(encoding="utf-8")
    assert "S4" in hoc and "S7" in hoc and "S8" in hoc and "BUỔI" in hoc and "KHÔNG tự sang phần" in hoc
