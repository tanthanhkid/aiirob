"""#249 Trang học + màn Xong buổi / Xong cả khoá của chế độ nói chuyện với Rob (noi_chuyen.tong_ket, /hoc/xong-buoi). KHÔNG gọi mạng.

Bắt buộc: Xong buổi đúng số liệu, điểm = 10 × mục tiêu; «câu hay nhất» = câu ĐÚNG dài nhất con tự nói thêm ngoài câu mẫu, chỉ nói câu mẫu
⇒ không có (app ẩn thẻ); thời gian nói tính theo lượt, khoảng nghỉ dài không cộng; xong buổi cuối ⇒ có phần Xong cả khoá."""
import types

import noi_chuyen as NC
from test_api_m import _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)
from test_noi_chuyen import _App, _env, _l1, aiigrow  # noqa: F401  (fixture)


def _hoc(a):
    r = a.c.get(f"/api/m/con/{a.id}/hoc", headers=_h(a.tok))
    assert r.status_code == 200, r.text
    return r.json()


def _xb(a, post=None):
    u = f"/api/m/con/{a.id}/hoc/xong-buoi"
    r = a.c.post(u, json=post, headers=_h(a.tok)) if post is not None else a.c.get(u, headers=_h(a.tok))
    assert r.status_code == 200, r.text
    return r.json()


def test_xong_buoi_dung_so_lieu_cau_hay_hoi_rob_va_chi_mo_mot_lan(ung_dung, monkeypatch, aiigrow):
    _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)
        h = _hoc(a)
        assert h["xongBuoiMoi"] is None and h["noiChuyenBuoi"]["buoi"] == {"so": 1, "tong": 2, "chuDe": ""}
        assert [m["id"] for m in h["noiChuyenBuoi"]["mucTieu"]] == ["b1-1", "b1-2", "b1-3", "b1-4"] and h["noiChuyenBuoi"]["buoiSau"]["so"] == 2
        assert a.noi("Hello Rob").json()["ket"] == "dung"
        m = _hoc(a)["noiChuyenBuoi"]["mucTieu"]
        assert m[0]["xong"] and not m[1]["xong"]                                       # trang học thấy mục đã xong
        assert a.noi("mẹ tiếng anh nói sao vậy").json()["ket"] == "hoi_rob"
        assert a.noi("this is my mom and she is very kind").json()["ket"] == "dung"   # tự nói thêm 5 từ
        assert a.noi("This is my father.").json()["ket"] == "dung"                     # biến thể chap_nhan: không phải câu tự nói thêm
        r = a.noi("I love my family.").json()
        assert r["xongBuoi"] and not r["xongKhoa"]
        xbm = _hoc(a)["xongBuoiMoi"]
        assert (xbm["buoi"], xbm["xongKhoa"]) == (1, False) and xbm["ma"].startswith("EN-BE|")
        x = _xb(a)
        tk = x["tongKet"]
        assert (tk["buoi"], tk["soMuc"], tk["soXong"], tk["diem"], tk["hoiRob"]) == (1, 4, 4, 40, 1) and a.diem() == 40
        assert tk["cauHay"] == "This is my mom and she is very kind" and tk["phut"] >= 1 and tk["buoiSau"]["so"] == 2
        assert tk["nhanXet"].startswith("Kết quả buổi này: ") and ". Nguyễn Thị Na " in tk["nhanXet"] and x["khoa"] is None
        h = _hoc(a)                                                                    # trang học đã sang buổi 2: mục ôn đầu buổi
        assert h["noiChuyenBuoi"]["buoi"]["so"] == 2 and h["noiChuyenBuoi"]["mucTieu"][0]["on"] and h["noiChuyenBuoi"]["mucTieu"][0]["onBuoi"] == 1
        assert _xb(a, {"buoi": 1}) == {"ok": True}
        assert _hoc(a)["xongBuoiMoi"] is None and _xb(a)["tongKet"]["daXem"]
        assert a.c.post(f"/api/m/con/{a.id}/hoc/xong-buoi", json={"buoi": "1"}, headers=_h(a.tok)).status_code == 400


