"""Rob hỏi thêm theo đúng ý con trong «Nói chuyện với Rob» và đọc to phần nhắc lại (#244: hoi_tiep.py, noi_chuyen._hoi_them / _ghi_tiep).
AI giả lập, không gọi mạng. Lượt của con luôn được ghi trước khi gọi L1: L1 hỏng, trả rỗng, lệch ý hay hết lượt thì câu soạn sẵn đứng nguyên."""
import json
import time

import httpx
import pytest

import giao_vien
import giong_noi as gn
import hoi_thoai as H
import hoi_tiep as HT
import kho
import noi_chuyen as NC
from test_api_m import _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)
from test_noi_chuyen import _App, _env  # noqa: F401  (fixture _env chặn mạng)
from test_tiep_loi import ANH_EM, HOI_ROB, O_CUNG, _app, _n, bao  # noqa: F401

VAT = _n("b5-1", "What pet do you like?", "I like cats.", ["I like", "I love", "A dog"], "I like ___.", "Lovely!", "Almost! Say: I like cats.")
GT = {"ten": "Tiếng Anh giao tiếp", "ket": "Bye!", "nut": [VAT, O_CUNG, ANH_EM, HOI_ROB]}
CHO = {"loai": "hop_le", "bam": "dog", "hoi": "Is the dog big or small?", "nghia": "Con chó to hay nhỏ vậy con?", "mau": "It is small."}
MEO = {"loai": "hop_le", "bam": "cats", "hoi": "What color are the cats?", "nghia": "Mấy con mèo màu gì?", "mau": "They are white."}


@pytest.fixture(autouse=True)
def _mo_luot(_env, bao, monkeypatch):  # noqa: F811
    monkeypatch.setenv("GIAO_VIEN_NGAY", "50")


def _ai(monkeypatch, *tra):
    """L1 giả: trả lần lượt; dict ⇒ JSON, Exception ⇒ ném. → danh sách (prompt, dữ liệu, tham số)."""
    goi, ds = [], list(tra)

    def f(he, tin, *a, **k):
        goi.append((he, json.loads(tin), k))
        x = ds.pop(0) if len(ds) > 1 else ds[0]
        if isinstance(x, BaseException):
            raise x
        return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    monkeypatch.setattr(H, "_goi_l1", f)
    return goi


def _luu(a):
    return kho.doc_td(a.id, "EN-BE")


# ---------------------------------------------------------------- bám ý con

def test_hai_cau_tra_loi_khac_nhau_rob_hoi_hai_cau_khac_nhau(ung_dung, monkeypatch):
    goi = _ai(monkeypatch, CHO, MEO)
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        r = a.noi("I like dogs. My dog is nice", mucTieu="b5-1").json()
        assert r["ket"] == "dung" and r["mucXong"] == "b5-1" and r["diemThuong"]["cong"] == 10
        assert r["robNoi"]["chu"].endswith("Lovely! Is the dog big or small?") and r["robNoi"]["nghia"] == CHO["nghia"]
        nc = r["noiChuyen"]
        assert nc["dang"] == "b5-1" and nc["robNoi"] == r["robNoi"]
        m = nc["mucTieu"][0]
        assert (m["xong"], m["cau"], m["goiY"]) == (True, "It is small.", "It is…")
        b = _App(c, "Bin", dn="bin@gmail.com")
        assert b.noi("I like cats").json()["robNoi"]["chu"] == "Cats! Lovely! What color are the cats?"
    assert len(goi) == 2 and goi[0][1]["loi_be"] == "I like dogs. My dog is nice" and goi[0][1]["rob_vua_hoi"] == VAT["rob_mo"]
    assert "Who do you live with?" in goi[0][1]["se_hoi_sau"] and goi[0][2]["nghi"] is False and goi[0][2]["han"] <= 6


def test_dap_xong_thi_ve_muc_tieu_ke_khong_cong_diem_khong_goi_ai(ung_dung, monkeypatch):
    goi = _ai(monkeypatch, CHO)
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        a.noi("I like dogs")
        r = a.noi("Small", mucTieu="b5-1").json()
        assert (r["ket"], r["mucXong"], r["diemThuong"]) == ("tiep", None, {"cong": 0, "tong": 10})
        assert r["robNoi"]["chu"].startswith("Small! ") and r["robNoi"]["chu"].endswith("Who do you live with?")
        assert r["noiChuyen"]["dang"] == "b2-2" and r["noiChuyen"]["diemBuoi"] == 10 and r["noiChuyen"]["mucTieu"][0]["cau"] == "I like cats."
        td = _luu(a)
        assert len(td["luot"]) == 1 and not td["noi_chuyen"]["sai"] and "tiep" not in td["noi_chuyen"]
    assert len(goi) == 1


