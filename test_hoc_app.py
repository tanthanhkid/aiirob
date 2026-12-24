"""Học ngay trong app (hoc_app.py) + gia sư AI (gia_su.py) qua `/api/m/con/:id/hoc*`.

Bắt buộc (Thanh 20/10): giả lập khi thiếu khoá, hết lượt free → 429, Premium nhiều lượt hơn, cách ly con nhà khác (404), đáp án
không có trong JSON trả về, chấm đúng/sai ghi tiến độ + điểm thưởng, log token. KHÔNG gọi mạng (monkeypatch `gia_su._goi_llm`)."""
import json

import pytest

import gia_su
import goi_prompt
import kho
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for k in ("LLM_API_KEY", "LLM_PROVIDER", "LLM_MODEL", "LLM_BASE_URL", "LLM_GIA_VAO", "LLM_GIA_RA",
              "GIA_SU_LUOT_FREE", "GIA_SU_LUOT_PREMIUM"):
        monkeypatch.delenv(k, raising=False)


def _con(c, tok, ten="Na", ma=None):
    id_ = c.post("/api/m/con", json={"ten": ten}, headers=_h(tok)).json()["moi"][0]["id"]
    if ma:
        assert c.post(f"/api/m/con/{id_}/khoa", json={"ma": ma}, headers=_h(tok)).status_code == 200
    return id_


def _seed_kt():
    kho._xoa(kho.DU_LIEU / "_seed_kt.json")
    kho.seed_kien_thuc()


def _llm(monkeypatch, tra="Mình gợi ý nè: đọc lại câu mẫu nhé.", vao=1000, ra=200):
    monkeypatch.setenv("LLM_API_KEY", "khoa-thu")
    goi = []

    def gia(he, tin):
        goi.append((he, tin))
        return tra, vao, ra, "gemini-2.5-flash-lite"
    monkeypatch.setattr(gia_su, "_goi_llm", gia)
    return goi


# ---------------------------------------------------------------- bài luyện nói

def test_chua_chon_khoa_thi_moi_chon(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok)
        j = c.get(f"/api/m/con/{id_}/hoc", headers=_h(tok)).json()
        assert j["khoa"] is None and j["buoc"] is None and j["diemThuong"] == 0 and j["con"]["ten"] == "Na"
        r = c.post(f"/api/m/con/{id_}/hoc/tra-loi", json={"traLoi": "x"}, headers=_h(tok))
        assert r.status_code == 409 and r.json()["error"] == "chua_chon_khoa"


def test_bai_noi_cham_dung_sai_ghi_tien_do_va_diem_thuong(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok, ma="EN-T")
        u = f"/api/m/con/{id_}/hoc"
        j = c.get(u, headers=_h(tok)).json()
        assert j["khoa"]["ma"] == "EN-T" and j["khoa"]["loai"] == "noi" and j["xongKhoa"] is False
        b = j["buoc"]
        assert b["loai"] == "noi" and b["viTri"] == 0 and b["nodeId"] == "chao" and b["mauCau"] and b["ngonNgu"] in ("vi", "en")
        # sai trước: có gợi ý, không cộng điểm, không ghi lượt cho nút tổng hợp (chao)
        r = c.post(f"{u}/tra-loi", json={"nodeId": "chao", "traLoi": "bonjour"}, headers=_h(tok)).json()
        assert r["dung"] is False and r["goiY"] and r["diemThuong"] == {"cong": 0, "tong": 0, "khoa": 0} and r["nutKe"]["nodeId"] == "chao"
        assert kho.doc_td(id_, "EN-T")["luot"] == []
        # đúng sau khi sai: +5
        r = c.post(f"{u}/tra-loi", json={"nodeId": "chao", "traLoi": b["mauCau"]}, headers=_h(tok)).json()
        assert r["dung"] is True and r["khen"] and r["diemThuong"]["cong"] == 5
        # đi hết buổi, mỗi câu đúng ngay lần đầu: +10, cuối buổi +50
        tong, n = 5, 0
        while not r["xongBuoi"]:
            ke = r["nutKe"]
            if ke["nodeId"] == "n01":                               # câu mới: thử sai một lần → lượt sai được ghi
                s = c.post(f"{u}/tra-loi", json={"nodeId": "n01", "traLoi": "a chair"}, headers=_h(tok)).json()
                assert s["dung"] is False and "«" in s["goiY"]
                td = kho.doc_td(id_, "EN-T")
                assert td["luot"][-1]["nhan"] == "sai" and td["luot"][-1]["cach"] == "app" and td["luot"][-1]["nut"] == "n01"
            r = c.post(f"{u}/tra-loi", json={"nodeId": ke["nodeId"], "traLoi": ke["mauCau"]}, headers=_h(tok)).json()
            assert r["dung"] is True, ke
            tong += r["diemThuong"]["cong"]
            n += 1
            assert n < 20
        assert r["diemThuong"]["tong"] == tong and r["diemThuong"]["cong"] >= 50
        td = kho.doc_td(id_, "EN-T")
        assert td["nut_i"] == 2 and td["xong"] is True and "buoi_dang" not in td    # GT2 có 2 câu = một buổi = xong khoá
        assert {l["nut"] for l in td["luot"] if l["nhan"] == "dung"} >= {"n01", "n02"}
        j = c.get(u, headers=_h(tok)).json()
        assert j["xongKhoa"] is True and j["buoc"] is None and j["diemThuong"] == tong
        g = c.get("/api/m/gia-dinh", headers=_h(tok)).json()["con"][0]
        assert g["diemThuong"] == tong and g["hien"]["xong"] is True
        # học lại từ đầu
        assert c.post(f"{u}/tra-loi", json={"hocLai": True}, headers=_h(tok)).json() == {"ok": True}
        assert c.get(u, headers=_h(tok)).json()["buoc"]["nodeId"] == "chao"


