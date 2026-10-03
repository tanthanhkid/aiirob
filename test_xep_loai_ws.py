"""#99: bài xếp loại đi qua WebSocket như client thật — câu SAI, câu tiếng Việt, câu đúng, chạy tới
`xep_loai_xong`. Bản cũ dựng `Phien.__new__` nên mọi câu không khớp chuỗi là AttributeError và
server không trả lời gì (test cũ chỉ gọi thuật toán, không đi qua server). KHÔNG gọi mạng."""
import json

import pytest

import engine
import kho
from test_engine import GT, NHAN_GIA, khong_ra_mang  # noqa: F401  (fixture autouse)
from test_kien_thuc import ung_dung_kt  # noqa: F401  (fixture)

CO_CON = {"bot": "cô", "hoc_vien": "con"}


@pytest.fixture(autouse=True)
def tra_nhan_gia():
    cu = NHAN_GIA[0]
    yield
    NHAN_GIA[0] = cu


def _sp(ma, ten, bac=0, **kw):
    d = {"ma": ma, "ten": ten, "bac": bac, "master_prompt": "", "so_nut": len(GT["nut"]),
         "trang_thai": kho.XUAT_BAN, "giaotrinh": GT}
    d.update(kw)
    kho.ghi_sp(d)


def nhan(ws):
    """Tin JSON kế tiếp (bỏ qua MP3 nhị phân). Hết giờ thì test treo — đúng triệu chứng #99."""
    while True:
        m = ws.receive()
        if m.get("text") is not None:
            return json.loads(m["text"])


def mo(tc_ws, ma):
    tc_ws.send_json({"type": "xep_loai_mo", "ma_moi": ma})
    return nhan(tc_ws)


def muc_tieu_cua(hoi):
    sp = next(kho.doc_sp(d["ma"]) for d in kho.ds_san_pham() if d["ten"] == hoi["bac"])
    return next(n["muc_tieu"] for n in sp["giaotrinh"]["nut"] if n["id"] == hoi["nut"])


def ket_noi(ung_dung):
    from starlette.testclient import TestClient
    for d in kho.ds_san_pham():            # seed nạp cả khoá kiến thức (nút không có `bot`): ngoài phạm vi test này
        if d.get("kieu") == "kien_thuc":
            kho.xoa_sp(d["ma"])

    from test_chatgpt import ma_cua
    return TestClient(ung_dung), ma_cua("Bé An")


def test_cau_sai_khong_treo_server(ung_dung_kt):
    _sp("X-1", "Bài X")
    NHAN_GIA[0] = "sai"
    tc, ma = ket_noi(ung_dung_kt)
    with tc, tc.websocket_connect("/ws") as ws:
        hoi = mo(ws, ma)
        assert hoi["type"] == "xep_loai_hoi"
        ws.send_json({"type": "xep_loai_noi", "text": "hello"})
        m = nhan(ws)                                   # trước sửa: AttributeError, không bao giờ tới đây
        assert m["type"] == "xep_loai_hoi" and m["nhan_truoc"] == "sai"


def test_con_khong_biet_la_lac_de(ung_dung_kt):
    _sp("X-1", "Bài X", xung_ho=CO_CON, doi_tuong="Bé 6 tuổi")
    tc, ma = ket_noi(ung_dung_kt)
    with tc, tc.websocket_connect("/ws") as ws:
        mo(ws, ma)
        ws.send_json({"type": "xep_loai_noi", "text": "con không biết"})
        m = nhan(ws)
        assert m["type"] == "xep_loai_hoi" and m["nhan_truoc"] == "lac_de"   # luật tất định, không cần LLM


def test_cau_dung_khop_chuoi(ung_dung_kt):
    _sp("X-1", "Bài X")
    tc, ma = ket_noi(ung_dung_kt)
    with tc, tc.websocket_connect("/ws") as ws:
        hoi = mo(ws, ma)
        ws.send_json({"type": "xep_loai_noi", "text": muc_tieu_cua(hoi)})
        assert nhan(ws)["nhan_truoc"] == "dung"


