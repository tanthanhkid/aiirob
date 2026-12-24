"""#331: mỗi khoá trả môn (nhóm của khoá), độ tuổi, số phút mỗi buổi cho app; AiiLab nhập ở /admin, chưa nhập thì null."""
import kho
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)
from test_lop_admin_kt import _admin
from test_nhieu_khoa import _con, _the, _them

SO = {"tuoi_tu": 6, "tuoi_den": 8, "phut_buoi": 10}


def _sua(ma, **k):
    kho.ghi_sp({**kho.doc_sp(ma), **k})


def _luu(ws, sp):
    ws.send_json({"type": "luu", "sp": sp})
    return ws.receive_json()


def test_app_nhan_mon_tuoi_phut(ung_dung):
    kho.seed_nhom()
    kho.ghi_nhom({"ma": "XX", "ten": ""})
    _sua("EN-T", nhom="EN", **SO)
    _sua("EN-KS", nhom="DA-XOA", doi_tuong="Bé 6 tuổi")
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        _them(c, tok, na, "EN-T")
        t = _the(c, tok, na)
        k = {x["ma"]: x for x in t["khoa"]}
        co = {"mon": {"ma": "EN", "ten": "Tiếng Anh"}, "tuoiTu": 6, "tuoiDen": 8, "phutBuoi": 10}
        for x in (k["EN-T"], t["hien"], t["dangHoc"][0]):
            assert {y: x[y] for y in co} == co
        # nhóm đã xoá: không lỗi, không môn; tuổi KHÔNG suy từ `doi_tuong`
        assert {y: k["EN-KS"][y] for y in co} == dict.fromkeys(co)
        for nhom in (None, "", "XX"):                              # không nhóm / nhóm không tên
            _sua("EN-T", nhom=nhom)
            assert next(x for x in _the(c, tok, na)["khoa"] if x["ma"] == "EN-T")["mon"] is None
        kho.luu_tru.ghi(kho.NHOM / "EN.json", kho.DU_LIEU, "{hỏng")
        _sua("EN-T", nhom="EN")
        assert _the(c, tok, na)["hien"]["mon"] is None             # tệp nhóm hỏng: không lộ «FILE HỎNG» ra app


def test_doc_nhom_mot_lan_cho_ca_danh_sach(ung_dung, monkeypatch):
    kho.seed_nhom()
    _sua("EN-T", nhom="EN")
    _sua("EN-KS", nhom="EN")
    con = kho.them_ho_so(kho.tao_hv("Mẹ An")["id"], "An")
    dem, goc = [], kho.ds_nhom
    monkeypatch.setattr(kho, "ds_nhom", lambda: dem.append(1) or goc())
    import trang_phu_huynh
    ds = trang_phu_huynh.tien_do_con(con)["ds"]
    assert [d["mon"]["ten"] for d in ds] == ["Tiếng Anh"] * 2 and len(dem) == 1


def test_admin_luu_va_chan_so_sai(ung_dung):
    from starlette.testclient import TestClient
    kho.seed_nhom()
    _sua("EN-T", nhom="EN", doi_tuong="Bé", tac_gia="gv1", tu_khoa=["x"])
    with TestClient(ung_dung, base_url="https://testserver") as tc, _admin(tc) as ws:
        cu = kho.doc_sp("EN-T")
        m = _luu(ws, {"ma": "EN-T", "ten": "Bài thử", **SO})
        assert m["type"] == "da_luu"
        moi = kho.doc_sp("EN-T")
        assert {k: moi[k] for k in SO} == SO
        assert {k: v for k, v in moi.items() if k not in (*SO, "sua_luc")} == {k: v for k, v in cu.items() if k != "sua_luc"}
        for xau in ({"tuoi_tu": 9}, {"tuoi_den": 5}, {"tuoi_tu": 9, "tuoi_den": 8}, {"tuoi_tu": -1}, {"tuoi_tu": 0}, {"tuoi_den": 100},
                    {"phut_buoi": -10}, {"phut_buoi": 0}, {"phut_buoi": "mười"}, {"phut_buoi": "10"}, {"tuoi_tu": 6.5}, {"tuoi_tu": True},
                    {"phut_buoi": [10]}):
            assert _luu(ws, {"ma": "EN-T", "ten": "Tên khác", **xau})["type"] == "loi", xau
            assert kho.doc_sp("EN-T") == moi, xau                  # lỗi thì không lưu gì, kể cả tên
        # /admin bản cũ còn mở không gửi ba ô: số giữ nguyên
        assert _luu(ws, {"ma": "EN-T", "ten": "Bài thử"})["sp"]["tuoi_tu"] == 6
        # xoá trống từng ô; chỉ có «tuổi từ» là hợp lệ
        s = _luu(ws, {"ma": "EN-T", "tuoi_tu": 13, "tuoi_den": None, "phut_buoi": ""})["sp"]
        assert (s["tuoi_tu"], s["tuoi_den"], s["phut_buoi"]) == (13, None, None)


def test_luu_thong_tin_goi_giao_trinh_khong_mat_loai(ung_dung):
    from starlette.testclient import TestClient
    _sua("EN-KS", kieu="goi_prompt", goi={"so_ngay": 1})
    with TestClient(ung_dung, base_url="https://testserver") as tc, _admin(tc) as ws:
        s = _luu(ws, {"ma": "EN-KS", "ten": "Khách sạn", "kieu": "", "phut_buoi": 15})["sp"]
    assert s["kieu"] == "goi_prompt" and s["goi"] == {"so_ngay": 1} and s["phut_buoi"] == 15
