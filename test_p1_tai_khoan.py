"""P1 Codex còn mở — vùng tài khoản / quyền: #158 quyền cấp thẳng cho con, #166 cờ chuyển dữ liệu một lần có hạn, #151 đối soát
chỗ lớp tính thừa."""
import json
import time

import kho
import luu_tru
from test_chatgpt import ma_ph, ung_dung  # noqa: F401  (fixture: kho riêng cho mỗi test)


def _nha():
    chu = kho.doc_tk(ma_ph("Chị Hạnh"))["hv"]
    con = kho.them_ho_so(chu, "Su")["id"]
    return chu, con


def test_con_chi_dung_quyen_cua_chu_va_quyen_lop(ung_dung):
    """#158: quyền cấp THẲNG cho con (admin cũ cho phép) không còn hiệu lực — thu hồi khoá ở phụ huynh là con hết học được.
    Quyền con nhận từ lớp (`nguon` «lop:…») vẫn giữ."""
    kho.ghi_cau_hinh({"siet_quyen": True})
    chu, con = _nha()
    lop = kho.tao_lop("Lớp ABC", ["EN-L"], 5)
    kho.gan_lop(con, [lop["ma"]])
    kho.ghi_quyen(chu, [{"pham_vi": "san_pham", "ma": "EN-T", "trang_thai": "hoat_dong"}])
    kho.ghi_quyen(con, [{"pham_vi": "san_pham", "ma": "EN-T", "trang_thai": "hoat_dong"},          # cấp thẳng kiểu cũ
                        {"ma": "EN-L", "trang_thai": "hoat_dong", "nguon": f"lop:{lop['ma']}"}])
    assert kho.co_quyen(con, "EN-T")[0] is True                      # nhờ quyền của chủ
    assert kho.co_quyen(con, "EN-L")[0] is True                      # quyền lớp của chính con
    kho.ghi_quyen(chu, [])                                           # phụ huynh bị thu hồi khoá
    assert kho.co_quyen(con, "EN-T")[0] is False, "quyền cấp thẳng cho con không được giữ khoá đã thu hồi ở chủ"
    assert kho.co_quyen(con, "EN-L")[0] is True
    assert kho.co_quyen(chu, "EN-T")[0] is False
    kho.gan_lop(con, [])                                             # quản trị gỡ con khỏi lớp
    assert kho.co_quyen(con, "EN-L")[0] is False, "con rời lớp thì mất quyền lớp ngay"


def test_admin_khong_cap_quyen_thang_cho_con(ung_dung):
    from starlette.testclient import TestClient
    _chu, con = _nha()
    with TestClient(ung_dung, base_url="https://testserver") as tc:
        assert tc.post("/admin/dang-nhap", data={"mk": "mat-khau-admin"}, follow_redirects=False).status_code == 303
        with tc.websocket_connect("wss://testserver/ws-admin") as ws:
            ws.send_json({"type": "quyen_ghi", "hv": con, "quyen": [{"pham_vi": "tat_ca"}]})
            m = ws.receive_json()
            assert m["type"] == "loi" and "phụ huynh" in m["text"]
    assert not kho.doc_quyen(con).get("quyen")


def test_co_chuyen_du_lieu_dang_chay_qua_han_thi_chay_lai(ung_dung, monkeypatch):
    """#166: cờ `_bo_hoc_vien.json` đặt TRƯỚC khi chạy; function chết giữa chừng thì cờ «dang_chay» nằm đó mãi và migration không bao
    giờ chạy lại. Nay cờ có hạn; chỉ coi là xong khi có kết quả."""
    co = kho.DU_LIEU / "_bo_hoc_vien.json"
    chay = []
    monkeypatch.setattr(kho, "bo_hoc_vien", lambda: chay.append(1) or {"chuyen": [], "xoa": []})
    kho._ghi_json(co, {"luc": kho.bay_gio(), "dang_chay": True, "het": time.time() + 60})
    kho.seed()
    assert chay == [], "lượt khác đang chạy (cờ còn hạn): không chạy chồng"
    kho._ghi_json(co, {"luc": kho.bay_gio(), "dang_chay": True, "het": time.time() - 1})
    kho.seed()
    assert chay == [1] and "chuyen" in json.loads(kho._doc(co))
    kho.seed()
    assert chay == [1], "đã xong (có kết quả): không chạy lại"
    # cờ kiểu cũ (không có hạn) đặt từ lâu mà chưa có kết quả ⇒ chạy lại
    kho._ghi_json(co, {"luc": "2026-10-18 21:00:00", "dang_chay": True})
    kho.seed()
    assert chay == [1, 1]


def test_doi_soat_cho_lop_tinh_thua(ung_dung):
    """#151: lớp tạo trước #151 có lượt bị từ chối từng không trả chỗ ⇒ `lop_cho` đếm thừa, lớp còn chỗ mà báo đủ. Đối soát đặt bộ
    đếm = số con đang thuộc lớp."""
    chu, con = _nha()
    lop = kho.tao_lop("Lớp tối", "tat_ca", 2, "", [])
    assert kho.con_vao_lop(chu, con, lop["ma"])[0]
    k = f"lop_cho:{kho.chuan_ma(lop['ma'])}"
    luu_tru.dat_so(k, 2, 3600)                                       # thừa 1 (dữ liệu cũ)
    assert kho.doc_lop(lop["ma"])["da_dung"] == 2
    con2 = kho.them_ho_so(chu, "Bin")["id"]
    assert kho.con_vao_lop(chu, con2, lop["ma"]) == (None, "Lớp đã đủ chỗ"), "đếm thừa: lớp còn chỗ mà báo đủ"
    lech = kho.doi_soat_cho_lop()
    assert lech == {kho.chuan_ma(lop["ma"]): [2, 1]}
    assert kho.doc_lop(lop["ma"])["da_dung"] == 1
    assert kho.con_vao_lop(chu, con2, lop["ma"])[0]
    assert kho.doi_soat_cho_lop() == {}                              # đã khớp: chạy lại vô hại