def test_chay_het_bai_toi_xep_loai_xong(ung_dung_kt):
    _sp("X-1", "Bài X", 1)
    _sp("X-2", "Bài Y", 2)
    tc, ma = ket_noi(ung_dung_kt)
    with tc, tc.websocket_connect("/ws") as ws:
        m = mo(ws, ma)
        for luot in range(30):
            if m["type"] == "xep_loai_xong":
                break
            # xen kẽ: một câu sai, một câu tiếng Việt, rồi trả lời đúng — mọi nhánh chấm đều được chạy
            noi = ["hello", "con không biết"][luot] if luot < 2 else muc_tieu_cua(m)
            NHAN_GIA[0] = "sai"
            ws.send_json({"type": "xep_loai_noi", "text": noi})
            m = nhan(ws)
        assert m["type"] == "xep_loai_xong" and m["ket_luan"]["bac_dat"]


def test_de_cham_co_du_thuoc_tinh_va_cung_luat_voi_bai_hoc():
    """Phiên chấm lẻ chấm y như phiên học: cùng `ca_tinh` thì cùng nhãn, kể cả đường không khớp chuỗi."""
    import asyncio
    nut = GT["nut"][0]
    ca = engine.ca_tinh_tu_sp({"xung_ho": CO_CON, "doi_tuong": "Bé 6 tuổi"})
    le, hoc = engine.Phien.de_cham(nut, ca), engine.Phien({**GT, "nut": [nut]}, ca_tinh=ca)
    for noi in ["hello", "con không biết", "A table for two, please.", "", "तुम हटवा"]:
        a = asyncio.run(le.phan_loai(noi))
        b = asyncio.run(hoc.phan_loai(noi))
        assert (a[0], a[1].split(" [")[0]) == (b[0], b[1].split(" [")[0]), noi   # bỏ bộ đếm DUA_THANG toàn cục


# ---------------------------------------------------------------- #100: thang theo đối tượng

import xep_loai  # noqa: E402

BE = {"xung_ho": CO_CON, "doi_tuong": "Bé 6 tuổi chưa đọc thạo"}


def _hai_thang():
    """2 bài bé (bậc 0, 1), 2 bài người lớn (bậc 1, 2) + một khoá kiến thức (không được vào thang nào)."""
    _sp("BE-1", "Bé chào hỏi", 0, **BE)
    _sp("BE-2", "Bé màu sắc", 1, **BE)
    _sp("NL-1", "Khách sạn A1", 1)
    _sp("NL-2", "Nhà hàng", 2)
    kho.ghi_sp({"ma": "KT-1", "ten": "Kiến thức", "kieu": "kien_thuc", "bac": 1, "trang_thai": kho.XUAT_BAN,
                "master_prompt": "", "so_nut": 1, "giaotrinh": {"ten": "k", "nut": [{"id": "k1", "noi_dung": "x"}]}})


def _ma(thang):
    return [x["ma"] for x in thang]


def _chi_5_bai():
    _hai_thang()
    for d in kho.ds_san_pham():            # bỏ phần seed
        if d["ma"] not in ("BE-1", "BE-2", "NL-1", "NL-2", "KT-1"):
            kho.xoa_sp(d["ma"])


def _hoc_luc(hv, ma, luc):
    kho.ghi_td(hv, ma, 1, False)
    d = kho.doc_td(hv, ma)
    d["sua_luc"] = luc
    kho._ghi_json(kho._p_td(hv, ma), d)


def test_thang_tach_theo_doi_tuong_va_bo_khoa_kien_thuc(ung_dung_kt):
    _chi_5_bai()
    assert _ma(xep_loai.thang_bac(True)) == ["BE-1", "BE-2"]
    assert _ma(xep_loai.thang_bac(False)) == ["NL-1", "NL-2"]
    assert "KT-1" not in _ma(xep_loai.thang_bac())


