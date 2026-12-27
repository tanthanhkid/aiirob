"""#245 — giáo trình theo buổi cho chế độ nói chuyện với Rob: trường mới tuỳ chọn, ô biến {ten}/{so}, 1 mục tiêu ôn mỗi buổi ≥ 2,
API trả đủ trường mới. Giáo trình cũ (không có trường mới) giữ nguyên hành vi: chấm, kiem, dung_buoi."""
import copy

import khuon_buoi as kb
import kho
import mcp_hoc
import o_bien
import soan
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)

TEN_SO = {"id": "n01", "tinh_huong": "Nói tên và tuổi", "bot": "Rob hỏi tên con. Con nói: I'm {ten}. I'm {so} years old.",
          "muc_tieu": "I'm {ten}. I'm {so} years old.", "chap_nhan": ["My name is {ten}. I'm {so}."], "loi_thuong_gap": []}


def _nut(i, chu_de, **kw):
    n = {"id": f"b{i:03d}", "tinh_huong": f"Tình huống {i}", "bot": f"Con nói: Sentence {i}.", "muc_tieu": f"Sentence {i}.",
         "chap_nhan": [], "loi_thuong_gap": [], "chu_de": chu_de}
    n.update(kw)
    return n


def _khoa_24():
    """24 buổi × 3 câu mới (chu_de cắt buổi) — mỗi buổi ≥ 2 thêm 1 câu ôn = 4 mục tiêu như thiết kế."""
    return {"ten": "Tiếng Anh cho bé", "ket": "Xong khoá!",
            "nut": [_nut(b * 3 + j, f"buoi-{b + 1}") for b in range(24) for j in range(3)]}


# ---------------------------------------------------------------- ô biến

def test_o_bien_khop_moi_ten_va_so_1_20():
    for noi in ("I'm Na. I'm eight years old.", "I'm Bin. I'm 6 years old.", "i am... I'm Ngọc Anh. I'm twenty years old",
                "My name is Bin. I'm 7."):
        assert mcp_hoc.cham(noi, TEN_SO)["ket_qua"] == "dung", noi
    for noi in ("Im Na. Im eight years old", "Hi! My name is Na. I'm 7 and I like cats."):           # STT rơi nháy; tên rồi nói tiếp
        assert mcp_hoc.cham(noi, TEN_SO)["ket_qua"] == "dung", noi
    for noi in ("I'm Na. I'm 21 years old.", "I'm Na.", "I'm 8 years old.", "years old", "",
                "I'm hungry. I'm 8 years old.", "My name is what. I'm 8."):         # từ thông dụng không phải tên
        assert mcp_hoc.cham(noi, TEN_SO)["ket_qua"] == "sai", noi
    for noi in ("I'm Nguyễn Thị Ngọc Anh. I'm 8 years old.", "I'm An. I'm 7 years old.", "I'm Trà My. I'm seven years old.", "I'm Na. I'm eight year old"):   # tên Việt; STT trượt
        assert mcp_hoc.cham(noi, TEN_SO)["ket_qua"] == "dung", noi
    so_huu = {"muc_tieu": "This is {ten}'s mom."}
    assert mcp_hoc.cham("This is Na's mom.", so_huu)["ket_qua"] == "dung"
    assert mcp_hoc.cham("This is my mom.", so_huu)["ket_qua"] == "sai"
    for noi in ():
        assert mcp_hoc.cham(noi, TEN_SO)["ket_qua"] == "sai", noi
    assert mcp_hoc.cham("I'm Na. I'm years old.", TEN_SO)["gan_dung"] is True      # thiếu tuổi: gần đúng, không đúng


def test_cau_khong_o_bien_cham_nhu_cu():
    nut = {"muc_tieu": "This is my mom.", "chap_nhan": ["This is my mother."]}
    assert mcp_hoc.cham("this is my mother", nut)["ket_qua"] == "dung"
    assert mcp_hoc.cham("This is mom.", nut)["ket_qua"] == "sai"
    assert mcp_hoc.cham("{ten}", {"muc_tieu": "Hello!"})["ket_qua"] == "sai"


def test_dien_o_bien_de_hien():
    assert o_bien.dien("I'm {ten}. I'm {so} years old.", "Na", "8") == "I'm Na. I'm 8 years old."
    assert o_bien.dien("Great job, {ten}!", "") == "Great job, ___!"
    assert o_bien.dien("Giữ {la} nguyên") == "Giữ {la} nguyên"
    assert o_bien.doc_to("I'm {ten}. I'm {so} years old.") == "I'm Na. I'm eight years old."
    assert "{" not in o_bien.doc_to("I'm {ten}. I'm {so} years old.") and o_bien.doan_co_dinh("I'm {ten}. I'm {so} years old.") == "years old"


# ---------------------------------------------------------------- soan.kiem: giữ cũ, kiểm trường mới