def test_chi_noi_cau_mau_thi_khong_co_cau_hay(ung_dung, monkeypatch):
    _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)
        for cau in ("Hi Rob!", "This is my mother.", "this is my dad", "I love my family."):
            assert a.noi(cau).json()["ket"] == "dung"
        tk = _xb(a)["tongKet"]
    assert tk["cauHay"] is None and "đúng cả 4 câu ngay lần đầu" in tk["nhanXet"]


def test_xong_buoi_cuoi_co_xong_ca_khoa(ung_dung, monkeypatch, aiigrow):
    _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)
        for cau in ("Hello Rob", "This is my mom.", "This is my dad.", "I love my family."):
            a.noi(cau)
        s = a.st()
        for m in s["mucTieu"]:
            r = a.noi(m["cau"]).json()
            assert r["ket"] == "dung", r
        assert r["xongKhoa"]
        xbm = _hoc(a)["xongBuoiMoi"]
        assert (xbm["buoi"], xbm["xongKhoa"]) == (2, True) and _hoc(a)["noiChuyenBuoi"] is None
        x = _xb(a)
        assert x["tongKet"]["xongKhoa"] and x["tongKet"]["buoiSau"] is None and x["tongKet"]["soXong"] == 5
        k = x["khoa"]
        assert (k["ten"], k["buoi"], k["mucTieu"], k["diem"]) == ("Tiếng Anh cho bé", 2, 9, 90) and a.diem() == 90
        assert "nói chuyện với Rob 2 buổi, xong 9 mục tiêu" in k["nhanXet"]


def test_hoc_lai_khoa_diem_that_va_chi_dem_luot_hoc_nay(ung_dung, monkeypatch, aiigrow):
    _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)

        def ca_khoa():
            for cau in ("Hello Rob and my friends", "This is my mom.", "This is my dad.", "I love my family."):
                assert a.noi(cau).json()["ket"] == "dung"
            for m in a.st()["mucTieu"]:
                r = a.noi(m["cau"]).json()
            assert r["xongKhoa"]
        ca_khoa()
        ma1 = _hoc(a)["xongBuoiMoi"]["ma"]
        assert _xb(a)["khoa"]["nhanXet"].count("Có 1 buổi") == 1 and a.diem() == 90
        assert a.c.post(f"/api/m/con/{a.id}/hoc/tra-loi", json={"hocLai": True}, headers=_h(a.tok)).status_code == 200
        ca_khoa()
        assert a.diem() == 90                                                          # học lại: mục đã cộng không cộng lần hai
        x = _xb(a)
        assert x["tongKet"]["diem"] == 0 and "Có 1 buổi" in x["khoa"]["nhanXet"]        # chỉ đếm lượt học khoá này
        assert (x["khoa"]["mucTieu"], x["khoa"]["diem"]) == (9, 0)                      # điểm lượt học lại = 0, không lấy điểm lượt trước
        assert _hoc(a)["xongBuoiMoi"]["ma"] != ma1                                     # cùng số buổi nhưng mã khác ⇒ app vẫn tự mở


def test_buoi_mo_truoc_249_gieo_dem_tu_ban_chu(ung_dung, monkeypatch):
    _l1(monkeypatch)
    import kho
    with _tc(ung_dung) as c:
        a = _App(c)
        assert a.noi("Hello Rob and my best friends").json()["ket"] == "dung"
        assert a.noi("mẹ tiếng anh nói sao vậy").json()["ket"] == "hoi_rob"
        for cau in ("This is my mom.", "This is my dad."):
            assert a.noi(cau).json()["ket"] == "dung"
        d = kho.doc_td(a.id, "EN-BE")                                                   # giả buổi mở trước bản này: chưa có bộ đếm
        for k in ("diem", "hoi", "hay"):
            d["noi_chuyen"].pop(k)
        kho._ghi_json(kho._p_td(a.id, "EN-BE"), d)
        a.noi("I love my family.")
        tk = _xb(a)["tongKet"]
    assert (tk["diem"], tk["hoiRob"], tk["cauHay"]) == (40, 1, "Hello Rob and my best friends")


