"""Cổng cuối buổi nói chuyện (kiem_tra.py): không trợ giúp, chưa đạt thì học lại, không sang buổi sau. L1 giả lập."""
import copy
import json

import httpx

import kho
import kiem_tra as KT
import noi_chuyen as NC
import soan
from test_api_m import _h, _tc
from test_chatgpt import ung_dung  # noqa: F401
from test_noi_chuyen import GT, _App, _env, _l1, aiigrow  # noqa: F401

B1 = ["Hello Rob", "This is my mom.", "This is my dad.", "I love my family."]
CAN = [[["hello", "hi"], ["rob"]], [["this is my"], ["mom", "mother"]], [["this is my"], ["dad", "father"]], [["i love"], ["family"]]]
SAI = "The weather is very hot today"
THEM = json.dumps({"noi": "Cool! And then?", "nghia": ""})


def _khoa(luot=0, ca_buoi_2=False):
    gt = copy.deepcopy(GT)
    for n, can in zip(gt["nut"], CAN):
        n["kiem_tra"] = {"vi": f"Tình huống {n['id']}", "can": can}
    if ca_buoi_2:
        for n in gt["nut"][4:]:
            n["kiem_tra"] = {"vi": f"Tình huống {n['id']}", "can": [[n["muc_tieu"]]]}
    if luot:
        gt["luot_muc_tieu"] = luot
    assert not [x for x in soan.kiem(gt) if "kiem_tra" in x]
    kho.ghi_sp({"ma": "EN-BE", "ten": "Tiếng Anh cho bé", "master_prompt": "Bé.", "giaotrinh": gt})
    kho.xuat_ban("EN-BE")


def _mo(c, monkeypatch, sai=(), **kw):
    if not kw.get("luot"):
        monkeypatch.delenv("HOI_THOAI_BAT", raising=False)
    _khoa(**kw)
    a = _App(c)
    a.st()
    for i, x in enumerate(B1):
        if i in sai:
            a.noi(SAI)
        r = a.noi(x).json()
    return a, r


def _td(a):
    return kho.doc_td(a.id, "EN-BE")


