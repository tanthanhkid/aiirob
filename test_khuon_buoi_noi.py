"""Chỗ nối web <-> chat (MCP) của khuôn buổi: CÙNG tiến độ (`nut_i`, Leitner, con trỏ #85), CÙNG số buổi.

Học buổi 1 ở web rồi mở trong chat → chat mở buổi 2 (và ngược lại); `save_progress` của chat ghi `nut_i` giữa lúc
web có `buoi_dang` thì web `tiep` không được tiếp buổi đã cũ. KHÔNG gọi mạng."""
import kho
from test_chatgpt import chay, khach, lay_token, tool
from test_engine import GT8
from test_khuon_buoi_ws import (MA_SP, _bai, _den_loai, _hoc, _ket_noi, _mo, _noi,  # noqa: F401  (fixture autouse)
                                khong_nghe_that)
from test_kien_thuc import ung_dung_kt  # noqa: F401  (fixture)
from test_engine import khong_ra_mang  # noqa: F401  (fixture autouse)


def _mcp(ung_dung, ma, viec):
    """Chạy `viec(c, tok)` qua /mcp bằng đúng học viên `ma`."""
    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            return await viec(c, tok)
    return chay(f())


async def _ds_mcp(c, tok):
    r = await tool(c, tok, "list_lessons")
    return next(d for d in r["structuredContent"]["bai"] if d["ma"] == MA_SP)


def _cau(i):
    return GT8["nut"][i]["muc_tieu"]


def test_web_hoc_buoi_1_roi_chat_mo_dung_buoi_2_va_cung_so_buoi(ung_dung_kt):
    tc, ma, hv = _ket_noi(ung_dung_kt)
    with tc:
        with tc.websocket_connect("/ws") as ws:
            w0 = _bai(ws, ma)
            _mo(ws, ma)
            bot = _den_loai(ws, "bot")
            w_mo = _bai(ws, ma)                       # đã mở phiên, chưa nói lượt nào
            _hoc(ws, bot, 9)                          # hết buổi 1: chao, tu-moi, n01-n04, S6, S7, S7, S8 (+ kết)
            ws.send_json({"type": "chu", "text": "x"})
        w1 = None
        with tc.websocket_connect("/ws") as ws:
            w1 = _bai(ws, ma)
        td = kho.doc_td(hv, MA_SP)
        assert td["nut_i"] == 4 and "buoi_dang" not in td

        async def viec(c, tok):
            d = await _ds_mcp(c, tok)
            b = (await tool(c, tok, "start_lesson", {"lesson": MA_SP}))["structuredContent"]
            return d, b
        m1, b = _mcp(ung_dung_kt, ma, viec)
        assert (w1["so_buoi"], w1["buoi_hien_tai"]) == (m1["so_buoi"], m1["buoi_hien_tai"]) == (2, 2)
        assert b["buoi"]["so"] == 2 and b["vi_tri"] == 0
        assert [x["giai_doan"] for x in b["nut"]][:2] == ["S1", "S2"], "buổi 2 có gợi nhớ câu cuối buổi 1"
        assert b["buoi"]["tu"] == 4 and b["nut"][0]["id"] == "chao"
        assert (w0["so_buoi"], w0["buoi_hien_tai"]) == (2, 0)
        # mở phiên mà chưa nói lượt nào: web và chat cùng nói «chưa học» (0)
        assert w_mo["buoi_hien_tai"] == 0


def test_chat_hoc_buoi_1_roi_web_mo_dung_buoi_2(ung_dung_kt):
    tc, ma, hv = _ket_noi(ung_dung_kt)

    async def viec(c, tok):
        await tool(c, tok, "start_lesson", {"lesson": MA_SP})
        s = await tool(c, tok, "save_progress", {"lesson": MA_SP, "attempts": [
            {"node_id": "chao", "learner_said": "I'm ready!"}, {"node_id": "tu-moi", "learner_said": "x"},
            *[{"node_id": f"n0{i}", "learner_said": _cau(i - 1)} for i in range(1, 5)],
            {"node_id": "n01~kiem", "learner_said": _cau(0)}, {"node_id": "tong-ket", "learner_said": "See you next time!"}]})
        return s["structuredContent"], await _ds_mcp(c, tok)
    s, m = _mcp(ung_dung_kt, ma, viec)
    assert s["vi_tri_tiep"] == 4 and not s["xong"] and (m["so_buoi"], m["buoi_hien_tai"]) == (2, 2)
    td = kho.doc_td(hv, MA_SP)
    assert {x["nut"] for x in td["on_tap"]} == {"n01", "n02", "n03", "n04"}, "id buổi/nút tổng hợp không lọt vào Leitner"
    assert not any(x["nut"] in ("chao", "tu-moi", "tong-ket") or "~" in x["nut"] for x in td["luot"])
    with tc:
        with tc.websocket_connect("/ws") as ws:
            assert _bai(ws, ma)["buoi_hien_tai"] == 2
            _mo(ws, ma)
            bot = _den_loai(ws, "bot")
            assert (bot["giai_doan"], bot["buoi"]) == ("S1", {"so": 2, "tong": 2})