def test_bai_noi_lech_buoc_bo_qua_va_noi_tiep_chatgpt(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok, ma="EN-T")
        u = f"/api/m/con/{id_}/hoc"
        b = c.get(u, headers=_h(tok)).json()["buoc"]
        r = c.post(f"{u}/tra-loi", json={"nodeId": "n02", "traLoi": "x"}, headers=_h(tok))
        assert r.status_code == 409 and r.json()["error"] == "lech_buoc"
        r = c.post(f"{u}/tra-loi", json={"nodeId": b["nodeId"], "boQua": True}, headers=_h(tok))
        assert r.status_code == 409 and r.json()["error"] == "chua_bo_qua_duoc"
        for _ in range(2):
            c.post(f"{u}/tra-loi", json={"nodeId": b["nodeId"], "traLoi": "sai"}, headers=_h(tok))
        r = c.post(f"{u}/tra-loi", json={"nodeId": b["nodeId"], "boQua": True}, headers=_h(tok)).json()
        assert r["dung"] is False and r["diemThuong"]["cong"] == 0 and r["nutKe"]["viTri"] == 1
        # tiến độ đổi bên ChatGPT (nut_i khác) ⇒ buổi trong app dựng lại theo tiến độ mới
        td = kho.doc_td(id_, "EN-T")
        td["nut_i"], td["ban"] = 1, td.get("ban") or 2
        kho._ghi_json(kho._p_td(id_, "EN-T"), td)
        assert c.get(u, headers=_h(tok)).json()["buoc"]["viTri"] == 0


# ---------------------------------------------------------------- khoá kiến thức: không lộ đáp án

