"""Khuôn buổi 8 giai đoạn đi qua WebSocket `/ws` như trình duyệt (docs/khuon-buoi.md, nhóm B, điểm 5).

Mở bài phẳng → S1 rồi S4 → học hết buổi 1 → tiến độ `nut_i == 4`, `xong False`; mở lại → buổi 2 có S2 gợi nhớ;
`tiep`/`noi_lai` giữa buổi → tiếp ĐÚNG nút (không về S1); học hết buổi cuối → `xong True`. KHÔNG gọi mạng."""
import pytest

import kho
import nghe
from test_engine import GT8, NHAN_GIA, khong_ra_mang  # noqa: F401  (fixture autouse)
from test_kien_thuc import ung_dung_kt  # noqa: F401  (fixture)
from test_xep_loai_ws import nhan

MA_SP = "FL-8"


@pytest.fixture(autouse=True)
def khong_nghe_that(monkeypatch):
    """`NgheLive.mo` mở WebSocket tới Gemini Live (có khoá thật trên máy dev): chặn."""
    async def khong_lam_gi(self, *a, **kw):
        return None
    monkeypatch.setattr(nghe.NgheLive, "mo", khong_lam_gi)
    monkeypatch.setattr(nghe.NgheLive, "dong", khong_lam_gi)
    cu = NHAN_GIA[0]
    NHAN_GIA[0] = "dung"
    yield
    NHAN_GIA[0] = cu


def _ket_noi(ung_dung):
    from starlette.testclient import TestClient
    from test_chatgpt import ma_cua
    for d in kho.ds_san_pham():               # seed nạp cả khoá kiến thức (nút không có `bot`): ngoài phạm vi test này
        if d.get("kieu") == "kien_thuc":
            kho.xoa_sp(d["ma"])
    kho.ghi_sp({"ma": MA_SP, "ten": "Bài tám câu", "master_prompt": "", "so_nut": 8,
                "trang_thai": kho.XUAT_BAN, "giaotrinh": GT8})
    ma = ma_cua("Bé An")
    return TestClient(ung_dung), ma, kho.hv_tu_ma(ma)[0]


def _den_loai(ws, loai):
    while True:
        m = nhan(ws)
        if m["type"] == loai:
            return m


def _mo(ws, ma, **them):
    ws.send_json({"type": "bat_dau", "san_pham": MA_SP, "ma_moi": ma, **them})


def _noi(ws, noi):
    ws.send_json({"type": "chu", "text": noi})
    return _den_loai(ws, "bot")


def _hoc(ws, bot, so_luot):
    """Nói đúng câu mục tiêu `so_luot` lần → các tin bot theo thứ tự."""
    ra = []
    for _ in range(so_luot):
        bot = _noi(ws, bot["muc_tieu"])
        ra.append(bot)
    return ra


def _bai(ws, ma):
    ws.send_json({"type": "ds_hoc", "ma_moi": ma})
    d = _den_loai(ws, "ds_hoc")
    return next(x for x in d["ds"] if x["ma"] == MA_SP)


