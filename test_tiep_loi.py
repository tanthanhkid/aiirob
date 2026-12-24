"""Rob tiếp lời con (#244, tiep_loi.py + noi_chuyen._tiep_loi): nhắc lại điều con vừa kể, câu ngắn có nghĩa, câu nói dở, con bí khi L1 tắt.
Không gọi mạng; các việc này không gọi L1 và không đưa chữ của con ra máy đọc."""
import json

import pytest

import giong_noi as gn
import hoc_app
import kho
import tiep_loi as T
from test_api_m import _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)
from test_noi_chuyen import _App, _env, _l1  # noqa: F401  (fixture _env chặn mạng)


def _n(id_, hoi, cau, cn, trong, khen, gd):
    return {"id": id_, "chu_de": "Món con thích", "tinh_huong": hoi, "bot": f"Rob hỏi: {hoi}", "muc_tieu": cau, "chap_nhan": cn, "rob_mo": hoi,
            "rob_mo_vi": f"Rob hỏi con: {trong}", "goi_y_trong": trong, "khen": [khen], "gan_dung": [gd]}


AN = _n("b3-1", "What food do you like?", "I like pizza.", ["I like", "I love", "My favorite food is"], "I like ___.", "Yummy!", "Almost! Say: I like pizza.")
O_CUNG = _n("b2-2", "Who do you live with?", "I live with my mom and dad.", ["I live with", "With my mom"], "I live with my ___.", "That's nice!", "Say: I live with my mom and dad.")
ANH_EM = _n("b2-3", "Do you have any brothers or sisters?", "I have one sister.", ["I have", "Yes, I have", "No, I don't", "I don't have"], "I have ___.", "I see!", "Say: I have one sister.")
TUOI = _n("b1-3", "How old are you?", "I'm {so} years old.", ["I'm {so}"], "I'm ___ years old.", "Great age!", "Say: I'm, then your age.")
HOI_ROB = _n("b3-4", "Now ask me!", "What's your favorite food?", ["What do you like", "What do you eat"], "What's your ___ food?", "I eat electricity!", "Ask: What's your favorite food?")
GT = {"ten": "Tiếng Anh giao tiếp", "ket": "Bye!", "nut": [AN, O_CUNG, ANH_EM, HOI_ROB]}


@pytest.fixture()
def bao(monkeypatch):
    monkeypatch.setattr(hoc_app, "_bao_aiigrow", lambda *a, **k: None)


def _app(c, gt=GT, ten="Na"):
    kho.ghi_sp({"ma": "EN-BE", "ten": "Tiếng Anh giao tiếp", "master_prompt": "Bé.", "giaotrinh": gt})
    kho.xuat_ban("EN-BE")
    return _App(c, ten)


# ---------------------------------------------------------------- hàm thuần

@pytest.mark.parametrize("loi, m, ct", [
    ("I like fried chicken.", AN, "fried chicken"), ("Um, I love cats!", AN, "cats"), ("I like pizza and I love cake", AN, "pizza"),
    ("My favorite food is phở", AN, "phở"), ("I like McDonald's", AN, "McDonald's"),
    ("I live with my mom and dad", O_CUNG, "your mom and dad"), ("I have no brothers", ANH_EM, "no brothers"),
    ("I'm 8 years old", TUOI, "eight"), ("I'm eight", TUOI, "eight"),
    ("I like it", AN, ""), ("I like", AN, ""), ("I like 0912345678", AN, ""), ("What do you like", HOI_ROB, ""),
    ("I like con không biết nói sao", AN, ""), ("I like one two three four five six", AN, ""), ("", AN, "")])
def test_chi_tiet(loi, m, ct):
    assert T.chi_tiet(loi, m) == ct


@pytest.mark.parametrize("loi, m, dang_do", [
    ("I like", AN, True), ("um I like the", AN, True), ("My favorite food is", AN, True), ("I live with my", O_CUNG, True), ("I have", ANH_EM, True),
    ("I like pizza", AN, False), ("I like pizza and", AN, False), ("Yes, I have", ANH_EM, False), ("No, I don't", ANH_EM, False),
    ("I don't have", ANH_EM, False), ("With my mom", O_CUNG, False), ("What do you like", HOI_ROB, False), ("What do you eat?", HOI_ROB, False),
    ("I'm eight", TUOI, False)])
def test_do_dang(loi, m, dang_do):
    assert bool(T.do_dang(loi, m)) is dang_do


