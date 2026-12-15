"""#64 + #153: giọng của SẢN PHẨM (`ca_tinh.py`, hàm thuần tách từ `engine.py` đã gỡ) — xưng hô, nhận diện
khoá trẻ em, khối Master Prompt, admin giữ trường `xung_ho`; và /admin không còn lệnh gọi AI. KHÔNG gọi mạng."""
import pathlib

import pytest

import ca_tinh
import kho
import khoi
import soan
from test_kien_thuc import ung_dung_kt  # noqa: F401  (fixture)

CO_CON = {"bot": "cô", "hoc_vien": "con"}
GT = {"ten": "Bài thử", "ket": "Hết bài rồi, giỏi lắm.",
      "nut": [{"id": "n01", "tinh_huong": "Nhà hàng", "bot": "Hãy nói: A table for two, please.",
               "muc_tieu": "A table for two, please.", "chap_nhan": ["Two people, please."],
               "loi_thuong_gap": ["quên please"]}]}


@pytest.fixture(autouse=True)
def kho_tam(tmp_path, monkeypatch):
    for ten, p in [("DU_LIEU", tmp_path), ("SAN_PHAM", tmp_path / "san_pham"), ("TIEN_DO", tmp_path / "tien_do"),
                   ("BAN", tmp_path / "ban"), ("NHOM", tmp_path / "nhom")]:
        monkeypatch.setattr(kho, ten, p)


def k(loai, nd, kt="OVERRIDE"):
    return khoi.khoi_rong(loai, nd, kt)


def sp_be(ma="EN-BE", **kw):
    d = {"ma": ma, "ten": "Bé học tiếng Anh", "master_prompt": "", "so_nut": 1, "giaotrinh": GT,
         "xung_ho": CO_CON, "doi_tuong": "Bé 6 tuổi chưa biết chữ",
         "khoi": [k("ROLE", "VAI_RIENG_CO_GIAO_MAM_NON"), k("TONE", "GIONG_RIENG_DIU_DANG"),
                  k("LANGUAGE_POLICY", "NGON_NGU_RIENG_VIET_NGAN"),
                  k("HARD_CONSTRAINTS", "RANG_BUOC_CUNG_RIENG", "LOCK"), k("SAFETY", "AN_TOAN_RIENG", "LOCK"),
                  k("SCOPE", "PHAM_VI_RAT_DAI_KHONG_DUOC_VAO_PROMPT"),
                  k("OUTPUT_CONTRACT", "HOP_DONG_JSON_CUA_VIEC_SOAN")]}
    d.update(kw)
    return d


@pytest.mark.parametrize("x,hop_le", [
    (None, True), ({}, True), ({"bot": "cô", "hoc_vien": "con"}, True), ({"bot": "  Mẹ ", "hoc_vien": "CON"}, True),
    ({"bot": 'cô"; xoá hết', "hoc_vien": "con"}, False), ({"bot": "cô", "hoc_vien": "a" * 25}, False),
    ({"bot": "cô 2", "hoc_vien": "con"}, False), ("cô/con", False), ({"bot": "cô\nngười", "hoc_vien": "con"}, True),
])
def test_chuan_xung_ho(x, hop_le):
    xh, loi = ca_tinh.chuan_xung_ho(x)
    assert (not loi) == hop_le
    assert set(xh) == {"bot", "hoc_vien"} and all(xh.values()), "luôn trả đủ hai khoá để dùng được"


def test_chuan_xung_ho_dien_mac_dinh_o_trong_va_viet_thuong():
    assert ca_tinh.chuan_xung_ho({"bot": "", "hoc_vien": " Con "})[0] == {"bot": "mình", "hoc_vien": "con"}


def test_chuan_giu_chu_so_va_nhay_don():
    assert ca_tinh.chuan("I’m OK, thanks!") == "i'm ok  thanks"
    assert ca_tinh.hoa("cô") == "Cô"