def test_bai_phang_hoc_qua_ws_theo_khuon_buoi(ung_dung_kt):
    tc, ma, hv = _ket_noi(ung_dung_kt)
    with tc:
        with tc.websocket_connect("/ws") as ws:
            b = _bai(ws, ma)
            assert (b["so_buoi"], b["buoi_hien_tai"]) == (2, 0), "chưa học → buoi_hien_tai = 0"

            # ---- buổi 1: S1 rồi S4 rồi 4 câu mới ---------------------------------------------------------
            _mo(ws, ma)
            bot = _den_loai(ws, "bot")
            assert (bot["giai_doan"], bot["buoi"]) == ("S1", {"so": 1, "tong": 2})
            assert bot["ten_giai_doan"] and bot["muc_tieu"] == "I'm ready!"
            td = kho.doc_td(hv, MA_SP)
            assert td["buoi_dang"]["i"] == 0 and td["buoi_dang"]["ban"] == td["ban"], "dựng và lưu lúc mở phiên"
            thu = [bot["giai_doan"]]
            for bot in _hoc(ws, bot, 6):                      # chao, tu-moi, n01, n02, n03, n04 → xong S5
                thu.append(bot["giai_doan"])
            assert thu == ["S1", "S4", "S5", "S5", "S5", "S5", "S6"]
            mid = kho.doc_td(hv, MA_SP)
            assert mid["nut_i"] == 4 and mid["xong"] is False and mid["buoi_dang"]["i"] == 6

            # ---- hết buổi 1 (S6, S7, S7, S8) ----------------------------------------------------------------
            for bot in _hoc(ws, bot, 3):
                thu.append(bot["giai_doan"])
            assert thu[-3:] == ["S7", "S7", "S8"]
            ws.send_json({"type": "chu", "text": bot["muc_tieu"]})
            ket = _den_loai(ws, "ket_thuc")
            assert ket["buoi"] == {"so": 1, "tong": 2, "het_khoa": False}
        td = kho.doc_td(hv, MA_SP)
        assert td["nut_i"] == 4 and td["xong"] is False and "buoi_dang" not in td
        assert {l["nut"] for l in td["luot"]} >= {"chao", "tu-moi", "n01", "n04"}
        assert not any("~" in l["nut"] for l in td["luot"]), "bản sao ôn ghi về id gốc"
        assert {x["nut"] for x in td["on_tap"]} == {"n01", "n02", "n03", "n04"}, "nút tổng hợp không vào Leitner"

        # ---- mở lại: buổi 2 có S2 gợi nhớ ---------------------------------------------------------------
        with tc.websocket_connect("/ws") as ws:
            assert _bai(ws, ma)["buoi_hien_tai"] == 2
            _mo(ws, ma)
            bot = _den_loai(ws, "bot")
            assert (bot["giai_doan"], bot["buoi"]) == ("S1", {"so": 2, "tong": 2})
            bot = _noi(ws, bot["muc_tieu"])
            assert bot["giai_doan"] == "S2" and "Câu số 4." in bot["text"], "gợi nhớ câu cuối buổi trước"
            for bot in _hoc(ws, bot, 2):                      # S2, tu-moi → đang ở n05 (S5)
                pass
            assert bot["giai_doan"] == "S5"
            bot = _noi(ws, bot["muc_tieu"])                   # n05 xong → n06
            assert bot["giai_doan"] == "S5" and bot["muc_tieu"] == "Câu số 6."
            dang = kho.doc_td(hv, MA_SP)["buoi_dang"]
            assert dang["da_qua"] == [4]

        # ---- nối lại giữa buổi: noi_lai KHÔNG đọc lại, tiep đọc lại đúng nút; cả hai không về S1 ------------
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma, tiep=True, noi_lai=True)
            m = _den_loai(ws, "noi_lai")
            assert m["nut"] == "n06" and m["muc_tieu"] == "Câu số 6."
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma, tiep=True)
            bot = _den_loai(ws, "bot")
            assert (bot["nut"], bot["giai_doan"], bot["buoi"]) == ("n06", "S5", {"so": 2, "tong": 2})
            assert [l["nut"] for l in kho.doc_td(hv, MA_SP)["luot"]][-1] == "n05", "lượt cũ còn nguyên"
            ws.send_json({"type": "chu", "text": bot["muc_tieu"]})       # n06 → n07
            bot = _den_loai(ws, "bot")
            assert bot["muc_tieu"] == "Câu số 7."

        # ---- hết khoá: buổi cuối + hết khoá mới `xong` ----------------------------------------------------
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma, tiep=True, noi_lai=True)
            m = _den_loai(ws, "noi_lai")
            assert m["nut"] == "n07"
            bot = {"muc_tieu": m["muc_tieu"]}
            while True:
                ws.send_json({"type": "chu", "text": bot["muc_tieu"]})
                tin = []
                while True:
                    x = nhan(ws)
                    tin.append(x)
                    if x["type"] == "ket_thuc" or (x["type"] == "bot" and x["muc_tieu"]):
                        break
                if tin[-1]["type"] == "ket_thuc":
                    ket = tin[-1]
                    break
                bot = tin[-1]
            assert ket["buoi"] == {"so": 2, "tong": 2, "het_khoa": True}
        td = kho.doc_td(hv, MA_SP)
        assert td["xong"] is True and td["nut_i"] == 8 and "buoi_dang" not in td


def test_tiep_ma_buoi_luu_da_cu_so_voi_tien_do_thi_dung_lai(ung_dung_kt):
    """ChatGPT (`save_progress`) cũng ghi `nut_i` mà không biết buổi đang dở: lệch khỏi [tu, den] thì dựng lại buổi."""
    tc, ma, hv = _ket_noi(ung_dung_kt)
    with tc:
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma)
            _hoc(ws, _den_loai(ws, "bot"), 2)
        td = kho.doc_td(hv, MA_SP)
        td["nut_i"] = 6                                    # học tiếp ở nơi khác tới câu 7: buổi 2
        kho._ghi_json(kho._p_td(hv, MA_SP), td)
        with tc.websocket_connect("/ws") as ws:
            _mo(ws, ma, tiep=True)
            bot = _den_loai(ws, "bot")
        assert (bot["giai_doan"], bot["buoi"]) == ("S1", {"so": 2, "tong": 2})
        assert kho.doc_buoi(hv, MA_SP)["gt"]["buoi"]["tu"] == 4


def test_ban_khac_hoac_khong_co_buoi_luu_thi_tiep_dung_moi_tu_s1(ung_dung_kt):
    tc, ma, hv = _ket_noi(ung_dung_kt)
    with tc:
        with tc.websocket_connect("/ws") as ws:           # tiep mà chưa từng học: dựng buổi 1
            _mo(ws, ma, tiep=True)
            bot = _den_loai(ws, "bot")
        assert (bot["giai_doan"], bot["buoi"]["so"]) == ("S1", 1)
        assert kho.doc_buoi(hv, MA_SP, ban=99) is None and kho.doc_buoi(hv, MA_SP) is not None


def test_kho_ghi_doc_buoi_dang():
    assert kho.doc_buoi("an", "X") is None
    kho.ghi_buoi("", "X", {"gt": {"nut": [{}]}})               # thiếu tên: không ghi, không nổ
    d = {"gt": {"ten": "t", "nut": [{"id": "a"}]}, "i": 2, "ban": 3, "da_qua": [0]}
    kho.ghi_buoi("an", "X", d)
    assert kho.doc_buoi("an", "X") == d and kho.doc_buoi("an", "X", ban=3) == d
    assert kho.doc_buoi("an", "X", ban=4) is None
    kho.ghi_td("an", "X", 1, False, None, buoi={"i": 5, "da_qua": [0, 1]})   # một lần ghi: tiến độ + chỗ dở
    assert kho.doc_buoi("an", "X")["i"] == 5 and kho.doc_td("an", "X")["nut_i"] == 1
    kho.ghi_td("an", "X", 1, False, None, het_buoi=True)
    assert kho.doc_buoi("an", "X") is None
    kho.ghi_buoi("an", "X", None)                              # xoá khi không có: không nổ