def test_dem_tong_ket_khong_mat_khi_ban_chu_bi_cat(monkeypatch):
    monkeypatch.setattr(NC, "TOI_DA_TIN", 4)
    st = {"hoi": 0, "hay": {"chu": "", "n": 0}}
    m = {"muc_tieu": "This is my mom.", "chap_nhan": []}
    NC._dem_tong_ket(st, m, "this is my mom and she is kind", "dung", "")
    for _ in range(10):
        NC._dem_tong_ket(st, m, "mẹ là gì", "hoi_rob", "")
    NC._dem_tong_ket(st, m, "this is my mom", "dung", "")
    assert st["hoi"] == 10 and st["hay"]["chu"] == "this is my mom and she is kind"


def test_thoi_gian_noi_khong_cong_khoang_nghi_dai(ung_dung, monkeypatch):
    _l1(monkeypatch)
    gio = [1_000_000.0]
    monkeypatch.setattr(NC, "time", types.SimpleNamespace(time=lambda: gio[0]))      # chỉ đồng hồ của noi_chuyen (token đăng nhập dùng giờ thật)
    with _tc(ung_dung) as c:
        a = _App(c)
        a.st()
        for buoc, cau in ((30, "Hello Rob"), (40, "This is my mom."), (3600, "This is my dad."), (50, "I love my family.")):
            gio[0] += buoc
            a.noi(cau)
        tk = _xb(a)["tongKet"]
    assert tk["phut"] == round((30 + 40 + NC.NGHI_TOI_DA + 50) / 60)


def test_tu_them_o_bien_va_chap_nhan():
    m = {"muc_tieu": "I'm {ten}. I'm {so} years old.", "chap_nhan": []}
    assert NC._tu_them("I'm Na. I'm eight years old.", m, "Na") == 0
    assert NC._tu_them("Um I'm Bin. I'm 6 years old.", m) == 0                       # tiếng đệm không tính
    assert NC._tu_them("I'm Na. I'm eight years old and I like cats.", m, "Na") == 4
    assert NC._tu_them("This is my father", {"muc_tieu": "This is my mom.", "chap_nhan": ["This is my father."]}) == 0


def test_ten_buoi_theo_chu_de():
    gt = {"nut": [{"id": f"n{i}", "muc_tieu": "x", "chu_de": cd} for i, cd in enumerate(["Gia đình"] * 4 + ["Đồ vật trong nhà"] * 4)]}
    assert NC._chu_de(gt, 0) == "Gia đình" and NC._buoi_sau(gt, 1) == {"so": 2, "chuDe": "Đồ vật trong nhà"} and NC._buoi_sau(gt, 2) is None


# ---------------------------------------------------------------- kiểm tĩnh màn app (không dựng app trên Mac)
_GOC = __import__("pathlib").Path(__file__).parent / "mobile" / "src" / "app" / "(app)" / "tre" / "[id]"
_XB = (_GOC / "xong-buoi.tsx").read_text(encoding="utf-8")
_HOC = (_GOC / "hoc.tsx").read_text(encoding="utf-8")


def test_man_xong_buoi_an_cau_hay_thoi_gian_chi_o_day_khong_emoji():
    import re
    assert "tk.cauHay ? (" in _XB and "Câu hay nhất của con" in _XB                # không có câu hay ⇒ ẩn cả thẻ
    assert "phút" in _XB and "nói chuyện" in _XB and "lần hỏi Rob" in _XB and "Chọn khoá tiếp theo" in _XB
    trang = _HOC[_HOC.index("function TrangBuoi"):_HOC.index("function loiRob")]
    assert "phút" not in trang and "Nói chuyện với Rob" in trang and "Ôn buổi" in trang   # thời gian chỉ ở màn Xong buổi
    co = {int(x) for s in (_XB, trang) for x in re.findall(r"<Chu\b[^>]*?\bco=\{(\d+)\}", s)}
    assert co <= {12, 14, 16, 20, 24}, sorted(co)
    assert not [c for c in _XB + trang if 0x1F000 <= ord(c) <= 0x1FAFF or 0x2600 <= ord(c) <= 0x27BF or ord(c) == 0xFE0F]
