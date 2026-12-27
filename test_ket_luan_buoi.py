"""#349 kết luận «Đạt / Cần ôn» luôn hiện ở màn Xong buổi, trang buổi và báo cáo của Ba Mẹ — có / không có kiểm tra, có / không có nhận xét AI.
Kèm: «đúng lần đầu» khớp với kết luận, và câu sai không lọt vào hàng chờ chấm oan. L1 giả lập, không mạng."""
import pytest

import kho
import noi_chuyen as NC
import so_lieu
from test_api_m import _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)
from test_kiem_tra_cuoi_buoi import B1, SAI, _mo
from test_nhan_xet_buoi import _nx, _nx_l1
from test_noi_chuyen import _App, _env, aiigrow  # noqa: F401  (fixture)


def _man(a):
    """(Xong buổi của con, trang buổi của Ba Mẹ, báo cáo tuần) qua API như app gọi."""
    g = lambda d: a.c.get(f"/api/m/con/{a.id}/{d}", headers=_h(a.tok)).json()  # noqa: E731
    tk = g("hoc/xong-buoi")["tongKet"]
    return tk, g(f"buoi-noi/{tk['ma']}"), g("bao-cao")


def _tk_luu(a):
    return kho.doc_td(a.id, "EN-BE")["noi_chuyen_xong"][-1]


def _hoc(a, sai=()):
    for i, cau in enumerate(B1):
        if i in sai:
            a.noi(SAI)
        r = a.noi(cau).json()
    assert r["xongBuoi"]


def _thay_ket_luan(man, nhan, ket_qua):
    tk, buoi, bc = man
    khac = "Đạt" if nhan == "Cần ôn" else "Cần ôn"
    for kl, chu in ((tk["ketLuan"], tk["nhanXet"]), (buoi["ketLuan"], buoi["nhanXet"]["chu"]), (bc["nhanXet"]["ketLuan"], bc["nhanXet"]["chu"])):
        assert kl["ketQua"] == ket_qua and nhan in chu and khac not in chu, chu
    assert buoi["ketQua"] == ket_qua


@pytest.mark.parametrize("sai,nhan,ket_qua,vung", [((), "Đạt", "dat", 4), ((1,), "Đạt", "dat", 3), ((1, 2), "Cần ôn", "can_on", 2)])
def test_khong_kiem_tra_khong_ai_van_hien_ket_luan(ung_dung, monkeypatch, aiigrow, sai, nhan, ket_qua, vung):
    monkeypatch.delenv("HOI_THOAI_BAT")
    with _tc(ung_dung) as c:
        a = _App(c)
        _hoc(a, sai)
        man = _man(a)
        _thay_ket_luan(man, nhan, ket_qua)
        assert man[0]["ketLuan"] == man[1]["ketLuan"] == man[2]["nhanXet"]["ketLuan"]
        kl = man[0]["ketLuan"]
        assert (kl["kiemTra"], kl["dung"], kl["tong"]) == (False, vung, 4) and kl["canOn"] == [B1[i] for i in sai]


@pytest.mark.parametrize("hoi,nhan,ket_qua", [((), "Đạt", "dat"), ((1, 2), "Cần ôn", "can_on")])
def test_khong_kiem_tra_co_nhan_xet_ai_van_hien_ket_luan(ung_dung, monkeypatch, aiigrow, hoi, nhan, ket_qua):
    goi = _nx_l1(monkeypatch, _nx("{ten} giỏi lắm, nói rõ «I love my family».", "I love my family"))     # AI chỉ khen
    with _tc(ung_dung) as c:
        a = _App(c)
        for i, cau in enumerate(B1):
            if i in hoi:
                assert a.noi("câu này nói sao vậy").json()["ket"] == "hoi_rob"
            a.noi(cau)
        man = _man(a)
        assert man[1]["nhanXet"]["ai"] and "giỏi lắm" in man[1]["nhanXet"]["chu"] and "giỏi lắm" in man[2]["nhanXet"]["chu"]
        _thay_ket_luan(man, nhan, ket_qua)
    assert len(goi) == 1


