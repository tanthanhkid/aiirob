"""Thu tiền theo tháng qua SePay (thu_tien.py, trang_thanh_toan.py). Gói Premium GIA ĐÌNH (phụ huynh trả), phụ thu từ con thứ 6; con có sẵn ân hạn.
Webhook đi qua đúng route `/api/sepay/webhook` của app (không gọi thẳng hàm), payload đúng tên trường SePay."""
import datetime as dt
import json
import threading

import pytest

import kho
import luu_tru
import thu_tien as tt
from test_chatgpt import MK, chay, khach, lay_token, ma_cua, ma_ph, tool, ung_dung  # noqa: F401  (fixture)

KHOA = "khoa-webhook-thu-123"
NGAY0 = dt.datetime(2026, 11, 1, 9, 0, tzinfo=tt.VN)


@pytest.fixture
def app_tt(ung_dung, monkeypatch):
    monkeypatch.setenv("SEPAY_WEBHOOK_KEY", KHOA)
    monkeypatch.setenv("SEPAY_SO_TK", "0123456789")
    monkeypatch.setenv("SEPAY_NGAN_HANG", "MBBank")
    monkeypatch.setenv("SEPAY_TEN_TK", "CONG TY AIILAB")
    dong_ho = {"t": NGAY0}
    monkeypatch.setattr(tt, "bay_gio", lambda: dong_ho["t"])
    # hồ sơ ghi `tao_luc` bằng đồng hồ của kho: phải cùng đồng hồ giả, không thì chạy test sau NGAY0 là nhà «tạo sau ngày bật thu» và hạn dùng thử dài ra
    monkeypatch.setattr(kho, "bay_gio", lambda: dong_ho["t"].strftime("%Y-%m-%d %H:%M:%S"))
    ung_dung.dong_ho = dong_ho
    return ung_dung


def _qua(app, ngay: int):
    app.dong_ho["t"] = NGAY0 + dt.timedelta(days=ngay)


def _tc(app):
    from starlette.testclient import TestClient
    return TestClient(app, base_url="https://hoc.example.test")


def _bat(gia=100_000, **them):
    tt.ghi_cau_hinh({"gia_thang": gia, "giam": {"3": 10, "6": 15, "12": 20}, **them})
    tt.ghi_cau_hinh({"bat": True})


def _gd(i, tien, noi_dung, **them):
    return {"id": i, "gateway": "MBBank", "transactionDate": "2026-11-01 09:30:00", "accountNumber": "0123456789",
            "code": None, "content": noi_dung, "transferType": "in", "transferAmount": tien, "accumulated": 0,
            "subAccount": None, "referenceCode": f"FT{i}", "description": "", **them}


def _hook(c, body, khoa=KHOA):
    h = {"Authorization": f"Apikey {khoa}"} if khoa is not None else {}
    return c.post("/api/sepay/webhook", content=json.dumps(body), headers={**h, "Content-Type": "application/json"})


def _phu_huynh(ten="Chị Lan", con=("Na", "Bin")):
    dn = ma_ph(ten)
    chu = kho.doc_tk(dn)["hv"]
    ids = [kho.them_ho_so(chu, x)["id"] for x in con]
    return dn, chu, ids


def _dang_nhap(c, dn):
    r = c.post("/phu-huynh", data={"buoc": "tk", "ten_dn": dn, "mat_khau": MK}, follow_redirects=False)
    assert r.status_code == 303, r.text


def _tao_don(c, so_thang=1):
    r = c.post("/thanh-toan", data={"so_thang": str(so_thang)}, follow_redirects=False)
    assert r.status_code == 303, r.text
    return r.headers["location"].rsplit("/", 1)[-1]


# ---------------------------------------------------------------- công tắc / cấu hình

def test_mac_dinh_tat_khong_chan_ai_va_trang_sap_mo(ung_dung, monkeypatch):
    for k in ("SEPAY_WEBHOOK_KEY", "SEPAY_SO_TK", "SEPAY_NGAN_HANG"):
        monkeypatch.delenv(k, raising=False)
    _dn, _chu, (na, _bin) = _phu_huynh()
    hv = kho.doc_hv(na)
    hv["tao_luc"] = "2020-01-01 00:00:00"                 # tạo rất lâu rồi, chưa trả gì
    kho._ghi_json(kho._p_hv(na), hv)
    assert tt.cau_hinh()["bat"] is False
    assert tt.trang_thai(na)["trang_thai"] == "tat" and tt.bi_chan(na) is None
    c = _tc(ung_dung)
    r = c.get("/thanh-toan")
    assert r.status_code == 200 and "Thanh toán sắp mở" in r.text
    # thiếu env thì không bật được (người học không có đường trả)
    tt.ghi_cau_hinh({"gia_thang": 100_000})
    with pytest.raises(ValueError, match="SEPAY"):
        tt.ghi_cau_hinh({"bat": True})
    # webhook khi chưa đặt khoá: luôn 401, không ghi gì
    assert _hook(c, _gd(1, 100_000, "x"), khoa="").status_code == 401
    assert not kho._ds(kho.DU_LIEU / "tt_gd")


