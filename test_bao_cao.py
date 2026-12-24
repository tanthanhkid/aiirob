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


@pytest.mark.parametrize("x,nhan", [((0, 0, 0), None), ((4, 4, 1), "Rất tự tin"), ((4, 4, 2), "Cần luyện thêm"), ((3, 4, 1), "Tự tin"), ((9, 9, 4), "Tự tin"), ((9, 9, 5), "Cần luyện thêm"), ((6, 10, 9), "Cần luyện thêm"), ((1, 4, 3), "Cần luyện thêm")])
def test_muc_tu_tin(x, nhan):
    assert bao_cao.tu_tin(*x) == nhan


def test_chua_hoc_roi_hoc_that_mot_buoi(ung_dung, aiigrow):
    with _tc(ung_dung) as c:
        a = _App(c)
        x = _bc(a).json()
        assert x["tuan"] | {"tu": "", "den": ""} == {"tu": "", "den": "", "soBuoi": 0, "buoi": None, "diem": 0, "diemTong": 0, "soXong": 0, "soMuc": 0,
                                                     "phut": 0, "buoiThieuPhut": 0, "buoiThieuDiem": 0, "tuTin": None, "dungLanDau": 0, "cauOn": [], "onDuoc": True}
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
        assert (x["tuan"]["soXong"], x["tuan"]["soMuc"], x["tuan"]["tuTin"]) == (4, 4, "Cần luyện thêm")      # 2/4 câu phải nói lại (#324)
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


# ---------------------------------------------------------------- #324: đúng ngay lần đầu, câu nên ôn, thời gian luyện

def _td_9(sai, nghi=0, **k):
    """Tiến độ một bài nói 9 câu (3 buổi) đã xong: câu thứ i sai `sai.get(i, 0)` lần rồi mới đúng, mỗi lượt cách nhau 20 giây; `nghi` = giây nghỉ thêm
    trước câu thứ hai."""
    luc, luot = dt.datetime(2026, 12, 22, 8, 0, 0), []
    for i in range(9):
        for nhan in ["sai"] * sai.get(i, 0) + ["dung"]:
            luc += dt.timedelta(seconds=20 + (nghi if i == 1 and nhan == "dung" else 0))
            luot.append(_luot(f"c{i}", str(luc)))
            luot[-1]["nhan"] = nhan
    return {"ban": 1, "xong": True, "luot": luot, **k}


def _tuan_9(monkeypatch, td):
    """Báo cáo tuần của con chỉ học khoá 9 câu đó."""
    import trang_phu_huynh as tph
    gt = {"nut": [{"id": f"c{i}", "muc_tieu": f"Câu {i}."} for i in range(9)]}
    sp = {"ma": "EN-9", "ten": "Chín câu", "ban": 1, "giaotrinh": gt}
    monkeypatch.setattr(tph, "tien_do_con", lambda con: {"ds": [{"ma": "EN-9", "da_hoc": True}], "chon": None})
    for ten, f in {"doc_dang_hoc": lambda hv: ["EN-9"], "doc_sp": lambda ma: sp, "doc_ban": lambda ma, ban: sp, "doc_td": lambda hv, ma: td}.items():
        monkeypatch.setattr(kho, ten, f)
    monkeypatch.setattr(kho, "giao_trinh_cho", lambda hv, ma: (gt, 1, False))
    monkeypatch.setattr(kho, "co_dang_hoc", lambda hv: True)
    return bao_cao.bao_cao({"id": "na", "ten": "Na"}, T4)["tuan"]


def test_dung_ngay_ca_9_cau(ung_dung, monkeypatch):
    t = _tuan_9(monkeypatch, _td_9({}))
    assert (t["soMuc"], t["soXong"], t["dungLanDau"], t["cauOn"], t["tuTin"]) == (9, 9, 9, [], "Rất tự tin")


def test_sai_4_trong_9_cau_xep_sai_nhieu_dung_dau(ung_dung, monkeypatch):
    t = _tuan_9(monkeypatch, _td_9({1: 1, 3: 6, 5: 3, 8: 4}))
    assert (t["dungLanDau"], t["tuTin"]) == (5, "Tự tin")
    assert t["cauOn"] == [{"cau": f"Câu {i}.", "noiLai": n, "ma": "EN-9", "id": f"c{i}"} for i, n in ((3, 6), (8, 4), (5, 3), (1, 1))]


def test_cau_nao_cung_sai_3_lan(ung_dung, monkeypatch):
    t = _tuan_9(monkeypatch, _td_9({i: 3 for i in range(9)}))
    assert (t["soXong"], t["dungLanDau"], len(t["cauOn"]), t["tuTin"]) == (9, 0, 5, "Cần luyện thêm")