def test_kiem_giao_trinh_cu_va_moi():
    gt = _khoa_24()
    assert soan.kiem(gt) == []
    gt["nut"][3].update({"rob_mo": "Now tell me about your mom!", "rob_mo_vi": "Giờ con kể Rob nghe về mẹ nha!",
                         "goi_y_trong": "This is my ___.", "khen": ["Wonderful!", "Great job, {ten}!"],
                         "gan_dung": "Almost! Say: This is my mom.", "ba_me_thu": "Chỉ ảnh gia đình, hỏi con «Who is this?»",
                         "on_tu": "b000"})
    gt["nut"][0] = {**TEN_SO, "id": "b000", "chu_de": "buoi-1"}
    assert soan.kiem(gt) == []


def test_kiem_chan_truong_moi_sai():
    gt = _khoa_24()
    gt["nut"][3]["khen"] = "Wonderful!"
    gt["nut"][4]["on_tu"] = "b010"                      # câu đứng sau
    gt["nut"][5]["muc_tieu"] = gt["nut"][5]["bot"] = "I'm {tuoi}."
    gt["nut"][6]["rob_mo"] = 5
    loi = "\n".join(soan.kiem(gt))
    assert "`khen` phải là danh sách chuỗi" in loi and "`on_tu` «b010»" in loi and "{tuoi}" in loi and "`rob_mo` phải là chuỗi" in loi


# ---------------------------------------------------------------- 1 mục tiêu ôn mỗi buổi

def test_moi_buoi_2_24_dung_mot_muc_tieu_on_dat_dau():
    gt = _khoa_24()
    ds = kb.chia_buoi(gt)
    assert len(ds) == 24
    b1 = kb.muc_tieu_buoi(gt, 0)
    assert b1["buoi"]["so"] == 1 and [x["_vai"] for x in b1["muc_tieu"]] == ["moi"] * 3
    for k in range(1, 24):
        mt = kb.muc_tieu_buoi(gt, ds[k][0])
        vai = [x["_vai"] for x in mt["muc_tieu"]]
        assert mt["buoi"]["so"] == k + 1 and vai == ["on", "moi", "moi", "moi"], (k, vai)
        on = mt["muc_tieu"][0]
        assert on["_goc"] < ds[k][0] and on["_on_buoi"] == k and on["id"] == f"{on['_id_goc']}~on"
        assert kb.id_ghi(on) == on["_id_goc"]


def test_chon_on_theo_on_tu_roi_leitner_roi_cau_dau():
    gt = _khoa_24()
    a = kb.chia_buoi(gt)[1][0]                          # buổi 2 bắt đầu ở câu 3
    assert kb.chon_on(gt, 1) == 0                       # mặc định: câu đầu buổi 1
    assert kb.chon_on(gt, 1, ["b002", "b001"]) == 2     # Leitner đến hạn trong buổi trước
    gt["nut"][a + 1]["on_tu"] = "b001"
    assert kb.chon_on(gt, 1, ["b002"]) == 1             # người soạn chọn thắng
    gt["nut"][a + 1]["on_tu"] = "b004"                  # trỏ vào câu cùng buổi ⇒ bỏ qua
    assert kb.chon_on(gt, 1) == 0
    assert kb.chon_on(gt, 5, ["b001"]) == 1 and kb.chon_on(gt, 5, ["b099"]) == 12   # đến hạn buổi xa; id lạ bỏ qua


def test_dung_buoi_cu_khong_doi():
    gt = _khoa_24()
    truoc = copy.deepcopy(kb.dung_buoi(gt, 3, ["b000"], tre_em=True))
    gt["nut"][3]["rob_mo"] = "Hi!"
    sau = kb.dung_buoi(gt, 3, ["b000"], tre_em=True)
    assert [x["id"] for x in sau["nut"]] == [x["id"] for x in truoc["nut"]]


# ---------------------------------------------------------------- API cho app + lưu lại không mất trường

