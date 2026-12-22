"""#285 Báo cáo học tập tuần (`bao_cao.py`, GET /api/m/con/:id/bao-cao): biên tuần giờ VN, cộng nhiều khoá, trạng thái từng buổi, chỉ đọc."""
import datetime as dt
import json
import pathlib

import pytest

import bao_cao
import goi_prompt
import kho
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)
from test_goi_prompt import MAU
from test_hoc_app import _con, _seed_kt
from test_noi_chuyen import GT, _App, _env, aiigrow  # noqa: F401  (fixture)

VN = dt.timezone(dt.timedelta(hours=7))
T4 = dt.datetime(2026, 12, 23, 9, 0, tzinfo=VN)


def _tk(buoi, luc, **k):
    return {"id": f"tk{buoi}{luc[8:10]}{luc[11:13]}", "buoi": buoi, "ban": k.pop("ban", 1), "lan": 0, "tong": 2, "chuDe": "x", "luc": luc, "giay": 600, "diem": 40, "soMuc": 4,
            "soXong": 3, "nhanXet": "Na học tốt.", **k}


def _ghi(hv, ma, *ds, **k):
    kho._ghi_json(kho._p_td(hv, ma), {**kho.doc_td(hv, ma), "noi_chuyen_xong": list(ds), **k})


def _bc(a, tok=None):
    return a.c.get(f"/api/m/con/{a.id}/bao-cao", headers=_h(tok or a.tok))


@pytest.mark.parametrize("luc,tu", [
    (dt.datetime(2026, 12, 20, 23, 30, tzinfo=VN), "2026-12-14"), (dt.datetime(2026, 12, 21, 0, 30, tzinfo=VN), "2026-12-21"),
    (dt.datetime(2026, 12, 20, 17, 30, tzinfo=dt.timezone.utc), "2026-12-21")])
def test_tuan_gio_viet_nam(luc, tu):
    assert bao_cao.tuan_nay(luc)[0] == tu


@pytest.mark.parametrize("x,nhan", [((0, 0, 0), None), ((4, 4, 1), "Rất tự tin"), ((4, 4, 2), "Tự tin"), ((3, 4, 1), "Tự tin"), ((6, 10, 9), "Tự tin"), ((1, 4, 3), "Cần luyện thêm")])
def test_muc_tu_tin(x, nhan):
    assert bao_cao.tu_tin(*x) == nhan


def test_chua_hoc_roi_hoc_that_mot_buoi(ung_dung, aiigrow):
    with _tc(ung_dung) as c:
        a = _App(c)
        x = _bc(a).json()
        assert x["tuan"] | {"tu": "", "den": ""} == {"tu": "", "den": "", "soBuoi": 0, "buoi": None, "diem": 0, "diemTong": 0, "soXong": 0, "soMuc": 0,
                                                     "phut": 0, "buoiThieuPhut": 0, "buoiThieuDiem": 0, "tuTin": None}
        assert x["nhanXet"] is None and [b["trangThai"] for b in x["khoa"][0]["buoiCuaKhoa"]] == ["sap-hoc", "chua-mo"]
        for cau in ("Hello Rob", "this is my", "This is my mom.", "This is my father.", "I love my family."):
            r = a.noi(cau).json()
        assert r["xongBuoi"]
        truoc = kho.doc_td(a.id, "EN-BE")
        x = _bc(a).json()
        assert (x["tuan"]["soBuoi"], x["tuan"]["buoi"], x["tuan"]["soXong"], x["tuan"]["soMuc"], x["tuan"]["diem"], x["tuan"]["tuTin"]) == (1, 1, 4, 4, 40, "Rất tự tin")
        assert x["tuan"]["diemTong"] >= 40 and x["chon"] == "EN-BE"
        assert x["nhanXet"]["canRen"] == ["This is my mom."] and len(x["nhanXet"]["diemTot"]) == 2 and x["nhanXet"]["baMeThu"] == "Hỏi con «Who is this?»"
        assert [(b["so"], b["trangThai"], b["diem"]) for b in x["khoa"][0]["buoiCuaKhoa"]] == [(1, "xong", 40), (2, "sap-hoc", None)]
        assert kho.doc_td(a.id, "EN-BE") == truoc                                                    # chỉ đọc
        khac = _dk(c, ten="Nhà khác", dn="khac@gmail.com")["token"]
        assert _bc(a, khac).status_code == 404 and c.get(f"/api/m/con/{a.id}/bao-cao").status_code == 401