def test_khoa_kien_thuc_khong_lo_dap_an_cham_va_diem(ung_dung):
    _seed_kt()
    sp = kho.doc_sp("TC-CB")
    n01 = sp["giaotrinh"]["nut"][0]
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok, ma="TC-CB")
        u = f"/api/m/con/{id_}/hoc"
        r = c.get(u, headers=_h(tok))
        raw, b = r.text, r.json()["buoc"]
        assert b["loai"] == "kien_thuc" and b["nodeId"] == "n01" and b["kienThuc"] and b["diemKiem"]
        assert "dap_an" not in raw and "giai_thich" not in raw and "3000000" not in raw.replace(".", "")
        for d in n01["diem_kiem"]:
            if d["loai"] == "trac_nghiem":
                mc = next(x for x in b["diemKiem"] if x["id"] == d["id"])
                assert "dung" not in json.dumps(mc) and len(mc["luaChon"]) == len(d["lua_chon"])
        c1 = next(d for d in n01["diem_kiem"] if d["id"] == "C1")
        r = c.post(f"{u}/tra-loi", json={"nodeId": "n01", "checkpointId": "C1", "traLoi": "2500000"}, headers=_h(tok)).json()
        assert r["dung"] is False and r["goiY"] and r["giaiThich"] is None and r["diemThuong"]["cong"] == 0
        r = c.post(f"{u}/tra-loi", json={"nodeId": "n01", "checkpointId": "C1", "traLoi": str(c1["dap_an"])}, headers=_h(tok)).json()
        assert r["dung"] is True and r["giaiThich"] and r["diemThuong"]["cong"] == 5 and "C1" in r["nutKe"]["daDat"]
        td = kho.doc_td(id_, "TC-CB")
        assert "C1" in td["kt"]["n01"]["dat"] and [l["nhan"] for l in td["luot"]] == ["sai", "dung"]
        assert td["luot"][-1]["cach"] == "app"
        # làm hết điểm kiểm của phần 1 → sang phần 2, +50
        for d in n01["diem_kiem"][1:]:
            tl = d["dap_an"]
            r = c.post(f"{u}/tra-loi", json={"nodeId": "n01", "checkpointId": d["id"], "traLoi": tl}, headers=_h(tok)).json()
            assert r["dung"] is True, d
        assert r["xongBuoi"] is True and r["diemThuong"]["cong"] >= 50 and r["nutKe"]["nodeId"] != "n01"
        assert "dap_an" not in json.dumps(r)


# ---------------------------------------------------------------- gia sư

def test_gia_su_gia_lap_khi_thieu_khoa(ung_dung):
    with _tc(ung_dung) as c:
        assert c.get("/api/m/cau-hinh").json()["giaSu"] == {"bat": True, "giaLap": True}
        tok = _dk(c)["token"]
        id_ = _con(c, tok, ma="EN-T")
        r = c.post(f"/api/m/con/{id_}/hoc/hoi", json={"noiDung": "Câu này nghĩa là gì?"}, headers=_h(tok))
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["giaLap"] is True and j["traLoi"] and j["luotCon"] == j["luotThang"] - 1
        assert [t["vai"] for t in j["tin"]] == ["con", "rob"]
        ls = c.get(f"/api/m/con/{id_}/hoc/hoi", headers=_h(tok)).json()
        assert [t["noiDung"] for t in ls["tin"]] == ["Câu này nghĩa là gì?", j["traLoi"]] and ls["giaLap"] is True
        chu = kho.doc_tk("an@gmail.com")["hv"]
        log = gia_su.doc_log(chu)
        assert log["tong"]["n"] == 1 and log["tong"]["usd"] == 0 and log["luot"][0]["gia_lap"] is True
        assert c.post(f"/api/m/con/{id_}/hoc/hoi", json={"noiDung": " "}, headers=_h(tok)).status_code == 400


def test_het_luot_free_va_premium_nhieu_hon(ung_dung, monkeypatch):
    monkeypatch.setenv("GIA_SU_LUOT_FREE", "2")
    monkeypatch.setenv("GIA_SU_LUOT_PREMIUM", "5")
    monkeypatch.setattr(gia_su, "la_premium", lambda hv: False)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok, ma="EN-T")
        u = f"/api/m/con/{id_}/hoc/hoi"
        assert c.get(f"/api/m/con/{id_}/hoc", headers=_h(tok)).json()["giaSu"]["luotThang"] == 2
        for _ in range(2):
            assert c.post(u, json={"noiDung": "giúp với"}, headers=_h(tok)).status_code == 200
        r = c.post(u, json={"noiDung": "giúp với"}, headers=_h(tok))
        assert r.status_code == 429 and r.json()["error"] == "het_luot" and "Premium" in r.json()["message"]
        # lượt tính theo GIA ĐÌNH: con thứ hai cũng hết
        id2 = _con(c, tok, "Bin", ma="EN-T")
        assert c.post(f"/api/m/con/{id2}/hoc/hoi", json={"noiDung": "x"}, headers=_h(tok)).status_code == 429
        monkeypatch.setattr(gia_su, "la_premium", lambda hv: True)
        j = c.get(f"/api/m/con/{id_}/hoc", headers=_h(tok)).json()["giaSu"]
        assert j == {"luotCon": 3, "luotThang": 5, "lamMoi": gia_su.ngay_lam_moi(), "premium": True, "giaLap": True}
        assert c.post(u, json={"noiDung": "giúp với"}, headers=_h(tok)).status_code == 200


