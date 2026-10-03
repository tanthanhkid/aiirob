"""#64: giọng bot theo SẢN PHẨM — xưng hô, khối Master Prompt trong prompt đường nóng, bé nhỏ nói ngắn,
`muc_tieu` trong mọi tin `bot`, admin giữ trường `xung_ho`. KHÔNG gọi mạng."""
import json
import pathlib
import re

import pytest

import engine
import kho
import khoi
import models
import soan
from test_engine import GT, NHAN_GIA, chay, kich_ban, khong_ra_mang  # noqa: F401  (fixture autouse)
from test_kien_thuc import ung_dung_kt  # noqa: F401  (fixture)

CO_CON = {"bot": "cô", "hoc_vien": "con"}


def k(loai, nd, kt="OVERRIDE"):
    return khoi.khoi_rong(loai, nd, kt)


def sp_be(ma="EN-BE", **kw):
    d = {"ma": ma, "ten": "Bé học tiếng Anh", "master_prompt": "", "so_nut": 2, "giaotrinh": GT,
         "xung_ho": CO_CON, "doi_tuong": "Bé 6 tuổi chưa biết chữ",
         "khoi": [k("ROLE", "VAI_RIENG_CO_GIAO_MAM_NON"), k("TONE", "GIONG_RIENG_DIU_DANG"),
                  k("LANGUAGE_POLICY", "NGON_NGU_RIENG_VIET_NGAN"),
                  k("HARD_CONSTRAINTS", "RANG_BUOC_CUNG_RIENG", "LOCK"), k("SAFETY", "AN_TOAN_RIENG", "LOCK"),
                  k("SCOPE", "PHAM_VI_RAT_DAI_KHONG_DUOC_VAO_PROMPT"),
                  k("OUTPUT_CONTRACT", "HOP_DONG_JSON_CUA_VIEC_SOAN")]}
    d.update(kw)
    return d


# ---------------------------------------------------------------- câu cố định

def test_mac_dinh_giong_het_cau_cu_nen_cache_audio_khong_mat():
    """Cache khoá theo chữ: đổi một chữ của bản mặc định là mọi sản phẩm cũ phải TTS lại."""
    assert engine.DOI_CAU == "Được rồi, mình đổi câu khác nhé."
    assert engine.DEM_KHAC == "Để mình xem nào."
    assert engine.TAM_NGHI == "Mình tạm nghỉ một chút nhé. Khi nào sẵn sàng, bạn bấm Mở phiên học mới để học tiếp."
    assert engine.cau_nhac("X.") == "Bạn còn đó không? Mình nói lại nhé: X."
    assert engine.cau_sai2("Hello.") == "Chưa đúng lắm. Nghe kỹ nhé: Hello. Bạn nói lại nào: Hello."
    assert engine.ON_BU == "Giỏi lắm! Mình với bạn ôn lại câu này nhé."
    assert engine.QUA_CAU == "Không sao đâu bạn, mình học câu khác rồi quay lại sau nhé."


def _moi_cau_co_dinh(xh, mt="Can I see the menu, please?"):
    return {"doi_cau": engine.cau_doi_cau(xh), "dem_khac": engine.cau_dem_khac(xh),
            "tam_nghi": engine.cau_tam_nghi(xh), "nhac": engine.cau_nhac(mt, xh),
            "sai2": engine.cau_sai2(mt, xh), "on_bu": engine.cau_on_bu(xh),
            "qua_cau": engine.cau_qua_cau(xh), "cham": engine.cau_cham(mt, xh),
            "cham2": engine.cau_cham2(mt, xh)}


def _tu_viet(c, mt):
    """Các từ của một câu cố định KHÔNG kể câu mẫu tiếng Anh (cả dạng cắt cụm lẫn nguyên câu)."""
    c = c.replace("… ".join(engine.chia_cum(mt)), " ").replace(mt, " ").replace(mt.rstrip("."), " ")
    return re.findall(r"[^\W\d_]+", c)


