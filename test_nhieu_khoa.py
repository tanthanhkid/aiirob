"""#275: một con học NHIỀU khoá cùng lúc — danh sách khoá đang học (`kho.dang_hoc`), API thêm / ngừng khoá, các đường học nhận
`?khoa=<mã>`, app bản cũ (chỉ biết `chon` / `hien`) vẫn chạy."""
import kho
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)


def _con(c, tok, ten="Na"):
    return c.post("/api/m/con", json={"ten": ten}, headers=_h(tok)).json()["moi"][0]["id"]


def _the(c, tok, id_):
    return next(x for x in c.get("/api/m/gia-dinh", headers=_h(tok)).json()["con"] if x["id"] == id_)


def _them(c, tok, id_, ma, **k):
    r = c.post(f"/api/m/con/{id_}/khoa", json={"ma": ma, **k}, headers=_h(tok))
    assert r.status_code == 200, r.text
    return r.json()


def _dung(c, tok, id_, ma, b):
    """Trả lời đúng bước `b` của khoá `ma` → bước kế."""
    r = c.post(f"/api/m/con/{id_}/hoc/tra-loi?khoa={ma}", json={"nodeId": b["nodeId"], "traLoi": b["mauCau"]}, headers=_h(tok))
    assert r.status_code == 200, r.text
    assert r.json()["dung"] is True and r.json()["khoa"]["ma"] == ma
    return r.json()["nutKe"]