def test_bat_xong_go_env_thi_khong_chan(app_tt, monkeypatch):
    _dn, _chu, (na, _b) = _phu_huynh()
    _bat()
    _qua(app_tt, 30)
    assert tt.bi_chan(na)
    monkeypatch.delenv("SEPAY_WEBHOOK_KEY")
    assert tt.bi_chan(na) is None                         # không đường trả ⇒ không chặn


def test_cau_hinh_kiem_gia_tri(app_tt):
    assert (tt.cau_hinh()["gia_thang"], tt.cau_hinh()["gia_nam"], tt.cau_hinh()["gia_app_thang"], tt.cau_hinh()["gia_app_nam"]) \
        == (49_000, 490_000, 59_000, 590_000)             # giá Thanh chốt 20/10
    tt.ghi_cau_hinh({"gia_thang": 0})
    with pytest.raises(ValueError):
        tt.ghi_cau_hinh({"bat": True})                    # chưa có giá
    for sai in ({"gia_thang": -1}, {"gia_thang": "1000"}, {"gia_nam": -5}, {"gia_app_thang": True}, {"gia_app_nam": 1e3},
                {"dung_thu_ngay": 999}, {"giam": {"3": 95}}):
        with pytest.raises(ValueError):
            tt.ghi_cau_hinh(sai)
    _bat()
    assert tt.cau_hinh()["bat_luc"] == "2026-11-01"
    assert [g["so_tien"] for g in tt.bang_gia()] == [100_000, 270_000, 510_000, 490_000]     # kỳ 12 tháng = giá năm, không giảm %
    tt.ghi_cau_hinh({"bat": False})
    _qua(app_tt, 5)
    tt.ghi_cau_hinh({"bat": True})
    assert tt.cau_hinh()["bat_luc"] == "2026-11-01"       # bật lại giữ mốc ân hạn cũ


# ---------------------------------------------------------------- trạng thái

def test_dung_thu_an_han_hoc_vien_lop_mien(app_tt):
    _dn, chu, (na, bin_) = _phu_huynh()
    for i in (chu, na, bin_):                             # gia đình có từ trước ngày bật thu
        h = kho.doc_hv(i)
        h["tao_luc"] = "2026-09-01 10:00:00"
        kho._ghi_json(kho._p_hv(i), h)
    tt.ghi_cau_hinh({"an_han_ngay": 10, "dung_thu_ngay": 7})
    _bat()
    x = tt.trang_thai(na)
    assert x["trang_thai"] == "dung_thu" and x["den"] == "2026-11-11" and x["con_ngay"] == 10
    _qua(app_tt, 2)
    moi = kho.them_ho_so(chu, "Bông")                     # con thêm sau: theo gói cả nhà, KHÔNG mở đợt dùng thử mới
    h = kho.doc_hv(moi["id"])
    h["tao_luc"] = "2026-11-03 08:00:00"
    kho._ghi_json(kho._p_hv(moi["id"]), h)
    assert tt.trang_thai(moi["id"])["den"] == "2026-11-11"
    _qua(app_tt, 12)
    assert tt.trang_thai(na)["trang_thai"] == "het_han" and tt.bi_chan(na)
    # bản ghi không phải hồ sơ con (học thử giáo viên): không bao giờ bị chặn
    gv = kho.tao_gv("Cô Thử")
    hv = kho.hv_thu_cua_gv(gv)["id"]
    x = tt.trang_thai(hv)
    assert x["trang_thai"] == "mien" and tt.bi_chan(hv) is None
    # lớp «trả qua lớp» ⇒ miễn; quản trị miễn từng bé
    lop = kho.tao_lop("Lớp 3A", "tat_ca", 10)
    kho.gan_lop(na, [lop["ma"]])
    assert tt.trang_thai(na)["trang_thai"] == "het_han"
    tt.dat_lop_tra(lop["ma"], True)
    assert tt.trang_thai(na)["trang_thai"] == "mien" and tt.trang_thai(na)["lop_tra"] == lop["ma"]
    tt.dat_mien(bin_, True)
    assert tt.bi_chan(bin_) is None
    tt.dat_mien(bin_, False)
    assert tt.bi_chan(bin_)
    # bảng admin: theo phụ huynh có con (con và học thử giáo viên không có hàng riêng)
    bang = {x["hv"]: x for x in tt.bang_nguoi_hoc()}
    assert chu in bang and na not in bang and hv not in bang and bang[chu]["ten"] == "Chị Lan" and bang[chu]["so_con"] == 3


def test_cong_thang_theo_lich():
    assert tt.cong_thang(dt.date(2026, 1, 31), 1) == dt.date(2026, 2, 28)
    assert tt.cong_thang(dt.date(2027, 12, 15), 3) == dt.date(2028, 3, 15)
    assert tt.cong_thang(dt.date(2028, 1, 31), 1) == dt.date(2028, 2, 29)


# ---------------------------------------------------------------- webhook

