"""Nói chuyện với Rob — phần chạy (noi_chuyen.py, #246) qua `/api/m/con/:id/hoc/noi-chuyen`. KHÔNG gọi mạng (giả lập `_goi_l1`, `_goi_tts`).

Bắt buộc: mọi gói dùng được; câu soạn sẵn đi trước, L1 chỉ cho câu lệch kịch bản / hỏi tiếng Việt và có trần lượt/ngày (cấu hình máy chủ);
+10 mỗi mục tiêu đúng MỘT lần, không +50 xong buổi nhưng vẫn báo AiiGrow; lưu tiến độ ngay mỗi lượt; buổi 2 bắt đầu bằng mục ôn;
prompt có luật an toàn trẻ em, không gửi tên thật; chỉ lưu chữ, không lưu âm thanh."""
import json

import httpx
import pytest

import ai_danh_gia
import giong_noi as gn
import hoc_app
import hoi_thoai as H
import kho
import noi_chuyen as NC
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)

B1 = [("b1-1", "Hello, Rob!", ["Hello Rob", "Hi Rob"]), ("b1-2", "This is my mom.", ["This is my mother."]),
      ("b1-3", "This is my dad.", ["This is my father."]), ("b1-4", "I love my family.", [])]
B2 = [("b2-1", "This is my sister.", []), ("b2-2", "This is my brother.", []), ("b2-3", "She is kind.", []), ("b2-4", "He is tall.", [])]


def _nut(id_, cau, cn):
    return {"id": id_, "tinh_huong": f"Nói «{cau}»", "bot": f"Con nói: {cau}", "muc_tieu": cau, "chap_nhan": cn,
            "rob_mo": f"Now tell me: {cau.rstrip('.!')}!", "rob_mo_vi": "Giờ con kể Rob nghe nha!", "goi_y_trong": cau.replace("mom", "___"),
            "khen": ["Wonderful, {ten}!"], "gan_dung": f"Almost! Say: {cau}", "ba_me_thu": "Hỏi con «Who is this?»"}


GT = {"ten": "Tiếng Anh cho bé", "ket": "See you next time!", "nut": [_nut(*x) for x in B1 + B2]}
MOM = "This is my mom."


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for k in ("NOI_CHUYEN_HOI_NGAY", "HOI_THOAI_NGAY", "HOI_THOAI_TONG_NGAY", "VERCEL_ENV", "GIONG_NOI_BAT", "LLM_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("HOI_THOAI_BAT", "1")
    monkeypatch.setenv("AIVE_API_KEY", "khoa-thu-bi-mat")

    def cam(*a, **k):
        raise AssertionError("test không được gọi mạng thật")
    monkeypatch.setattr(H.httpx, "post", cam)
    monkeypatch.setattr(ai_danh_gia, "la_premium", lambda hv: False)      # gói thường vẫn nói chuyện được


def _l1(monkeypatch, *tra):
    goi, ds = [], list(tra) or [json.dumps({"loai": "hop_le", "dung_ngon_ngu": False, "sua": "", "gop_y": "",
                                            "noi": "«Mẹ» là «mom» đó.", "nghia": "", "bang": ""}, ensure_ascii=False)]

    def f(he, tin):
        goi.append((he, json.loads(tin)))
        x = ds.pop(0) if len(ds) > 1 else ds[0]
        if isinstance(x, Exception):
            raise x
        return x
    monkeypatch.setattr(H, "_goi_l1", f)
    return goi


@pytest.fixture()
def aiigrow(monkeypatch):
    bao = []
    monkeypatch.setattr(hoc_app, "_bao_aiigrow", lambda hv, sp, duoi, ten, diem: bao.append((duoi, diem)))
    return bao


class _App:
    def __init__(self, c, ten="Nguyễn Thị Na", dn="na@gmail.com"):
        if not kho.doc_sp("EN-BE"):
            kho.ghi_sp({"ma": "EN-BE", "ten": "Tiếng Anh cho bé", "master_prompt": "Bé.", "giaotrinh": GT})
            kho.xuat_ban("EN-BE")
        self.c, self.tok, self.n = c, _dk(c, dn=dn)["token"], 0
        self.id = c.post("/api/m/con", json={"ten": ten}, headers=_h(self.tok)).json()["moi"][0]["id"]
        assert c.post(f"/api/m/con/{self.id}/khoa", json={"ma": "EN-BE"}, headers=_h(self.tok)).status_code == 200
        self.u = f"/api/m/con/{self.id}/hoc/noi-chuyen"

    def st(self):
        r = self.c.get(self.u, headers=_h(self.tok))
        assert r.status_code == 200, r.text
        return r.json()

    def noi(self, cau, khoa=None, **b):
        self.n += 1
        return self.c.post(self.u, json={"noiDung": cau, "khoa": khoa or f"khoa-thu-{self.n}", **b}, headers=_h(self.tok))

    def diem(self):
        return self.c.get(f"/api/m/con/{self.id}/hoc", headers=_h(self.tok)).json()["diemThuong"]


def test_mo_buoi_goi_thuong_cau_mo_soan_san(ung_dung):
    with _tc(ung_dung) as c:
        s = _App(c).st()
    assert s["buoi"] == {"so": 1, "tong": 2} and [m["id"] for m in s["mucTieu"]] == ["b1-1", "b1-2", "b1-3", "b1-4"]
    assert s["dang"] == "b1-1" and s["robNoi"]["chu"] == "Now tell me: Hello, Rob!" and s["robNoi"]["nghia"]
    assert s["mucTieu"][0]["cau"] == "Hello, Rob!" and s["mucTieu"][1]["goiY"] == "This is my ___." and s["diemBuoi"] == 0 and s["luotHoi"] == {"con": 999, "tran": 999}


def test_dung_cung_muc_tieu_nhieu_lan_chi_cong_10(ung_dung, monkeypatch, aiigrow):
    goi = _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)
        a.st()
        r = a.noi("Hello Rob").json()
        assert (r["ket"], r["mucXong"], r["diemThuong"]["cong"]) == ("dung", "b1-1", 10)
        assert r["robNoi"]["chu"].startswith("Wonderful, Na! Now tell me: This is my mom")
        r2 = a.noi("Hi Rob", khoa=f"khoa-thu-{a.n}").json()                    # gửi lại cùng mã: không chấm lần hai
        assert r2["mucXong"] == "b1-1" and r2["diemThuong"]["cong"] == 0
        r3 = a.noi("Hello, Rob!").json()                       # câu của mục tiêu đã xong: không khớp mục đang làm
        assert r3["mucXong"] is None and r3["diemThuong"]["cong"] == 0
        assert a.diem() == 10
        # dựng lại buổi (vd. dữ liệu buổi hỏng) rồi nói đúng lại: mã đã cộng nằm ngoài buổi ⇒ không cộng lần hai
        d = kho.doc_td(a.id, "EN-BE")
        d.pop("noi_chuyen")
        kho._ghi_json(kho._p_td(a.id, "EN-BE"), d)
        assert a.noi("Hello Rob").json()["diemThuong"]["cong"] == 0 and a.diem() == 10
    assert len(goi) == 1 and not aiigrow                                           # câu lệch kịch bản (tiếng Anh) mới tới L1