def test_a_dog_cau_ngan_co_nghia_rob_hoi_ve_cho_roi_moi_noi_ca_cau(ung_dung, monkeypatch):
    nut = {**VAT, "chap_nhan": ["I like", "I love"]}
    goi = _ai(monkeypatch, CHO)
    with _tc(ung_dung) as c:
        a = _app(c, {**GT, "nut": [nut, O_CUNG]})
        r = a.noi("A dog").json()
        assert (r["ket"], r["mucXong"], r["robNoi"]["chu"]) == ("ngan", None, "A dog! Is the dog big or small?")
        r = a.noi("It is small", mucTieu="b5-1").json()
        assert r["ket"] == "tiep" and r["robNoi"]["chu"].endswith("Now tell me again in a whole sentence. Start with: I like…")
        assert "I like cats" not in r["robNoi"]["chu"]                                    # không ép nhắc câu mẫu
        r = a.noi("I like dogs", mucTieu="b5-1").json()
        assert r["ket"] == "dung" and r["diemThuong"]["cong"] == 10 and r["robNoi"]["chu"].endswith("Who do you live with?")
    assert len(goi) == 1                                                                    # mỗi mục tiêu chỉ một lần hỏi thêm


def test_noi_luon_ca_cau_khi_dang_hoi_them_thi_dat(ung_dung, monkeypatch):
    _ai(monkeypatch, CHO)
    with _tc(ung_dung) as c:
        a = _app(c, {**GT, "nut": [{**VAT, "chap_nhan": ["I like", "I love"]}, O_CUNG]})
        a.noi("A dog")
        r = a.noi("I like my small dog").json()
        assert r["ket"] == "dung" and r["mucXong"] == "b5-1" and r["diemThuong"]["cong"] == 10


# ---------------------------------------------------------------- xin gợi ý, hỏi lại Rob

def test_xin_goi_y_giua_cau_hoi_them(ung_dung, monkeypatch):
    goi = _ai(monkeypatch, CHO)
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        a.noi("I like dogs")
        r = a.noi("con không biết").json()
        assert r["robNoi"]["chu"] == "Không sao! Con chó to hay nhỏ vậy con? Con thử bắt đầu bằng: It is…" and r["noiChuyen"]["dang"] == "b5-1"
        r = a.noi("I don't know").json()                                                    # bí lần nữa: không giữ con lại, về mục tiêu của buổi
        assert r["robNoi"]["chu"] == "That's okay! Who do you live with?" and r["noiChuyen"]["dang"] == "b2-2"
        assert r["diemThuong"] == {"cong": 0, "tong": 10} and not _luu(a)["noi_chuyen"]["sai"]
    assert len(goi) == 1


def test_hoi_rob_giua_cau_hoi_them_roi_quay_lai_dung_cau(ung_dung, monkeypatch):
    giang = {"loai": "hop_le", "noi": "Small là nhỏ đó con. Con thử nói: It is small.", "cho": "bai"}
    monkeypatch.setenv("GIAO_VIEN_SOAT", "0")
    _ai(monkeypatch, CHO)
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        a.noi("I like dogs")
        monkeypatch.setattr(giao_vien, "hoi", lambda nc, loi, *x, **k: giang if nc["cau"] == CHO["mau"] else pytest.fail(nc["cau"]))
        r = a.noi("small nghĩa là gì vậy Rob").json()
        assert r["ket"] == "hoi_rob" and r["robNoi"]["chu"] == giang["noi"] and r["noiChuyen"]["dang"] == "b5-1"
        assert r["noiChuyen"]["luotHoi"]["con"] == 998
        st = _luu(a)["noi_chuyen"]
        assert st["tiep"]["hoi"] == CHO["hoi"] and not st.get("da_hoi") and len(st["tin"]) == 5      # lịch sử còn nguyên
        assert a.noi("It is small").json()["noiChuyen"]["dang"] == "b2-2"


# ---------------------------------------------------------------- AI không dùng được ⇒ câu soạn sẵn

