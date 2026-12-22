"""#289: đọc `dang_hoc/<con>.json` lỗi thì báo lỗi, không quay về `khoa_chon` rồi ghi đè mất khoá của con.
#292: `daHoc` = con đã trả lời ít nhất một câu (app / nói chuyện / ChatGPT / gói); `ngayXong` = số buổi đã xong."""
import logging
import threading

import pytest

import goi_prompt
import kho
import luu_tru
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)
from test_nhieu_khoa import _con, _dung, _the, _them

ABC = ["EN-T", "EN-KS", "EN-C"]


@pytest.fixture()
def con_abc(ung_dung):  # noqa: F811
    """Con đang học ba khoá, khoá gần nhất EN-T; EN-D có sẵn để thêm."""
    for ma in ("EN-C", "EN-D"):
        kho.ghi_sp({"ma": ma, "ten": f"Khoá {ma}", "giaotrinh": kho.doc_sp("EN-KS")["giaotrinh"]})
        kho.xuat_ban(ma)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        for i, ma in enumerate(ABC):
            _them(c, tok, na, ma, **({"chiThem": True} if i else {}))
        yield c, tok, na


def _hong(monkeypatch, thu_muc: str, so_lan: int | None = None, loi=OSError("đĩa bận")):
    """`kho._doc` ném `loi` khi đọc tệp trong `thu_muc`, `so_lan` lần đầu (None = mãi). → bộ đếm số lần đọc."""
    goc, dem = kho._doc, {"n": 0}

    def f(p):
        if p.parent.name == thu_muc:
            dem["n"] += 1
            if so_lan is None or dem["n"] <= so_lan:
                raise loi
        return goc(p)
    monkeypatch.setattr(kho, "_doc", f)
    return dem


def _tep(na) -> str:
    return kho._p_dang_hoc(na).read_text()


# ---------------------------------------------------------------- #289

def test_chua_co_tep_thi_di_tru_tu_khoa_chon(ung_dung):  # noqa: F811
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        assert kho.doc_dang_hoc(na) == [] and kho.doc_khoa_chon(na) is None
        kho._ghi_json(kho._p_khoa_chon(na), {"ma": "EN-KS", "luc": kho.bay_gio()})
        assert [k["ma"] for k in _the(c, tok, na)["dangHoc"]] == ["EN-KS"]
        assert not kho._co(kho._p_dang_hoc(na))                       # chỉ đọc: chưa ghi tệp mới


@pytest.mark.parametrize("loi", [OSError("đĩa bận"), luu_tru.LoiLuu("Redis GET hỏng: 500"), ConnectionError("mạng"), ValueError("phản hồi lạ")])
def test_doc_loi_mot_lan_thi_doc_lai_duoc(con_abc, monkeypatch, loi):
    _c, _tok, na = con_abc
    dem = _hong(monkeypatch, "dang_hoc", 1, loi)
    assert kho.doc_dang_hoc(na) == ABC and dem["n"] == 2


def test_kiem_ton_tai_loi_cung_doc_lai(con_abc, monkeypatch):
    _c, _tok, na = con_abc
    goc, dem = kho._co, {"n": 0}

    def f(p):
        if p.parent.name == "dang_hoc":
            dem["n"] += 1
            if dem["n"] == 1:
                raise luu_tru.LoiLuu("Redis EXISTS hỏng")
        return goc(p)
    monkeypatch.setattr(kho, "_co", f)
    assert kho.doc_dang_hoc(na) == ABC


# RuntimeError đứng cho lỗi mạng httpx (không phải LoiLuu / OSError): vẫn phải ra 503, không phải 500
@pytest.mark.parametrize("loi", [OSError("đĩa bận"), RuntimeError("mạng")])
def test_doc_loi_mai_api_503_khong_409_khong_ghi(con_abc, monkeypatch, loi):
    c, tok, na = con_abc
    truoc, chon = _tep(na), kho._p_khoa_chon(na).read_text()
    with monkeypatch.context() as m:
        _hong(m, "dang_hoc", None, loi)
        u = f"/api/m/con/{na}"
        for r in (c.get(f"{u}/hoc?khoa=EN-C", headers=_h(tok)), c.get(f"{u}/hoc", headers=_h(tok)), c.get("/api/m/gia-dinh", headers=_h(tok)),
                  c.post(f"{u}/hoc/tra-loi?khoa=EN-C", json={"nodeId": "chao", "traLoi": "x"}, headers=_h(tok)),
                  c.post(f"{u}/khoa", json={"ma": "EN-D", "chiThem": True}, headers=_h(tok)),
                  c.post(f"{u}/khoa", json={"ma": "EN-D"}, headers=_h(tok)),                 # app bản cũ «đổi khoá»
                  c.post(f"{u}/khoa/ngung", json={"ma": "EN-KS"}, headers=_h(tok))):
            assert r.status_code == 503 and r.json()["error"] == "kho_loi", r.text
            assert na not in r.text
        for ham in (lambda: kho.them_khoa(na, "EN-D"), lambda: kho.ngung_khoa(na, "EN-KS"), lambda: kho.dat_khoa_gan(na, "EN-C"),
                    lambda: kho.ghi_khoa_chon(na, "EN-D")):
            with pytest.raises(luu_tru.LoiLuu):
                ham()
    assert _tep(na) == truoc and kho._p_khoa_chon(na).read_text() == chon
    assert kho.doc_dang_hoc(na) == ABC


