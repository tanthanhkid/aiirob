"""Gói giáo trình ăn liền + điều hướng + tên từ tài khoản (góp ý Khang 10/10)."""
import pathlib

import pytest

import goi_prompt
import kho
from test_chatgpt import chay, khach, lay_token, ma_cua, tool, ung_dung  # noqa: F401  (fixture)

KERNEL = "[KERNEL] You are Lena. " + "Teach well. " * 40


def _ngay(so, ten):
    return (f"Ngày {so} · A1 · {ten}\n{KERNEL}\n[TODAY] Topic {ten}\n"
            "[LAST SESSION CARD] (paste yesterday's card): …\nStart now IN ENGLISH.")


MAU = "\n".join([
    "DEUTSCH TEST", "Phần 1 · Cách dùng", "Mỗi ngày copy ô xám.",
    "Phần 2 · Master Prompt",
    "=== MASTER PROMPT — TEST ===", "YOUR ROLE: Lena Weber.", "Day 7 is the week check.", "=== END OF MASTER PROMPT ===",
    "Phần 3 · Lộ trình", "Ngày 1–7: tuần 1", "Ngày 7: ADVANCE",
    "Phần 5 · Prompt từng ngày",
    "★ A1 · Review Day (dùng khi Level Check ra REVIEW)", KERNEL, "[TODAY] A1 REVIEW DAY number …",
    "Tuần 1 · A1 · Begrüßen",
    "Ngày 1–3   Role-play (Ngày 3)",
    _ngay(1, "Hallo"), _ngay(2, "Woher"), _ngay(3, "Role-play"),
])


def test_tach_giu_nguyen_van():
    g = goi_prompt.tach(MAU)
    assert g["master"].startswith("=== MASTER PROMPT") and g["master"].endswith("=== END OF MASTER PROMPT ===")
    assert [d["so"] for d in g["ngay"]] == [1, 2, 3]                 # «Ngày 1–7», «Ngày 7: ADVANCE» không phải ô prompt
    assert g["ngay"][0]["ten"] == "Ngày 1 · A1 · Hallo"
    assert g["ngay"][0]["text"] == _ngay(1, "Hallo").split("\n", 1)[1]   # nguyên văn
    assert len(g["phu"]) == 1 and g["phu"][0]["ten"].startswith("A1 · Review Day")
    assert "[TODAY] A1 REVIEW DAY" in g["phu"][0]["text"]            # dòng [TODAY] … REVIEW DAY không tách thành ô mới
    assert not g["canh_bao"]


def test_tach_bao_thieu_ngay():
    g = goi_prompt.tach(MAU.replace(_ngay(2, "Woher"), ""))
    assert [d["so"] for d in g["ngay"]] == [1, 3] and any("Thiếu 1 ngày: 2" in c for c in g["canh_bao"])


def test_file_deutsch_that():
    p = pathlib.Path.home() / "OFFLINE_FILES/AiiLab/aiirob-gop-y-khang/Deutsch_Sprechen_350_Tage_A1-C1_v2.3.docx"
    if not p.exists():
        pytest.skip("không có file mẫu Deutsch trên máy này")
    g = goi_prompt.tach(goi_prompt.chu_tu_file(p.name, p.read_bytes()))
    assert len(g["ngay"]) == 350 and [d["so"] for d in g["ngay"]] == list(range(1, 351))
    assert len(g["phu"]) == 5 and not g["canh_bao"]
    assert all(d["text"].startswith("[KERNEL]") and d["text"].rstrip().endswith("Time is not a reason to stop.") for d in g["ngay"])