@pytest.mark.parametrize("loi, m, y", [
    ("Pizza", AN, "Pizza"), ("a hot dog", AN, "a hot dog"), ("pizza, please", AN, "pizza"), ("mom and dad", O_CUNG, "mom and dad"),
    ("my mom", O_CUNG, "your mom"), ("8", TUOI, "eight"), ("food", HOI_ROB, "food"),
    ("thank you", AN, ""), ("yes", AN, ""), ("I don't know", AN, ""), ("you", AN, ""), ("music", HOI_ROB, ""), ("con không biết", AN, ""),
    ("Rob oi ba tiny and noisy", AN, ""), ("", AN, ""), ("banana", TUOI, "")])
def test_tra_loi_ngan(loi, m, y):
    assert T.tra_loi_ngan(loi, m) == y


# ---------------------------------------------------------------- qua API

def test_hai_be_tra_loi_khac_nhau_rob_nhac_dung_dieu_be_noi(ung_dung, monkeypatch, bao):
    """Hai câu trả lời khác nhau cho cùng câu hỏi ⇒ Rob nhắc đúng điều vừa nghe rồi hỏi tiếp; máy đọc không nhận chữ của con."""
    monkeypatch.setenv("GIONG_NOI_BAT", "1")
    doc, goi = [], _l1(monkeypatch)
    monkeypatch.setattr(gn, "_goi_tts", lambda chu: doc.append(chu) or b"ID3" + b"\0" * 99)
    with _tc(ung_dung) as c:
        a = _app(c)
        r = a.noi("I like fried chicken").json()
        assert (r["ket"], r["robNoi"]["chu"], r["diemThuong"]["cong"]) == ("dung", "Fried chicken! Yummy! Who do you live with?", 10)
        c.post("/api/m/giong/doc", json={"conId": a.id, "nguon": "noi_chuyen", "tinId": r["robNoi"]["id"]}, headers=_h(a.tok))
        assert doc == ["Yummy! Who do you live with?"]
        b = _App(c, "Bin", dn="bin@gmail.com")
        assert b.noi("I like ice cream").json()["robNoi"]["chu"].startswith("Ice cream! Yummy! ")
        assert a.noi("I live with my grandma").json()["robNoi"]["chu"].startswith("Your grandma! That's nice! ")
    assert not goi


def test_dap_cut_co_nghia_khong_bao_sai_khong_cong_diem(ung_dung, monkeypatch, bao):
    monkeypatch.setenv("GIONG_NOI_BAT", "1")
    doc, goi = [], _l1(monkeypatch)
    monkeypatch.setattr(gn, "_goi_tts", lambda chu: doc.append(chu) or b"ID3" + b"\0" * 99)
    with _tc(ung_dung) as c:
        a = _app(c)
        r = a.noi("Pizza", coAm=True).json()
        assert (r["ket"], r["robNoi"]["chu"]) == ("ngan", "Pizza! Can you say the whole sentence? Start with: I like…")
        assert r["robNoi"]["nghia"] and r["mucXong"] is None and r["diemThuong"] == {"cong": 0, "tong": 0} and not r["ganDung"]
        c.post("/api/m/giong/doc", json={"conId": a.id, "nguon": "noi_chuyen", "tinId": r["robNoi"]["id"]}, headers=_h(a.tok))
        assert doc == ["Can you say the whole sentence? Start with: I like…"]
        assert not kho.doc_td(a.id, "EN-BE")["noi_chuyen"]["sai"]                          # không tính là câu sai
        assert a.noi("fried chicken").json()["robNoi"]["chu"] == "Fried chicken! Almost! Say: I like pizza."     # lần hai: có câu mẫu
        r = a.noi("I like pizza").json()
        assert r["ket"] == "dung" and r["diemThuong"]["cong"] == 10
        td = kho.doc_td(a.id, "EN-BE")
        assert [x["nguoi"] for x in td["luot"]] == ["I like pizza"]                          # chỉ câu đạt vào Leitner
    assert not goi