def test_hai_khoa_bien_tuan_va_buoi_cu(ung_dung, monkeypatch):
    with _tc(ung_dung) as c:
        a = _App(c)
        kho.ghi_sp({"ma": "EN-HAI", "ten": "Khoá hai", "master_prompt": "Bé.", "giaotrinh": GT})
        kho.xuat_ban("EN-HAI")
        assert c.post(f"/api/m/con/{a.id}/khoa", json={"ma": "EN-HAI"}, headers=_h(a.tok)).status_code == 200
        ban = kho.giao_trinh_cho(a.id, "EN-HAI")[1]
        con = kho.doc_hv(a.id)
        _ghi(a.id, "EN-BE", _tk(1, "2026-12-20 23:30:00", ban=ban), _tk(2, "2026-12-21 00:30:00", ban=ban), ban=ban, xong=True)
        _ghi(a.id, "EN-HAI", _tk(1, "2026-12-22 08:00:00", ban=ban, soXong=4, giay=0,
                                 cauCon=[{"id": "1", "cau": "Hi", "xong": True, "boQua": False, "noiLai": 0, "goiY": True}]), ban=ban, nut_i=0)
        x = bao_cao.bao_cao(con, T4)
        t = x["tuan"]
        assert (t["tu"], t["den"], t["soBuoi"], t["buoi"], t["soXong"], t["soMuc"], t["diem"], t["phut"]) == ("2026-12-21", "2026-12-27", 2, None, 7, 8, 80, 11)
        assert (x["nhanXet"]["khoa"], x["nhanXet"]["canRen"], x["nhanXet"]["diemTot"]) == ("Khoá hai", ["Hi"], [])
        assert [k["d"]["ma"] for k in x["khoa"]] == ["EN-BE", "EN-HAI"] and x["chon"] == "EN-HAI"
        assert all(b["trangThai"] == "xong" for b in x["khoa"][0]["buoiCuaKhoa"])                       # khoá xong hết: không có buổi «sắp học»
        sau = bao_cao.bao_cao(con, T4 + dt.timedelta(days=7))
        assert sau["tuan"]["soBuoi"] == 0 and sau["nhanXet"] is None and sau["khoa"] == x["khoa"]        # tuần mới về 0, tiến độ giữ nguyên
        cu = bao_cao.bao_cao(con, T4 - dt.timedelta(days=7))["nhanXet"]                                 # buổi cũ không có cauCon
        assert cu["chu"] == "Na học tốt." and cu["diemTot"] == cu["canRen"] == []


# ---------------------------------------------------------------- #307: buổi xong bằng «Luyện từng câu mẫu»

def _luyen(a, toi_buoi=1, sai_truoc=()):
    """Đi hết buổi bằng đường luyện từng câu (`tra-loi`) → tổng điểm nhận được."""
    u, tong = f"/api/m/con/{a.id}/hoc", 0
    for _ in range(60):
        b = a.c.get(u, headers=_h(a.tok)).json()["buoc"]
        if not b or b["buoi"]["so"] > toi_buoi:
            return tong
        for s in (["xyz"] if b["mauCauGoc"] in sai_truoc and b["vai"] == "moi" else []) + [b["mauCau"]]:
            r = a.c.post(f"{u}/tra-loi", json={"nodeId": b["nodeId"], "traLoi": s}, headers=_h(a.tok)).json()
            tong += r["diemThuong"]["cong"]
    raise AssertionError("không xong buổi")


def _noi_het(a):
    for cau in ("Hello Rob", "This is my mom.", "This is my father.", "I love my family."):
        r = a.noi(cau).json()
    assert r["xongBuoi"]


def test_chi_luyen_tung_cau_van_tinh_la_mot_buoi(ung_dung, aiigrow):
    with _tc(ung_dung) as c:
        a = _App(c)
        diem = _luyen(a, sai_truoc=("This is my mom.",))
        x = _bc(a).json()
        t = x["tuan"]
        assert (t["soBuoi"], t["buoi"], t["soXong"], t["soMuc"], t["phut"], t["buoiThieuPhut"], t["buoiThieuDiem"]) == (1, 1, 4, 4, 0, 1, 0)
        assert t["diem"] == diem == t["diemTong"] and t["tuTin"] == "Rất tự tin" and x["nhanXet"] is None
        assert [(b["trangThai"], b["diem"]) for b in x["khoa"][0]["buoiCuaKhoa"]] == [("xong", diem), ("sap-hoc", None)]