def test_webhook_sai_khoa_va_payload_hong(app_tt):
    c = _tc(app_tt)
    assert _hook(c, _gd(1, 1000, "x"), khoa="sai").status_code == 401
    assert _hook(c, _gd(1, 1000, "x"), khoa=None).status_code == 401
    r = c.post("/api/sepay/webhook", content=json.dumps(_gd(1, 1000, "x")), headers={"Authorization": f"Bearer {KHOA}"})
    assert r.status_code == 401                            # sai kiểu header
    assert _hook(c, {"id": "abc"}).status_code == 400
    assert _hook(c, {**_gd(2, 1000, "x"), "transferType": "ra"}).status_code == 400
    assert c.post("/api/sepay/webhook", content=b"{hong", headers={"Authorization": f"Apikey {KHOA}"}).status_code == 400
    assert not kho._ds(kho.DU_LIEU / "tt_gd")
    r = c.post("/api/sepay/webhook", content=json.dumps(_gd(3, 1000, "x")), headers={"Authorization": f"apikey   {KHOA}"})
    assert r.status_code == 200 and r.json() == {"success": True, "ket_qua": "khong_khop"}


def test_luong_day_du_khop_trung_lech_cong_don(app_tt):
    dn, chu, (na, bin_) = _phu_huynh()
    _bat()
    c = _tc(app_tt)
    _dang_nhap(c, dn)
    r = c.get("/thanh-toan")
    assert r.status_code == 200 and "Gia hạn gói Premium gia đình" in r.text and "270.000 đ" in r.text
    assert "Gia hạn cho con nào?" not in r.text and 'name="hv"' not in r.text and "Từ con thứ 6" in r.text
    ma = _tao_don(c, 1)
    assert ma.startswith("AIIROB") and len(ma) == 12
    r = c.get(f"/thanh-toan/don/{ma}")
    assert r.status_code == 200 and "qr.sepay.vn/img?acc=0123456789&amp;bank=MBBank&amp;amount=100000&amp;des=" + ma in r.text
    assert c.get(f"/thanh-toan/don/{ma}/kiem").json()["trang_thai"] == "cho"
    # ngân hàng chèn chữ, đổi hoa thường, chèn dấu cách/gạch vào giữa mã
    lon = f"MBVCB.12345.{ma[:8].lower()}-{ma[8:]} chuyen tien hoc"
    r = _hook(c, _gd(101, 100_000, lon))
    assert r.status_code == 201 and r.json()["ket_qua"] == "khop"
    han1 = tt.doc_goi(chu)["han"]                         # gói ghi ở CHỦ, không ghi ở con
    assert han1 == "2026-12-08" and tt.doc_goi(na).get("han") is None   # còn dùng thử tới 08/11 ⇒ cộng nối từ đó
    assert c.get(f"/thanh-toan/don/{ma}/kiem").json()["trang_thai"] == "da_tra"
    assert "Đã kích hoạt" in c.get(f"/thanh-toan/don/{ma}").text
    # SePay gửi lại cùng id: không cộng thêm
    r = _hook(c, _gd(101, 100_000, lon))
    assert r.status_code == 200 and r.json()["ket_qua"] == "trung"
    assert tt.doc_goi(chu)["han"] == han1
    # giao dịch khác cùng mã đơn đã trả ⇒ chuyển trùng, không cộng
    assert _hook(c, _gd(102, 100_000, ma)).json()["ket_qua"] == "thua"
    assert tt.doc_goi(chu)["han"] == han1
    # đơn 3 tháng, chuyển thiếu ⇒ chờ xử lý, không kích hoạt; chuyển bù đủ ⇒ kích hoạt, cộng nối từ hạn cũ
    ma3 = _tao_don(c, 3)
    assert _hook(c, _gd(103, 200_000, ma3)).json()["ket_qua"] == "thieu"
    d = tt.doc_don(ma3)
    assert d["trang_thai"] == "cho_xu_ly" and d["da_nhan"] == 200_000 and tt.doc_goi(chu)["han"] == han1
    t = c.get(f"/thanh-toan/don/{ma3}").text
    assert "còn thiếu 70.000 đ" in t and "amount=70000" in t
    assert _hook(c, _gd(103, 200_000, ma3)).json()["ket_qua"] == "trung"     # gửi lại lần thiếu: không cộng 2 lần
    assert tt.doc_don(ma3)["da_nhan"] == 200_000
    assert _hook(c, _gd(104, 70_000, f"bu {ma3}")).json()["ket_qua"] == "khop"
    assert tt.doc_goi(chu)["han"] == "2027-03-08"
    # tiền ra: bỏ qua
    assert _hook(c, _gd(105, 50_000, ma3, transferType="out")).json()["ket_qua"] == "bo_qua"
    # gói gia đình: cả hai con cùng hiệu lực
    assert tt.trang_thai(na)["han"] == tt.trang_thai(bin_)["han"] == "2027-03-08"
    # đơn của người khác: không xem được
    dn2, _c2, (x,) = _phu_huynh("Anh Tú", ("Tí",))
    c2 = _tc(app_tt)
    _dang_nhap(c2, dn2)
    assert c2.get(f"/thanh-toan/don/{ma}").status_code == 404
    assert c2.get("/thanh-toan").status_code == 200                       # nhà Tú chỉ thấy gói nhà mình
    ma2 = _tao_don(c2, 1)
    assert tt.doc_don(ma2)["chu"] != chu and c.get(f"/thanh-toan/don/{ma2}").status_code == 404