def test_hoc_goi_qua_mcp(ung_dung):
    goi_prompt.luu("DE-TEST", "German A1 · Deutsch Sprechen (thử)", goi_prompt.tach(MAU), tu_khoa=["German", "tiếng Đức"])

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Trần Minh Khang")))[0]["access_token"]
            # điều hướng: «hôm nay học German» → đúng khoá; chưa học thì chỉ mời bắt đầu
            r = await tool(c, tok, "open_course", {"lesson": "hôm nay học German"})
            o = r["structuredContent"]
            assert not r.get("isError") and o["san_pham"]["ma"] == "DE-TEST" and o["hoc_vien"] == "Trần Minh Khang"
            assert [x["ma"] for x in o["lua_chon"]] == ["hoc_tiep"] and not o["da_hoc"]
            # mở ngày 1: master + prompt ngày nguyên văn, tên từ tài khoản
            r = await tool(c, tok, "start_lesson", {"lesson": "tiếng Đức"})
            b = r["structuredContent"]
            assert b["kieu"] == "goi_prompt" and b["hoc_vien"] == "Trần Minh Khang" and "không hỏi tên" in r["content"][0]["text"]
            assert b["master_prompt"].startswith("=== MASTER PROMPT") and b["goi"]["ngay"] == 1
            assert b["goi"]["prompt_ngay"] == goi_prompt.tach(MAU)["ngay"][0]["text"] and b["goi"]["the_truoc"] == []
            assert "ĐÚC KẾT" in b["cach_day"] and b["dut_ket"] == "Hôm nay bạn đã học được gì?"
            # tool chấm câu không chạy trên gói
            r = await tool(c, tok, "check_answer", {"lesson": "DE-TEST", "node_id": "ngay-1", "learner_said": "Hallo"})
            assert r["isError"] and "finish_day" in r["content"][0]["text"]
            # dừng sớm: REPEAT → vẫn ngày 1
            r = await tool(c, tok, "finish_day", {"lesson": "DE-TEST", "day": 1, "passed": False,
                                                  "decision": "DAY DECISION: REPEAT (Day 1)", "card": "DAY DECISION: REPEAT (Day 1)\nFehler: x"})
            assert r["structuredContent"]["ngay_dang_hoc"] == 1
            # qua ngày 1 → ngày 2; gửi lại cùng thẻ không đẩy thêm
            the1 = "DAY DECISION: PASSED (Day 1)\nSätze des Tages: Hallo!\nFehler: ich bin → ich heiße"
            arg = {"lesson": "DE-TEST", "day": 1, "passed": True, "decision": "DAY DECISION: PASSED (Day 1)", "card": the1,
                   "reflection": "Em biết chào và giới thiệu tên"}
            k = (await tool(c, tok, "finish_day", arg))["structuredContent"]
            assert k["ngay_dang_hoc"] == 2 and not k["trung_lap"]
            k = (await tool(c, tok, "finish_day", arg))["structuredContent"]
            assert k["ngay_dang_hoc"] == 2 and k["trung_lap"]
            td = kho.doc_td(next(d["id"] for d in kho.ds_hv() if d["ten"] == "Trần Minh Khang" and d.get("chu")), "DE-TEST")
            assert td["goi"]["the"][-1]["dut_ket"] == "Em biết chào và giới thiệu tên"
            # mở lại: ngày 2 + thẻ hôm trước để điền ô [LAST SESSION CARD]
            b = (await tool(c, tok, "start_lesson", {"lesson": "DE-TEST"}))["structuredContent"]
            assert b["goi"]["ngay"] == 2 and b["goi"]["the_truoc"][-1]["the"] == the1
            # «mình đang ở đâu?» → 3 lựa chọn
            o = (await tool(c, tok, "open_course", {}))["structuredContent"]
            assert [x["nhan"] for x in o["lua_chon"]] == ["Ôn lại", "Học lại từ đầu", "Học tiếp"] and "ngày 2/3" in o["dang_o"]
            # ôn lại: mở ngày 1, nộp không đổi chỗ
            b = (await tool(c, tok, "start_lesson", {"lesson": "DE-TEST", "mode": "on_lai"}))["structuredContent"]
            assert b["goi"]["ngay"] == 1 and b["goi"]["on_lai"]
            k = (await tool(c, tok, "finish_day", {**arg, "card": the1 + "\n(ôn)"}))["structuredContent"]
            assert k["on_lai"] and k["ngay_dang_hoc"] == 2
            # chưa mở tới ngày 3
            assert (await tool(c, tok, "start_lesson", {"lesson": "DE-TEST", "day": 3}))["isError"]
            # ôn tập phụ (Review Day)
            b = (await tool(c, tok, "start_lesson", {"lesson": "DE-TEST", "extra": 1}))["structuredContent"]
            assert "REVIEW DAY" in b["goi"]["prompt_ngay"] and b["goi"]["on_lai"]
            # học lại từ đầu: về ngày 1, thẻ cũ vẫn giữ
            b = (await tool(c, tok, "start_lesson", {"lesson": "DE-TEST", "mode": "tu_dau"}))["structuredContent"]
            assert b["goi"]["ngay"] == 1 and b["goi"]["xa_nhat"] == 2 and len(b["goi"]["the_truoc"]) == 3
            # trang tiến độ và danh sách khoá vẫn chạy với gói
            assert not (await tool(c, tok, "show_progress"))["isError"]
            assert "German A1" in (await tool(c, tok, "list_lessons"))["content"][0]["text"]
    chay(f())