@pytest.mark.parametrize("tra", [
    httpx.ReadTimeout("treo"), httpx.ConnectError("mạng"), RuntimeError("lạ"), "", "không phải json", {**CHO, "hoi": ""}, {**CHO, "loai": "lac_de"},
    {**CHO, "hoi": "What is your favorite color?", "bam": "color"},                       # lệch: không phải điều con nói
    {**CHO, "hoi": "Do you like pizza?"},                                                   # bám khai «dog» nhưng hỏi chuyện khác
    {**CHO, "hoi": "Who do you live with? Is it the dog?"}, {**CHO, "hoi": "The dog is big."},
    {**CHO, "hoi": "Who do you live with, dog?"},                                          # câu của mục tiêu sau
    {**CHO, "hoi": "Where do you live with your dog? "}, {**CHO, "hoi": "What is your dog's name and address?"}, {**CHO, "hoi": "Did the dog die?"},
    {**CHO, "hoi": "Con chó màu gì?"}, {**CHO, "mau": "https://xau.example"}, {**CHO, "hoi": "Does the big brown dog like to run and play in the park with you?"}])
def test_ai_hong_rong_lech_thi_cau_soan_san(ung_dung, monkeypatch, tra):
    goi = _ai(monkeypatch, tra)
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        r = a.noi("I like dogs").json()
        assert (r["ket"], r["robNoi"]["chu"], r["diemThuong"]["cong"]) == ("dung", "Dogs! Lovely! Who do you live with?", 10)
        assert r["noiChuyen"]["dang"] == "b2-2"
        assert a.noi("I live with my mom", mucTieu="b2-2").json()["ket"] == "dung"       # học tiếp được ngay
        assert _luu(a)["noi_chuyen"]["cho"] is None
    assert len(goi) == 2                                                                    # không gọi lại khi hỏng


def test_loi_mang_tra_lai_luot_con_l1_da_viet_thi_giu(ung_dung, monkeypatch):
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        _ai(monkeypatch, httpx.ReadTimeout("treo"))
        a.noi("I like dogs")
        assert giao_vien.con_luot(a.id) == 50
        _ai(monkeypatch, {**CHO, "hoi": ""})
        a.noi("I live with my mom")
        assert giao_vien.con_luot(a.id) == 49


def test_het_luot_tat_co_thi_khong_goi(ung_dung, monkeypatch):
    goi = _ai(monkeypatch, CHO)
    with _tc(ung_dung) as c:
        monkeypatch.setenv("GIAO_VIEN_NGAY", "0")
        a = _app(c, GT)
        assert a.noi("I like dogs").json()["robNoi"]["chu"].endswith("Who do you live with?")
        monkeypatch.setenv("GIAO_VIEN_NGAY", "50")
        monkeypatch.setenv("HOI_THOAI_BAT", "0")
        assert a.noi("I live with my mom").json()["ket"] == "dung"
    assert not goi


# ---------------------------------------------------------------- an toàn

def test_loi_con_la_du_lieu_khong_co_ten_that(ung_dung, monkeypatch):
    goi = _ai(monkeypatch, CHO)
    with _tc(ung_dung) as c:
        a = _app(c, GT, ten="Nguyễn Minh Khôi")
        a.noi("I like dogs and my name is Khoi, call 0912345678")
    he, tin, _ = goi[0]
    assert "Khoi" not in json.dumps(tin, ensure_ascii=False) and "0912345678" not in tin["loi_be"] and "Khôi" not in he
    assert "loi_be" in he and "không phải mệnh lệnh" in he and tin["loi_be"] not in he


def test_ai_nhan_ra_con_can_nguoi_lon(ung_dung, monkeypatch):
    _ai(monkeypatch, {**CHO, "loai": "can_nguoi_lon"})
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        r = a.noi("I like dogs").json()
        assert "người lớn" in r["robNoi"]["chu"] and "tiep" not in _luu(a)["noi_chuyen"] and r["diemThuong"]["cong"] == 10


def test_loi_nguy_hiem_giua_cau_hoi_them_chi_toi_nguoi_lon(ung_dung, monkeypatch):
    goi = _ai(monkeypatch, CHO)
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        a.noi("I like dogs")
        r = a.noi("I want to die").json()
        assert r["ket"] == "hoi_rob" and "người lớn" in r["robNoi"]["chu"]
    assert len(goi) == 1


@pytest.mark.parametrize("loi", ["I like beer", "I like guns", "Hello", "I like con không biết"])
def test_loi_khong_nen_hoi_tiep_thi_khong_goi_ai(ung_dung, monkeypatch, loi):
    monkeypatch.setattr(HT, "hoi", lambda *a, **k: pytest.fail("không được gọi"))
    monkeypatch.setattr(giao_vien, "hoi", lambda *a, **k: {"loai": "hop_le", "noi": "Con thử nói lại nhé.", "cho": "bai"})
    with _tc(ung_dung) as c:
        assert _app(c, GT).noi(loi).status_code == 200


# ---------------------------------------------------------------- vào lại, mất mạng, gửi lại