def test_het_han_thi_cong_tu_hom_nay(app_tt):
    _dn, chu, (na,) = _phu_huynh(con=("Na",))
    _bat()
    _qua(app_tt, 40)                                     # hết dùng thử từ lâu
    assert tt.trang_thai(na)["trang_thai"] == "het_han"
    don = tt.tao_don(chu, 1)
    assert tt.nhan_gd(tt.doc_gd(_gd(7, 100_000, don["ma"])))["ket_qua"] == "khop"
    assert tt.doc_goi(chu)["han"] == "2027-01-11"         # hôm nay 11/12 + 1 tháng
    assert tt.trang_thai(na)["trang_thai"] == "hieu_luc"


def test_khong_khop_quan_tri_gan_tay_va_kich_hoat_tay(app_tt):
    _dn, chu, (na,) = _phu_huynh(con=("Na",))
    _bat()
    don = tt.tao_don(chu, 1)
    assert tt.nhan_gd(tt.doc_gd(_gd(8, 100_000, "chuyen tien hoc cho be Na")))["ket_qua"] == "khong_khop"
    assert tt.gan_gd(8, don["ma"])["ket_qua"] == "khop"
    with pytest.raises(ValueError):
        tt.gan_gd(8, don["ma"])                           # đã khớp rồi
    don2 = tt.tao_don(chu, 1)
    assert tt.nhan_gd(tt.doc_gd(_gd(9, 98_000, don2["ma"])))["ket_qua"] == "thieu"
    han = tt.doc_goi(chu)["han"]
    tt.kich_hoat_tay(don2["ma"], "thiếu phí ngân hàng")
    assert tt.doc_goi(chu)["han"] == tt.cong_thang(dt.date.fromisoformat(han), 1).isoformat()
    with pytest.raises(ValueError):
        tt.kich_hoat_tay(don2["ma"])
    tt.danh_dau_gd(9, "ok")
    assert json.loads(kho._doc(tt._p_gd(9)))["trang_thai"] == "da_xu_ly"


def test_xu_ly_do_dang_thi_lam_tiep(app_tt):
    """Lần trước chết giữa chừng (bản ghi giao dịch còn «moi») ⇒ SePay gửi lại thì xử lý tiếp, không coi là trùng."""
    _dn, chu, (na,) = _phu_huynh(con=("Na",))
    _bat()
    don = tt.tao_don(chu, 1)
    g = tt.doc_gd(_gd(11, 100_000, don["ma"]))
    luu_tru.ghi_neu_chua(tt._p_gd(11), kho.DU_LIEU, json.dumps({**g, "trang_thai": "moi"}))
    assert tt.nhan_gd(g)["ket_qua"] == "khop"
    assert tt.nhan_gd(g)["ket_qua"] == "trung"


def test_song_song_cung_id_chi_cong_mot_lan(app_tt):
    _dn, chu, (na,) = _phu_huynh(con=("Na",))
    _bat()
    don = tt.tao_don(chu, 1)
    g = tt.doc_gd(_gd(12, 100_000, don["ma"]))
    kq = []
    ts = [threading.Thread(target=lambda: kq.append(tt.nhan_gd(dict(g))["ket_qua"])) for _ in range(8)]
    for x in ts:
        x.start()
    for x in ts:
        x.join()
    assert kq.count("khop") == 1, kq
    assert len(tt.doc_goi(chu)["lich_su"]) == 1


# ---------------------------------------------------------------- chat + trang

def test_chat_het_han_chan_hoc_kem_link_van_xem_tien_do(app_tt):
    dn, chu, (na,) = _phu_huynh(con=("Na",))

    async def f(mong_chan):
        async with khach(app_tt) as c:
            tok = (await lay_token(c, dn))[0]["access_token"]
            r = await tool(c, tok, "start_lesson", {"lesson": "EN-T"})
            if mong_chan:
                t = r["content"][0]["text"]
                assert r["isError"] and "hết hạn" in t and "/goi" in t and "/thanh-toan" not in t and "VietQR" not in t and "Tiến độ vẫn giữ nguyên" in t
                assert not (await tool(c, tok, "show_progress"))["isError"]
                assert not (await tool(c, tok, "list_lessons"))["isError"]
                assert (await tool(c, tok, "start_review", {"lesson": "EN-T"}))["isError"]
            else:
                assert not r.get("isError"), r

    chay(f(False))                                      # tắt: học bình thường
    _bat()
    _qua(app_tt, 30)
    chay(f(True))
    tt.ghi_cau_hinh({"bat": False})                      # tắt công tắc ⇒ không chặn ai
    chay(f(False))
    tt.ghi_cau_hinh({"bat": True})
    tt.cong_han(chu, 1, nguon="test")
    chay(f(False))