def test_nghi_mot_gio_khong_cong_vao_thoi_gian(ung_dung, monkeypatch):
    # 3 buổi 4 + 4 + 1 câu: buổi 1 và 2 mỗi buổi 60 giây; buổi 3 chỉ một lượt ⇒ không đo được
    t = _tuan_9(monkeypatch, _td_9({}))
    assert (t["phut"], t["buoiThieuPhut"]) == (2, 1)
    assert _tuan_9(monkeypatch, _td_9({}, nghi=3600))["phut"] == 2
    gt = {"nut": [{"id": f"c{i}"} for i in range(9)]}
    assert [bao_cao.mot_buoi_luyen(gt, _td_9({}, nghi=n), 1, 0, 0)["giay"] for n in (0, 280, 281, 3600)] == [60, 340, 40, 40]


def test_tong_ket_cu_khong_ghi_tung_cau_thi_khong_doan(ung_dung):
    with _tc(ung_dung) as c:
        a = _App(c)
        _ghi(a.id, "EN-BE", _tk(1, "2026-12-22 08:00:00"))
        t = bao_cao.bao_cao(kho.doc_hv(a.id), T4)["tuan"]
        assert (t["soMuc"], t["dungLanDau"], t["cauOn"]) == (4, None, [])


def _mot_luot(a, sai, bo_qua=()):
    """Đi hết MỘT lượt buổi (dừng ở `xongBuoi`): câu mới trong `sai` nói lệch chừng đó lần; trong `bo_qua` thì bỏ qua sau 2 lần lệch."""
    u, tong = f"/api/m/con/{a.id}/hoc", 0
    gui = lambda **k: a.c.post(f"{u}/tra-loi", json=k, headers=_h(a.tok)).json()  # noqa: E731
    for _ in range(40):
        b = a.c.get(u, headers=_h(a.tok)).json()["buoc"]
        moi, cau = b["vai"] == "moi", b["mauCauGoc"]
        for _ in range((2 if cau in bo_qua else sai.get(cau, 0)) if moi else 0):
            gui(nodeId=b["nodeId"], traLoi="xyz")
        r = gui(nodeId=b["nodeId"], **({"boQua": True} if moi and cau in bo_qua else {"traLoi": b["mauCau"]}))
        tong += r["diemThuong"]["cong"]
        if r["xongBuoi"]:
            return r, tong
    raise AssertionError("không xong buổi")


def test_luyen_that_sai_roi_dung(ung_dung, aiigrow):
    with _tc(ung_dung) as c:
        a = _App(c)
        _mot_luot(a, {"This is my mom.": 3, "This is my dad.": 1})
        t = _bc(a).json()["tuan"]
        assert (t["soBuoi"], t["soXong"], t["dungLanDau"], t["tuTin"]) == (1, 4, 2, "Cần luyện thêm")
        assert [(x["cau"], x["noiLai"], x["ma"], x["id"]) for x in t["cauOn"]] == [("This is my mom.", 3, "EN-BE", "b1-2"), ("This is my dad.", 1, "EN-BE", "b1-3")]


def test_bo_qua_mot_cau_roi_hoc_lai_buoi(ung_dung, aiigrow):
    """Buổi có câu bỏ qua: con vẫn xong buổi (điểm đã cộng) nhưng vị trí đứng lại, lần sau học lại cả buổi ⇒ báo cáo tính cả hai lần, không lẫn số."""
    with _tc(ung_dung) as c:
        a = _App(c)
        _, diem1 = _mot_luot(a, {}, bo_qua=("This is my mom.",))
        t = _bc(a).json()["tuan"]
        assert (t["soBuoi"], t["soXong"], t["soMuc"], t["dungLanDau"], t["diem"]) == (1, 3, 4, 3, diem1) and t["diem"] == t["diemTong"]
        assert [(x["id"], x["noiLai"]) for x in t["cauOn"]] == [("b1-2", 2)]
        assert _bc(a).json()["khoa"][0]["buoiCuaKhoa"][0]["trangThai"] == "sap-hoc"
        _, diem2 = _mot_luot(a, {})
        t = _bc(a).json()["tuan"]
        assert (t["soBuoi"], t["soXong"], t["soMuc"], t["dungLanDau"], t["diem"]) == (2, 7, 8, 7, diem1 + diem2) and t["diem"] == t["diemTong"]
        assert t["cauOn"] == []                                                       # lần gần nhất đã nói đúng ngay