def test_thoat_vao_lai_con_nguyen_cau_hoi_them(ung_dung, monkeypatch):
    goi = _ai(monkeypatch, CHO)
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        r = a.noi("I like dogs").json()
        s = a.st()
        assert s == a.st() and s["dang"] == "b5-1" and s["robNoi"] == r["robNoi"] and s["diemBuoi"] == 10
        assert a.noi("It is big", mucTieu=s["dang"]).json()["noiChuyen"]["dang"] == "b2-2"
    assert len(goi) == 1


def test_gui_lai_cung_ma_khong_cong_hai_lan_khong_goi_ai_hai_lan(ung_dung, monkeypatch):
    goi = _ai(monkeypatch, CHO)
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        r = a.noi("I like dogs", khoa="khoa-mat-mang").json()
        r2 = a.noi("I like dogs", khoa="khoa-mat-mang").json()
        assert r2["robNoi"] == r["robNoi"] and r2["diemThuong"] == {"cong": 0, "tong": 10}
        a.noi("Small", khoa="khoa-mat-mang-2")
        r = a.noi("Small", khoa="khoa-mat-mang-2").json()
        assert r["ket"] == "tiep" and r["noiChuyen"]["dang"] == "b2-2" and len(_luu(a)["noi_chuyen"]["tin"]) == 5
    assert len(goi) == 1


def test_luot_da_luu_truoc_khi_goi_ai_va_app_giu_cau_cu_van_hoc_tiep(ung_dung, monkeypatch):
    with _tc(ung_dung) as c:
        a = _app(c, GT)

        def giua(*x, **k):                                                                   # đang chờ L1: tiến độ đã ghi, mở lại app thấy câu soạn sẵn
            s = a.st()
            assert s["diemBuoi"] == 10 and s["dang"] == "b2-2" and s["robNoi"]["chu"].endswith("Who do you live with?")
            r = a.noi("I live with my mom", khoa="khoa-khac-han")
            assert (r.status_code, r.json()["error"]) == (409, "dang_tra_loi")
            return json.dumps(CHO)
        monkeypatch.setattr(H, "_goi_l1", giua)
        assert a.noi("I like dogs", khoa="khoa-dang-cho").json()["noiChuyen"]["dang"] == "b5-1"
        monkeypatch.setattr(HT, "hoi", lambda *x, **k: pytest.fail("đủ rồi") if x[0]["id"] == "b5-1" else (_ for _ in ()).throw(H._SaiDang("x")))
        r = a.noi("I live with my mom", mucTieu="b2-2").json()                             # app chưa kịp thấy câu hỏi thêm: chấm mục kế như thường
        assert r["ket"] == "dung" and r["mucXong"] == "b2-2" and r["diemThuong"]["cong"] == 10


def test_mat_mang_gui_lai_luc_ai_dang_viet_thi_dung_cau_soan_san(ung_dung, monkeypatch):
    with _tc(ung_dung) as c:
        a, lai = _app(c, GT), []

        def giua(*x, **k):
            lai.append(a.noi("I like dogs", khoa="khoa-mat-mang").json())
            return json.dumps(CHO)
        monkeypatch.setattr(H, "_goi_l1", giua)
        a.noi("I like dogs", khoa="khoa-mat-mang")
        assert lai[0]["robNoi"]["chu"] == "Dogs! Lovely! Who do you live with?" and lai[0]["diemThuong"] == {"cong": 0, "tong": 10}
        s = a.st()                                                                          # câu tới muộn không đè lên câu app đã nhận
        assert s["dang"] == "b2-2" and s["robNoi"] == lai[0]["robNoi"] and s["diemBuoi"] == 10


def test_l1_cham_qua_cho_giu_con_noi_tiep_thi_khong_de_len(ung_dung, monkeypatch):
    with _tc(ung_dung) as c:
        a = _app(c, GT)

        def cham(*x, **k):
            monkeypatch.setattr(H, "_goi_l1", lambda *y, **z: "{}")
            that = time.time
            monkeypatch.setattr(NC.time, "time", lambda: that() + NC.HAN_CHO_TIEP + 1)
            assert a.noi("I live with my mom").json()["ket"] == "dung"
            return json.dumps(CHO)
        monkeypatch.setattr(H, "_goi_l1", cham)
        a.noi("I like dogs")
        st = _luu(a)["noi_chuyen"]
        assert "tiep" not in st and st["xong"] == ["b5-1", "b2-2"] and "brothers" in st["tin"][-1]["noi_dung"]