@pytest.mark.parametrize("viec", ["them", "ngung"])
def test_loi_dung_luc_doc_lai_trong_khoa_thi_khong_ghi(con_abc, monkeypatch, viec):
    """Lần đọc ngoài khoá (ngừng khoá kiểm trước) còn tốt, lần đọc TRONG `_khoa_dh` mới lỗi ⇒ vẫn không ghi gì."""
    _c, _tok, na = con_abc
    truoc, goc, trong = _tep(na), kho._doc, {"khoa": False}
    khoa_goc = kho._khoa_dh

    import contextlib

    @contextlib.contextmanager
    def khoa(hv):
        with khoa_goc(hv):
            trong["khoa"] = True
            try:
                yield
            finally:
                trong["khoa"] = False

    def doc(p):
        if trong["khoa"] and p.parent.name == "dang_hoc":
            raise OSError("đĩa bận")
        return goc(p)
    monkeypatch.setattr(kho, "_khoa_dh", khoa)
    monkeypatch.setattr(kho, "_doc", doc)
    with pytest.raises(luu_tru.LoiLuu):
        kho.them_khoa(na, "EN-D") if viec == "them" else kho.ngung_khoa(na, "EN-KS")
    assert _tep(na) == truoc


@pytest.mark.parametrize("chu", ['{"ds": ["EN-T", ', "", "null", '["EN-T"]'])
def test_json_hong_co_log_api_loi_khong_ghi_de(con_abc, caplog, chu):
    c, tok, na = con_abc
    kho._p_dang_hoc(na).write_text(chu)
    with caplog.at_level(logging.WARNING, logger="kho"):
        r = c.post(f"/api/m/con/{na}/khoa", json={"ma": "EN-D", "chiThem": True}, headers=_h(tok))
    assert r.status_code == 503 and r.json()["error"] == "kho_loi" and na not in r.text
    assert any("tệp hỏng" in x.getMessage() and kho.an_toan(na) in x.getMessage() for x in caplog.records)
    assert c.post(f"/api/m/con/{na}/khoa/ngung", json={"ma": "EN-T"}, headers=_h(tok)).status_code == 503
    assert _tep(na) == chu


def test_con_cu_doc_khoa_chon_loi_thi_khong_mat_khoa_cu(ung_dung, monkeypatch):  # noqa: F811
    """Con chưa di trú: `khoa_chon` đọc lỗi ⇒ báo lỗi, không coi là «chưa chọn khoá» rồi ghi danh sách chỉ có khoá mới."""
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        kho._ghi_json(kho._p_khoa_chon(na), {"ma": "EN-KS", "luc": kho.bay_gio()})
        with monkeypatch.context() as m:
            _hong(m, "khoa_chon")
            assert c.post(f"/api/m/con/{na}/khoa", json={"ma": "EN-T", "chiThem": True}, headers=_h(tok)).status_code == 503
        assert not kho._co(kho._p_dang_hoc(na)) and kho.doc_dang_hoc(na) == ["EN-KS"]


def test_hai_luong_cung_them_hai_khoa_du_ca_hai(con_abc):
    _c, _tok, na = con_abc
    kho.ngung_khoa(na, "EN-C")
    cho, loi = threading.Barrier(2), []

    def them(ma):
        try:
            cho.wait()
            kho.them_khoa(na, ma, gan=False)
        except Exception as e:                       # noqa: BLE001 — gom lỗi của luồng để assert
            loi.append(e)
    ts = [threading.Thread(target=them, args=(m,)) for m in ("EN-C", "EN-D")]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert not loi and set(kho.doc_dang_hoc(na)) == {"EN-T", "EN-KS", "EN-C", "EN-D"}


# ---------------------------------------------------------------- #292

def _k(c, tok, id_, ma):
    return next(k for k in _the(c, tok, id_)["dangHoc"] if k["ma"] == ma)