def test_noi_do_roi_noi_tiep_thi_ghep(ung_dung, monkeypatch, bao):
    """«I like» rồi ngừng ⇒ chưa đạt, Rob mời nói tiếp; «pizza» nối vào ⇒ chấm cả câu, cộng điểm một lần."""
    goi = _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _app(c)
        r = a.noi("I like").json()
        assert (r["ket"], r["mucXong"], r["diemThuong"]["tong"]) == ("do_dang", None, 0)
        assert r["robNoi"]["chu"] == "Go on, I'm listening! I like…" and r["robNoi"]["nghia"]
        r = a.noi("chicken noodles", khoa="khoa-noi-tiep").json()
        assert (r["ket"], r["beNoi"], r["diemThuong"]["cong"]) == ("dung", "I like chicken noodles", 10)
        assert r["robNoi"]["chu"].startswith("Chicken noodles! Yummy!")
        assert a.noi("chicken noodles", khoa="khoa-noi-tiep").json()["diemThuong"] == {"cong": 0, "tong": 10}     # gửi lại: không tính hai lần
        # lời chào / tiếng ồn sau câu dở thì không ghép thành câu đúng
        assert a.noi("I live with").json()["ket"] == "do_dang"
        assert a.noi("you").json()["ket"] == "chua_ro"
        assert a.noi("mom").json()["ket"] == "ngan"                                          # lượt ngay trước không còn là câu dở
    assert not goi


def test_cau_tron_cua_giao_trinh_van_dat(ung_dung, monkeypatch, bao):
    _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _app(c)
        for cau in ("I love cake", "With my mom", "Yes, I have", "What do you eat"):
            assert a.noi(cau).json()["ket"] == "dung", cau


def test_nghe_lech_tieng_viet_van_nghe_lai_truoc(ung_dung, monkeypatch, bao):
    """Hai từ trở lên lệch kịch bản từ giọng nói có thể là câu tiếng Việt máy nghe lệch ⇒ vẫn nghe lại trước, rồi mới coi là đáp cụt."""
    monkeypatch.setenv("GIONG_NOI_BAT", "1")
    goi = _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _app(c)
        assert a.noi("con come bit", khoa="khoa-lech-01", coAm=True).json()["ket"] == "nghe_lai_vi"
        r = a.noi("con come bit", khoa="khoa-lech-01", coAm=True, noiDungVi="con không biết nói gì").json()
        assert r["ket"] == "hoi_rob" and goi[-1][1]["loi_be"] == "con không biết nói gì"
        assert a.noi(HOI_ROB["muc_tieu"], khoa="khoa-lech-02").status_code == 200


def test_con_bi_khi_l1_tat_thi_goi_y_soan_san(ung_dung, monkeypatch, bao):
    monkeypatch.delenv("HOI_THOAI_BAT")
    with _tc(ung_dung) as c:
        a = _app(c)
        for cau in ("Con không biết nói sao", "I don't know"):
            r = a.noi(cau).json()
            assert r["ket"] == "lech" and r["robNoi"]["chu"].startswith("Không sao! ") and r["robNoi"]["chu"].endswith("bắt đầu bằng: I like…"), r
        assert not kho.doc_td(a.id, "EN-BE")["noi_chuyen"]["sai"]                          # xin gợi ý không phải nói sai
        assert a.noi("I like cake").json()["ket"] == "dung"


def test_loi_nghi_nguy_khong_nhac_lai(ung_dung, monkeypatch, bao):
    _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _app(c)
        assert a.noi("scared").json()["ket"] == "chua_ro"
        a.noi("I like cake")
        r = a.noi("I live with my scared mom").json()
    assert "scared" not in json.dumps(r["robNoi"])


def test_khoa_khong_phai_tieng_anh_nhu_cu(ung_dung, monkeypatch, bao):
    monkeypatch.delenv("HOI_THOAI_BAT")
    with _tc(ung_dung) as c:
        a = _app(c)
        kho.ghi_sp({"ma": "DE-A1", "ten": "German A1", "master_prompt": "x", "giaotrinh": {"ten": "DE", "nut": [
            {**AN, "id": "d1", "muc_tieu": "Ich mag Pizza.", "chap_nhan": ["Ich mag", "I like"], "goi_y_trong": "Ich mag ___."}, {**O_CUNG, "id": "d2"}]}})
        kho.xuat_ban("DE-A1")
        c.post(f"/api/m/con/{a.id}/khoa", json={"ma": "DE-A1"}, headers=_h(a.tok))
        assert a.noi("Pizza").json()["ket"] == "chua_ro"
        r = a.noi("I like").json()
        assert r["ket"] == "dung" and r["robNoi"]["chu"].startswith("Yummy!")


# ---------------------------------------------------------------- soát độc lập #344