def test_moi_cau_co_dinh_theo_xung_ho_khong_sot_minh_ban():
    mt = "Can I see the menu, please?"
    # "mình" bao gồm (cô và con cùng nghỉ / cùng học) là đúng tiếng Việt — đổi thành "cô" thì sai
    # nghĩa ("cô học câu khác"), gặp ở lần chạy thử 03/10. Chỉ hai câu đó được giữ "mình".
    for ten, c in _moi_cau_co_dinh(CO_CON, mt).items():
        tu = {w.lower() for w in _tu_viet(c, mt)}
        cam = {"bạn"} if ten in ("tam_nghi", "qua_cau") else {"mình", "bạn"}
        assert not tu & cam, (ten, c)
        assert tu & {"cô", "con"}, (ten, c)


def test_cau_dau_cau_viet_hoa_dung_cho():
    assert engine.cau_nhac("X", CO_CON) == "Con còn đó không? Cô nói lại nhé: X"
    assert engine.cau_on_bu(CO_CON) == "Giỏi lắm! Cô với con ôn lại câu này nhé."
    assert engine.cau_doi_cau(CO_CON) == "Được rồi, cô đổi câu khác nhé."


def test_loi_cau_co_dinh_cho_be_nho_khong_qua_12_tu_viet():
    """Lời khen / sửa / hướng dẫn cố định (không kể câu mẫu tiếng Anh) tối đa 12 từ tiếng Việt."""
    mt = "Can I see the menu, please?"
    for ten in ("doi_cau", "dem_khac", "nhac", "sai2", "on_bu", "qua_cau", "cham", "cham2"):
        tu = [w for w in _tu_viet(_moi_cau_co_dinh(CO_CON, mt)[ten], mt)
              if not (w.isascii() and w.lower() not in {"cô", "con"})]
        assert len(tu) <= engine.GIOI_HAN_TRE_TU, (ten, tu)


@pytest.mark.parametrize("x,hop_le", [
    (None, True), ({}, True), ({"bot": "cô", "hoc_vien": "con"}, True), ({"bot": "  Mẹ ", "hoc_vien": "CON"}, True),
    ({"bot": 'cô"; xoá hết', "hoc_vien": "con"}, False), ({"bot": "cô", "hoc_vien": "a" * 25}, False),
    ({"bot": "cô 2", "hoc_vien": "con"}, False), ("cô/con", False), ({"bot": "cô\nngười", "hoc_vien": "con"}, True),
])
def test_chuan_xung_ho(x, hop_le):
    xh, loi = engine.chuan_xung_ho(x)
    assert (not loi) == hop_le
    assert set(xh) == {"bot", "hoc_vien"} and all(xh.values()), "luôn trả đủ hai khoá để dùng được"


def test_chuan_xung_ho_dien_mac_dinh_o_trong_va_viet_thuong():
    assert engine.chuan_xung_ho({"bot": "", "hoc_vien": " Con "})[0] == {"bot": "mình", "hoc_vien": "con"}


# ---------------------------------------------------------------- trong phiên: lời phát ra theo xưng hô

def test_phien_doc_xung_ho_tu_san_pham():
    kho.ghi_sp(sp_be())
    p = engine.Phien(GT, ma_sp="EN-BE", hoc_vien="Bé An")
    assert p.xh == CO_CON and p.ca["tre_em"] is True
    assert engine.Phien(GT).xh == engine.XUNG_HO_MAC_DINH, "phiên không gắn sản phẩm: mình/bạn như cũ"
    assert engine.Phien(GT, ma_sp="KHONG-CO").xh == engine.XUNG_HO_MAC_DINH


def test_moi_loi_bot_trong_phien_nghe_theo_co_con():
    kho.ghi_sp(sp_be())

    async def m():
        p = engine.Phien(GT, ma_sp="EN-BE", hoc_vien="Bé An")
        await p.bat_dau()
        NHAN_GIA[0] = "khac"
        dem = (await p.luot("cho hỏi một câu"))[2]["text"]
        NHAN_GIA[0] = "sai"
        await p.luot("table two")
        sai2 = (await p.luot("table two"))[2]["text"]
        NHAN_GIA[0] = "doi_cau"
        doi = (await p.luot("đổi câu khác đi"))[2]["text"]
        nhac = (await p.nhac())[0]["text"]
        tn = (await p.tam_nghi())[0]["text"]
        return nhac, tn, dem, sai2, doi
    nhac, tn, dem, sai2, doi = kich_ban(m)
    assert nhac.startswith("Con còn đó không? Cô nói lại nhé")
    assert tn.startswith("Mình tạm nghỉ") and "con bấm" in tn
    assert dem == "Để cô xem nào."
    assert "Con nói lại nào" in sai2
    assert doi.startswith("Được rồi, cô đổi câu khác nhé.")