def test_on_tap_phu_khong_day_ngay(ung_dung):
    """#157: start_lesson(extra) trả goi.ngay = ngày đang học ⇒ finish_day(day=goi.ngay, passed) của buổi Review Day từng đẩy sang
    ngày kế. Nay: gửi extra thì không đẩy; AI cũ KHÔNG gửi extra (schema trước) cũng không đẩy nhờ dấu start_lesson để lại; buổi
    thường mở sau đó (dấu bị bỏ) vẫn đẩy như cũ."""
    goi_prompt.luu("DE-PHU", "German A1 (ôn tập phụ)", goi_prompt.tach(MAU))

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Phạm Thu")))[0]["access_token"]

            async def nop(day, the, **them):
                return (await tool(c, tok, "finish_day", {"lesson": "DE-PHU", "day": day, "passed": True,
                                                          "decision": "PASSED", "card": the, **them}))["structuredContent"]

            await tool(c, tok, "start_lesson", {"lesson": "DE-PHU"})
            assert (await nop(1, "Day 1 PASSED"))["ngay_dang_hoc"] == 2
            # schema mới: start_lesson(extra) báo goi.extra, finish_day(extra) không đẩy ngày
            r = await tool(c, tok, "start_lesson", {"lesson": "DE-PHU", "extra": 1})
            b = r["structuredContent"]["goi"]
            assert b["ngay"] == 2 and b["extra"] == 1 and "extra=1" in r["content"][0]["text"]
            k = await nop(b["ngay"], "REVIEW DAY A1: PASSED", extra=1)
            assert k["ngay_dang_hoc"] == 2 and k["on_lai"] and not k["xong_khoa"]
            # dạng cũ: không gửi extra — dấu của start_lesson(extra) vẫn chặn đẩy ngày, và chỉ dùng một lần
            await tool(c, tok, "start_lesson", {"lesson": "DE-PHU", "extra": 1})
            k = await nop(2, "REVIEW DAY A1: PASSED (lần 2)")
            assert k["ngay_dang_hoc"] == 2 and k["on_lai"]
            # mở Review Day rồi đổi ý học ngày thường: dấu bị bỏ, qua ngày 2 → ngày 3
            await tool(c, tok, "start_lesson", {"lesson": "DE-PHU", "extra": 1})
            b = (await tool(c, tok, "start_lesson", {"lesson": "DE-PHU"}))["structuredContent"]["goi"]
            assert b["ngay"] == 2 and b["extra"] is None
            k = await nop(2, "Day 2 PASSED")
            assert k["ngay_dang_hoc"] == 3 and not k["on_lai"]
            # thẻ ôn tập phụ không phải «ngày đã qua»: Ôn lại mở ngày 2 (qua thật gần nhất)
            b = (await tool(c, tok, "start_lesson", {"lesson": "DE-PHU", "mode": "on_lai"}))["structuredContent"]["goi"]
            assert b["ngay"] == 2 and b["on_lai"]
            # extra không có trong gói ⇒ lỗi thường
            assert (await tool(c, tok, "finish_day", {"lesson": "DE-PHU", "day": 3, "passed": True, "card": "x", "extra": 9}))["isError"]
    chay(f())


def test_dau_phu_het_han_va_hoc_trong_app(tmp_path, monkeypatch):
    """Dấu «đang ôn tập phụ» chỉ khớp đúng ngày nó mở, hết hạn sau 12 giờ; extra=0 (học trong app) bỏ qua dấu và không xoá nó."""
    sp = {"ma": "DE-X", "ngay": [{"so": 1}, {"so": 2}, {"so": 3}]}
    monkeypatch.setattr(goi_prompt, "ds_so_ngay", lambda _sp: [1, 2, 3])
    td = {"goi": {"ngay": 2, "xa_nhat": 2, "the": []}}
    assert goi_prompt.dat_phu(td, sp, 1) and goi_prompt.phu_dang(td["goi"], 2) == 1
    assert goi_prompt.phu_dang(td["goi"], 1) is None                        # mở lúc ngày 2, nộp ngày 1 ⇒ không phải buổi phụ
    td["goi"]["phu_dang"]["t"] -= goi_prompt.PHU_HAN_S + 1
    assert goi_prompt.phu_dang(td["goi"], 2) is None                        # quá 12 giờ
    assert goi_prompt.dat_phu(td, sp, None) and "phu_dang" not in td["goi"]   # buổi thường bỏ dấu
    assert not goi_prompt.dat_phu(td, sp, None)                             # không dấu ⇒ không ghi gì

    luu = {}
    monkeypatch.setattr(kho, "doc_td", lambda hv, ma: luu.get("td") or {"goi": {"ngay": 2, "xa_nhat": 2, "the": [],
                                                                              "phu_dang": {"extra": 1, "ngay": 2, "t": __import__("time").time()}}})
    monkeypatch.setattr(kho, "_ghi_json", lambda p, d: luu.__setitem__("td", d))
    monkeypatch.setattr(kho, "_p_td", lambda hv, ma: "p")
    td = goi_prompt.ghi_ket_qua("hv", sp, 2, True, "APP", "Học trong app", "", extra=0)
    assert td["goi"]["ngay"] == 3 and "phu_dang" in td["goi"]               # app: buổi thường, đẩy ngày, dấu MCP còn nguyên