def test_chat_ghi_nut_i_giua_luc_web_co_buoi_dang_thi_web_tiep_dung_buoi_moi(ung_dung_kt):
    tc, ma, hv = _ket_noi(ung_dung_kt)
    with tc:
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma)
            _hoc(ws, _den_loai(ws, "bot"), 3)             # chao, tu-moi, n01 → web đang giữa buổi 1
        assert kho.doc_buoi(hv, MA_SP)["i"] == 3

        async def viec(c, tok):
            return await tool(c, tok, "save_progress", {"lesson": MA_SP, "attempts": [
                {"node_id": f"n0{i}", "learner_said": _cau(i - 1)} for i in range(1, 5)]})
        _mcp(ung_dung_kt, ma, viec)                       # chat học nốt buổi 1 → nut_i = 4
        assert kho.doc_td(hv, MA_SP)["nut_i"] == 4
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma, tiep=True)
            bot = _den_loai(ws, "bot")
        assert (bot["giai_doan"], bot["buoi"]) == ("S1", {"so": 2, "tong": 2}), "không tiếp buổi 1 đã cũ"
        assert kho.doc_td(hv, MA_SP)["nut_i"] == 4, "web không kéo tiến độ lùi"


def test_chat_ghi_nut_i_trong_buoi_web_tiep_khong_lui_tien_do(ung_dung_kt):
    tc, ma, hv = _ket_noi(ung_dung_kt)
    with tc:
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma)
            _hoc(ws, _den_loai(ws, "bot"), 3)             # web: da_qua = [0]
        td = kho.doc_td(hv, MA_SP)
        assert td["nut_i"] == 1

        async def viec(c, tok):
            return await tool(c, tok, "save_progress", {"lesson": MA_SP, "attempts": [
                {"node_id": f"n0{i}", "learner_said": _cau(i - 1)} for i in range(1, 4)]})
        _mcp(ung_dung_kt, ma, viec)                       # chat đẩy tới câu 3 (nut_i = 3), vẫn buổi 1
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma, tiep=True)
            bot = _den_loai(ws, "bot")
            assert bot["buoi"]["so"] == 1 and bot["giai_doan"] == "S1", "tiến độ đã đổi ngoài web: dựng lại buổi"


def test_khoa_soan_san_giai_doan_chay_dung_o_ca_web_va_chat(ung_dung_kt):
    """Khoá soạn sẵn theo khuôn (khai `giai_doan`) = MỘT buổi trọn vẹn: S3 luôn chạy dù hàng ôn rỗng; hết là hết khoá."""
    gd = ["S1", "S3", "S4", "S5", "S5", "S7", "S8"]
    gt = {"ten": "Khuôn sẵn", "ket": "Xong khoá.", "nut": [
        {"id": f"s{i}", "giai_doan": g, "tinh_huong": "tình huống", "bot": f"Nói: Câu {i}.", "muc_tieu": f"Câu {i}."}
        for i, g in enumerate(gd)]}
    tc, ma, hv = _ket_noi(ung_dung_kt)
    kho.ghi_sp({"ma": "FL-SAN", "ten": "Khoá soạn sẵn", "master_prompt": "", "so_nut": len(gd),
                "trang_thai": kho.XUAT_BAN, "giaotrinh": gt})
    with tc:
        with tc.websocket_connect("/ws") as ws:
            ws.send_json({"type": "bat_dau", "san_pham": "FL-SAN", "ma_moi": ma})
            bot = _den_loai(ws, "bot")
            thu, ket = [bot["giai_doan"]], None
            assert bot["buoi"] == {"so": 1, "tong": 1}
            while ket is None:
                ws.send_json({"type": "chu", "text": bot["muc_tieu"]})
                while True:
                    m = _den_loai_nhieu(ws)
                    if m["type"] == "ket_thuc":
                        ket = m
                        break
                    if m["type"] == "bot" and m["muc_tieu"]:     # lời kết cuối khoá không có mục tiêu
                        bot = m
                        thu.append(m["giai_doan"])
                        break
            assert thu == gd, "S3 chạy dù chưa có câu đến hạn ôn"
            assert ket["buoi"] == {"so": 1, "tong": 1, "het_khoa": True}
        td = kho.doc_td(hv, "FL-SAN")
        assert td["xong"] is True and td["nut_i"] == len(gd) and "buoi_dang" not in td
        assert not td["on_tap"] or all(x["nut"].startswith("s") for x in td["on_tap"])

    async def viec(c, tok):
        d = next(x for x in (await tool(c, tok, "list_lessons"))["structuredContent"]["bai"] if x["ma"] == "FL-SAN")
        b = (await tool(c, tok, "start_lesson", {"lesson": "FL-SAN"}))["structuredContent"]
        return d, b
    d, b = _mcp(ung_dung_kt, ma, viec)
    assert (d["so_buoi"], d["buoi_hien_tai"]) == (1, 1)
    assert [x["giai_doan"] for x in b["nut"]] == gd and b["buoi"]["het_khoa"] is True