def test_hoc_lai_khoa_khong_lan_luot_lan_truoc(ung_dung, aiigrow):
    with _tc(ung_dung) as c:
        a = _App(c)
        _mot_luot(a, {})
        c.post(f"/api/m/con/{a.id}/hoc/tra-loi", json={"hocLai": True}, headers=_h(a.tok))
        _mot_luot(a, {}, bo_qua=("This is my mom.",))
        t = _bc(a).json()["tuan"]
        assert (t["soBuoi"], t["soXong"], t["dungLanDau"], [x["id"] for x in t["cauOn"]]) == (2, 7, 7, ["b1-2"])


def test_con_cau_on_ma_sang_noi_chuyen_thi_so_lieu_luyen_khong_mat(ung_dung, aiigrow):
    """#326: nói đủ câu mới buổi 1 (còn câu ôn) thì màn nói chuyện cũng mở buổi 1. Nói chuyện xong buổi đó không xoá lần luyện khỏi báo cáo."""
    with _tc(ung_dung) as c:
        a = _App(c)
        u = f"/api/m/con/{a.id}/hoc"
        while (b := c.get(u, headers=_h(a.tok)).json()["buoc"])["vai"] not in ("mo", "kiem", "tong_ket"):
            for cau in (["xyz"] * 3 if b["vai"] == "moi" and b["mauCauGoc"] == "This is my mom." else []) + [b["mauCau"]]:
                c.post(f"{u}/tra-loi", json={"nodeId": b["nodeId"], "traLoi": cau}, headers=_h(a.tok))
        x = _bc(a).json()
        luyen, k = x["tuan"], x["khoa"][0]
        assert (luyen["soBuoi"], luyen["dungLanDau"], luyen["diem"]) == (1, 3, luyen["diemTong"]) and luyen["diem"] > 0
        assert (k["ngay"], [b["trangThai"] for b in k["buoiCuaKhoa"]]) == (1, ["sap-hoc", "chua-mo"])      # cùng số buổi với thẻ khoá
        a.noi("Hello Rob")
        t = _bc(a).json()["tuan"]
        assert (t["soBuoi"], t["dungLanDau"], t["diem"], t["cauOn"]) == (1, 3, luyen["diem"], luyen["cauOn"])
        for cau in ("This is my mom.", "This is my father.", "I love my family."):
            r = a.noi(cau).json()
        assert r["xongBuoi"]
        x = _bc(a).json()
        t = x["tuan"]
        assert (t["soBuoi"], t["soXong"], t["dungLanDau"], t["diem"], t["cauOn"]) == (2, 8, 7, t["diemTong"], [])
        assert [b["trangThai"] for b in x["khoa"][0]["buoiCuaKhoa"]] == ["xong", "sap-hoc"]


def test_cau_on_tong_ket_cu_khong_co_id():
    cu = {"cauCon": [{"cau": "Hi.", "xong": True, "noiLai": 3}]}
    moi = {"cauCon": [{"id": "c1", "cau": "Hi.", "xong": True, "noiLai": 0}]}
    assert [x["noiLai"] for x in bao_cao.cau_on([(cu, "EN")], "Na")] == [3] and bao_cao.cau_on([(cu, "EN"), (moi, "EN")], "Na") == []


def test_noi_chuyen_giua_chung_roi_luyen_not_khong_mat_cau_sai(ung_dung, aiigrow):
    """#334: đang còn câu ôn thì nói chuyện vài câu, rồi quay lại luyện nốt ⇒ màn Xong buổi và báo cáo vẫn giữ câu sai, điểm của lần luyện."""
    with _tc(ung_dung) as c:
        a = _App(c)
        u, cong = f"/api/m/con/{a.id}/hoc", 0
        for _ in range(20):
            b = c.get(u, headers=_h(a.tok)).json()["buoc"]
            if b["vai"] in ("mo", "kiem", "tong_ket") and not a.n:
                assert a.noi("Hello Rob").json()["ket"] == "dung"
            for cau in (["xyz"] * 3 if b["vai"] == "moi" and b["mauCauGoc"] == "Hello, Rob!" else []) + [b["mauCau"]]:
                r = c.post(f"{u}/tra-loi", json={"nodeId": b["nodeId"], "traLoi": cau}, headers=_h(a.tok)).json()
                cong += r["diemThuong"]["cong"]
            if r["xongBuoi"]:
                break
        t, bc = r["tomBuoi"], _bc(a).json()["tuan"]
        assert a.n == 1 and (t["dungLanDau"], t["diem"], [x["cau"] for x in t["cauOn"]]) == (3, cong, ["Hello, Rob!"])
        assert (bc["dungLanDau"], bc["diem"], [x["id"] for x in bc["cauOn"]]) == (3, cong, ["b1-1"])