def test_tai_khoan_mot_con_tra_cho_con_khong_cho_chinh_minh(app_tt):
    """Không còn học viên tự học (18/10 tối): tài khoản một con thì gói là của CON; phụ huynh không có gói."""
    dn = ma_cua("Anh Minh")
    chu, con = kho.doc_tk(dn)["hv"], kho.ds_ho_so(kho.doc_tk(dn)["hv"])[0]["id"]
    _bat()
    assert tt.nguoi_hoc_cua(chu) == [kho.doc_hv(con)]
    assert tt.trang_thai(con)["trang_thai"] == "dung_thu" and tt.trang_thai(chu)["trang_thai"] == "mien"


def test_trang_phu_huynh_hien_trang_thai_tung_con(app_tt):
    dn, chu, (na, bin_) = _phu_huynh()
    c = _tc(app_tt)
    _dang_nhap(c, dn)
    assert 'class="goi-hoc"' not in c.get("/phu-huynh").text        # tắt: không hiện gì
    _bat()
    tt.cong_han(na, 1, nguon="test")                      # gia hạn qua một con = gia hạn cả nhà
    t = c.get("/phu-huynh").text
    assert t.count('data-goi="hieu_luc"') == 2 and 'data-goi="het_han"' not in t
    _qua(app_tt, 60)                                      # quá hạn: cả nhà hết hạn, nút dẫn tới gói gia đình
    t = c.get("/phu-huynh").text
    assert t.count('data-goi="het_han"') == 2
    assert 'href="/thanh-toan"' in t and "Gia hạn gói gia đình để học tiếp" in t


def test_admin_ws_thu_tien(app_tt):
    _dn, chu, (na,) = _phu_huynh(con=("Na",))
    from starlette.testclient import TestClient
    c = TestClient(app_tt)
    assert c.post("/admin/dang-nhap", data={"mk": "mat-khau-admin"}, follow_redirects=False).status_code == 303
    with c.websocket_connect("wss://testserver/ws-admin") as ws:
        ws.send_json({"type": "tt_ds"})
        m = ws.receive_json()
        assert m["type"] == "tt_ds" and m["cau_hinh"]["bat"] is False and m["ngan_hang"]["so_tk"] == "0123456789"
        assert m["webhook"].endswith("/api/sepay/webhook") and m["khoa_webhook"] is True and "khoa" not in json.dumps(m["ngan_hang"])
        ws.send_json({"type": "tt_cau_hinh", "gia_thang": 0})
        assert ws.receive_json()["cau_hinh"]["gia_thang"] == 0
        ws.send_json({"type": "tt_cau_hinh", "bat": True})
        assert ws.receive_json()["type"] == "loi"           # chưa có giá
        ws.send_json({"type": "tt_cau_hinh", "gia_thang": 150_000, "gia_nam": 1_500_000, "gia_app_thang": 180_000,
                      "gia_app_nam": 1_800_000, "dung_thu_ngay": 5, "giam": {"3": 5}})
        m = ws.receive_json()
        assert m["cau_hinh"]["gia_thang"] == 150_000 and m["bang_gia"][1]["so_tien"] == 428_000
        assert (m["cau_hinh"]["gia_nam"], m["cau_hinh"]["gia_app_thang"], m["cau_hinh"]["gia_app_nam"]) == (1_500_000, 180_000, 1_800_000)
        assert m["bang_gia"][3]["so_tien"] == 1_500_000
        ws.send_json({"type": "tt_cau_hinh", "bat": True})
        assert ws.receive_json()["cau_hinh"]["bat"] is True
        ws.send_json({"type": "tt_gia_han", "hv": na, "den_ngay": "2027-01-31"})
        assert ws.receive_json()["text"].endswith("2027-01-31.")
        ws.send_json({"type": "tt_mien", "hv": chu, "mien": True})
        m = ws.receive_json()
        row = next(x for x in m["nguoi_hoc"] if x["hv"] == chu)                  # bảng theo PHỤ HUYNH
        assert row["trang_thai"] == "mien" and row["so_con"] == 1 and row["con"] == ["Na"]
        ws.send_json({"type": "tt_gan_gd", "id": 999, "ma": "AIIROBAAAAAA"})
        assert ws.receive_json()["type"] == "loi"


