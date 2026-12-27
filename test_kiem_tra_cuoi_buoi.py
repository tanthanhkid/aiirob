"""Kiểm tra cuối buổi để chọn câu ôn, luôn được học tiếp. L1 giả lập."""
import copy
import json

import pytest

import kho
import kiem_tra as KT
import noi_chuyen as NC
import soan
from test_api_m import _h, _tc
from test_chatgpt import ung_dung  # noqa: F401
from test_noi_chuyen import GT, _App, _l1, aiigrow  # noqa: F401

B1 = ["Hello Rob", "This is my mom.", "This is my dad.", "I love my family."]
CAN = [[["hello", "hi"], ["rob"]], [["this is my"], ["mom", "mother"]], [["this is my"], ["dad", "father"]], [["i love"], ["family"]]]
SAI = "The weather is very hot today"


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


def test_loi_cu_van_duoc_hoc_tiep_va_on_lai(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch, sai=(1,))
        a.noi(B1[0]), a.noi(SAI), a.noi(B1[2])
        r = a.noi(B1[3]).json()
        assert r["xongBuoi"] and r["ket"] == "kt_dat"
        assert _td(a)["noi_chuyen_xong"][-1]["canOn"] == ["b1-2"]


def test_duoi_70_van_sang_buoi_sau_va_on_cau_sai(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch)
        for x in (B1[0], SAI, SAI, B1[3]):
            r = a.noi(x).json()
        assert r["xongBuoi"] and r["ket"] == "kt_can_on"
        tk = _td(a)["noi_chuyen_xong"][-1]
        assert tk["kiemTra"] == {"dung": 2, "tong": 4, "vong": 1}
        assert tk["ketQua"] == "can_on" and tk["canOn"] == ["b1-2", "b1-3"]
        x = NC.chi_tiet_buoi({"id": a.id, "ten": "Na"}, tk["id"], goi_l1=False)["nhanXet"]["chu"]
        assert "2/4" in x and "Cần ôn" in x
        st = a.st()
        assert st["buoi"]["so"] == 2
        assert [m["id"] for m in st["mucTieu"][:2]] == ["b1-2~on", "b1-3~on"]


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


def test_khong_goi_ai_bu_luot_du_co_cau_hinh_cu(ung_dung, monkeypatch, aiigrow):
    goi = _l1(monkeypatch)
    with _tc(ung_dung) as c:
        a, r = _mo(c, monkeypatch, luot=20)
        assert r["noiChuyen"]["kiemTra"]["buoc"] == "hoi"
        assert not goi


def test_luyen_tung_cau_sang_buoi_ke_khong_can_kiem_tra_rob(ung_dung, monkeypatch, aiigrow):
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
        assert r["xongBuoi"] and _td(a)["nut_i"] == 4 and a.st()["buoi"]["so"] == 2


@pytest.mark.parametrize("can_on", [False, True])
def test_buoi_cuoi_luon_xong_khoa_roi_hoc_lai(ung_dung, monkeypatch, aiigrow, can_on):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch, ca_buoi_2=True)
        for x in B1:
            a.noi(x)
        for _ in range(12):
            s = a.st()
            m = next(m for m in s["mucTieu"] if m["id"] == s["dang"])
            cau = m["cau"] or next(n["muc_tieu"] for n in GT["nut"] if n["id"] == m["id"])
            r = a.noi(SAI if can_on and s.get("kiemTra") else cau).json()
            if r["xongBuoi"]:
                break
        assert r["xongKhoa"] and _td(a)["xong"] and a.st()["xongKhoa"]
        tk = _td(a)["noi_chuyen_xong"][-1]
        assert tk["ketQua"] == ("can_on" if can_on else "dat")
        if can_on:
            assert tk["kiemTra"]["dung"] == 0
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
    p = kho.HERE / "tests" / "fixtures" / "EN-B1-GT20-cum1.json"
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


