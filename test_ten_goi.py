"""#284: Rob gọi con bằng ĐÚNG tên hiển thị («Na bé bỏng»), và mọi chỗ che tên trước khi gửi ra ngoài phải che hết tên nhiều chữ.
Tên trong tệp này là tên đặt ra. KHÔNG gọi mạng."""
import json
import time
import unicodedata

import pytest

import ca_tinh
import gia_su
import giao_vien
import giong_noi as gn
import hoi_thoai as H
import kho
import loi_day
import mcp_hoc
import noi_chuyen as NC
import o_bien
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)

TEN = "Na bé bỏng"


# ---------------------------------------------------------------- che tên

@pytest.mark.parametrize("ten,chu,ra", [
    (TEN, "Giỏi lắm, Na bé bỏng! Na nói lại nhé.", "Giỏi lắm, con! con nói lại nhé."),
    (TEN, "Great, Na  bé bỏng!", "Great, con!"),
    ("  Na   bé  bỏng ", "Chào Na bé bỏng!", "Chào con!"),                        # hồ sơ cũ còn khoảng trắng thừa
    (TEN, "Na bé bỏng's mom", "con's mom"),
    (TEN, "Con bị bỏng, em bé khóc.", "Con bị bỏng, em bé khóc."),                # chữ thường trong tên không phải tên
    ("Bé Na", "Chào Bé Na! Na ơi", "Chào con! con ơi"),
    ("Nguyễn Văn An", "An ơi, Nguyễn Văn An học bài văn an toàn", "con ơi, con học bài văn an toàn"),
    ("Na (Bống)", "Chào Na!", "Chào con!"), ("Sóc Nâu", "Sóc ơi, Nâu ơi, Sóc Nâu ơi", "con ơi, con ơi, con ơi"),
    ("Minh Anh", "Minh Anh ơi, Anh giỏi lắm, anh trai con đâu", "con ơi, con giỏi lắm, anh trai con đâu"),
    ("", "Chào con!", "Chào con!"), ("   ", "a b", "a b"),
])
def test_an_ten_che_het_ten_nhieu_chu(ten, chu, ra):
    assert gn.an_ten(chu, ten) == ra


@pytest.mark.parametrize("ten,cau,ra", [
    (TEN, "My name is Na be bong", "My name is X"), (TEN, "I'm Na.", "I'm X."), (TEN, "Hello, Na here", "Hello, X here"), (TEN, "na bé bỏng thích mèo", "X thích mèo"),
    ("Na Na", "Hello, Na Na here", "Hello, X here"), ("Sóc Nâu", "Soc likes cats", "X likes cats"),
    ("Happy Girl", "I am happy with the girl", "I am happy with the girl"), ("Na (lớp 2)", "I am 2, I have 2 cats", "I am 2, I have 2 cats")])
def test_che_loi_con_noi_ca_ten_lan_mot_phan(ten, cau, ra):
    assert H.che(cau, ten, "X") == ra


def test_gia_su_che_ten_thuong_goi():
    assert gia_su._an_ten("na hỏi: Na bé bỏng là ai?", TEN, "bạn") == "bạn hỏi: bạn là ai?"


# ---------------------------------------------------------------- chấm câu có ô {ten}

MAU = {"muc_tieu": "I'm {ten}. I'm {so} years old.", "chap_nhan": ["My name is {ten}."]}


@pytest.mark.parametrize("noi", [
    "I'm Na bé bỏng. I'm eight years old.", "I'm na be bong I'm 8 years old", "I'm Na. I'm eight years old.", "I'm bé bỏng, I'm eight years old.",
    "I'm be na, I'm eight years old", "I'm Na Baby. I'm eight years old.", "I'm Na bé bỏng của mẹ Lan ơi. I'm eight years old.",
    "I'm Nguyễn Văn An. I'm eight years old.", "My name is be na"])
def test_cham_nhan_ten_day_du_va_mot_phan(noi):
    assert mcp_hoc.cham(noi, MAU)["ket_qua"] == "dung"


@pytest.mark.parametrize("noi", ["I'm hungry. I'm eight years old.", "I'm be. I'm eight years old.", "I'm little. I'm eight years old.", "I'm a baby girl. I'm eight years old.",
                                 "I'm. I'm eight years old.", "My name is what"])
def test_cham_van_chan_tu_khong_phai_ten(noi):
    assert mcp_hoc.cham(noi, MAU)["ket_qua"] != "dung"