def test_phu_thu_tu_con_thu_6(app_tt):
    """Thanh 20/10: 1–5 con không phụ thu; từ con thứ 6 mỗi con +20.000đ/tháng (web), +25.000đ (app); sửa được."""
    c = tt.cau_hinh()
    assert (c["so_con_thuong"], c["gia_con_them"], c["them_app_phan_tram"]) == (5, 20_000, 25)
    assert tt.phu_thu(5)["tien_thang"] == 0
    assert tt.phu_thu(6) == {"tu_con": 6, "so_con_them": 1, "gia_con": 20_000, "tien_thang": 20_000}
    assert tt.phu_thu(8, nen="app")["tien_thang"] == 75_000
    tt.ghi_cau_hinh({"gia_con_them": 30_000, "so_con_thuong": 3, "them_app_phan_tram": 20})
    assert tt.phu_thu(5, nen="app") == {"tu_con": 4, "so_con_them": 2, "gia_con": 36_000, "tien_thang": 72_000}
    for sai in ({"gia_con_them": -1}, {"so_con_thuong": True}, {"them_app_phan_tram": 101}):
        with pytest.raises(ValueError):
            tt.ghi_cau_hinh(sai)


# ---------------------------------------------------------------- gói GIA ĐÌNH (Thanh 20/10)

def _nha_dong(n):
    return _phu_huynh("Chị Đông", tuple(f"Con{i}" for i in range(1, n + 1)))


def test_gia_dinh_7_con_don_1_thang_cong_phu_thu(app_tt):
    dn, chu, ids = _nha_dong(7)
    _bat(gia=49_000, giam={"3": 0, "6": 0, "12": 0})
    assert tt.phu_thu(7)["tien_thang"] == 40_000
    c = _tc(app_tt)
    _dang_nhap(c, dn)
    r = c.get("/thanh-toan")
    assert "Từ con thứ 6: thêm 20.000 đ/con/tháng" in r.text and "2 con × 20.000 đ = <b>40.000 đ/tháng</b>" in r.text
    ma = _tao_don(c, 1)
    d = tt.doc_don(ma)
    assert d["so_tien"] == 49_000 + 2 * 20_000 == 89_000 and d["hv"] == chu and d["so_con"] == 7 and d["phu_thu"] == 40_000
    assert f"amount=89000" in c.get(f"/thanh-toan/don/{ma}").text
    # thiếu phụ thu ⇒ chưa kích hoạt; đủ ⇒ gói của CHỦ hiệu lực cho cả 7 con
    assert _hook(c, _gd(201, 49_000, ma)).json()["ket_qua"] == "thieu"
    _qua(app_tt, 30)                                       # hết dùng thử
    assert all(tt.trang_thai(i)["trang_thai"] == "het_han" for i in ids)
    assert _hook(c, _gd(202, 40_000, ma)).json()["ket_qua"] == "khop"
    assert tt.doc_goi(chu)["han"]
    assert all(tt.trang_thai(i)["trang_thai"] == "hieu_luc" for i in ids)
    assert all(tt.doc_goi(i).get("han") is None for i in ids)
    assert tt.trang_thai_gd(chu)["trang_thai"] == "hieu_luc"
    # đơn 3 tháng: phụ thu × 3
    assert tt.tao_don(chu, 3)["so_tien"] == 3 * 49_000 + 3 * 40_000


def test_ky_12_thang_la_gia_nam_khong_giam(app_tt):
    _dn, chu, _ids = _nha_dong(2)
    _bat(gia=49_000, giam={"3": 0, "6": 0, "12": 50})
    assert tt.gia(12) == 490_000 and tt.tao_don(chu, 12)["so_tien"] == 490_000
    _dn, chu7, _ = _phu_huynh("Chị Bảy", tuple(f"B{i}" for i in range(7)))
    assert tt.tao_don(chu7, 12)["so_tien"] == 490_000 + 12 * 40_000
    tt.ghi_cau_hinh({"gia_nam": 0})                        # không đặt giá năm ⇒ tính như kỳ khác (có giảm %)
    assert tt.gia(12) == 294_000


def test_goi_cu_theo_con_van_duoc_tinh(app_tt):
    _dn, chu, (na, bin_) = _phu_huynh()
    _bat()
    _qua(app_tt, 40)                                       # hết dùng thử
    assert tt.trang_thai(na)["trang_thai"] == "het_han"
    tt._ghi_goi({"hv": na, "han": "2027-02-01", "lich_su": []})    # gói cũ theo con (mô hình trước 20/10)
    assert tt.trang_thai(na)["trang_thai"] == "hieu_luc" and tt.trang_thai(na)["han"] == "2027-02-01"
    assert tt.trang_thai(bin_)["trang_thai"] == "het_han"          # gói cũ chỉ của con đó
    assert tt.trang_thai_gd(chu)["han"] == "2027-02-01"
    # mua gói gia đình: cộng nối sau hạn cũ lớn nhất, không mất tiền ai đã trả
    g = tt.cong_han(chu, 1, nguon="test")
    assert g["han"] == "2027-03-01" and tt.trang_thai(bin_)["trang_thai"] == "hieu_luc"
    # hạn của chủ lớn hơn thì thắng
    tt.cong_han(chu, den_ngay="2028-01-01")
    assert tt.trang_thai(na)["han"] == "2028-01-01"
    # miễn ở chủ ⇒ cả nhà miễn; miễn theo con vẫn riêng từng con
    tt.dat_mien(chu, True)
    assert tt.trang_thai(na)["trang_thai"] == tt.trang_thai(bin_)["trang_thai"] == "mien"