def _den_loai_nhieu(ws):
    from test_xep_loai_ws import nhan
    while True:
        m = nhan(ws)
        if m["type"] in ("bot", "ket_thuc"):
            return m


def test_widget_tien_do_khong_dem_luot_nut_tong_hop(ung_dung_kt):
    """Web lưu lượt `chao`/`tu-moi`/`tong-ket` (để nạp lại buổi) nhưng đó không phải câu học: widget không đếm."""
    tc, ma, hv = _ket_noi(ung_dung_kt)
    with tc:
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma)
            _hoc(ws, _den_loai(ws, "bot"), 6)             # chao, tu-moi, n01..n04
    td = kho.doc_td(hv, MA_SP)
    assert {l["nut"] for l in td["luot"]} >= {"chao", "tu-moi"}

    import mcp_hoc
    t = mcp_hoc.tien_do_cua(hv)
    k = next(x for x in t.khoa if x.ma == MA_SP)
    assert k.so_luot == 4 and k.so_dung == 4
    assert sum(b.so_cau for b in t.lich_su) == 4


def test_buoi_on_tap_khong_dung_khuon_buoi_va_khong_dung_tien_do(ung_dung_kt):
    tc, ma, hv = _ket_noi(ung_dung_kt)
    with tc:
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma)
            _hoc(ws, _den_loai(ws, "bot"), 4)             # chao, tu-moi, n01, n02
        td = kho.doc_td(hv, MA_SP)
        td["on_tap"] = [{"nut": "n01", "hop": 1, "den_ngay": "2020-01-01"}]
        kho._ghi_json(kho._p_td(hv, MA_SP), td)
        truoc = kho.doc_td(hv, MA_SP)
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma, on=True)
            m = _den_loai(ws, "on_tap")
            assert m["so_nut"] == 1
            bot = _den_loai(ws, "bot")
            assert bot["nut"] == "n01" and "giai_doan" not in bot and "buoi" not in bot
            _noi(ws, bot["muc_tieu"])
        sau = kho.doc_td(hv, MA_SP)
        assert sau["nut_i"] == truoc["nut_i"] and sau["buoi_dang"] == truoc["buoi_dang"], "ôn không đụng buổi đang dở"


def test_xung_ho_cua_san_pham_den_trang_hoc_qua_ds_hoc_va_tin_mo_buoi(ung_dung_kt):
    """Trang học đổi «cô/con» cố định sang xưng hô của sản phẩm: server gửi `xung_ho` ở ds_hoc và tin bot mở buổi."""
    tc, ma, hv = _ket_noi(ung_dung_kt)
    sp = kho.doc_sp(MA_SP)
    sp["xung_ho"] = {"bot": "Mình", "hoc_vien": "bạn"}
    kho.ghi_sp(sp)
    kho.ghi_sp({"ma": "FL-BE", "ten": "Bài cho bé", "master_prompt": "", "so_nut": 8, "xung_ho": {"bot": "cô", "hoc_vien": "con"},
                "trang_thai": kho.XUAT_BAN, "giaotrinh": GT8})
    with tc:
        with tc.websocket_connect("/ws") as ws:
            ws.send_json({"type": "ds_hoc", "ma_moi": ma})
            ds = {d["ma"]: d for d in _den_loai(ws, "ds_hoc")["ds"]}
            assert ds[MA_SP]["xung_ho"] == {"bot": "mình", "hoc_vien": "bạn"}, "đã chuẩn hoá (chữ thường)"
            assert ds["FL-BE"]["xung_ho"] == {"bot": "cô", "hoc_vien": "con"}
            _mo(ws, ma)
            assert _den_loai(ws, "bot")["xung_ho"] == {"bot": "mình", "hoc_vien": "bạn"}