def test_xong_buoi_40_diem_khong_50_bao_aiigrow_buoi_sau_on_truoc(ung_dung, monkeypatch, aiigrow):
    _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)
        for cau in ("Hi Rob!", "This is my mother.", "This is my dad.", "I love my family."):
            r = a.noi(cau).json()
            assert r["ket"] == "dung", r
        assert r["xongBuoi"] and not r["xongKhoa"] and a.diem() == 40
        assert r["noiChuyen"]["diemBuoi"] == 40 and r["noiChuyen"]["dang"] is None
        assert aiigrow == [("buoi-1", 100)]
        td = kho.doc_td(a.id, "EN-BE")
        assert td["nut_i"] == 4 and [x["cach"] for x in td["luot"]] == ["app-noi-chuyen"] * 4
        s = a.st()
        assert s["buoi"]["so"] == 2 and s["mucTieu"][0]["on"] and s["mucTieu"][0]["id"].startswith("b1-")
        assert [m["id"] for m in s["mucTieu"][1:]] == ["b2-1", "b2-2", "b2-3", "b2-4"]


def test_luu_ngay_mo_lai_khong_mat(ung_dung, monkeypatch):
    _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)
        a.noi("Hello Rob")
        b = _App.__new__(_App)                                                    # «mở lại app»: client mới, cùng token
        b.c, b.tok, b.id, b.u, b.n = c, a.tok, a.id, a.u, 100
        s = b.st()
        assert s["dang"] == "b1-2" and s["mucTieu"][0]["xong"] and s["diemBuoi"] == 10 and b.diem() == 10


def test_gan_dung_va_chua_ro_dung_cau_soan_san_khong_goi_l1(ung_dung, monkeypatch):
    goi = _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)
        a.noi("Hello Rob")
        r = a.noi("This is mom.").json()
        assert (r["ket"], r["robNoi"]["chu"], r["ganDung"]) == ("gan_dung", "Almost! Say: This is my mom.", True)
        r = a.noi("").json()
        assert (r["ket"], r["robNoi"]["chu"]) == ("chua_ro", NC.KHONG_RO)
        r = a.noi("mom").json()
        assert r["ket"] == "chua_ro"
        assert a.noi(MOM).json()["diemThuong"]["cong"] == 10
    assert not goi