def test_chon_thang_theo_hoc_vien(ung_dung_kt):
    _chi_5_bai()
    assert _ma(xep_loai.thang_cho("hv-moi")) == ["NL-1", "NL-2"], "chưa có dấu vết nào ⇒ người lớn"
    _hoc_luc("hv-a", "NL-1", "2026-10-01 09:00:00")
    _hoc_luc("hv-a", "BE-1", "2026-10-02 09:00:00")
    assert _ma(xep_loai.thang_cho("hv-a")) == ["BE-1", "BE-2"], "bài học gần nhất là bài bé"
    _hoc_luc("hv-b", "BE-1", "2026-10-01 09:00:00")
    _hoc_luc("hv-b", "NL-2", "2026-10-02 09:00:00")
    assert _ma(xep_loai.thang_cho("hv-b")) == ["NL-1", "NL-2"], "bài học gần nhất là bài người lớn"
    # chưa học gì nhưng được cấp quyền đích danh bài bé
    kho.ghi_quyen("hv-c", [{"ma": "BE-2", "trang_thai": "hoat_dong"}])
    assert _ma(xep_loai.thang_cho("hv-c")) == ["BE-1", "BE-2"]


def test_phien_xep_loai_cua_be_chi_hoi_bai_be(ung_dung_kt):
    _chi_5_bai()
    _hoc_luc("hv-a", "BE-1", "2026-10-02 09:00:00")
    p = xep_loai.PhienXepLoai("hv-a", lambda *a: None)
    assert _ma(p.thang) == ["BE-1", "BE-2"]
    p.mo_vong()
    ids = {n["id"] for sp in p.thang for n in sp["nut"]}
    assert p.nhiem_vu_ke()["id"] in ids


def test_ds_hoc_bao_co_nen_moi_xep_loai_khong(ung_dung_kt):
    from starlette.testclient import TestClient

    from test_chatgpt import ma_cua
    _chi_5_bai()
    ma = ma_cua("Bé An")
    hv = kho.hv_tu_ma(ma)[0]
    with TestClient(ung_dung_kt) as tc, tc.websocket_connect("/ws") as ws:
        ws.send_json({"type": "ds_hoc", "ma_moi": ma})
        assert nhan(ws)["xep_loai"] is True                 # thang người lớn: 2 bậc
        kho.xoa_sp("NL-2")                                  # còn 1 bậc người lớn
        ws.send_json({"type": "ds_hoc", "ma_moi": ma})
        assert nhan(ws)["xep_loai"] is False
        _hoc_luc(hv, "BE-1", "2026-10-02 09:00:00")         # đổi sang thang bé: 2 bậc
        ws.send_json({"type": "ds_hoc", "ma_moi": ma})
        assert nhan(ws)["xep_loai"] is True
        kho.xoa_sp("BE-2")
        ws.send_json({"type": "ds_hoc", "ma_moi": ma})
        assert nhan(ws)["xep_loai"] is False


def test_xep_loai_ws_bat_dau_bang_bai_be_cho_hoc_vien_be(ung_dung_kt):
    from starlette.testclient import TestClient

    from test_chatgpt import ma_cua
    _chi_5_bai()
    ma = ma_cua("Bé An")
    _hoc_luc(kho.hv_tu_ma(ma)[0], "BE-2", "2026-10-02 09:00:00")
    with TestClient(ung_dung_kt) as tc, tc.websocket_connect("/ws") as ws:
        hoi = mo(ws, ma)
        assert hoi["bac"] == "Bé màu sắc"                   # bậc giữa của thang 2 bậc, và là bài BÉ


def test_trang_hoc_an_the_xep_loai_khi_thang_duoi_2_bac():
    html = open("index.html", encoding="utf-8").read()
    assert "m.xep_loai" in html and "moiXepLoai === false" in html


def test_en_be_co_bac_trong_du_lieu_goc():
    import json
    import pathlib
    d = json.loads((pathlib.Path(__file__).parent / "du_lieu/san_pham/EN-BE.json").read_text())
    assert d["bac"] == 0