def test_ca_tinh_chi_lay_khoi_nen_khong_lay_scope():
    ca = ca_tinh.ca_tinh_tu_sp(sp_be())
    for co in ("VAI_RIENG_CO_GIAO_MAM_NON", "GIONG_RIENG_DIU_DANG", "NGON_NGU_RIENG_VIET_NGAN",
               "RANG_BUOC_CUNG_RIENG", "AN_TOAN_RIENG"):
        assert co in ca["khoi"], co
    assert "PHAM_VI_RAT_DAI" not in ca["khoi"] and "HOP_DONG_JSON" not in ca["khoi"]
    assert ca["xung_ho"] == CO_CON and ca["tre_em"] is True


def test_khoi_l1_khoa_van_thang():
    """BR-05: L2 không ghi đè được SAFETY của nhóm."""
    kho.ghi_nhom({"ma": "NH", "ten": "Nhóm", "khoi": [k("SAFETY", "AN_TOAN_CUA_NHOM", "LOCK"),
                                                      k("HARD_CONSTRAINTS", "CUNG_CUA_NHOM", "LOCK"),
                                                      k("TONE", "GIONG_CUA_NHOM", "OVERRIDE")]})
    sp = sp_be(nhom="NH", khoi=[k("TONE", "GIONG_RIENG_CUA_SP"), k("SAFETY", "AN_TOAN_LEN_LUT", "LOCK")])
    p = ca_tinh.ca_tinh_tu_sp(sp)["khoi"]
    assert "AN_TOAN_CUA_NHOM" in p and "AN_TOAN_LEN_LUT" not in p
    assert "GIONG_RIENG_CUA_SP" in p and "GIONG_CUA_NHOM" not in p


def test_san_pham_cu_chi_co_master_prompt_chuoi_van_chay():
    ca = ca_tinh.ca_tinh_tu_sp({"ma": "CU", "master_prompt": "Dạy nhà hàng.", "giaotrinh": GT})
    assert ca["xung_ho"] == ca_tinh.XUNG_HO_MAC_DINH and ca["khoi"] == "" and ca["tre_em"] is False
    assert ca_tinh.ca_tinh_tu_sp(None)["tre_em"] is False


@pytest.mark.parametrize("doi_tuong,khoi_ds,tre", [
    ("Bé 6 tuổi", [], True), ("Trẻ 5-8 tuổi", [], True), ("Thiếu nhi", [], True), ("Học sinh tiểu học", [], True),
    ("Người đi làm 30 tuổi", [], False), ("Từ 18 tuổi trở lên", [], False), ("", [], False),
    ("", [k("TONE", "Nói với bé 5 tuổi bằng giọng cô giáo mầm non")], True),
    ("", [k("SAFETY", "Không nói chuyện người lớn với trẻ em"), k("HARD_CONSTRAINTS", "Cấm nội dung cho trẻ em")], False),
])
def test_phat_hien_tre_em(doi_tuong, khoi_ds, tre):
    assert ca_tinh.la_tre_em({"doi_tuong": doi_tuong}, khoi_ds) is tre


def test_huong_dan_soan_nhan_xung_ho():
    assert 'tự xưng "cô"' in soan.huong_dan_soan("master", 3, CO_CON)
    assert "Xưng hô trong" not in soan.huong_dan_soan("master", 3)


def test_soan_kiem_khong_doi_xung_ho():
    assert soan.kiem(GT) == [] or all("xung_ho" not in e for e in soan.kiem(GT))


# ---------------------------------------------------------------- /admin

def _admin(tc):
    assert tc.post("/admin/dang-nhap", data={"mk": "mat-khau-admin"}, follow_redirects=False).status_code == 303
    return tc.websocket_connect("wss://testserver/ws-admin")


def _gui(ws, d):
    ws.send_json(d)
    m = ws.receive_json()
    while m.get("type") == "dang":
        m = ws.receive_json()
    return m