def test_hoc_xong_4_cau_chua_sang_buoi_va_khong_lo_mau(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, r = _mo(c, monkeypatch)
        n = r["noiChuyen"]
        assert not r["xongBuoi"] and n["kiemTra"] == {"vong": 1, "buoc": "hoi"} and n["dang"]
        assert all(m["cau"] == "" and m["goiY"] is None for m in n["mucTieu"])
        assert not any(x in json.dumps(n, ensure_ascii=False) for x in ("This is my mom", "I love my family"))
        assert _td(a)["nut_i"] == 0 and not _td(a).get("noi_chuyen_xong") and aiigrow == []
        assert c.post("/api/m/giong/doc", json={"conId": a.id, "nguon": "noi_chuyen", "tinId": "mau:b1-1"}, headers=_h(a.tok)).status_code >= 400


def test_dat_het_thi_sang_buoi_2(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch)
        r = [a.noi(x).json() for x in B1]
        assert [x["ket"] for x in r] == ["kt_dung"] * 3 + ["kt_dat"] and r[-1]["xongBuoi"]
        tk = _td(a)["noi_chuyen_xong"][-1]
        assert tk["ketQua"] == "dat" and tk["kiemTra"] == {"dung": 4, "tong": 4, "vong": 1} and tk["canOn"] == []
        assert a.st()["buoi"]["so"] == 2 and a.diem() == 40 and aiigrow == [("buoi-1", 100)]


def test_dung_3_tren_4_van_dat_va_on_cau_sai(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch)
        a.noi(B1[0]), a.noi(SAI), a.noi(B1[2])
        assert a.noi(B1[3]).json()["xongBuoi"]
        assert _td(a)["noi_chuyen_xong"][-1]["canOn"] == ["b1-2"] and a.st()["mucTieu"][0]["id"] == "b1-2~on"


def test_loi_cu_chua_sua_thi_3_tren_4_khong_dat(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch, sai=(1,))
        a.noi(B1[0]), a.noi(SAI), a.noi(B1[2])
        r = a.noi(B1[3]).json()
        assert not r["xongBuoi"] and "3/4" in r["robNoi"]["chu"] and r["noiChuyen"]["kiemTra"]["buoc"] == "day"


def test_truot_hoc_lai_kiem_lai_roi_dat(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch)
        a.noi(B1[0]), a.noi("I don't know"), a.noi("không biết")
        r = a.noi(B1[3]).json()
        assert not r["xongBuoi"] and "2/4" in r["robNoi"]["chu"] and "This is my mom." in r["robNoi"]["chu"]
        assert _td(a)["nut_i"] == 0 and a.st()["buoi"]["so"] == 1               # thoát ra vào lại vẫn ở buổi 1
        assert a.noi(SAI).json()["ket"] == "kt_day"
        a.noi(B1[1])
        r = a.noi(B1[2]).json()
        assert r["noiChuyen"]["kiemTra"] == {"vong": 2, "buoc": "hoi"} and "This is" not in r["robNoi"]["chu"]
        a.noi(SAI)                                                             # vòng 2 đúng 1/2 ⇒ 3/4, không có lỗi cũ trong bài ⇒ đạt
        assert a.noi(B1[2]).json()["xongBuoi"]
        tk = _td(a)["noi_chuyen_xong"][-1]
        assert tk["kiemTra"] == {"dung": 3, "tong": 4, "vong": 2} and tk["canOn"] == ["b1-2", "b1-3"]
        x = NC.chi_tiet_buoi({"id": a.id, "ten": "Na"}, tk["id"], goi_l1=False)["nhanXet"]["chu"]
        assert "3/4 câu, 2 lần" in x and "cần ôn" in x and "ngay lần đầu" not in x


def test_xin_nhac_lai_va_im_lang_khong_tinh_sai(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch)
        for x in ("", "Can you repeat that?", "nhắc lại đi"):
            r = a.noi(x).json()
            assert r["ket"] == "kt_nhac" and r["noiChuyen"]["dang"] == "b1-1"


def test_gui_lai_cung_ma_khong_cham_hai_lan(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch)
        a.noi(B1[0], khoa="khoa-kt-lap"), a.noi(B1[0], khoa="khoa-kt-lap")
        assert a.st()["dang"] == "b1-2"
        for x in B1[1:3]:
            a.noi(x)
        assert a.noi(B1[3], khoa="khoa-kt-cuoi").json()["xongBuoi"] and a.noi(B1[3], khoa="khoa-kt-cuoi").json()["xongBuoi"]
        assert len(_td(a)["noi_chuyen_xong"]) == 1


def test_noi_them_du_luot_moi_kiem_tra(ung_dung, monkeypatch, aiigrow):
    _l1(monkeypatch, THEM)
    with _tc(ung_dung) as c:
        a, r = _mo(c, monkeypatch, luot=7)
        assert r["noiChuyen"]["troChuyenThem"] and "kiemTra" not in r["noiChuyen"]
        assert c.post(a.u, json={"khoa": "dung-them-01", "ketThucThem": True}, headers=_h(a.tok)).status_code == 200
        assert a.st()["troChuyenThem"] and a.st()["buoi"]["so"] == 1            # bấm Kết thúc không né được kiểm tra
        r = [a.noi(f"I like it number {i}").json() for i in range(3)]
        assert [bool(x["noiChuyen"].get("kiemTra")) for x in r] == [False, False, True] and not r[-1]["xongBuoi"]


def test_ai_hong_van_noi_them_ba_lan_thi_vao_kiem_tra(ung_dung, monkeypatch, aiigrow):
    _l1(monkeypatch, httpx.ReadTimeout("x"))
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch, luot=20)
        r = [a.noi(f"I like it number {i}").json() for i in range(3)]
        assert [bool(x["noiChuyen"].get("kiemTra")) for x in r] == [False, False, True] and r[0]["robNoi"]["chu"].endswith("?")


def test_luyen_tung_cau_khong_di_vong_qua_cong(ung_dung, monkeypatch, aiigrow):
    monkeypatch.delenv("HOI_THOAI_BAT", raising=False)
    with _tc(ung_dung) as c:
        _khoa()
        a = _App(c)
        u = f"/api/m/con/{a.id}/hoc"
        for _ in range(40):
            b = c.get(u, headers=_h(a.tok)).json()["buoc"]
            r = c.post(f"{u}/tra-loi", json={"nodeId": b["nodeId"], "traLoi": b["mauCau"]}, headers=_h(a.tok)).json()
            if r["xongBuoi"]:
                break
        assert r["xongBuoi"] and _td(a)["nut_i"] == 3 and a.st()["buoi"]["so"] == 1
        assert KT.giu_cong(kho.doc_sp("EN-BE")["giaotrinh"], 0, 8) == 3 and KT.giu_cong(kho.doc_sp("EN-BE")["giaotrinh"], 4, 8) == 8


