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