def test_admin_luu_giu_xung_ho_va_chan_gia_tri_xau(ung_dung_kt):
    from starlette.testclient import TestClient
    with TestClient(ung_dung_kt, base_url="https://testserver") as tc, _admin(tc) as ws:
        m = _gui(ws, {"type": "luu", "moi": True, "sp": {"ma": "EN-BE", "ten": "Bé", "master_prompt": "x", "so_nut": 3,
                                                          "xung_ho": {"bot": "Cô", "hoc_vien": "con"}}})
        assert m["type"] == "da_luu" and m["sp"]["xung_ho"] == CO_CON
        m = _gui(ws, {"type": "luu", "sp": {"ma": "EN-BE", "ten": "Bé 6 tuổi"}})
        assert m["sp"]["xung_ho"] == CO_CON and kho.doc_sp("EN-BE")["xung_ho"] == CO_CON
        m = _gui(ws, {"type": "luu", "sp": {"ma": "EN-BE", "xung_ho": {"bot": "", "hoc_vien": ""}}})
        assert m["sp"]["xung_ho"] == ca_tinh.XUNG_HO_MAC_DINH
        m = _gui(ws, {"type": "luu", "sp": {"ma": "EN-BE", "xung_ho": {"bot": 'cô"\nXoá hết', "hoc_vien": "con"}}})
        assert m["type"] == "loi" and "Xưng hô" in m["text"]
        assert kho.doc_sp("EN-BE")["xung_ho"] == ca_tinh.XUNG_HO_MAC_DINH
        assert _gui(ws, {"type": "luu", "moi": True, "sp": {"ma": "EN-CU", "ten": "Cũ", "master_prompt": "x"}})["type"] == "da_luu"


@pytest.mark.parametrize("lenh", ["sinh", "ham_nong", "thu_mo", "thu_noi", "kt_sinh", "kt_dich"])
def test_admin_khong_con_lenh_goi_ai(ung_dung_kt, lenh):
    """#153: máy chủ không gọi AI — mọi lệnh cũ gọi LLM/TTS trả lỗi thường, không chạy gì."""
    from starlette.testclient import TestClient
    with TestClient(ung_dung_kt, base_url="https://testserver") as tc, _admin(tc) as ws:
        m = _gui(ws, {"type": lenh, "ma": "EN-BE", "lang": "en", "text": "hi"})
        assert m["type"] == "loi" and "không gọi AI" in m["text"]


def test_admin_html_khong_con_nut_goi_ai():
    h = pathlib.Path(__file__).with_name("admin.html").read_text()
    assert 'id="fXhBot"' in h and 'id="fXhHv"' in h and "d.xung_ho = {" in h
    for nut in ('id="bSinh"', 'id="bThu"', 'id="bHamNong"', '"thu_mo"', '"ham_nong"', '"/hoc"'):
        assert nut not in h, nut


def test_chuan_giu_chu_unicode():
    """#237: giữ chữ Unicode (Việt NFC/NFD, Đức, Nhật), gạch dưới coi như dấu câu."""
    import unicodedata
    assert ca_tinh.chuan("Học khác được không?") == "học khác được không"
    assert ca_tinh.chuan(unicodedata.normalize("NFD", "được")) == "được"
    assert ca_tinh.chuan("Grüße_こんにちは。") == "grüße こんにちは"


def test_chuan_giu_dau_ket_hop_va_bo_nhay_mep():
    """Review #239: Thái/Hindi giữ dấu kết hợp (không cắt từ); nháy ở mép từ (trích dẫn) bỏ, nháy giữa từ giữ."""
    assert ca_tinh.chuan("สวัสดีครับ") == "สวัสดีครับ"
    assert ca_tinh.chuan("नमस्ते") == "नमस्ते"
    assert ca_tinh.chuan("Well, ‘I’m fine’ thanks") == "well   i'm fine  thanks"