def test_luyen_va_noi_chuyen_cong_chung_khong_dem_doi(ung_dung, aiigrow):
    with _tc(ung_dung) as c:
        a = _App(c)
        _noi_het(a)
        diem = _luyen(a, 2)
        t = _bc(a).json()["tuan"]
        assert (t["soBuoi"], t["soXong"], t["soMuc"], t["diem"], t["buoiThieuPhut"]) == (2, 8, 8, 40 + diem, 1) and t["phut"] >= 1
        assert _bc(a).json()["nhanXet"]["buoi"] == 1                                  # nhận xét từ buổi nói chuyện
        c.post(f"/api/m/con/{a.id}/hoc/tra-loi", json={"hocLai": True}, headers=_h(a.tok))
        x = _bc(a).json()
        assert x["tuan"] == t and x["khoa"][0]["buoiCuaKhoa"][0]["trangThai"] == "sap-hoc"      # học lại không làm mất buổi đã xong trong tuần
        _luyen(a)
        assert _bc(a).json()["tuan"]["soBuoi"] == 3


def test_noi_do_roi_luyen_khong_dem_doi_va_khong_doan_diem(ung_dung, aiigrow):
    with _tc(ung_dung) as c:
        a = _App(c)
        a.noi("Hello Rob")
        assert _bc(a).json()["tuan"]["soBuoi"] == 0
        _luyen(a)
        assert _bc(a).json()["tuan"]["soBuoi"] == 1


def _luot(nut, luc, nhan="dung", **k):
    return {"luc": luc, "nut": nut, "nguoi": "x", "nhan": nhan, "ban": 1, "cach": "app", "giong": 1.0, **k}


def test_du_lieu_cu_lay_ngay_tu_luot_va_ghi_ro_khong_co(ung_dung):
    """Buổi luyện trước #307: ngày thật từ lượt; phút và điểm không có thì đếm là thiếu. Câu ôn về sau không kéo buổi cũ sang tuần này."""
    with _tc(ung_dung) as c:
        a = _App(c)
        ban = kho.giao_trinh_cho(a.id, "EN-BE")[1]
        luot = [_luot(f"b1-{i}", "2026-12-20 23:30:00") for i in (1, 2, 3, 4)] + [_luot("b1-1", "2026-12-22 08:00:00", on_tap=True)]
        luot += [_luot("b2-1", "2026-12-21 00:20:00", "sai"), *[_luot(f"b2-{i}", "2026-12-21 00:30:00") for i in (1, 2, 3, 4)]]
        _ghi(a.id, "EN-BE", ban=ban, xong=True, luot=[{**l, "ban": ban} for l in luot])
        con = kho.doc_hv(a.id)
        x = bao_cao.bao_cao(con, T4)
        t = x["tuan"]
        assert (t["soBuoi"], t["buoi"], t["soXong"], t["soMuc"], t["diem"], t["phut"], t["buoiThieuPhut"], t["buoiThieuDiem"]) == (1, 2, 4, 4, 0, 0, 1, 1)
        assert [(b["trangThai"], b["diem"]) for b in x["khoa"][0]["buoiCuaKhoa"]] == [("xong", None)] * 2
        assert bao_cao.bao_cao(con, T4 - dt.timedelta(days=7))["tuan"]["buoi"] == 1


def test_noi_lech_roi_noi_lai_duoc_van_la_cau_noi_duoc(ung_dung, aiigrow):
    """Câu hỏi ở #285: % đúng là kết quả cuối theo thiết kế; nói lệch hạ mức tự tin và vào «Cần rèn thêm», bỏ qua mới hạ %."""
    with _tc(ung_dung) as c:
        a = _App(c)
        for cau in ("Hello Rob", "this is my", "This is my mom.", "this is my", "This is my father.", "I love my family."):
            a.noi(cau)
        x = _bc(a).json()
        assert (x["tuan"]["soXong"], x["tuan"]["soMuc"], x["tuan"]["tuTin"]) == (4, 4, "Tự tin")
        assert x["nhanXet"]["canRen"] == ["This is my mom.", "This is my dad."]


def _nha(c, ma):
    """Một nhà mới, một con học khoá `ma` → (con, token, đường học)."""
    tok = _dk(c)["token"]
    id_ = _con(c, tok, ma=ma)
    return id_, tok, f"/api/m/con/{id_}/hoc"


def _bc_con(c, id_, tok):
    return c.get(f"/api/m/con/{id_}/bao-cao", headers=_h(tok)).json()


def _hoc_lai(c, u, tok):
    assert c.post(f"{u}/tra-loi", json={"hocLai": True}, headers=_h(tok)).status_code == 200