def test_them_moi_chua_hoc_mo_bai_van_chua_hoc(con_abc):
    c, tok, na = con_abc
    k = _k(c, tok, na, "EN-T")
    assert (k["daHoc"], k["ngayXong"], k["xong"]) == (False, 0, False)
    c.get(f"/api/m/con/{na}/hoc?khoa=EN-T", headers=_h(tok))            # mở bài (dựng buổi) mà chưa trả lời
    c.get(f"/api/m/con/{na}/hoc/noi-chuyen?khoa=EN-T", headers=_h(tok))
    assert _k(c, tok, na, "EN-T")["daHoc"] is False


@pytest.mark.parametrize("dung", [True, False])
def test_tra_loi_mot_cau_trong_app_la_da_hoc(con_abc, dung):
    """Câu đầu buổi là nút tổng hợp (chào): không thành lượt trong tiến độ, nhưng con đã học."""
    c, tok, na = con_abc
    b = c.get(f"/api/m/con/{na}/hoc?khoa=EN-T", headers=_h(tok)).json()["buoc"]
    r = c.post(f"/api/m/con/{na}/hoc/tra-loi?khoa=EN-T", json={"nodeId": b["nodeId"], "traLoi": b["mauCau"] if dung else "zzz"}, headers=_h(tok)).json()
    assert r["dung"] is dung and not kho.doc_td(na, "EN-T")["luot"]
    k = _k(c, tok, na, "EN-T")
    assert k["daHoc"] is True and k["diem"] == (10 if dung else 0) and k["lanCuoi"] and k["ngayXong"] == 0
    t = _the(c, tok, na)
    assert t["hien"]["daHoc"] is True and _k(c, tok, na, "EN-KS")["daHoc"] is False      # khoá khác vẫn «Mới thêm»
    # ngừng rồi thêm lại: không quay về «Mới thêm»
    c.post(f"/api/m/con/{na}/khoa/ngung", json={"ma": "EN-T"}, headers=_h(tok))
    _them(c, tok, na, "EN-T", chiThem=True)
    assert _k(c, tok, na, "EN-T")["daHoc"] is True


def test_noi_chuyen_chua_dung_cau_nao_van_la_da_hoc(con_abc, monkeypatch):
    c, tok, na = con_abc
    for k in ("HOI_THOAI_BAT", "AIVE_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    u = f"/api/m/con/{na}/hoc/noi-chuyen?khoa=EN-T"
    c.get(u, headers=_h(tok))
    r = c.post(u, json={"noiDung": "A table for three", "khoa": "khoa-thu-1"}, headers=_h(tok))
    assert r.status_code == 200 and r.json()["mucXong"] is None and not kho.doc_td(na, "EN-T")["luot"]
    assert _k(c, tok, na, "EN-T")["daHoc"] is True


def test_cham_dung_qua_chatgpt_chua_luu_van_la_da_hoc(con_abc):
    c, tok, na = con_abc
    kho.ghi_con_tro(na, "EN-T", 2, 1)                                    # check_answer đúng ghi con trỏ, chưa save_progress
    assert _k(c, tok, na, "EN-T")["daHoc"] is True and _k(c, tok, na, "EN-C")["daHoc"] is False


def test_goi_da_tro_chuyen_chua_xong_buoi_la_da_hoc_va_ngay_xong(con_abc):
    c, tok, na = con_abc
    van = "x" * 400
    goi_prompt.luu("GP-T", "Gói thử", {"master": "Bạn là cô giáo.", "ngay": [{"so": i, "ten": f"Ngày {i}", "text": van} for i in (1, 2, 3)]})
    _them(c, tok, na, "GP-T")
    u = f"/api/m/con/{na}/hoc"
    assert _k(c, tok, na, "GP-T")["daHoc"] is False
    assert c.post(f"{u}/hoi?khoa=GP-T", json={"noiDung": "Chào Rob"}, headers=_h(tok)).status_code == 200
    k = _k(c, tok, na, "GP-T")
    assert (k["daHoc"], k["ngay"], k["ngayXong"], k["soNgay"]) == (True, 1, 0, 3)
    c.post(f"{u}/tra-loi?khoa=GP-T", json={"nodeId": "ngay-1", "xongNgay": True}, headers=_h(tok))
    k = _k(c, tok, na, "GP-T")
    assert (k["ngay"], k["ngayXong"], k["soNgay"]) == (2, 1, 3)         # đang ở buổi 2 chưa xong: 1/3, không phải 2/3


def test_xong_khoa_thi_du_ngay(con_abc):
    c, tok, na = con_abc
    b = c.get(f"/api/m/con/{na}/hoc?khoa=EN-KS", headers=_h(tok)).json()["buoc"]
    for _ in range(40):
        if b is None:
            break
        b = _dung(c, tok, na, "EN-KS", b)
    k = _k(c, tok, na, "EN-KS")
    assert k["xong"] is True and k["ngayXong"] == k["soNgay"] >= 1