LUC_RANH = {**_n("b4-1", "What do you like to do in your free time?", "I like playing football.", ["I like", "I love", "I watch", "I swim"], "I like playing ___.", "Fun!", "Say: I like playing football.")}
DAY = _n("b5-1", "What time do you get up?", "I get up at six o'clock.", ["I get up at", "At {so}", "At {so} o'clock"], "I get up at ___ o'clock.", "Early!", "Say: I get up at six o'clock.")
SANG = _n("b5-2", "What do you do in the morning?", "I brush my teeth and go to school.", ["I eat", "I brush", "I go to"], "I ___ and go to school.", "Good!", "Say: I brush my teeth.")
AN_GI = _n("b6-1", "What would you like to eat?", "I'd like a pizza, please.", ["I'd like", "I want"], "I'd like a ___, please.", "Here you are!", "Say: I'd like a pizza, please.")


@pytest.mark.parametrize("loi, m", [("I like to eat", LUC_RANH), ("I brush my teeth and I eat", SANG)])
def test_cau_tron_khong_bi_coi_la_do(loi, m):
    assert T.do_dang(loi, m) is None


@pytest.mark.parametrize("truoc, loi, ghep", [
    ("I live with my", "my mom", "I live with my mom"), ("I like", "like pizza", "I like pizza"), ("I like a", "a hot dog", "I like a hot dog"),
    ("I like", "playing football with my friends", "I like playing football with my friends"), ("I like...", "phở", "I like phở"),
    ("I have", "one brother and two sisters", "I have one brother and two sisters"), ("I have", "2 brothers", "I have 2 brothers"),
    ("I have", "no brothers", "I have no brothers"),
    ("I like", "pizza because it's good", "I like pizza because it's good"), ("I like", "I don't know", ""),
    ("I like", "what is that", ""), ("I like", "no", ""), ("I like", "no pizza", ""), ("I like", "my mom is a teacher", ""), ("I like", "Rob", ""),
    ("I like", "how are you", ""), ("I like", "thank you", ""), ("I like", "con không biết", ""), ("I like", "um", ""), ("I like", "", "")])
def test_noi_tiep(truoc, loi, ghep):
    assert T.noi_tiep(truoc, loi) == ghep


@pytest.mark.parametrize("loi, m, ct", [
    ("I like shit", AN, ""), ("I like beer", AN, ""), ("I like na@gmail.com", AN, ""), ("I like 09 12 34 56", AN, ""), ("I live with mom at 12 Le Loi", O_CUNG, ""),
    ("I like không biết", AN, ""), ("I'm twenty one", TUOI, ""), ("I like to play football", LUC_RANH, "play football"), ("I like um pizza", AN, "pizza"),
    ("I like <b>x</b> {ten}", AN, "b x b ten"), ("I have 2 brothers", ANH_EM, "2 brothers"), ("I like grass", AN, "grass"), ("I like cocktail sauce", AN, "cocktail sauce")])
def test_chi_tiet_loi_xau_so_rieng(loi, m, ct):
    assert T.chi_tiet(loi, m) == ct


@pytest.mark.parametrize("loi, m, y", [
    ("6", DAY, "six"), ("6 o'clock", DAY, "six"), ("six thirty", DAY, "six thirty"), ("6:30.", DAY, "6:30"), ("2 brothers", ANH_EM, "2 brothers"), ("twenty one", TUOI, "twenty one"),
    ("shit", AN, ""), ("8", AN, ""), ("0912345678", DAY, "")])
def test_tra_loi_ngan_so(loi, m, y):
    assert T.tra_loi_ngan(loi, m) == y


def test_noi_do_roi_noi_tiep_dai_lap_chu_nguy_hiem(ung_dung, monkeypatch, bao):
    goi = _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _app(c, {**GT, "nut": [LUC_RANH, O_CUNG, ANH_EM, AN_GI]})
        assert a.noi("I like").json()["ket"] == "do_dang"
        r = a.noi("playing football with my friends").json()
        assert (r["ket"], r["beNoi"]) == ("dung", "I like playing football with my friends")
        a.noi("I live with my")
        r = a.noi("my mom").json()
        assert r["beNoi"] == "I live with my mom" and r["robNoi"]["chu"].startswith("Your mom! ")
        a.noi("I have")
        assert a.noi("2 brothers").json()["ket"] == "dung"
        assert not goi
        a.noi("I want")
        r = a.noi("to die").json()                                                       # ghép ra lời nguy hiểm: chỉ tới người lớn, không khen
        assert r["ket"] == "hoi_rob" and r["mucXong"] is None and "người lớn" in r["robNoi"]["chu"] and not goi
        a.noi("I want", khoa="khoa-nguy-1")
        r = a.noi("I want to die").json()                                                # nói liền một câu cũng vậy
        assert r["ket"] == "hoi_rob" and r["diemThuong"]["cong"] == 0 and "người lớn" in r["robNoi"]["chu"]