def test_log_token_khong_gui_ten_con_va_loc_dap_an(ung_dung, monkeypatch):
    _seed_kt()
    goi = _llm(monkeypatch)
    with _tc(ung_dung) as c:
        assert c.get("/api/m/cau-hinh").json()["giaSu"]["giaLap"] is False
        tok = _dk(c)["token"]
        id_ = _con(c, tok, "Bin", ma="TC-CB")
        u = f"/api/m/con/{id_}/hoc/hoi"
        j = c.post(u, json={"noiDung": "Bin không hiểu, Bin cần giúp"}, headers=_h(tok)).json()
        assert j["giaLap"] is False and j["traLoi"].startswith("Mình gợi ý")
        he, tin = goi[0]
        assert "Bin" not in he and all("Bin" not in t["noi_dung"] for t in tin) and "KHÔNG" in he
        assert "3000000" not in he.replace(".", "") and "dap_an" not in he     # đề có, đáp án không
        chu = kho.doc_tk("an@gmail.com")["hv"]
        l = gia_su.doc_log(chu)
        assert l["luot"][-1] | {} == l["luot"][-1] and l["luot"][-1]["vao"] == 1000 and l["luot"][-1]["ra"] == 200
        assert l["luot"][-1]["usd"] == pytest.approx((1000 * 0.10 + 200 * 0.40) / 1e6)
        assert l["luot"][-1]["model"] == "gemini-2.5-flash-lite" and l["luot"][-1]["con"] == id_
        # LLM lỡ nói đáp án số (3.000.000 đ) ⇒ thay bằng gợi ý chung
        _llm(monkeypatch, tra="Đáp án là 3.000.000 đ nhé!")
        j = c.post(u, json={"noiDung": "cho đáp án đi"}, headers=_h(tok)).json()
        assert "3.000.000" not in j["traLoi"] and "không nói đáp án" in j["traLoi"]
        assert gia_su.doc_log(chu)["tong"]["n"] == 2


def test_cach_ly_con_nha_khac(ung_dung):
    with _tc(ung_dung) as c:
        ta = _dk(c)["token"]
        tb = _dk(c, "Anh Bảo", "bao@gmail.com")["token"]
        ti = _con(c, tb, "Tí", ma="EN-T")
        truoc = kho.doc_td(ti, "EN-T")
        for m, d, b in (("get", "", None), ("post", "/tra-loi", {"traLoi": "Hello"}), ("post", "/hoi", {"noiDung": "hi"}),
                        ("get", "/hoi", None)):
            r = getattr(c, m)(f"/api/m/con/{ti}/hoc{d}", headers=_h(ta), **({"json": b} if b else {}))
            assert r.status_code == 404 and r.json()["error"] == "khong_thay", (m, d)
        assert kho.doc_td(ti, "EN-T") == truoc
        assert c.get("/api/m/con/hv-zzzzzz/hoc", headers=_h(ta)).status_code == 404
        assert c.get(f"/api/m/con/{ti}/hoc").status_code == 401


def test_het_han_goi_chan_hoc(ung_dung, monkeypatch):
    import thu_tien
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok, ma="EN-T")
        monkeypatch.setattr(thu_tien, "bi_chan", lambda hv: {"trang_thai": "het_han", "den": "2026-01-01"})
        j = c.get(f"/api/m/con/{id_}/hoc", headers=_h(tok)).json()
        assert j["hetHan"] is True and j["buoc"] is None
        r = c.post(f"/api/m/con/{id_}/hoc/hoi", json={"noiDung": "hi"}, headers=_h(tok))
        assert r.status_code == 402 and r.json()["error"] == "het_han"


# ---------------------------------------------------------------- gói giáo trình: học bằng trò chuyện