def test_dien_theo_loi_lay_ca_cum_ten():
    assert o_bien.dien_theo_loi("I'm {ten}.", "i'm na be bong") == "I'm na be bong."
    assert o_bien.dien_theo_loi("I'm {ten}.", "i'm be na") == "I'm be na."
    goi = loi_day.goi_y_sai("I be na", {"muc_tieu": "I'm {ten}."}, ca_tinh.XUNG_HO_MAC_DINH)["goi_y"]
    assert "{ten}" not in goi and "thừa" not in goi


# ---------------------------------------------------------------- chạy thật qua API

GT = {"ten": "Tiếng Anh cho bé", "ket": "Bye!", "nut": [
    {"id": f"n{i}", "tinh_huong": "Giới thiệu", "bot": f"Con nói: {cau}", "muc_tieu": cau, "chap_nhan": [], "rob_mo": f"Hi {{ten}}! Say: {cau}", "rob_mo_vi": "Chào {ten}!",
     "khen": ["Great, {ten}!"], "gan_dung": f"Almost! Say: {cau}"} for i, cau in enumerate(["I'm {ten}.", "This is my mom.", "This is my dad.", "I love my family."], 1)]}


@pytest.fixture()
def nha(ung_dung, monkeypatch):  # noqa: F811
    monkeypatch.setenv("GIONG_NOI_BAT", "1")
    monkeypatch.setenv("AIVE_API_KEY", "khoa-thu")
    monkeypatch.delenv("HOI_THOAI_BAT", raising=False)

    def cam(*a, **k):
        raise AssertionError("test không được gọi mạng thật")
    monkeypatch.setattr(H.httpx, "post", cam)
    tts = []
    monkeypatch.setattr(gn, "_goi_tts", lambda chu: tts.append(chu) or b"ID3" + b"\0" * 99)
    with _tc(ung_dung) as c:
        kho.ghi_sp({"ma": "EN-BE", "ten": "Tiếng Anh cho bé", "master_prompt": "Bé.", "giaotrinh": GT})
        kho.xuat_ban("EN-BE")
        h = _h(_dk(c)["token"])
        id_ = c.post("/api/m/con", json={"ten": "Na"}, headers=h).json()["moi"][0]["id"]
        c.post(f"/api/m/con/{id_}/khoa", json={"ma": "EN-BE"}, headers=h)

        class Nha:
            con = staticmethod(lambda: kho.doc_hv(id_))
            goi = staticmethod(lambda duoi, b=None: (c.get(f"/api/m/con/{id_}/{duoi}", headers=h) if b is None else c.post(f"/api/m/con/{id_}/{duoi}", json=b, headers=h)).json())

            @staticmethod
            def doc(**b):
                r = c.post("/api/m/giong/doc", json={"conId": id_, **b}, headers=h)
                assert r.status_code == 200, r.text
                return tts
        yield Nha


def test_doi_ten_giua_buoi_thi_chao_ten_moi_va_khong_gui_ten_ra_tts(nha):
    assert "Chào Na!" in nha.goi("hoc")["buoc"]["loiRob"]
    nha.goi("ho-so", {"ten": "Sóc Nâu"})
    nha.goi("ho-so", {"ten": TEN})
    b = nha.goi("hoc")["buoc"]
    assert "Chào Na bé bỏng!" in b["loiRob"]
    tts = nha.doc(nguon="rob")
    assert len(tts) == 1 and "Chào con!" in tts[0]
    assert "Na" not in tts[0] and "bỏng" not in tts[0] and "Sóc" not in tts[0]


def test_noi_chuyen_goi_du_ten_doc_to_khong_lo_ten(nha):
    nha.goi("ho-so", {"ten": TEN})
    s = nha.goi("hoc/noi-chuyen")
    assert s["robNoi"]["chu"].startswith("Hi Na bé bỏng!") and s["robNoi"]["nghia"] == "Chào Na bé bỏng!" and s["mucTieu"][0]["cau"] == "I'm Na bé bỏng."
    tts = nha.doc(nguon="noi_chuyen", tinId=s["robNoi"]["id"])
    assert tts == ["Hi Na! Say: I'm Na."]                       # ví dụ trung tính, không thành «I'm con»
    r = nha.goi("hoc/noi-chuyen", {"khoa": "luot-0001", "noiDung": "I'm na be bong"})
    assert r["ket"] == "dung" and "Na bé bỏng" in r["robNoi"]["chu"]
    nha.doc(nguon="noi_chuyen", tinId=r["robNoi"]["id"])
    assert "bé bỏng" not in json.dumps(tts, ensure_ascii=False)