def test_hoc_lai_tu_dau_bai_noi(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Lê An")))[0]["access_token"]
            await tool(c, tok, "start_lesson", {"lesson": "EN-T"})
            r = await tool(c, tok, "save_progress", {"lesson": "EN-T", "idempotency_key": "khoa-hl001",
                                                     "attempts": [{"node_id": "n01", "learner_said": "A table for two, please"}]})
            assert not r.get("isError"), r
            o = (await tool(c, tok, "open_course", {"lesson": "EN-T"}))["structuredContent"]
            assert [x["ma"] for x in o["lua_chon"]] == ["on_lai", "hoc_lai", "hoc_tiep"]
            assert o["lua_chon"][0]["goi"].startswith("start_review")
            r = await tool(c, tok, "start_lesson", {"lesson": "EN-T", "mode": "on_lai"})
            assert r["isError"] and "start_review" in r["content"][0]["text"]
            b = (await tool(c, tok, "start_lesson", {"lesson": "EN-T", "mode": "tu_dau"}))["structuredContent"]
            assert b["buoi"]["so"] == 1 and b["mo_buoi"].startswith("Chào Lê An!")
    chay(f())


def test_giao_vien_nap_goi_tren_web(ung_dung):
    from starlette.testclient import TestClient
    gv = kho.tao_gv("Cô Hoa")                                  # quyền mặc định: soạn + dịch, KHÔNG tự xuất bản
    with TestClient(ung_dung, base_url="https://testserver") as tc:
        assert tc.post("/giao-vien", data={"ma": gv["ma"]}, follow_redirects=False).status_code == 303
        assert "Nạp gói giáo trình" in tc.get("/giao-vien").text
        r = tc.post("/giao-vien/nap-goi", data={"ma": "de-web", "ten": "German web", "tu_khoa": "German, tiếng Đức"},
                    files={"tep": ("goi.txt", MAU.encode(), "text/plain")})
        assert r.status_code == 200 and "3 ngày" in r.text and "chờ quản trị viên duyệt" in r.text, r.text[-800:]
        sp = kho.doc_sp("DEWEB")
        assert sp["kieu"] == "goi_prompt" and sp["trang_thai"] == kho.CHO_DUYET and sp["tu_khoa"] == ["German", "tiếng Đức"]
        assert goi_prompt.doc_ngay("DEWEB", 2)["text"] == goi_prompt.tach(MAU)["ngay"][1]["text"]
        # file không có ngày nào: báo lỗi rõ, không 500
        r = tc.post("/giao-vien/nap-goi", data={"ma": "x1", "ten": "Rỗng"}, files={"tep": ("a.txt", b"abc", "text/plain")})
        assert r.status_code == 400 and "Không nạp được" in r.text
    kho.dat_quyen_gv(gv["ma"], ["soan", "xuat_ban"])
    with TestClient(ung_dung, base_url="https://testserver") as tc:
        tc.post("/giao-vien", data={"ma": gv["ma"]})
        r = tc.post("/giao-vien/nap-goi", data={"ma": "de-web", "ten": "German web 2"},
                    files={"tep": ("goi.txt", MAU.encode(), "text/plain")})
        assert "Đã xuất bản" in r.text and kho.doc_sp("DEWEB")["trang_thai"] == kho.XUAT_BAN


def test_giao_vien_hoc_thu_goi_qua_mcp(ung_dung):
    from test_soan_mcp import token_gv
    from test_soan_mcp import tool as tool_gv
    gv = kho.tao_gv("Cô Hoa", quyen=["soan", "xuat_ban"])
    goi_prompt.luu("DE-GV", "German GV", goi_prompt.tach(MAU), tac_gia={"tac_gia": gv["id"], "tac_gia_ten": gv["ten"]},
                   xuat_ban=False)

    async def f():
        async with khach(ung_dung) as c:
            t = (await token_gv(c, gv["ma"]))["access_token"]
            assert not (await tool_gv(c, t, "list_courses"))["isError"]
            assert not (await tool_gv(c, t, "get_course", course="DE-GV"))["isError"]
            r = await tool_gv(c, t, "save_course", course="DE-GV", script={"nut": []})
            assert r["isError"] and "GÓI GIÁO TRÌNH" in r["chu"]
            assert (await tool_gv(c, t, "review_course", course="DE-GV"))["isError"]
            assert not (await tool_gv(c, t, "start_preview", course="DE-GV"))["isError"]
            b = (await tool_gv(c, t, "start_lesson", lesson="DE-GV"))["structuredContent"]
            assert b["kieu"] == "goi_prompt" and b["goi"]["ngay"] == 1 and b["hoc_vien"]
            r = await tool_gv(c, t, "publish_course", course="DE-GV")
            assert not r["isError"] and kho.doc_sp("DE-GV")["trang_thai"] == kho.XUAT_BAN
    chay(f())