@pytest.mark.parametrize("sai,nhan,ket_qua", [((), "Đạt", "dat"), ((1, 2), "Cần ôn", "can_on")])
def test_co_kiem_tra_ket_luan_theo_diem_kiem_tra(ung_dung, monkeypatch, aiigrow, sai, nhan, ket_qua):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch)
        for i, cau in enumerate(B1):
            a.noi(SAI if i in sai else cau)
        tk, buoi, bc = _man(a)
        for x in (tk, buoi, bc["nhanXet"]):
            assert x["ketLuan"] == {"ketQua": ket_qua, "kiemTra": True, "dung": 4 - len(sai), "tong": 4, "canOn": [B1[i] for i in sai]}
        assert nhan.lower() in tk["nhanXet"].lower() and nhan in buoi["nhanXet"]["chu"] and nhan in bc["nhanXet"]["chu"]
        yeu = [B1[i] for i in sai]                              # danh sách ôn của tuần và «Cần rèn thêm» khớp kết luận, không nằm ở «Điểm tốt»
        assert [x["cau"] for x in bc["tuan"]["cauOn"]] == yeu == bc["nhanXet"]["canRen"] and not set(yeu) & set(bc["nhanXet"]["diemTot"])
        assert bc["tuan"]["dungLanDau"] == 4                    # câu kiểm tra sai không đổi số «đúng lần đầu» của phần học


@pytest.mark.parametrize("con_kt", [False, True])
def test_tong_ket_cu_khong_co_ket_luan_van_mo_duoc(ung_dung, monkeypatch, aiigrow, con_kt):
    monkeypatch.delenv("HOI_THOAI_BAT")
    with _tc(ung_dung) as c:
        a = _App(c)
        _hoc(a, (1, 2))
        d = kho.doc_td(a.id, "EN-BE")
        cu = d["noi_chuyen_xong"][-1]
        for k in ("ketQua", "canOn"):
            cu.pop(k)
        for x in cu["cauCon"]:
            x.pop("sai")
        if con_kt:
            cu["kiemTra"] = {"dung": 2, "tong": 4, "vong": 1}
        kho._ghi_json(kho._p_td(a.id, "EN-BE"), d)
        tk, buoi, bc = _man(a)
        assert tk["ketLuan"] is buoi["ketLuan"] is bc["nhanXet"]["ketLuan"] is None and buoi["ketQua"] is None
        for chu in (tk["nhanXet"], buoi["nhanXet"]["chu"], bc["nhanXet"]["chu"]):
            assert chu and "Đạt" not in chu and "Cần ôn" not in chu                    # không suy ngược


def test_dung_lan_dau_khop_ket_luan_va_khong_vao_hang_cho_cham_oan(ung_dung, monkeypatch, aiigrow):
    monkeypatch.delenv("HOI_THOAI_BAT")
    with _tc(ung_dung) as c:
        a = _App(c)
        a.noi(B1[0])
        a.noi(SAI), a.noi(B1[1])                                 # nói lệch hẳn
        a.noi("This is my"), a.noi(B1[2])                        # nói thiếu một chữ, dễ bị nhầm là chấm oan
        assert a.noi(B1[3]).json()["xongBuoi"]
        t = _man(a)[2]["tuan"]
        assert _tk_luu(a)["canOn"] == ["b1-2", "b1-3"]
        assert t["dungLanDau"] == 2 and {x["id"] for x in t["cauOn"]} == {"b1-2", "b1-3"}
        luot = kho.doc_td(a.id, "EN-BE")["luot"]
        assert [x["nut"] for x in luot] == ["b1-1", "b1-2", "b1-3", "b1-4"] and all(x["nhan"] == "dung" for x in luot)
        assert so_lieu.cham_oan("EN-BE")["ds"] == []