def test_to_chu_thieu_khong_to_ten_nhieu_chu():
    doan = NC.danh_dau("Say: I'm Na bé bỏng.", "I'm Na bé bỏng.", "I'm", TEN)
    assert not any(d["thieu"] for d in doan)


# ---------------------------------------------------------------- tên có số / dấu câu, tên trùng từ thường, tên cũ

@pytest.mark.parametrize("noi,dien", [
    ("I'm Na 2. I'm eight years old.", "I'm na 2. I'm eight years old."), ("I'm Na2, I'm 8 years old", "I'm na2. I'm 8 years old."),
    ("I'm na two I'm eight years old", "I'm na two. I'm eight years old."), ("I'm Bé Na 10. I'm 9 years old.", "I'm bé na 10. I'm 9 years old.")])
def test_cham_ten_co_so(noi, dien):
    assert mcp_hoc.cham(noi, MAU)["ket_qua"] == "dung"
    assert o_bien.dien_theo_loi(MAU["muc_tieu"], noi) == dien


@pytest.mark.parametrize("noi", ["I'm 2. I'm eight years old.", "I'm two. I'm eight years old.", "I'm be 2. I'm eight years old.", "I'm hungry 2. I'm eight years old."])
def test_so_khong_co_ten_thi_khong_dat(noi):
    assert mcp_hoc.cham(noi, MAU)["ket_qua"] != "dung"


def test_dien_theo_loi_van_lay_dung_tuoi():
    assert o_bien.dien_theo_loi("I'm {ten}. I'm {so} years old.", "I'm na 8 year old") == "I'm na. I'm 8 years old."


def test_cham_dau_vao_dai_khong_cham_bac_hai():
    luc = time.perf_counter()
    assert not o_bien.khop("be " * 4000, "{ten} is my friend.")
    assert time.perf_counter() - luc < 2                    # trước đây > 5 giây


@pytest.mark.parametrize("ten,cau,ra", [
    ("Na 2", "I am 2. My name is Na", "I am 2. My name is X"), ("Na✨", "Hello, Na here", "Hello, X here"), ("Na.", "My name is Na", "My name is X"),
    ("Sóc-Nâu", "Hi, soc nau here", "Hi, X here"), ("Na2", "Hello, Na here. Na2!", "Hello, X here. X!"), ("Sóc.*(", "Soc likes a+b", "X likes a+b"),
    ("Bé An", "I want to be an engineer", "I want to be an engineer"), ("Bé An", "My name is be an", "My name is X"), ("May Happy", "I'm happy", "I'm happy")])
def test_che_ten_la_va_ten_trung_tu_thuong(ten, cau, ra):
    assert H.che(cau, ten, "X") == ra


def test_gia_su_che_ca_khong_dau_va_dau_to_hop():
    assert gia_su._an_ten("na be bong hỏi bài", TEN, "bạn") == "bạn hỏi bài"
    assert gia_su._an_ten(unicodedata.normalize("NFD", "Đức hỏi bài"), "Đức", "bạn") == unicodedata.normalize("NFC", "bạn hỏi bài")


def test_doi_ten_thi_lich_su_cu_van_che_ten_cu(nha):
    nha.goi("ho-so", {"ten": "Sóc Nâu"})
    nha.goi("ho-so", {"ten": "Sóc Nâu"})                    # lưu lại không đổi: không thêm tên cũ
    con = nha.con()
    assert con["ten_cu"] == ["Na"] and "ten_cu" not in json.dumps(nha.goi("hoc"))
    tin = giao_vien.tin_gui("I'm Soc", [{"vai": "con", "noi_dung": "my name is Na"}, {"vai": "rob", "noi_dung": "Great, Na!"}], loi_day.ten_che(con), "con", "chua_cham", 0, 0)
    assert "Na" not in tin and "Soc" not in tin
    nha.goi("ho-so", {"ten": "Na"})
    assert nha.con()["ten_cu"] == ["Sóc Nâu"]


@pytest.mark.parametrize("ten", ["Na", "My", "Mom"])
def test_doc_to_cau_soan_san_khong_bi_ten_trung_lam_hong(nha, ten):
    nha.goi("ho-so", {"ten": ten})
    s = nha.goi("hoc/noi-chuyen")
    assert nha.doc(nguon="noi_chuyen", tinId=s["robNoi"]["id"]) == ["Hi Na! Say: I'm Na."]
    b = {"loiRob": "Say: My mom is kind.", "loiRobGoc": "Say: My mom is kind.", "vai": "moi"}
    assert gn._rob_doc(b, ten) == "Say: My mom is kind."