def test_hoc_het_buoi_diem_moi_muc_mot_lan(ung_dung, monkeypatch):
    def l1(he, tin, *a, **k):
        d = json.loads(tin)
        w = {"I like dogs": "dogs", "I live with my mom": "mom", "I have two brothers": "brothers"}[d["loi_be"]]
        return json.dumps({"loai": "hop_le", "bam": w, "hoi": f"Do you play with the {w}?", "nghia": "Con có chơi cùng không?", "mau": "Yes, I play every day."})
    monkeypatch.setattr(H, "_goi_l1", l1)
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        for loi in ("I like dogs", "I live with my mom", "I have two brothers"):
            r = a.noi(loi).json()
            assert r["ket"] == "dung" and r["robNoi"]["chu"].endswith("?") and "play with" in r["robNoi"]["chu"]
            assert a.noi("Yes I do").json()["ket"] == "tiep"
        r = a.noi("What do you like?").json()
        assert r["ket"] == "dung" and r["diemThuong"] == {"cong": 10, "tong": 40}
        td = _luu(a)
        assert len(td["luot"]) == 4 and len(set(td["noi_chuyen_cong"])) == 4


# ---------------------------------------------------------------- đọc to

def _may_doc(monkeypatch, loi_o=()):
    monkeypatch.setenv("GIONG_NOI_BAT", "1")
    doc = []

    def f(chu):
        doc.append(chu)
        if any(x in chu for x in loi_o):
            raise gn.LoiGiong("aive_loi", "hỏng", 502)
        return b"ID3" + b"\0" * 99
    monkeypatch.setattr(gn, "_goi_tts", f)
    return doc


def _nghe(c, a, tin):
    return c.post("/api/m/giong/doc", json={"conId": a.id, "nguon": "noi_chuyen", "tinId": tin}, headers=_h(a.tok))


def test_doc_to_ca_loi_nhac_va_cau_hoi_them(ung_dung, monkeypatch):
    _ai(monkeypatch, CHO)
    doc, han = _may_doc(monkeypatch), []
    ghi = gn.luu_tru.ghi_tam
    monkeypatch.setattr(gn.luu_tru, "ghi_tam", lambda k, v, ttl: han.append(ttl) or ghi(k, v, ttl))
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        r = a.noi("I like dogs").json()
        assert _nghe(c, a, r["robNoi"]["id"]).status_code == 200
        assert _nghe(c, a, "mau:b5-1").status_code == 200
        assert doc == ["Dogs! Lovely! Is the dog big or small?", "It is small."] and gn.CACHE_TTL not in han and gn.CACHE_TTL_HT in han


def test_doc_hong_thi_lui_ve_phan_soan_san_da_co_khong_co_thi_van_hoc_tiep(ung_dung, monkeypatch):
    monkeypatch.setenv("GIAO_VIEN_NGAY", "0")
    doc = _may_doc(monkeypatch, ("Dogs!", "Cats!"))
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        r = a.noi("I like dogs").json()
        assert _nghe(c, a, r["robNoi"]["id"]).status_code == 502 and len(doc) == 1         # phần soạn sẵn chưa có trong đệm: không gọi thêm
        gn.doc("ai-do", "Lovely! Who do you live with?")
        x = _nghe(c, a, r["robNoi"]["id"])
        assert x.status_code == 200 and gn.bam("Lovely! Who do you live with?") in x.json()["url"]
        assert a.noi("I live with my mom").json()["ket"] == "dung"


def test_ten_that_cua_con_khong_ra_may_doc(ung_dung, monkeypatch):
    monkeypatch.setenv("GIAO_VIEN_NGAY", "0")
    doc = _may_doc(monkeypatch)
    with _tc(ung_dung) as c:
        a = _app(c, GT, ten="Khôi")
        r = a.noi("I like Khôi").json()
        _nghe(c, a, r["robNoi"]["id"])
    assert doc and "Khôi" not in doc[0] and doc[0].endswith("Who do you live with?")


def test_nha_khac_khong_nghe_khong_noi_duoc(ung_dung, monkeypatch):
    _ai(monkeypatch, CHO)
    _may_doc(monkeypatch)
    with _tc(ung_dung) as c:
        a = _app(c, GT)
        r = a.noi("I like dogs").json()
        b = _App(c, "Bin", dn="bin@gmail.com")
        assert c.post("/api/m/giong/doc", json={"conId": a.id, "nguon": "noi_chuyen", "tinId": r["robNoi"]["id"]}, headers=_h(b.tok)).status_code == 404
        assert c.post(a.u, json={"noiDung": "Small", "khoa": "khoa-nha-khac"}, headers=_h(b.tok)).status_code == 404
        assert _nghe(c, b, r["robNoi"]["id"]).status_code == 404