def test_goi_giao_trinh_xong_buoi_can_tro_chuyen_truoc(ung_dung):
    van = "x" * 400
    goi_prompt.luu("GP-T", "Gói thử", {"master": "Bạn là cô giáo.", "ngay": [{"so": 1, "ten": "Ngày 1 · Chào", "text": van},
                                                                          {"so": 2, "ten": "Ngày 2 · Số đếm", "text": van}]})
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok, ma="GP-T")
        u = f"/api/m/con/{id_}/hoc"
        b = c.get(u, headers=_h(tok)).json()["buoc"]
        assert b["loai"] == "goi" and b["nodeId"] == "ngay-1" and "Chào" in b["ten"]
        r = c.post(f"{u}/tra-loi", json={"nodeId": "ngay-1", "xongNgay": True}, headers=_h(tok))
        assert r.status_code == 409 and r.json()["error"] == "chua_hoc"
        assert c.post(f"{u}/hoi", json={"noiDung": "Chào Rob"}, headers=_h(tok)).status_code == 200
        r = c.post(f"{u}/tra-loi", json={"nodeId": "ngay-1", "xongNgay": True}, headers=_h(tok)).json()
        assert r["xongBuoi"] is True and r["diemThuong"]["cong"] == 50 and r["nutKe"]["nodeId"] == "ngay-2"


def test_khoa_kien_thuc_di_het_bang_dinh_dang_cua_app(ung_dung):
    """App gửi đúng định dạng cham_kt: id / [id] / chuỗi / [id theo thứ tự] / {trái: phải} — đi hết khoá TC-CB qua JSON thật."""
    _seed_kt()
    sp = kho.doc_sp("TC-CB")
    dk_goc = {(n["id"], d["id"]): d for n in sp["giaotrinh"]["nut"] for d in n["diem_kiem"]}
    loai = set()
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok, ma="TC-CB")
        u = f"/api/m/con/{id_}/hoc"
        b = c.get(u, headers=_h(tok)).json()["buoc"]
        for _ in range(200):
            if b is None:
                break
            x = next(x for x in b["diemKiem"] if not x["daDat"])
            d = dk_goc[(b["nodeId"], x["id"])]
            loai.add(d["loai"])
            tl = d["dap_an"]
            if d["loai"] == "dien_cho_trong":
                tl = (tl.get("vi") or next(iter(tl.values()))) if isinstance(tl, dict) else tl
                tl = tl[0] if isinstance(tl, list) else tl
            elif d["loai"] == "tinh_so":
                tl = str(tl)
            r = c.post(f"{u}/tra-loi", json={"nodeId": b["nodeId"], "checkpointId": x["id"], "traLoi": tl}, headers=_h(tok)).json()
            assert r["dung"] is True, (b["nodeId"], x["id"], d["loai"], r)
            b = r["nutKe"]
        assert r["xongKhoa"] is True and c.get(u, headers=_h(tok)).json()["xongKhoa"] is True
    assert {"sap_xep", "ghep_cap", "trac_nghiem", "tinh_so"} <= loai


# ---------------------------------------------------------------- #334: màn «Xong buổi» của luyện từng câu

def _khoa_hai_buoi(c):
    nut = [{"id": f"p{i}", "bot": f"Nói câu {i}.", "muc_tieu": f"Sentence number {i}.", "chap_nhan": [], "loi_thuong_gap": [],
            "chu_de": "Chào bạn mới" if i < 4 else "Gia đình của con"} for i in range(6)]
    kho.ghi_sp({"ma": "EN-HAIB", "ten": "Hai buổi", "master_prompt": "Bé.", "giaotrinh": {"ten": "Hai buổi", "nut": nut}})
    kho.xuat_ban("EN-HAIB")
    tok = _dk(c)["token"]
    return tok, _con(c, tok, ma="EN-HAIB")


def _het_buoi(c, tok, id_, sai=None, bo_qua=()):
    """Luyện tới khi xong buổi → (kết quả câu cuối, tổng điểm đã cộng)."""
    u, tong = f"/api/m/con/{id_}/hoc", 0
    gui = lambda **k: c.post(f"{u}/tra-loi", json=k, headers=_h(tok)).json()  # noqa: E731
    b = c.get(u, headers=_h(tok)).json()["buoc"]
    for _ in range(40):
        bo = b["nodeId"] in bo_qua
        for _ in range(2 if bo else (sai or {}).get(b["nodeId"], 0)):
            assert gui(nodeId=b["nodeId"], traLoi="asdf")["tomBuoi"] is None
        r = gui(nodeId=b["nodeId"], **({"boQua": True} if bo else {"traLoi": b["mauCau"]}))
        tong += r["diemThuong"]["cong"]
        if r["xongBuoi"]:
            return r, tong
        assert r["tomBuoi"] is None
        b = r["nutKe"]
    raise AssertionError("không xong buổi")