def test_hoi_tieng_viet_goi_l1_an_ten_luat_tre_em_va_tran_ngay(ung_dung, monkeypatch):
    monkeypatch.setenv("NOI_CHUYEN_HOI_NGAY", "2")
    goi = _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)
        a.noi("Hello Rob")
        r = a.noi("Rob ơi Na muốn hỏi mẹ tiếng Anh nói sao?").json()
        assert r["ket"] == "hoi_rob" and r["robNoi"]["chu"].endswith("Now you try: This is my mom.")
        assert r["noiChuyen"]["luotHoi"] == {"con": 1, "tran": 2}
        he, tin = goi[0]
        assert "dưới 13 tuổi" in he and "Na" not in json.dumps(tin, ensure_ascii=False) and "This is my mom." in he
        a.noi("Rob ơi ba tiếng Anh nói sao?")
        r = a.noi("Rob ơi chị tiếng Anh nói sao?").json()
        assert r["ket"] == "het_luot_hoi" and r["robNoi"]["chu"] == "Almost! Say: This is my mom." and len(goi) == 2
        assert a.noi(MOM).json()["ket"] == "dung"                              # hết lượt hỏi vẫn học, vẫn chấm


def test_l1_hong_khong_tru_luot_va_l1_tat_van_hoc(ung_dung, monkeypatch):
    goi = _l1(monkeypatch, httpx.ConnectError("x"))
    with _tc(ung_dung) as c:
        a = _App(c)
        r = a.noi("Con không biết nói sao hết").json()
        assert r["ket"] == "rob_loi" and r["robNoi"]["chu"] == "Almost! Say: Hello, Rob!" and r["noiChuyen"]["luotHoi"]["con"] == 999
        monkeypatch.delenv("HOI_THOAI_BAT")
        r = a.noi("Con không biết nói sao hết").json()
        assert r["ket"] == "lech" and len(goi) == 1 and r["noiChuyen"]["hoiRob"] is False


def test_noi_dung_khong_phu_hop_tra_cau_co_dinh(ung_dung, monkeypatch):
    _l1(monkeypatch, json.dumps({"loai": "can_nguoi_lon", "dung_ngon_ngu": False, "sua": "", "gop_y": "", "noi": "bất kỳ", "nghia": "", "bang": ""}))
    with _tc(ung_dung) as c:
        r = _App(c).noi("Bạn ở lớp đánh con đau lắm").json()
    assert r["ket"] == "hoi_rob" and "bố mẹ" in r["robNoi"]["chu"] and "bất kỳ" not in r["robNoi"]["chu"]


def test_tran_mac_dinh_production_20(monkeypatch):
    assert NC.tran_hoi() == 999
    monkeypatch.setenv("VERCEL_ENV", "production")
    assert NC.tran_hoi() == 20
    monkeypatch.setenv("NOI_CHUYEN_HOI_NGAY", "5")
    assert NC.tran_hoi() == 5


def test_giong_doc_cau_rob_da_luu_bo_ten(ung_dung, monkeypatch):
    monkeypatch.setenv("GIONG_NOI_BAT", "1")
    doc = []
    monkeypatch.setattr(gn, "_goi_tts", lambda chu: doc.append(chu) or b"ID3" + b"\0" * 99)
    with _tc(ung_dung) as c:
        a = _App(c)
        rob = a.st()["robNoi"]
        r = c.post("/api/m/giong/doc", json={"conId": a.id, "nguon": "noi_chuyen", "tinId": rob["id"]}, headers=_h(a.tok))
        assert r.status_code == 200 and doc == [rob["chu"].replace("Na", "con")]
        r = c.post("/api/m/giong/doc", json={"conId": a.id, "nguon": "noi_chuyen", "tinId": "khong-co"}, headers=_h(a.tok))
        assert r.status_code == 404


def test_chi_luu_chu_khong_luu_am(ung_dung, monkeypatch):
    _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)
        a.noi("Hello Rob")
    st = kho.doc_td(a.id, "EN-BE")["noi_chuyen"]
    assert [t["vai"] for t in st["tin"]] == ["rob", "con", "rob"] and st["tin"][1]["noi_dung"] == "Hello Rob"
    assert not any(k for t in st["tin"] for k in t if "am" == k or "audio" in k)


def test_gong_nghe_nang_tran_cho_buoi_10_phut(monkeypatch):
    monkeypatch.delenv("GIONG_NOI_NGHE_NGAY", raising=False)
    assert gn.cau_hinh()["nghe_ngay"] >= 400


def test_doc_duoc_muc_tieu_buoi_dang_dict_cua_245(monkeypatch):
    """#245 (`khuon_buoi.muc_tieu_buoi`) trả {buoi, muc_tieu}; bản dự phòng trả list — cả hai đều đọc được."""
    import khuon_buoi
    ds = NC._muc_tam(GT, 4, [])
    monkeypatch.setattr(khuon_buoi, "muc_tieu_buoi", lambda gt, nut_i, den_han, i_on=None: {"buoi": {"so": 2}, "muc_tieu": ds}, raising=False)
    m = NC.muc_tieu(GT, 4, [])
    assert [x["id"] for x in m] == ["b1-1~on", "b2-1", "b2-2", "b2-3", "b2-4"] and m[0]["on"] and m[0]["id_goc"] == "b1-1"