def test_luyen_sai_van_sang_buoi_moi_va_on_mau_do(ung_dung, monkeypatch, aiigrow):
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
        assert r["xongBuoi"] and "3/4" in r["robNoi"]["chu"]
        assert _td(a)["noi_chuyen_xong"][-1]["canOn"] == ["b1-1"]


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


def test_nguong_70_phan_tram():
    kt = {"cau": list(range(10)), "dat": list(range(7))}
    assert KT.qua(kt)
    kt["dat"].pop()
    assert not KT.qua(kt)


@pytest.mark.parametrize("ma,so_buoi", [("B1", 5), ("EN-GT", 6), ("EN-DL", 3)])
def test_het_khoa_bang_loi_mau(ung_dung, monkeypatch, aiigrow, ma, so_buoi):
    import khuon_buoi
    monkeypatch.delenv("HOI_THOAI_BAT", raising=False)
    if ma == "B1":
        sp = _b1()
    elif ma == "EN-GT":
        sp = json.loads((kho.HERE / "mau_noi" / "EN-GT.json").read_text(encoding="utf-8"))
    else:
        gt = json.loads((kho.HERE / "giaotrinh.json").read_text(encoding="utf-8"))
        sp = {"giaotrinh": gt, "ten": gt["ten"], "master_prompt": "Du lịch"}
    gt = sp["giaotrinh"]
    assert not soan.kiem(gt)
    assert len(khuon_buoi.chia_buoi(gt)) == so_buoi
    ds = {n["id"]: n for n in gt["nut"]}
    with _tc(ung_dung) as c:
        kho.ghi_sp({**sp, "ma": "EN-BE"})
        kho.xuat_ban("EN-BE")
        a = _App(c)
        for buoi in range(1, so_buoi + 1):
            st = a.st()
            assert st["buoi"]["so"] == buoi
            dem = {"mau": 0, "luyen": 0, "kt": 0}
            for _ in range(40):
                n = ds[st["dang"].split("~")[0]]
                if st.get("luyen"):
                    loai = "luyen"
                    muc = n["luyen"][dem["luyen"] // 4]
                    assert muc["vi"] in st["robNoi"]["chu"]
                    if muc.get("khung"):
                        assert next(m for m in st["mucTieu"] if m["id"] == st["dang"])["cau"] == muc["khung"]
                    cau = muc["mau"]
                    assert NC.cau_rob({"id": a.id}, "mau:" + st["dang"]) == cau
                elif st.get("kiemTra"):
                    loai = "kt"
                    k = n["kiem_tra"]
                    cau = (k[0] if isinstance(k, list) else k).get("mau") or n["muc_tieu"]
                else:
                    loai = "mau"
                    cau = n["muc_tieu"].replace("{ten}", "Na").replace("{so}", "six")
                dem[loai] += 1
                r = a.noi(cau, coAm=True).json()
                assert r["ket"] in ("dung", "lt_dung", "lt_xong", "kt_dung", "kt_dat"), (ma, buoi, cau, r["ket"])
                if r["xongBuoi"]:
                    break
                st = r["noiChuyen"]
            assert r["xongBuoi"] and bool(r["xongKhoa"]) == (buoi == so_buoi)
            assert dem["kt"] == (4 if ma == "B1" else 0)
            assert dem["luyen"] == ([16, 12, 12, 15, 12][buoi - 1] if ma == "B1" else 0)
            print(ma, buoi, dem)
        assert _td(a)["xong"]


def test_b1_kiem_tra_2_den_5_can_van_dung():
    ds = _b1()["giaotrinh"]["nut"][4:]
    for n in ds:
        k = n["kiem_tra"]
        assert KT.dung(k["mau"], k)
        assert not KT.dung(n["muc_tieu"], k)
        assert not KT.dung("I don't " + k["mau"], k)
    k = ds[0]["kiem_tra"]
    assert KT.dung("I have been to Huế recently.", k)
    assert not KT.dung("I've been to Japan.", k)
    assert not KT.dung("I've never been to Hue.", k)