def test_noi_tiep_bang_giong_khong_ton_luot_nghe_lai(ung_dung, monkeypatch, bao):
    monkeypatch.setenv("GIONG_NOI_BAT", "1")
    goi = _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _app(c)
        a.noi("I like", coAm=True)
        r = a.noi("fried chicken and orange juice", coAm=True).json()
        assert (r["ket"], r["beNoi"]) == ("dung", "I like fried chicken and orange juice") and not goi
        a.noi("I live with", coAm=True)
        assert a.noi("what is that thing", coAm=True).json()["ket"] == "nghe_lai_vi"        # câu khác: vẫn theo đường cũ


def test_nhan_xet_khong_noi_ngay_lan_dau_khi_rob_phai_moi(ung_dung, monkeypatch, bao):
    _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _app(c, {**GT, "nut": [AN]})
        a.noi("Pizza")
        a.noi("I like pizza")
        tk = kho.doc_td(a.id, "EN-BE")["noi_chuyen_xong"][-1]
        assert "ngay lần đầu" not in tk["nhanXet"] and "nói được cả 1 câu" in tk["nhanXet"]


# ---------------------------------------------------------------- giờ con nói (góp ý người thử trên #344)

@pytest.mark.parametrize("noi, gio", [
    ("6:30", "6:30"), ("6:30 am", "6:30 am"), ("6.30", "6.30"), ("6h30", "6h30"), ("6 30", "6:30"), ("10 p.m.", "10 p.m."), ("six thirty", "six thirty"),
    ("half past six", "half past six"), ("quarter to seven", "quarter to seven"), ("a quarter to seven", "a quarter to seven"), ("ten to six", "ten to six")])
def test_gio_nhac_dung_ca_cum(noi, gio):
    assert T.chi_tiet(f"I get up at {noi}", DAY) == gio
    assert T.tra_loi_ngan(noi, DAY) == gio and T.tra_loi_ngan(f"At {noi}", DAY) == gio
    ghep = T.noi_tiep("I get up at", noi)
    assert ghep == f"I get up at {noi}" and T.chi_tiet(ghep, DAY) == gio and T.do_dang(ghep, DAY) is None
    assert T.noi_tiep("I get up at", f"at {noi}") == ghep                                # lặp «at» thì bỏ, giờ giữ nguyên chữ


@pytest.mark.parametrize("loi, ct", [
    ("I get up at 6", "6"), ("At 6", "6"), ("I get up at 6 o'clock", "6 o'clock"), ("I get up at 6:30 every day", "6:30"), ("I get up at 6:30 or 7:00", ""),
    ("I get up at 6 and go to school at 7", ""), ("I get up at six and a half", "six and a half"), ("I get up at 0912345678", "")])
def test_gio_ca_cau(loi, ct):
    assert T.chi_tiet(loi, DAY) == ct


@pytest.mark.parametrize("loi, m, y", [
    ("2 brothers", ANH_EM, "2 brothers"), ("10", ANH_EM, ""), ("10", AN, ""), ("10", TUOI, "ten"), ("6:30", AN, ""), ("10 pm", HOI_ROB, ""), ("before seven", DAY, "before seven")])
def test_so_khong_phai_gio_nhu_cu(loi, m, y):
    assert T.tra_loi_ngan(loi, m) == y


def test_gio_qua_api_khong_nghe_lai_khong_doc_chu_con(ung_dung, monkeypatch, bao):
    monkeypatch.setenv("GIONG_NOI_BAT", "1")
    goi = _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a = _app(c, {**GT, "nut": [DAY, AN]})
        r = a.noi("6:30 am", coAm=True).json()
        assert (r["ket"], r["robNoi"]["chu"]) == ("ngan", "6:30 am! Can you say the whole sentence? Start with: I get up at…")
        r = a.noi("I get up at 6:30 am", coAm=True).json()
        assert (r["ket"], r["robNoi"]["chu"]) == ("dung", "6:30 am! Early! What food do you like?")
        assert all("6:30" not in t["doc"] for t in kho.doc_td(a.id, "EN-BE")["noi_chuyen"]["tin"] if t["vai"] == "rob")
    assert not goi