def test_luot_dang_cho_l1_thi_luot_khac_409_khong_goi_l1_hai_lan(ung_dung, monkeypatch):
    goi = _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)
        a.st()
        d = kho.doc_td(a.id, "EN-BE")
        d["noi_chuyen"]["cho"] = {"khoa": "khoa-khac-123", "het": 9e12}       # lượt khác đang chờ L1
        kho._ghi_json(kho._p_td(a.id, "EN-BE"), d)
        r = a.noi("Rob ơi con hỏi cái này")
        assert (r.status_code, r.json()["error"]) == (409, "dang_tra_loi") and not goi
        d["noi_chuyen"]["cho"]["het"] = 0                                        # chỗ giữ đã hết hạn (hàm chết) ⇒ đi tiếp
        kho._ghi_json(kho._p_td(a.id, "EN-BE"), d)
        r = a.noi("Rob ơi con hỏi cái này").json()
        assert r["ket"] == "hoi_rob" and len(goi) == 1 and kho.doc_td(a.id, "EN-BE")["noi_chuyen"]["cho"] is None


def test_hoc_lai_sau_khi_xong_buoi_khong_ket(ung_dung, monkeypatch, aiigrow):
    _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _App(c)
        for cau in ("Hi Rob!", "This is my mother.", "This is my dad.", "I love my family."):
            a.noi(cau)
        assert c.post(f"/api/m/con/{a.id}/hoc/tra-loi", json={"hocLai": True}, headers=_h(a.tok)).status_code == 200
        s = a.st()
        assert s["buoi"]["so"] == 1 and s["dang"] == "b1-1" and not any(m["xong"] for m in s["mucTieu"])
        assert a.noi("Hello Rob").json()["ket"] == "dung"


def test_trang_hoc_bao_co_noi_chuyen(ung_dung):
    with _tc(ung_dung) as c:
        a = _App(c)
        assert c.get(f"/api/m/con/{a.id}/hoc", headers=_h(a.tok)).json()["noiChuyen"] is True


def test_loi_la_khi_cho_l1_nha_cho_ngay(ung_dung, monkeypatch):
    _l1(monkeypatch, TypeError("lạ"))
    with _tc(ung_dung) as c:
        a = _App(c)
        a.st()
        with pytest.raises(TypeError):
            a.noi("Rob ơi con hỏi cái này")
        assert kho.doc_td(a.id, "EN-BE")["noi_chuyen"]["cho"] is None


def test_o_bien_man_hinh_ten_that_giong_doc_vi_du(ung_dung, monkeypatch):
    """#245: tên thật chỉ hiện trên màn; câu đọc to (TTS) dùng ví dụ trung tính; chấm khớp ô biến."""
    monkeypatch.setenv("GIONG_NOI_BAT", "1")
    doc = []
    monkeypatch.setattr(gn, "_goi_tts", lambda chu: doc.append(chu) or b"ID3" + b"\0" * 99)
    gt = {"ten": "Bé", "nut": [{"id": "t1", "bot": "Nói tên", "muc_tieu": "I'm {ten}. I'm {so} years old.", "chap_nhan": [],
                                "rob_mo": "Hi! I'm Rob. Say: I'm {ten}.", "rob_mo_vi": "Con nói tên nha", "khen": ["Great, {ten}!"]},
                               {"id": "t2", "bot": "Nói mẹ", "muc_tieu": MOM, "chap_nhan": []}]}
    kho.ghi_sp({"ma": "EN-OB", "ten": "Tiếng Anh cho bé", "master_prompt": "Bé.", "giaotrinh": gt})
    kho.xuat_ban("EN-OB")
    with _tc(ung_dung) as c:
        a = _App(c)
        assert c.post(f"/api/m/con/{a.id}/khoa", json={"ma": "EN-OB"}, headers=_h(a.tok)).status_code == 200
        s = a.st()
        assert s["robNoi"]["chu"] == "Hi! I'm Rob. Say: I'm Na."
        c.post("/api/m/giong/doc", json={"conId": a.id, "nguon": "noi_chuyen", "tinId": s["robNoi"]["id"]}, headers=_h(a.tok))
        assert doc == ["Hi! I'm Rob. Say: I'm con."] or doc == ["Hi! I'm Rob. Say: I'm Na."]
        r = a.noi("I'm Na. I'm 8 years old.").json()
        assert r["ket"] == "dung" and r["robNoi"]["chu"].startswith("Great, Na!")