def test_api_tra_du_truong_moi(ung_dung):
    gt = _khoa_24()
    gt["nut"][0] = {**TEN_SO, "id": "b000", "chu_de": "buoi-1", "khen": ["Great job, {ten}!"],
                    "rob_mo": "What's your name, {ten}?", "ba_me_thu": "Hỏi con «How old are you?»"}
    kho.ghi_sp({"ma": "EN-BE24", "ten": "Tiếng Anh cho bé", "doi_tuong": "Bé 6 tuổi", "giaotrinh": gt})
    kho.xuat_ban("EN-BE24")
    sp = kho.doc_sp("EN-BE24")
    assert sp["giaotrinh"]["nut"][0]["ba_me_thu"] == "Hỏi con «How old are you?»"   # ghi/đọc lại không mất trường
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = c.post("/api/m/con", json={"ten": "Trần Na"}, headers=_h(tok)).json()["moi"][0]["id"]
        assert c.post(f"/api/m/con/{id_}/khoa", json={"ma": "EN-BE24"}, headers=_h(tok)).status_code == 200
        j = c.get(f"/api/m/con/{id_}/hoc", headers=_h(tok)).json()
        m = j["mucTieuBuoi"]
        assert m["buoi"] == {"so": 1, "tong": 24} and len(m["mucTieu"]) == 3
        x = m["mucTieu"][0]
        assert x["laOn"] is False and x["mauCauGoc"] == "I'm {ten}. I'm {so} years old." and x["coBien"] is True
        assert x["mauCau"] == "I'm Trần Na. I'm ___ years old."
        assert x["mauCauHien"] == "I'm Trần Na. I'm ___ years old." and x["khenMau"] == ["Great job, Trần Na!"]
        assert x["robMo"] == "What's your name, Trần Na?" and x["baMeThu"] and x["goiYTrong"] == "" and x["ganDungMau"] == ""
        for k in ("robMo", "robMoVi", "goiYTrong", "khenMau", "ganDungMau", "baMeThu", "mauCauHien"):
            assert k in j["buoc"]
        # sang buổi 2 ⇒ câu ôn đứng đầu, nhãn buổi gốc
        td = kho.doc_td(id_, "EN-BE24")
        td.update({"ban": sp["ban"], "nut_i": 3})
        td.pop("buoi_dang", None)
        kho._ghi_json(kho._p_td(id_, "EN-BE24"), td)
        m = c.get(f"/api/m/con/{id_}/hoc", headers=_h(tok)).json()["mucTieuBuoi"]
        assert m["buoi"]["so"] == 2 and [x["laOn"] for x in m["mucTieu"]] == [True, False, False, False]
        assert m["mucTieu"][0]["onBuoi"] == 1 and m["mucTieu"][0]["idGoc"] == "b000"


def test_cau_on_ghim_theo_buoi_dang_khong_doi_khi_leitner_doi(ung_dung, monkeypatch):
    kho.ghi_sp({"ma": "EN-BE24", "ten": "Tiếng Anh cho bé", "doi_tuong": "Bé 6 tuổi", "giaotrinh": _khoa_24()})
    kho.xuat_ban("EN-BE24")
    sp = kho.doc_sp("EN-BE24")
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = c.post("/api/m/con", json={"ten": "Na"}, headers=_h(tok)).json()["moi"][0]["id"]
        assert c.post(f"/api/m/con/{id_}/khoa", json={"ma": "EN-BE24"}, headers=_h(tok)).status_code == 200
        kho._ghi_json(kho._p_td(id_, "EN-BE24"), {**kho.doc_td(id_, "EN-BE24"), "ban": sp["ban"], "nut_i": 3})
        monkeypatch.setattr(kho, "den_han_on", lambda hv, ma: ["b001"])
        m = c.get(f"/api/m/con/{id_}/hoc", headers=_h(tok)).json()["mucTieuBuoi"]
        assert m["mucTieu"][0]["idGoc"] == "b001"
        monkeypatch.setattr(kho, "den_han_on", lambda hv, ma: ["b002"])          # Leitner đổi giữa buổi
        m = c.get(f"/api/m/con/{id_}/hoc", headers=_h(tok)).json()["mucTieuBuoi"]
        assert m["mucTieu"][0]["idGoc"] == "b001"


def test_goi_y_va_khen_khong_lo_o_bien():
    import loi_day
    xh = {"bot": "Rob", "hoc_vien": "con"}
    g = loi_day.goi_y_sai("I'm Na. I'm 21 years old.", TEN_SO, xh)
    assert "{" not in g["goi_y"] and "{" not in g["moi_noi_lai"]
    assert all("ten" not in loi_day.khen({"muc_tieu": "My name is {ten}."}, i, xh) for i in range(8))


def test_muc_tieu_buoi_theo_buoi_dang_do_khi_nut_i_da_sang_buoi_sau(ung_dung):
    kho.ghi_sp({"ma": "EN-BE24", "ten": "Tiếng Anh cho bé", "doi_tuong": "Bé 6 tuổi", "giaotrinh": _khoa_24()})
    kho.xuat_ban("EN-BE24")
    sp = kho.doc_sp("EN-BE24")
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = c.post("/api/m/con", json={"ten": "Na"}, headers=_h(tok)).json()["moi"][0]["id"]
        assert c.post(f"/api/m/con/{id_}/khoa", json={"ma": "EN-BE24"}, headers=_h(tok)).status_code == 200
        kho._ghi_json(kho._p_td(id_, "EN-BE24"), {**kho.doc_td(id_, "EN-BE24"), "ban": sp["ban"], "nut_i": 3})
        assert c.get(f"/api/m/con/{id_}/hoc", headers=_h(tok)).json()["mucTieuBuoi"]["buoi"]["so"] == 2
        td = kho.doc_td(id_, "EN-BE24")
        td["nut_i"] = td["buoi_dang"]["nut_i"] = 6                 # qua hết câu mới, còn ở S7/S8 của buổi 2
        kho._ghi_json(kho._p_td(id_, "EN-BE24"), td)
        m = c.get(f"/api/m/con/{id_}/hoc", headers=_h(tok)).json()["mucTieuBuoi"]
        assert m["buoi"]["so"] == 2 and [x["idGoc"] for x in m["mucTieu"]][1:] == ["b003", "b004", "b005"]