# ---------------------------------------------------------------- race thanh toán (Codex P1 #165)

def _sau_phut(app, phut):
    app.dong_ho["t"] = app.dong_ho["t"] + dt.timedelta(minutes=phut)


@pytest.mark.parametrize("cho_chet", ["_ghi_goi", "_ghi_don"])
def test_kich_hoat_chet_giua_chung_lan_sepay_gui_lai_cong_han_dung_mot_lan(app_tt, monkeypatch, cho_chet):
    """Chết khi đang ghi gói (chưa cộng hạn) hoặc ngay sau khi cộng (chưa ghi đơn) ⇒ SePay gửi lại sau 60 s: hạn được cộng ĐÚNG một lần.
    Bản cũ ghi cờ tt_kich TRƯỚC khi cộng ⇒ chết ở _ghi_goi là đơn «đã trả» mà gia đình không được cộng hạn."""
    _dn, chu, (na,) = _phu_huynh(con=("Na",))
    _bat()
    don = tt.tao_don(chu, 1)
    g = tt.doc_gd(_gd(21, 100_000, don["ma"]))
    that = getattr(tt, cho_chet)
    lan = {"n": 0}

    def hong(*a, **k):
        lan["n"] += 1
        if lan["n"] == 1:
            raise OSError("Redis mất kết nối")
        return that(*a, **k)
    monkeypatch.setattr(tt, cho_chet, hong)
    with pytest.raises(OSError):
        tt.nhan_gd(dict(g))
    han_sau_loi = tt.doc_goi(chu).get("han")
    _sau_phut(app_tt, 2)                                  # bản ghi giao dịch còn «moi» quá 60 s ⇒ xử lý tiếp
    assert tt.nhan_gd(dict(g))["ket_qua"] == "khop"
    goi = tt.doc_goi(chu)
    assert [x["nguon"] for x in goi["lich_su"]] == [f"don:{don['ma']}"], goi["lich_su"]
    assert goi["han"] == "2026-12-08" and (han_sau_loi is None or han_sau_loi == goi["han"])
    assert tt.doc_don(don["ma"])["trang_thai"] == "da_tra"
    assert tt.nhan_gd(dict(g))["ket_qua"] == "trung"
    assert len(tt.doc_goi(chu)["lich_su"]) == 1


def test_hai_giao_dich_cung_don_khong_mat_lan_tra_khi_don_doc_cu(app_tt):
    """Giao dịch 2 cầm bản đơn đọc TRƯỚC khi giao dịch 1 ghi (hai request song song): vẫn cộng dồn đủ 2 lần chuyển."""
    _dn, chu, _ids = _phu_huynh()
    _bat()
    don = tt.tao_don(chu, 3)                              # 270.000 đ
    cu = tt.doc_don(don["ma"])                            # request 2 đọc đơn lúc này
    assert tt.ap_vao_don(tt.doc_gd(_gd(31, 100_000, don["ma"])), tt.doc_don(don["ma"]))["ket_qua"] == "thieu"
    assert tt.ap_vao_don(tt.doc_gd(_gd(32, 170_000, don["ma"])), cu)["ket_qua"] == "khop"
    d = tt.doc_don(don["ma"])
    assert d["da_nhan"] == 270_000 and d["gd"] == [31, 32] and d["trang_thai"] == "da_tra"
    # cùng kiểu với đơn đã trả: giao dịch thứ ba cầm bản đơn cũ (chưa trả) vẫn bị coi là chuyển trùng, không cộng hạn lần nữa
    han = tt.doc_goi(chu)["han"]
    assert tt.ap_vao_don(tt.doc_gd(_gd(33, 270_000, don["ma"])), cu)["ket_qua"] == "thua"
    assert tt.doc_goi(chu)["han"] == han


def test_dang_co_khoa_thi_bao_ban_khong_ghi_de(app_tt, monkeypatch):
    """Khoá theo đơn / theo gia đình đang bị request khác giữ ⇒ báo bận (webhook lỗi, SePay gửi lại), không đọc-sửa-ghi chồng."""
    _dn, chu, (na,) = _phu_huynh(con=("Na",))
    _bat()
    monkeypatch.setattr(tt, "KHOA_CHO_S", 0.2)
    don = tt.tao_don(chu, 1)
    assert luu_tru.dat_neu_chua(f"tt_khoa:don:{don['ma']}", 30)
    with pytest.raises(RuntimeError, match="bận"):
        tt.ap_vao_don(tt.doc_gd(_gd(41, 100_000, don["ma"])), don)
    assert tt.doc_don(don["ma"]).get("da_nhan") in (None, 0)
    luu_tru.bo_tam(f"tt_khoa:don:{don['ma']}")
    assert luu_tru.dat_neu_chua(f"tt_khoa:goi:{chu}", 30)
    with pytest.raises(RuntimeError, match="bận"):
        tt.cong_han(chu, 1, nguon="quan_tri")
    luu_tru.bo_tam(f"tt_khoa:goi:{chu}")
    assert tt.cong_han(chu, 1, nguon="quan_tri")["lich_su"][-1]["nguon"] == "quan_tri"
    assert tt.ap_vao_don(tt.doc_gd(_gd(41, 100_000, don["ma"])), don)["ket_qua"] == "khop"   # khoá đã nhả ⇒ chạy bình thường