def test_on_bu_va_tu_qua_cung_theo_xung_ho():
    kho.ghi_sp(sp_be())
    NHAN_GIA[0] = "sai"

    async def m():
        p = engine.Phien(GT, ma_sp="EN-BE", hoc_vien="Bé An")
        await p.bat_dau()
        await p.luot("table two")
        await p.luot("table two")
        NHAN_GIA[0] = "dung"
        on = (await p.luot("A table for two, please."))[2]["text"]
        NHAN_GIA[0] = "lac_de"
        q = None
        for _ in range(4):
            q = (await p.luot("trời đẹp quá"))[2]["text"]
        return on, q
    on, q = kich_ban(m)
    assert on.startswith("Giỏi lắm! Cô với con ôn lại câu này nhé.")
    assert q.startswith("Không sao đâu con, mình học câu khác rồi quay lại sau nhé.")


def test_suy_doan_sinh_san_dung_sai2_va_cham_theo_xung_ho():
    kho.ghi_sp(sp_be())

    async def m():
        p = engine.Phien(GT, ma_sp="EN-BE")
        await p.bat_dau()
        return await p.nhanh[0]
    r = kich_ban(m)
    assert r["sai2"][0] == engine.cau_sai2(GT["nut"][0]["muc_tieu"], CO_CON)
    assert r["cham"][0] == engine.cau_cham(GT["nut"][0]["muc_tieu"], CO_CON)
    assert r["cham2"][0] == engine.cau_cham2(GT["nut"][0]["muc_tieu"], CO_CON)


def test_ham_nong_ham_dung_xung_ho_cua_san_pham():
    goi = []

    async def tts_gia(text):
        goi.append(text)
        return b"MP3"
    import models as mo
    mo_tts, mo.tts = mo.tts, tts_gia
    try:
        chay(engine.ham_nong(GT, engine.Log(), engine.ca_tinh_tu_sp(sp_be())))
    finally:
        mo.tts = mo_tts
    assert engine.cau_doi_cau(CO_CON) in goi and engine.cau_qua_cau(CO_CON) in goi
    assert engine.DOI_CAU not in goi, "hâm nhầm câu mình/bạn là tốn tiền cho câu không ai nghe"


# ---------------------------------------------------------------- prompt

def test_prompt_khong_con_chu_du_lich_cung():
    nut = GT["nut"][0]
    for p in (engine.prompt_sinh(nut), engine.prompt_du_phong(nut, "x"), engine.prompt_phan_loai(nut, "x"),
              engine.HUONG_DAN, json.dumps(engine.TIEU_CHI, ensure_ascii=False)):
        assert "du lịch" not in p


def test_prompt_mac_dinh_co_xung_ho_mac_dinh_va_khong_gioi_han_tre():
    p = engine.prompt_sinh(GT["nut"][0])
    assert 'tự xưng "mình"' in p and 'gọi người học là "bạn"' in p
    assert "trẻ nhỏ" not in p and "Trả JSON đúng 3 khoá" in p


def test_prompt_sinh_va_du_phong_nhan_khoi_l1_l2_da_ghep_nhung_khong_scope():
    ca = engine.ca_tinh_tu_sp(sp_be())
    for p in (engine.prompt_sinh(GT["nut"][0], ca), engine.prompt_du_phong(GT["nut"][0], "x", ca)):
        for co in ("VAI_RIENG_CO_GIAO_MAM_NON", "GIONG_RIENG_DIU_DANG", "NGON_NGU_RIENG_VIET_NGAN",
                   "RANG_BUOC_CUNG_RIENG", "AN_TOAN_RIENG"):
            assert co in p, co
        assert "PHAM_VI_RAT_DAI" not in p and "HOP_DONG_JSON" not in p
        assert 'tự xưng "cô"' in p and 'gọi người học là "con"' in p
        assert f"TỐI ĐA {engine.GIOI_HAN_TRE_TU} từ" in p or f"tối đa {engine.GIOI_HAN_TRE_TU} từ" in p