def test_khoa_soan_san_khuon_8_giai_doan_tinh_la_mot_buoi(ung_dung):
    """«Khách sạn A1» khai `giai_doan` ⇒ cả khoá là MỘT buổi (`khuon_buoi.chia_buoi`); luyện từng câu xong phải ra 1 buổi, không phải 0."""
    sp = json.loads((pathlib.Path(__file__).parent / "du_lieu/san_pham/EN-KS.json").read_text("utf-8"))
    kho.ghi_sp({"ma": "KS-A1", **{k: sp[k] for k in ("ten", "master_prompt", "giaotrinh")}})
    kho.xuat_ban("KS-A1")
    with _tc(ung_dung) as c:
        id_, tok, u = _nha(c, "KS-A1")

        def hoc():
            tong = 0
            while b := c.get(u, headers=_h(tok)).json()["buoc"]:
                assert _bc_con(c, id_, tok)["tuan"]["soBuoi"] == lan                # chưa xong thì chưa tính
                tong += c.post(f"{u}/tra-loi", json={"nodeId": b["nodeId"], "traLoi": b["mauCau"]}, headers=_h(tok)).json()["diemThuong"]["cong"]
            return tong
        lan = 0
        diem = hoc()
        t = _bc_con(c, id_, tok)["tuan"]
        assert (t["soBuoi"], t["buoi"], t["soXong"], t["soMuc"], t["diem"], t["buoiThieuPhut"], t["buoiThieuDiem"]) == (1, 1, 6, 6, diem, 1, 0) and diem
        _hoc_lai(c, u, tok)
        assert _bc_con(c, id_, tok)["tuan"] == t
        lan = 1
        hoc()
        assert _bc_con(c, id_, tok)["tuan"]["soBuoi"] == 2


def test_khoa_kien_thuc_moi_phan_xong_la_mot_buoi(ung_dung):
    _seed_kt()
    nut = kho.doc_sp("TC-CB")["giaotrinh"]["nut"]
    with _tc(ung_dung) as c:
        id_, tok, u = _nha(c, "TC-CB")

        def nop(n, d, tl):
            return c.post(f"{u}/tra-loi", json={"nodeId": n["id"], "checkpointId": d["id"], "traLoi": tl}, headers=_h(tok)).json()

        def dap(d):
            tl = d["dap_an"]
            if d["loai"] == "dien_cho_trong":
                tl = (tl.get("vi") or next(iter(tl.values()))) if isinstance(tl, dict) else tl
                return tl[0] if isinstance(tl, list) else tl
            return str(tl) if d["loai"] == "tinh_so" else tl
        tong = 0
        for i, n in enumerate(nut):
            for j, d in enumerate(n["diem_kiem"]):
                assert _bc_con(c, id_, tok)["tuan"]["soBuoi"] == i                  # phần dở chưa tính
                if j == 0 and d["loai"] == "tinh_so":
                    assert nop(n, d, "1")["dung"] is False
                tong += nop(n, d, dap(d))["diemThuong"]["cong"]
        t = _bc_con(c, id_, tok)["tuan"]
        # khoá kiến thức không có câu mẫu ⇒ không vào «Đúng câu mẫu»
        assert (t["soBuoi"], t["diem"], t["soMuc"], t["tuTin"], t["buoiThieuPhut"], t["buoiThieuDiem"]) == (len(nut), tong, 0, None, len(nut), 0)
        _hoc_lai(c, u, tok)
        assert _bc_con(c, id_, tok)["tuan"] == t
        for d in nut[0]["diem_kiem"]:
            nop(nut[0], d, dap(d))
        assert _bc_con(c, id_, tok)["tuan"]["soBuoi"] == len(nut) + 1


def test_khoa_kien_thuc_lay_ngay_xong_that_va_lam_lai_khong_keo_sang_tuan_nay(ung_dung):
    _seed_kt()
    n = kho.doc_sp("TC-CB")["giaotrinh"]["nut"][0]
    dk = [d["id"] for d in n["diem_kiem"]]
    with _tc(ung_dung) as c:
        id_, _tok, _u = _nha(c, "TC-CB")
        ban = kho.giao_trinh_cho(id_, "TC-CB")[1]
        l = lambda d, luc: {"luc": luc, "nut": n["id"], "nhan": "dung", "ban": ban, "cach": "app", "kieu": "diem_kiem", "diem_kiem": d}  # noqa: E731
        luot = [l(d, "2026-12-20 23:30:00") for d in dk] + [l(dk[0], "2026-12-22 08:00:00")]
        kho._ghi_json(kho._p_td(id_, "TC-CB"), {**kho.doc_td(id_, "TC-CB"), "ban": ban, "nut_i": 1, "luot": luot,
                                                "kt": {n["id"]: {"dat": dk, "sai_lien": 0, "nop": len(luot)}}})
        con = kho.doc_hv(id_)
        assert bao_cao.bao_cao(con, T4)["tuan"]["soBuoi"] == 0
        cu = bao_cao.bao_cao(con, T4 - dt.timedelta(days=7))["tuan"]
        assert (cu["soBuoi"], cu["diem"], cu["buoiThieuDiem"]) == (1, 0, 1)          # điểm trước bản này không ghi theo lượt ⇒ thiếu, không đoán