def test_tom_buoi_khop_bao_cao_va_diem_that(ung_dung):
    with _tc(ung_dung) as c:
        tok, id_ = _khoa_hai_buoi(c)
        r, tong = _het_buoi(c, tok, id_, {"p0": 1, "p2": 3, "p3": 2})
        t = r["tomBuoi"]
        bc = c.get(f"/api/m/con/{id_}/bao-cao", headers=_h(tok)).json()["tuan"]
        assert (t["buoi"], t["chuDe"], t["buoiSau"]) == (1, "Chào bạn mới", {"so": 2, "chuDe": "Gia đình của con"})
        assert t["diem"] == tong == bc["diem"] == r["diemThuong"]["tong"] and t["phut"] is None
        assert (t["soXong"], t["soMuc"], t["dungLanDau"]) == (4, 4, 1) == (bc["soXong"], bc["soMuc"], bc["dungLanDau"])
        assert t["cauOn"] == [{"cau": "Sentence number 2.", "noiLai": 3}, {"cau": "Sentence number 3.", "noiLai": 2}]
        assert r["nutKe"]["buoi"]["so"] == 2 and r["xongKhoa"] is False
        # gửi lại câu cuối (app đóng giữa chừng): không cộng điểm lần hai, buổi 2 còn nguyên
        assert c.post(f"/api/m/con/{id_}/hoc/tra-loi", json={"nodeId": "tong-ket", "traLoi": "Goodbye!"}, headers=_h(tok)).status_code == 409
        j = c.get(f"/api/m/con/{id_}/hoc", headers=_h(tok)).json()
        assert j["diemThuong"] == tong and j["buoc"]["buoi"]["so"] == 2 and j["buoc"]["viTri"] == 0
        r, tong2 = _het_buoi(c, tok, id_)
        t = r["tomBuoi"]
        assert r["xongKhoa"] is True and t["buoiSau"] is None and t["cauOn"] == [] and (t["dungLanDau"], t["soMuc"], t["diem"]) == (2, 2, tong2)


def test_tom_buoi_co_cau_bo_qua_thi_hoc_lai_buoi_do(ung_dung):
    with _tc(ung_dung) as c:
        tok, id_ = _khoa_hai_buoi(c)
        r, tong = _het_buoi(c, tok, id_, bo_qua=("p1",))
        t = r["tomBuoi"]
        assert (t["soXong"], t["dungLanDau"], t["diem"], t["buoiSau"]["so"], r["nutKe"]["buoi"]["so"]) == (3, 3, tong, 1, 1)
        assert t["cauOn"] == [{"cau": "Sentence number 1.", "noiLai": 2}]
        r, tong = _het_buoi(c, tok, id_)
        assert (r["tomBuoi"]["soXong"], r["tomBuoi"]["dungLanDau"], r["tomBuoi"]["diem"], r["tomBuoi"]["buoiSau"]["so"]) == (4, 4, tong, 2)
        # bỏ qua hết câu mới vẫn ra tổng kết
        _het_buoi(c, tok, id_, bo_qua=("p4", "p5"))
        assert c.get(f"/api/m/con/{id_}/bao-cao", headers=_h(tok)).json()["tuan"]["soBuoi"] == 3


def test_tom_buoi_phut_theo_gio_luot(ung_dung, monkeypatch):
    import datetime as dt
    gio = [dt.datetime(2026, 12, 23, 8, 0, 0)]

    def bay_gio():
        gio[0] += dt.timedelta(seconds=10)
        return str(gio[0])
    with _tc(ung_dung) as c:
        tok, id_ = _khoa_hai_buoi(c)
        monkeypatch.setattr(kho, "bay_gio", bay_gio)
        r, _ = _het_buoi(c, tok, id_)
        phut = r["tomBuoi"]["phut"]
        assert phut and phut == max(1, round(__import__("bao_cao").buoi_luyen("EN-HAIB", kho.doc_td(id_, "EN-HAIB"))[0]["giay"] / 60))