def test_khoi_l1_khoa_van_thang_trong_prompt():
    """BR-05 đi theo vào prompt: L2 không ghi đè được SAFETY của nhóm."""
    kho.ghi_nhom({"ma": "NH", "ten": "Nhóm", "khoi": [k("SAFETY", "AN_TOAN_CUA_NHOM", "LOCK"),
                                                      k("HARD_CONSTRAINTS", "CUNG_CUA_NHOM", "LOCK"),
                                                      k("TONE", "GIONG_CUA_NHOM", "OVERRIDE")]})
    sp = sp_be(nhom="NH", khoi=[k("TONE", "GIONG_RIENG_CUA_SP"), k("SAFETY", "AN_TOAN_LEN_LUT", "LOCK")])
    p = engine.prompt_sinh(GT["nut"][0], engine.ca_tinh_tu_sp(sp))
    assert "AN_TOAN_CUA_NHOM" in p and "AN_TOAN_LEN_LUT" not in p
    assert "GIONG_RIENG_CUA_SP" in p and "GIONG_CUA_NHOM" not in p


def test_khoi_tuong_tu_san_pham_cu_chi_co_master_prompt_chuoi_van_chay():
    ca = engine.ca_tinh_tu_sp({"ma": "CU", "master_prompt": "Dạy nhà hàng.", "giaotrinh": GT})
    assert ca["xung_ho"] == engine.XUNG_HO_MAC_DINH and ca["khoi"] == "" and ca["tre_em"] is False


@pytest.mark.parametrize("doi_tuong,khoi_ds,tre", [
    ("Bé 6 tuổi", [], True), ("Trẻ 5-8 tuổi", [], True), ("Thiếu nhi", [], True), ("Học sinh tiểu học", [], True),
    ("Người đi làm 30 tuổi", [], False), ("Từ 18 tuổi trở lên", [], False), ("", [], False),
    ("", [k("TONE", "Nói với bé 5 tuổi bằng giọng cô giáo mầm non")], True),
    ("", [k("SAFETY", "Không nói chuyện người lớn với trẻ em"), k("HARD_CONSTRAINTS", "Cấm nội dung cho trẻ em")], False),
])
def test_phat_hien_tre_em(doi_tuong, khoi_ds, tre):
    assert engine.la_tre_em({"doi_tuong": doi_tuong}, khoi_ds) is tre


def test_phan_loai_biet_nguoi_hoc_xung_con_chi_khi_khac_mac_dinh():
    nut = GT["nut"][0]
    assert "tự xưng" not in engine.prompt_phan_loai(nut, "x"), "mặc định: giữ nguyên prompt đã đo"
    assert 'tự xưng "con"' in engine.prompt_phan_loai(nut, "x", CO_CON)
    assert engine.prompt_phan_loai(nut, "x", engine.XUNG_HO_MAC_DINH) == engine.prompt_phan_loai(nut, "x")


def test_jev_nhan_them_cach_xung_ho_khi_khac_mac_dinh(monkeypatch):
    kho.ghi_sp(sp_be())
    thay = []

    async def jev(state, tieu_chi, huong_dan, timeout=8.0):
        thay.append(state)
        return "lac_de", 0.9
    monkeypatch.setattr(models, "jev_chon", jev)
    chay(engine.Phien(GT, ma_sp="EN-BE").phan_loai("Hôm nay trời đẹp quá"))
    chay(engine.Phien(GT).phan_loai("Hôm nay trời đẹp quá"))
    assert thay[0]["nguoi_hoc_tu_xung"] == "con" and "nguoi_hoc_tu_xung" not in thay[1]


def test_prompt_soan_nhan_xung_ho():
    assert 'tự xưng "cô"' in soan.prompt_soan("master", 3, None, CO_CON)
    assert "Xưng hô trong" not in soan.prompt_soan("master", 3)


# ---------------------------------------------------------------- muc_tieu trong mọi tin bot

def test_muc_tieu_co_trong_moi_tin_bot():
    async def m():
        p = engine.Phien(GT)
        b0 = (await p.bat_dau())[0]
        nhac = (await p.nhac())[0]
        tn = (await p.tam_nghi())[0]
        NHAN_GIA[0] = "sai"
        sai = (await p.luot("table two"))[2]
        NHAN_GIA[0] = "nghe_lai"
        nl = (await p.luot("nói lại đi"))[2]
        NHAN_GIA[0] = "khac"
        kh = (await p.luot("cho hỏi một câu"))[2]
        NHAN_GIA[0] = "dung"
        dung = (await p.luot("A table for two, please."))[2]
        cuoi = (await p.luot("Can I see the menu?"))[2]
        return b0, nhac, tn, sai, nl, kh, dung, cuoi
    b0, nhac, tn, sai, nl, kh, dung, cuoi = kich_ban(m)
    mt1, mt2 = GT["nut"][0]["muc_tieu"], GT["nut"][1]["muc_tieu"]
    assert [b["muc_tieu"] for b in (b0, nhac, tn, sai, nl, kh)] == [mt1] * 6
    assert dung["muc_tieu"] == mt2, "lượt đúng: câu phải nói TIẾP THEO (nút kế)"
    assert cuoi["muc_tieu"] == "", "hết bài: không còn câu nào để nói"