def test_them_hai_khoa_dang_hoc_giu_thu_tu_va_them_lai_khong_loi(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        assert _the(c, tok, na)["dangHoc"] == []
        assert _them(c, tok, na, "EN-T")["dangHoc"] == ["EN-T"]
        j = _them(c, tok, na, "EN-KS", chiThem=True)
        assert j["dangHoc"] == ["EN-T", "EN-KS"] and j["ma"] == "EN-KS"
        assert _them(c, tok, na, "EN-T", chiThem=True)["dangHoc"] == ["EN-T", "EN-KS"]          # đã có: không lỗi, không đổi thứ tự
        t = _the(c, tok, na)
        assert [k["ma"] for k in t["dangHoc"]] == ["EN-T", "EN-KS"]
        assert set(t["dangHoc"][0]) == {"ma", "ten", "ngay", "soNgay", "daHoc", "xong", "lanCuoi", "ngayXong", "diem", "buoi",
                                         "mon", "tuoiTu", "tuoiDen", "phutBuoi"}
        assert t["chon"] == "EN-T" and t["hien"]["ma"] == "EN-T"                                # chiThem: «Học tiếp» giữ khoá cũ
        b = t["dangHoc"][0]["buoi"]
        assert b["so"] == 1 and b["tong"] >= 1 and isinstance(b["chuDe"], str) and b["cauMau"]
        # app bản cũ «đổi khoá» (không chiThem) = thêm + đặt làm khoá gần nhất
        _them(c, tok, na, "EN-KS")
        t = _the(c, tok, na)
        assert t["chon"] == "EN-KS" and t["hien"]["ma"] == "EN-KS" and [k["ma"] for k in t["dangHoc"]] == ["EN-T", "EN-KS"]
        assert c.post(f"/api/m/con/{na}/khoa", json={"ma": "khong-co", "chiThem": True}, headers=_h(tok)).status_code == 400


def test_tien_do_rieng_tung_khoa_va_khong_gui_khoa_thi_hoc_khoa_gan_nhat(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        _them(c, tok, na, "EN-T")
        _them(c, tok, na, "EN-KS", chiThem=True)
        u = f"/api/m/con/{na}/hoc"
        j = c.get(f"{u}?khoa=EN-T", headers=_h(tok)).json()
        assert j["khoa"]["ma"] == "EN-T"
        ke = _dung(c, tok, na, "EN-T", j["buoc"])
        ke = _dung(c, tok, na, "EN-T", ke)
        # sang khoá khác: bắt đầu từ đầu khoá đó, và nó thành khoá học gần nhất
        k2 = c.get(f"{u}?khoa=EN-KS", headers=_h(tok)).json()
        assert k2["khoa"]["ma"] == "EN-KS" and k2["buoc"]["viTri"] == 0
        assert kho.doc_khoa_chon(na) == "EN-KS"
        _dung(c, tok, na, "EN-KS", k2["buoc"])
        # quay lại EN-T: đúng chỗ cũ
        j = c.get(f"{u}?khoa=EN-T", headers=_h(tok)).json()
        assert j["khoa"]["ma"] == "EN-T" and j["buoc"]["nodeId"] == ke["nodeId"] and j["buoc"]["viTri"] == ke["viTri"]
        # không gửi khoá ⇒ khoá học gần nhất (EN-T vừa mở)
        assert c.get(u, headers=_h(tok)).json()["khoa"]["ma"] == "EN-T"
        t = _the(c, tok, na)
        assert t["chon"] == "EN-T" and t["hien"]["ma"] == "EN-T"
        # điểm thưởng: tổng theo con, từng khoá có điểm riêng
        d = {k["ma"]: k["diem"] for k in t["dangHoc"]}
        assert d["EN-T"] > 0 and d["EN-KS"] > 0 and t["diemThuong"] == d["EN-T"] + d["EN-KS"]


def test_khoa_chua_them_bao_loi(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        _them(c, tok, na, "EN-T")
        u = f"/api/m/con/{na}/hoc"
        for r in (c.get(f"{u}?khoa=EN-KS", headers=_h(tok)),
                  c.post(f"{u}/tra-loi?khoa=EN-KS", json={"nodeId": "chao", "traLoi": "x"}, headers=_h(tok)),
                  c.post(f"{u}/tra-loi", json={"maKhoa": "EN-KS", "nodeId": "chao", "traLoi": "x"}, headers=_h(tok)),
                  c.get(f"{u}/noi-chuyen?khoa=EN-KS", headers=_h(tok)),
                  c.get(f"/api/m/con/{na}/buoi-noi?khoa=EN-KS", headers=_h(tok))):
            assert r.status_code == 409 and r.json()["error"] == "khoa_chua_them", r.text
        assert kho.doc_dang_hoc(na) == ["EN-T"] and kho.doc_td(na, "EN-KS").get("luot") in (None, [])


def test_ngung_khoa_giu_tien_do_them_lai_hoc_tiep(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        _them(c, tok, na, "EN-T")
        _them(c, tok, na, "EN-KS", chiThem=True)
        u = f"/api/m/con/{na}/hoc"
        ke = _dung(c, tok, na, "EN-KS", c.get(f"{u}?khoa=EN-KS", headers=_h(tok)).json()["buoc"])
        r = c.post(f"/api/m/con/{na}/khoa/ngung", json={"ma": "EN-KS"}, headers=_h(tok))
        assert r.status_code == 200 and r.json()["dangHoc"] == ["EN-T"]
        assert c.post(f"/api/m/con/{na}/khoa/ngung", json={"ma": "EN-KS"}, headers=_h(tok)).status_code == 200   # gửi lại: không lỗi
        t = _the(c, tok, na)
        assert [k["ma"] for k in t["dangHoc"]] == ["EN-T"] and t["chon"] == "EN-T"           # khoá gần nhất rơi về khoá còn lại
        assert c.get(f"{u}?khoa=EN-KS", headers=_h(tok)).json()["error"] == "khoa_chua_them"
        _them(c, tok, na, "EN-KS", chiThem=True)
        j = c.get(f"{u}?khoa=EN-KS", headers=_h(tok)).json()
        assert j["buoc"]["nodeId"] == ke["nodeId"]                                            # học tiếp đúng chỗ cũ
        # ngừng hết ⇒ chưa có khoá (app mời chọn khoá)
        for ma in ("EN-T", "EN-KS"):
            c.post(f"/api/m/con/{na}/khoa/ngung", json={"ma": ma}, headers=_h(tok))
        t = _the(c, tok, na)
        assert t["dangHoc"] == [] and t["chon"] is None and t["hien"] is None
        assert c.post(f"/api/m/con/{na}/khoa/ngung", json={}, headers=_h(tok)).status_code == 400


def test_di_tru_khoa_chon_cu_thanh_mot_khoa_dang_hoc(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        kho._ghi_json(kho._p_khoa_chon(na), {"ma": "EN-KS", "luc": kho.bay_gio()})          # bản ghi trước #275
        assert not kho._co(kho._p_dang_hoc(na))
        t = _the(c, tok, na)
        assert [k["ma"] for k in t["dangHoc"]] == ["EN-KS"] and t["chon"] == "EN-KS"
        assert c.get(f"/api/m/con/{na}/hoc", headers=_h(tok)).json()["khoa"]["ma"] == "EN-KS"   # app cũ: không gửi khoá
        _them(c, tok, na, "EN-T", chiThem=True)
        assert kho.doc_dang_hoc(na) == ["EN-KS", "EN-T"] and kho.doc_khoa_chon(na) == "EN-KS"


def test_ghi_khoa_chon_mcp_them_khong_bo_khoa_khac_va_tep_cu_theo_khoa_gan_nhat(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        _them(c, tok, na, "EN-T")
        assert kho.ghi_khoa_chon(na, "EN-KS") is True                      # select_course / start_lesson(lesson)
        assert kho.doc_dang_hoc(na) == ["EN-T", "EN-KS"] and kho.doc_khoa_chon(na) == "EN-KS"
        assert kho.ghi_khoa_chon(na, "EN-KS") is False                     # chọn lại: không ghi
        assert kho._doc_khoa_chon_cu(na) == "EN-KS"                         # máy chủ cũ (quay lui) đọc đúng khoá gần nhất
        kho.ngung_khoa(na, "EN-KS")
        assert kho._doc_khoa_chon_cu(na) == "EN-T"
        kho.ngung_khoa(na, "EN-T")
        assert kho._doc_khoa_chon_cu(na) is None and kho.doc_khoa_chon(na) is None


def test_hai_khoa_xen_ke_khong_ghi_de_tien_do(ung_dung):
    """Ca 8: hai máy học hai khoá của cùng một con xen kẽ — mỗi khoá một bản tiến độ, ghi dưới cùng khoá kho của con."""
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        _them(c, tok, na, "EN-T")
        _them(c, tok, na, "EN-KS", chiThem=True)
        u = f"/api/m/con/{na}/hoc"
        a = c.get(f"{u}?khoa=EN-T", headers=_h(tok)).json()["buoc"]
        b = c.get(f"{u}?khoa=EN-KS", headers=_h(tok)).json()["buoc"]
        for _ in range(2):
            a = _dung(c, tok, na, "EN-T", a)
            b = _dung(c, tok, na, "EN-KS", b)
        assert c.get(f"{u}?khoa=EN-T", headers=_h(tok)).json()["buoc"]["nodeId"] == a["nodeId"]
        assert c.get(f"{u}?khoa=EN-KS", headers=_h(tok)).json()["buoc"]["nodeId"] == b["nodeId"]
        assert kho.doc_td(na, "EN-T")["buoi_dang"]["i"] == 2 and kho.doc_td(na, "EN-KS")["buoi_dang"]["i"] == 2


def test_con_nha_khac_khong_dung_duoc_khoa(ung_dung):
    with _tc(ung_dung) as c:
        ta = _dk(c)["token"]
        na = _con(c, ta)
        _them(c, ta, na, "EN-T")
        tb = _dk(c, "Anh Ba", "ba@gmail.com")["token"]
        for r in (c.get(f"/api/m/con/{na}/hoc?khoa=EN-T", headers=_h(tb)),
                  c.post(f"/api/m/con/{na}/khoa/ngung", json={"ma": "EN-T"}, headers=_h(tb)),
                  c.post(f"/api/m/con/{na}/khoa", json={"ma": "EN-KS", "chiThem": True}, headers=_h(tb))):
            assert r.status_code == 404 and r.json()["error"] == "khong_thay"
        assert kho.doc_dang_hoc(na) == ["EN-T"]


def test_ngung_het_khong_gui_khoa_thi_chua_co_khoa(ung_dung):
    """Đã từng học khoá rồi ngừng hết: không gửi khoá (app cũ) cũng KHÔNG mở lại khoá đã ngừng — app mời chọn khoá."""
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        _them(c, tok, na, "EN-T")
        _dung(c, tok, na, "EN-T", c.get(f"/api/m/con/{na}/hoc?khoa=EN-T", headers=_h(tok)).json()["buoc"])
        c.post(f"/api/m/con/{na}/khoa/ngung", json={"ma": "EN-T"}, headers=_h(tok))
        j = c.get(f"/api/m/con/{na}/hoc", headers=_h(tok)).json()
        assert j["khoa"] is None and j["buoc"] is None
        r = c.post(f"/api/m/con/{na}/hoc/tra-loi", json={"traLoi": "x"}, headers=_h(tok))
        assert r.status_code == 409 and r.json()["error"] == "chua_chon_khoa"


def test_gui_lai_tra_loi_cung_khoa_khong_cong_diem_hai_lan(ung_dung):
    """Ca 6: lỗi mạng ⇒ app gửi lại đúng câu trả lời của khoá đó — điểm chỉ cộng một lần."""
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        _them(c, tok, na, "EN-T")
        _them(c, tok, na, "EN-KS", chiThem=True)
        b = c.get(f"/api/m/con/{na}/hoc?khoa=EN-KS", headers=_h(tok)).json()["buoc"]
        body = {"nodeId": b["nodeId"], "traLoi": b["mauCau"]}
        r1 = c.post(f"/api/m/con/{na}/hoc/tra-loi?khoa=EN-KS", json=body, headers=_h(tok))
        r2 = c.post(f"/api/m/con/{na}/hoc/tra-loi?khoa=EN-KS", json=body, headers=_h(tok))
        assert r1.status_code == 200 and r1.json()["diemThuong"]["cong"] > 0
        tong = r1.json()["diemThuong"]["tong"]
        assert r2.status_code != 200 or r2.json()["diemThuong"]["cong"] == 0
        assert _the(c, tok, na)["diemThuong"] == tong


def test_khoa_gan_nhat_bi_go_quyen_roi_ve_khoa_khac_da_hoc(ung_dung, monkeypatch):
    """Khoá gần nhất không còn được học (gỡ quyền / bỏ xuất bản) mà con còn khoá khác ⇒ học khoá khác, không «chưa chọn khoá»."""
    import mcp_hoc
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        _them(c, tok, na, "EN-T")
        _dung(c, tok, na, "EN-T", c.get(f"/api/m/con/{na}/hoc?khoa=EN-T", headers=_h(tok)).json()["buoc"])
        kho.ghi_khoa_chon(na, "EN-KS")
        goc = mcp_hoc.ds_bai
        monkeypatch.setattr(mcp_hoc, "ds_bai", lambda hv, *a, **k: [d for d in goc(hv, *a, **k) if d["ma"] != "EN-KS"])
        assert c.get(f"/api/m/con/{na}/hoc", headers=_h(tok)).json()["khoa"]["ma"] == "EN-T"


# ---------------------------------------------------------------- #291: điểm của khoá đang học / tổng

def test_diem_khoa_o_man_hoc_va_ket_qua_tra_loi(ung_dung):
    import hoc_app
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na, bin_ = _con(c, tok), _con(c, tok, "Bin")
        _them(c, tok, na, "EN-T")
        _them(c, tok, na, "EN-KS", chiThem=True)
        _them(c, tok, bin_, "EN-T")
        hoc_app.cong_diem(na, 150, "EN-T:x")
        hoc_app.cong_diem(na, 10, "EN-KS:x")
        u = f"/api/m/con/{na}/hoc"
        ks = c.get(f"{u}?khoa=EN-KS", headers=_h(tok)).json()
        j = c.get(f"{u}?khoa=EN-T", headers=_h(tok)).json()
        assert (j["diemKhoa"], ks["diemKhoa"], j["diemThuong"]) == (150, 10, 160)
        r = c.post(f"{u}/tra-loi?khoa=EN-T", json={"nodeId": j["buoc"]["nodeId"], "traLoi": j["buoc"]["mauCau"]}, headers=_h(tok)).json()
        assert r["diemThuong"] == {"cong": 10, "tong": 170, "khoa": 160}
        t = _the(c, tok, na)
        assert {k["ma"]: k["diem"] for k in t["dangHoc"]} == {"EN-T": 160, "EN-KS": 10} and t["diemThuong"] == 170
        assert c.get(f"/api/m/con/{bin_}/hoc", headers=_h(tok)).json()["diemKhoa"] == 0            # điểm con này không lẫn con kia
        c.post(f"/api/m/con/{na}/khoa/ngung", json={"ma": "EN-KS"}, headers=_h(tok))
        _them(c, tok, na, "EN-KS", chiThem=True)
        assert next(k["diem"] for k in _the(c, tok, na)["dangHoc"] if k["ma"] == "EN-KS") == 10


def test_diem_cu_truoc_275_duoc_chia_ve_khoa_tong_khong_doi(ung_dung):
    """Con học một khoá từ trước #275 (chưa có `theo_khoa`): điểm khoá = tổng; thêm khoá mới thì phần cũ không nhảy sang khoá mới."""
    import hoc_app
    p = hoc_app._p_diem("be-cu")
    gan = [{"luc": "", "so": 10, "ly_do": "EN-T:n01"}] * hoc_app.GAN_DAY
    kho._ghi_json(p, {"tong": 500, "gan_day": gan})
    assert hoc_app.diem_khoa("be-cu") == {"EN-T": 500}
    for i in range(hoc_app.GAN_DAY + 5):                                   # đủ để `gan_day` chỉ còn mục của khoá mới
        assert hoc_app.cong_diem("be-cu", 10, f"EN-KS:{i}") == 510 + 10 * i
    assert hoc_app.diem_khoa("be-cu") == {"EN-T": 500, "EN-KS": 10 * (hoc_app.GAN_DAY + 5)}
    # bản ghi của #275: `theo_khoa` chỉ đếm từ đó, điểm cũ còn thấy trong `gan_day`
    kho._ghi_json(p, {"tong": 60, "gan_day": [{"so": 40, "ly_do": "EN-T:a"}, {"so": 10, "ly_do": "EN-KS:a"}, {"so": 10, "ly_do": "EN-T:b"}],
                      "theo_khoa": {"EN-KS": 10, "EN-T": 10}})
    assert hoc_app.diem_khoa("be-cu") == {"EN-KS": 10, "EN-T": 50}
    kho._ghi_json(p, {"tong": 30, "gan_day": []})                          # không biết khoá nào ⇒ không đoán
    assert hoc_app.diem_khoa("be-cu") == {} and hoc_app.diem_thuong("be-cu") == 30


def test_trang_hoc_ghi_dung_buoi_dang_hoc_do(ung_dung):
    """#326: hết câu mới của buổi 1 (còn câu ôn, chào cuối buổi) thì mọi chỗ vẫn ghi buổi 1; trả lời xong câu cuối mới sang buổi 2."""
    nut = [{"id": f"p{i}", "bot": f"Nói câu {i}.", "muc_tieu": f"Sentence number {i}.", "chap_nhan": [], "loi_thuong_gap": []} for i in range(6)]
    kho.ghi_sp({"ma": "EN-HAIB", "ten": "Hai buổi", "master_prompt": "Bé.", "giaotrinh": {"ten": "Hai buổi", "nut": nut}})
    kho.xuat_ban("EN-HAIB")
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        _them(c, tok, na, "EN-HAIB")
        u = f"/api/m/con/{na}/hoc?khoa=EN-HAIB"

        def so():
            k = _the(c, tok, na)["dangHoc"][0]
            return k["buoi"]["so"], k["buoi"]["cauMau"], k["ngay"], k["ngayXong"]
        assert so() == (1, "Sentence number 0.", 1, 0)                              # con mới
        b = c.get(u, headers=_h(tok)).json()["buoc"]
        while b["viTri"] < b["tong"] - 1:
            b = _dung(c, tok, na, "EN-HAIB", b)
            assert so() == (1, "Sentence number 0.", 1, 0), b
        td = kho.doc_td(na, "EN-HAIB")
        assert td["nut_i"] == 4                                                     # vị trí đã là câu đầu buổi 2
        _the(c, tok, na)
        assert kho.doc_td(na, "EN-HAIB") == td                                      # mở Trang học không ghi gì
        j = c.get(u, headers=_h(tok)).json()
        assert (j["khoa"]["ngay"], j["buoc"]["buoi"]["so"], j["noiChuyenBuoi"]["buoi"]["so"], j["mucTieuBuoi"]["buoi"]["so"]) == (1, 1, 1, 1)
        assert [m["cau"] for m in j["noiChuyenBuoi"]["mucTieu"]] == [f"Sentence number {i}." for i in range(4)]
        # đổi bản giáo trình: buổi dở của bản khác không tính nữa
        kho._ghi_json(kho._p_td(na, "EN-HAIB"), {**td, "ban": 0, "nut_i": 0})
        assert so()[0] == 1
        kho._ghi_json(kho._p_td(na, "EN-HAIB"), {**td, "buoi_dang": {**td["buoi_dang"], "ban": 99}})
        assert so()[0] == 2
        kho._ghi_json(kho._p_td(na, "EN-HAIB"), td)
        b = _dung(c, tok, na, "EN-HAIB", b)
        assert b["buoi"]["so"] == 2 and so() == (2, "Sentence number 4.", 2, 1)
        while b:
            b = _dung(c, tok, na, "EN-HAIB", b)
        k = _the(c, tok, na)["dangHoc"][0]
        assert k["buoi"] is None and k["xong"] is True and (k["ngay"], k["ngayXong"]) == (2, 2)