def test_buoi_cuoi_dat_thi_xong_khoa_roi_hoc_lai(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch, ca_buoi_2=True)
        for x in B1:
            a.noi(x)
        for _ in range(12):
            s = a.st()
            m = next(m for m in s["mucTieu"] if m["id"] == s["dang"])
            cau = m["cau"] or next(n["muc_tieu"] for n in GT["nut"] if n["id"] == m["id"])
            r = a.noi(cau).json()
            if r["xongBuoi"]:
                break
        assert r["xongKhoa"] and _td(a)["xong"] and a.st()["xongKhoa"]
        kho.hoc_lai_tu_dau(a.id, "EN-BE")
        s = a.st()
        assert s["buoi"]["so"] == 1 and "kiemTra" not in s


def test_hoc_lai_giua_luc_kiem_tra_thi_mo_buoi_moi(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch)
        kho.hoc_lai_tu_dau(a.id, "EN-BE")
        assert "kiemTra" not in a.st() and a.st()["dang"] == "b1-1"

# ------------------------------------------------------------ luyện mẫu ở tình huống mới
def _b1():
    import pathlib
    p = pathlib.Path(r"D:\AiiCafe_AiiXX\AiiRob\mau_giao_trinh\EN-B1-GT20-cum1.json")
    if not p.exists():
        import pytest
        pytest.skip("chưa có file B1 trên máy này")
    return json.loads(p.read_text("utf-8"))


def _mo_b1(c, monkeypatch):
    monkeypatch.delenv("HOI_THOAI_BAT", raising=False)
    sp = _b1()
    assert not soan.kiem(sp["giaotrinh"])
    kho.ghi_sp({**sp, "ma": "EN-BE"})
    kho.xuat_ban("EN-BE")
    a = _App(c)
    a.st()
    nut = sp["giaotrinh"]["nut"][:4]
    for n in nut:
        r = a.noi(n["muc_tieu"]).json()
    return a, r, nut