def test_song_song_nhieu_giao_dich_cung_don_va_nhieu_don_cung_gia_dinh(app_tt):
    """Race THẬT bằng luồng: 6 lần chuyển khác id cùng một đơn + 4 đơn khác của cùng gia đình, tới cùng lúc.
    Không mất lần trả nào (da_nhan đủ), đơn đầu kích hoạt một lần, mỗi đơn cộng hạn đúng một lần, không lần nào lỗi."""
    _dn, chu, (na,) = _phu_huynh(con=("Na",))
    _bat()
    don = tt.tao_don(chu, 3)                              # 270.000 đ = 6 x 45.000
    khac = [tt.tao_don(chu, 1) for _ in range(4)]
    viec = [tt.doc_gd(_gd(500 + i, 45_000, don["ma"])) for i in range(6)]
    viec += [tt.doc_gd(_gd(600 + i, 100_000, d["ma"])) for i, d in enumerate(khac)]
    kq, loi = [], []
    rao = threading.Barrier(len(viec))

    def chay_mot(g):
        try:
            rao.wait()
            kq.append(tt.nhan_gd(dict(g))["ket_qua"])
        except Exception as e:                            # noqa: BLE001
            loi.append(repr(e))
    ts = [threading.Thread(target=chay_mot, args=(g,)) for g in viec]
    for x in ts:
        x.start()
    for x in ts:
        x.join()
    assert not loi, loi
    d = tt.doc_don(don["ma"])
    assert d["da_nhan"] == 270_000 and sorted(d["gd"]) == list(range(500, 506)) and d["trang_thai"] == "da_tra"
    assert kq.count("khop") == 5 and kq.count("thieu") == 5, kq
    nguon = sorted(x["nguon"] for x in tt.doc_goi(chu)["lich_su"])
    assert nguon == sorted(f"don:{x['ma']}" for x in [don, *khac]), nguon


def test_huy_don_cho_khoa_don_khong_de_len_don_vua_kich_hoat(app_tt):
    """VIỆC 3: quản trị huỷ đơn đúng lúc tiền về. `huy_don` trước đây đọc–sửa–ghi KHÔNG khoá ⇒ bản «huy» đọc trước khi webhook ghi
    «da_tra» đè lên đơn vừa kích hoạt (gói đã cộng mà đơn hiện «đã huỷ»). Nay nó chờ khoá theo đơn và đọc lại trong khoá."""
    _dn, chu, _con = _phu_huynh(con=("Na",))
    _bat()
    don = tt.tao_don(chu, 1)
    kq = {}

    def huy():
        try:
            kq["don"] = tt.huy_don(don["ma"])
        except ValueError as e:
            kq["loi"] = str(e)
    with tt._khoa(f"don:{don['ma']}"):                    # webhook đang giữ khoá đơn này
        t = threading.Thread(target=huy)
        t.start()
        t.join(0.5)
        assert t.is_alive(), "huy_don phải chờ khoá theo đơn, không ghi ngay"
        assert tt._ap_vao_don(tt.doc_gd(_gd(701, 100_000, don["ma"])), tt.doc_don(don["ma"]), "")["ket_qua"] == "khop"
    t.join(15)
    assert kq.get("loi") == "Đơn đã kích hoạt, không huỷ được"
    assert tt.doc_don(don["ma"])["trang_thai"] == "da_tra"


def test_giao_dich_toi_sau_khi_don_bi_huy_trong_luc_cho_khoa_khong_kich_hoat(app_tt):
    """`_khop` kiểm «huy» trên bản đọc TRƯỚC khoá; đơn bị huỷ trong lúc giao dịch chờ khoá thì bản đọc lại trong khoá phải chặn: không
    kích hoạt đơn đã huỷ, giao dịch vào hàng «không khớp» (quản trị gắn tay / hoàn tiền), gói không cộng."""
    _dn, chu, _con = _phu_huynh(con=("Na",))
    _bat()
    don = tt.tao_don(chu, 1)
    cu = tt.doc_don(don["ma"])                            # bản giao dịch đọc lúc đơn còn «cho»
    han_truoc = tt.doc_goi(chu).get("han")
    tt.huy_don(don["ma"])
    g = tt.doc_gd(_gd(702, 100_000, don["ma"]))
    assert tt.ap_vao_don(g, cu)["ket_qua"] == "khong_khop"
    assert tt.doc_don(don["ma"])["trang_thai"] == "huy" and tt.doc_goi(chu).get("han") == han_truoc
    assert json.loads(kho._doc(tt._p_gd(702)))["trang_thai"] == "khong_khop"
    with pytest.raises(ValueError, match="đã huỷ"):
        tt.kich_hoat_tay(don["ma"])