def test_cau_kiem_tra_gan_dung_khong_vao_hang_cho_cham_oan(ung_dung, monkeypatch, aiigrow):
    with _tc(ung_dung) as c:
        a, _ = _mo(c, monkeypatch)
        for cau in (B1[0], "This is my mum.", B1[2], B1[3]):
            r = a.noi(cau).json()
        assert r["xongBuoi"] and _tk_luu(a)["canOn"] == ["b1-2"]
        assert so_lieu.cham_oan("EN-BE")["ds"] == []


def test_noi_sai_luc_het_luot_hoi_van_la_cau_can_on(ung_dung, monkeypatch, aiigrow):
    """Con thử nói câu mẫu chưa đúng mà Rob hết lượt hỏi: kết luận và báo cáo phải cùng tính câu đó là chưa vững."""
    monkeypatch.setenv("NOI_CHUYEN_HOI_NGAY", "0")
    loi = "This is my very big happy green mom today okay"
    with _tc(ung_dung) as c:
        a = _App(c)
        a.noi(B1[0])
        assert a.noi(loi).json()["ket"] == "het_luot_hoi" and NC._gan_cau(B1[1], loi)
        for cau in B1[1:]:
            a.noi(cau)
        monkeypatch.delenv("HOI_THOAI_BAT")
        t = _man(a)[2]["tuan"]
        assert _tk_luu(a)["canOn"] == ["b1-2"] == [x["id"] for x in t["cauOn"]] and t["dungLanDau"] == 3


@pytest.mark.parametrize("hong", ["het_luot", "rob_loi", "lech"])
@pytest.mark.parametrize("loi,oan", [("Rob ơi this is my nghĩa là gì vậy bạn", True), ("I don't know what to say after this is my", True),
                                     ("Hey Rob please tell me what does this is my mean", True), (None, False)])
def test_rob_hong_con_chi_hoi_thi_khong_bi_can_on(ung_dung, monkeypatch, aiigrow, hong, loi, oan):
    """Rob lỗi / hết lượt: con hỏi về câu mẫu thì không tính vào con; con thử nói mà sai thật thì vẫn tính."""
    if hong == "het_luot":
        monkeypatch.setenv("NOI_CHUYEN_HOI_NGAY", "0")
    elif hong == "lech":                                         # L1 tắt
        monkeypatch.delenv("HOI_THOAI_BAT")
    else:
        def _hong(*a, **k):
            raise ValueError("L1 hỏng")
        monkeypatch.setattr(NC, "_hoi_l1", _hong)
    noi = {1: "This is my very big happy green mom today okay", 2: "This is my very big happy green dad today okay"}
    with _tc(ung_dung) as c:
        a = _App(c)
        for i, cau in enumerate(B1):
            if i in noi:
                x = a.noi(loi or noi[i]).json()
                assert x["ket"] == {"het_luot": "het_luot_hoi"}.get(hong, hong), x
            a.noi(cau)
        monkeypatch.delenv("HOI_THOAI_BAT", raising=False)
        tk, buoi, bc = _man(a)
        yeu = [] if oan else [B1[1], B1[2]]
        assert tk["ketLuan"]["canOn"] == yeu and tk["ketLuan"]["ketQua"] == ("dat" if oan else "can_on")
        assert bc["tuan"]["dungLanDau"] == 4 - len(yeu) and [x["cau"] for x in bc["tuan"]["cauOn"]] == yeu


def test_kiem_tra_dung_het_nhung_luc_hoc_can_goi_y_khong_noi_dung_ngay(ung_dung):
    cc = [{"id": "a", "cau": "Hi.", "noi": "hi", "xong": True, "noiLai": 0, "goiY": True}]
    tk = {"cauCon": cc, "ketQua": "dat", "canOn": [], "soMuc": 1, "kiemTra": {"dung": 1, "tong": 1, "vong": 1}}
    assert "ngay lần đầu" not in NC.chu_nhan_xet(tk, "Na", None)
    assert "ngay lần đầu" in NC.chu_nhan_xet({**tk, "cauCon": [{**cc[0], "goiY": False}]}, "Na", None)