def test_goi_giao_trinh_moi_ngay_xong_la_mot_buoi(ung_dung, monkeypatch):
    import gia_su
    monkeypatch.setattr(gia_su, "da_hoi", lambda *a: True)
    goi_prompt.luu("DE-BC", "German A1", goi_prompt.tach(MAU))
    with _tc(ung_dung) as c:
        id_, tok, u = _nha(c, "DE-BC")
        sp = kho.doc_sp("DE-BC")
        xong = lambda so: c.post(f"{u}/tra-loi", json={"nodeId": f"ngay-{so}", "xongNgay": True}, headers=_h(tok)).json()  # noqa: E731
        assert xong(1)["xongBuoi"]
        t = _bc_con(c, id_, tok)["tuan"]
        assert (t["soBuoi"], t["buoi"], t["diem"], t["soMuc"], t["buoiThieuPhut"], t["buoiThieuDiem"]) == (1, 1, 50, 0, 1, 0)
        goi_prompt.ghi_ket_qua(id_, sp, 1, True, "PASSED", "ôn ngày cũ", "")          # ôn lại ngày cũ, ôn tập phụ, chưa đạt: không phải buổi mới
        goi_prompt.ghi_ket_qua(id_, sp, 2, True, "PASSED", "ôn phụ", "", extra=1)
        goi_prompt.ghi_ket_qua(id_, sp, 2, False, "REPEAT", "chưa đạt", "")
        assert _bc_con(c, id_, tok)["tuan"] == t
        goi_prompt.ghi_ket_qua(id_, sp, 2, True, "PASSED", "đạt", "")                 # xong qua ChatGPT: tính buổi, không có điểm app
        assert xong(3)["xongKhoa"]
        t = _bc_con(c, id_, tok)["tuan"]
        assert (t["soBuoi"], t["diem"], t["buoiThieuDiem"]) == (3, 100, 1)
        goi_prompt.ghi_ket_qua(id_, sp, 3, True, "PASSED", "ôn ngày cuối", "")
        assert _bc_con(c, id_, tok)["tuan"] == t
        _hoc_lai(c, u, tok)
        assert _bc_con(c, id_, tok)["tuan"] == t
        xong(1)
        assert _bc_con(c, id_, tok)["tuan"]["soBuoi"] == 4


def test_goi_du_lieu_cu_khong_co_dau_tien(ung_dung):
    """Lượt gói ghi trước bản này không nói buổi nào đẩy ngày ⇒ lần đạt đầu của mỗi ngày, bỏ thẻ ôn tập phụ."""
    sp = {"ma": "X", "kieu": goi_prompt.KIEU, "ban": 1, "giaotrinh": {"nut": [{"id": "ngay-1"}, {"id": "ngay-2"}]}}
    kho.ghi_sp({"ten": "X", **sp})
    l = lambda so, luc, nhan="dung": {"nut": f"ngay-{so}", "nhan": nhan, "luc": luc}  # noqa: E731
    td = {"ban": 1, "goi": {"ngay": 2, "the": [{"ngay": 1, "luc": "2026-12-20 09:00:00", "phu": 1}]},
          "luot": [l(1, "2026-12-20 08:00:00", "sai"), l(1, "2026-12-20 09:00:00"), l(1, "2026-12-21 08:00:00"), l(1, "2026-12-22 08:00:00")]}
    assert [(b["buoi"], b["luc"], b["diem"]) for b in bao_cao.buoi_luyen("X", td)] == [(1, "2026-12-21 08:00:00", None)]


def test_khoa_khong_phai_bai_noi_khong_bi_chia_buoi(ung_dung, monkeypatch):
    with _tc(ung_dung) as c:
        a = _App(c)
        _luyen(a)
        td = kho.doc_td(a.id, "EN-BE")
        assert len(bao_cao.buoi_luyen("EN-BE", td)) == 1
        monkeypatch.setattr(bao_cao.hoc_app, "loai_cua", lambda sp: "kien_thuc")
        assert bao_cao.buoi_luyen("EN-BE", td) == [] == bao_cao.buoi_luyen("KHONG-CO", td)