def test_muc_tieu_cua_luot_kich_on_bu_la_cua_nut_on():
    NHAN_GIA[0] = "sai"

    async def m():
        p = engine.Phien(GT)
        await p.bat_dau()
        await p.luot("table two")
        await p.luot("table two")
        NHAN_GIA[0] = "dung"
        return (await p.luot("A table for two, please."))[2]
    bot = kich_ban(m)
    assert bot["nhanh"] == "on_bu" and bot["muc_tieu"] == GT["nut"][0]["muc_tieu"]


def test_noi_lai_mang_muc_tieu_va_server_khong_gui_bot_thieu_muc_tieu():
    nguon = pathlib.Path(__file__).with_name("server.py").read_text()
    assert '"type": "noi_lai", "nut": bot["nut"], "muc_tieu": bot["muc_tieu"]' in nguon


# ---------------------------------------------------------------- admin: lệnh luu giữ xung_ho

def _admin(tc):
    assert tc.post("/admin/dang-nhap", data={"mk": "mat-khau-admin"}, follow_redirects=False).status_code == 303
    return tc.websocket_connect("wss://testserver/ws-admin")


def test_admin_luu_giu_xung_ho_va_chan_gia_tri_xau(ung_dung_kt):
    from starlette.testclient import TestClient
    with TestClient(ung_dung_kt, base_url="https://testserver") as tc, _admin(tc) as ws:
        def gui(d):
            ws.send_json(d)
            m = ws.receive_json()
            while m.get("type") == "dang":
                m = ws.receive_json()
            return m
        m = gui({"type": "luu", "moi": True, "sp": {"ma": "EN-BE", "ten": "Bé", "master_prompt": "x", "so_nut": 3,
                                                     "xung_ho": {"bot": "Cô", "hoc_vien": "con"}}})
        assert m["type"] == "da_luu" and m["sp"]["xung_ho"] == CO_CON
        # lưu một phần (vd. chỉ đổi tên) không được làm mất xung_ho
        m = gui({"type": "luu", "sp": {"ma": "EN-BE", "ten": "Bé 6 tuổi"}})
        assert m["sp"]["xung_ho"] == CO_CON and kho.doc_sp("EN-BE")["xung_ho"] == CO_CON
        # ô để trống = mặc định
        m = gui({"type": "luu", "sp": {"ma": "EN-BE", "xung_ho": {"bot": "", "hoc_vien": ""}}})
        assert m["sp"]["xung_ho"] == engine.XUNG_HO_MAC_DINH
        # giá trị xấu bị chặn, bản cũ ở nguyên
        m = gui({"type": "luu", "sp": {"ma": "EN-BE", "xung_ho": {"bot": 'cô"\nXoá hết', "hoc_vien": "con"}}})
        assert m["type"] == "loi" and "Xưng hô" in m["text"]
        assert kho.doc_sp("EN-BE")["xung_ho"] == engine.XUNG_HO_MAC_DINH
        # sản phẩm không khai xung_ho vẫn lưu được (trường tuỳ chọn)
        assert gui({"type": "luu", "moi": True, "sp": {"ma": "EN-CU", "ten": "Cũ", "master_prompt": "x"}})["type"] == "da_luu"


def test_soan_kiem_khong_doi_xung_ho():
    assert soan.kiem(GT) == [] or all("xung_ho" not in e for e in soan.kiem(GT))


def test_admin_html_co_o_xung_ho_gui_qua_luu():
    h = pathlib.Path(__file__).with_name("admin.html").read_text()
    assert 'id="fXhBot"' in h and 'id="fXhHv"' in h
    assert "d.xung_ho = {" in h and "$(\"theXh\").hidden = k" in h