def test_b1_buoi_1_du_20_luot_roi_kiem_tra_tinh_huong_moi(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, r, nut = _mo_b1(c, monkeypatch)
        assert r["noiChuyen"]["luyen"] == {"i": 5, "tong": 20} and "sleep" not in json.dumps(r["noiChuyen"])
        for i in range(4):
            for n in nut:
                assert "luyen" in r["noiChuyen"]
                r = a.noi(n["luyen"][i]["mau"]).json()
                assert r["ket"] == ("lt_xong" if (i, n) == (3, nut[3]) else "lt_dung")
        assert r["noiChuyen"]["kiemTra"] == {"vong": 1, "buoc": "hoi"} and nut[0]["kiem_tra"][0]["vi"] in r["robNoi"]["chu"]
        assert a.noi(nut[0]["muc_tieu"]).json()["ket"] == "kt_sai"                 # thuộc câu mẫu không còn đủ để qua
        for n in nut[1:]:
            r = a.noi(n["kiem_tra"][0]["mau"]).json()
        assert r["xongBuoi"]
        k = _td(a)["noi_chuyen_xong"][-1]["kiemTra"]
        assert k["luyen"] == {"dung": 16, "tong": 16} and k["dung"] == 3


def test_luyen_sai_phai_noi_dung_mau_do_khi_kiem_tra_va_vong_2_hoi_cau_khac(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, r, nut = _mo_b1(c, monkeypatch)
        r = a.noi("I aim sleep earlier").json()
        assert r["ket"] == "lt_sai" and "I aim to sleep earlier." in r["robNoi"]["chu"]
        assert a.st()["luyen"]["i"] == 5                                          # thoát ra vào lại vẫn đúng câu
        assert a.noi("I aim sleep earlier").json()["ket"] == "lt_day"
        assert a.noi("I aim to sleep earlier").json()["noiChuyen"]["luyen"]["i"] == 6
        for i in range(4):
            for n in nut[1 if i == 0 else 0:]:
                a.noi(n["luyen"][i]["mau"])
        a.noi(SAI)                                                                # trượt đúng mẫu «aim to»
        for n in nut[1:]:
            r = a.noi(n["kiem_tra"][0]["mau"]).json()
        assert not r["xongBuoi"] and "3/4" in r["robNoi"]["chu"] and nut[0]["kiem_tra"][0]["mau"] in r["robNoi"]["chu"]
        r = a.noi(nut[0]["kiem_tra"][0]["mau"]).json()
        assert nut[0]["kiem_tra"][1]["vi"] in r["robNoi"]["chu"]
        assert a.noi(nut[0]["kiem_tra"][1]["mau"]).json()["xongBuoi"]


def test_b1_bat_loi_hay_gap():
    nut = {n["id"]: n for n in _b1()["giaotrinh"]["nut"]}
    for id_, i, sai, dung in [
        ("b1-1", 0, "I aim to sleeping", "i aim to go to bed early"), ("b1-1", 2, "My sister aim to save money", "She aims to save more money"),
        ("b1-1", 3, "What you aim to achieve this year", "What do you aim to do this year?"),
        ("b1-2", 1, "Although I'm tired, but I make time to study English", "Even though I am tired I always make time to learn English"),
        ("b1-2", 2, "Although my mom is busy, she make time to cook", "Though my mother is busy she always makes time to cook dinner"),
        ("b1-3", 1, "My top priority this week is finish my project", "My top priority is to finish the project this week"),
        ("b1-3", 3, "Last year my top priority is learning English", "My top priority last year was to learn English"),
        ("b1-4", 2, "How do your sister stay productive", "How does your sister always stay productive at work"),
        ("b1-4", 3, "How did you stayed organized at the class", "How did you keep everything organized in school"),
    ]:
        x = nut[id_]["luyen"][i]
        assert not KT.dung(sai, x), sai
        assert KT.dung(dung, x), dung

# ------------------------------------------------------------ hỏi nghĩa / không hiểu: trả lời từ giáo trình, không gọi AI
def test_hoi_nghia_va_khong_hieu_khong_goi_ai_khong_tinh_sai(ung_dung, monkeypatch, aiigrow):
    goi = _l1(monkeypatch, httpx.ReadTimeout("x"))
    with _tc(ung_dung) as c:
        sp = _b1()
        kho.ghi_sp({**sp, "ma": "EN-BE"})
        kho.xuat_ban("EN-BE")
        a = _App(c)
        a.st()
        for cau, co in [("Improve nghĩa là gì vậy?", "cải thiện"), ("what does improve mean", "cải thiện"), ("minh khong hieu", "Năm nay bạn muốn"),
                        ("Nó nghĩa là gì?", "cân bằng giữa công việc"), ("I don't understand", "I aim to…"), ("Từ banana nghĩa là gì?", "cân bằng giữa"),
                        ("My cat is sleeping on the table", "I aim to…")]:
            r = a.noi(cau).json()
            assert r["ket"] == "tro_giup" and co in r["robNoi"]["chu"], (cau, r["ket"], r["robNoi"]["chu"])
        st = _td(a)["noi_chuyen"]
        assert goi == [] and st["sai"] == {} and not st.get("noi") and r["noiChuyen"]["dang"] == "b1-1"
        a.noi("Sao không dùng want mà dùng aim?")
        assert goi                                                                 # câu hỏi máy không có sẵn lời đáp ⇒ vẫn nhờ AI


def test_tra_tu_va_khong_nham_cau_tra_loi():
    import tro_giup as TG
    nut = {n["id"]: n for n in _b1()["giaotrinh"]["nut"]}
    assert TG.tra_tu("Giải thích cho mình local, từ local nghĩa là gì?", nut["b2-2"]["ngu_lieu"])["noi_dung"] == "locals"
    assert TG.tra_tu("người địa phương tiếng Anh nói sao", nut["b2-2"]["ngu_lieu"])["noi_dung"] == "locals"
    for s in ("I don't know many people there", "I don't understand my boss sometimes", "I want to help my family", "It means a lot to me", "What helps people reduce stress?"):
        assert TG.loai(s) == "", s


def test_luyen_hoi_giup_khong_tinh_sai_con_kiem_tra_thi_khong_giup(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, r, nut = _mo_b1(c, monkeypatch)
        for cau in ("Mình không biết", "improve nghĩa là gì"):
            r = a.noi(cau).json()
            assert r["ket"] == "lt_nhac" and r["noiChuyen"]["luyen"]["i"] == 5 and nut[0]["luyen"][0]["vi"] in r["robNoi"]["chu"]
        for i in range(4):
            for n in nut:
                a.noi(n["luyen"][i]["mau"])
        assert _td(a)["noi_chuyen"]["lt_kq"] == {"dung": 16, "tong": 16, "sai": []}
        assert a.noi("aim nghĩa là gì").json()["ket"] == "kt_nhac" and a.noi("không biết").json()["ket"] == "kt_sai"


def test_cau_tu_do_khong_con_duoc_tinh_dung_cho_mau_make_time():
    import mcp_hoc
    n = next(n for n in _b1()["giaotrinh"]["nut"] if n["id"] == "b1-2")
    assert mcp_hoc.cham("I go to school.", n)["ket_qua"] == "sai" and mcp_hoc.cham("Although I'm busy, I make time to read", n)["ket_qua"] == "dung"
