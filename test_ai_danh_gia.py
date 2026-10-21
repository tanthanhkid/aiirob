"""AI nhận xét tuần (ai_danh_gia.py, /api/m/con/:id/danh-gia): thiếu env ⇒ ẩn; chỉ Premium; cache theo tuần không tốn lượt;
giới hạn lượt/tháng; cách ly gia đình. Không gọi mạng thật (monkeypatch `_goi_ai`)."""
import ai_danh_gia as ag
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)

SO_LIEU = [{"khoa": "Bài thử", "ngay": 2, "so_ngay": 20, "cau_dung": 5, "cau_sai": 1}]


def _bat(monkeypatch, luot=30, so_lieu=SO_LIEU):
    monkeypatch.setenv("AI_API_KEY", "khoa-thu")
    monkeypatch.setenv("AI_LUOT_THANG", str(luot))
    monkeypatch.setattr(ag, "du_lieu", lambda con: so_lieu)
    goi = []
    monkeypatch.setattr(ag, "_goi_ai", lambda prompt: (goi.append(prompt), (f"Nhận xét: lần {len(goi)}", "gemini-2.5-flash-lite"))[1])
    return goi


def _con(c, tok, ten="Na"):
    return c.post("/api/m/con", json={"ten": ten}, headers=_h(tok)).json()["moi"][0]["id"]


def test_thieu_env_thi_an(ung_dung, monkeypatch):
    monkeypatch.delenv("AI_API_KEY", raising=False)
    with _tc(ung_dung) as c:
        assert c.get("/api/m/cau-hinh").json()["aiDanhGia"] is False
        tok = _dk(c)["token"]
        r = c.get(f"/api/m/con/{_con(c, tok)}/danh-gia", headers=_h(tok))
        assert r.status_code == 404 and r.json()["error"] == "chua_bat"


def test_cache_tuan_lam_moi_va_het_luot(ung_dung, monkeypatch):
    goi = _bat(monkeypatch, luot=2)
    with _tc(ung_dung) as c:
        assert c.get("/api/m/cau-hinh").json()["aiDanhGia"] is True
        tok = _dk(c)["token"]
        u = f"/api/m/con/{_con(c, tok)}/danh-gia"
        j = c.get(u, headers=_h(tok)).json()
        assert j["moi"] is True and j["vanBan"] == "Nhận xét: lần 1" and j["luotCon"] == 1
        j = c.get(u, headers=_h(tok)).json()                     # bản đã lưu tuần này, không tốn lượt
        assert j["moi"] is False and j["vanBan"] == "Nhận xét: lần 1" and j["luotCon"] == 1 and len(goi) == 1
        j = c.post(u, json={"lamMoi": True}, headers=_h(tok)).json()
        assert j["vanBan"] == "Nhận xét: lần 2" and j["luotCon"] == 0
        r = c.post(u, json={"lamMoi": True}, headers=_h(tok))
        assert r.status_code == 429 and r.json()["error"] == "het_luot" and len(goi) == 2
        assert c.get(u, headers=_h(tok)).json()["vanBan"] == "Nhận xét: lần 2"   # hết lượt vẫn xem được bản đã có


def test_khong_gui_ten_con_va_chua_hoc(ung_dung, monkeypatch):
    goi = _bat(monkeypatch, so_lieu=[])
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        r = c.get(f"/api/m/con/{_con(c, tok, 'Bin')}/danh-gia", headers=_h(tok))
        assert r.status_code == 409 and r.json()["error"] == "chua_hoc" and goi == []
    monkeypatch.setattr(ag, "du_lieu", lambda con: SO_LIEU)
    with _tc(ung_dung) as c:
        tok = _dk(c, dn="binh@gmail.com")["token"]
        assert c.get(f"/api/m/con/{_con(c, tok, 'Bin')}/danh-gia", headers=_h(tok)).status_code == 200
        assert "Bin" not in goi[0]


def test_can_premium_va_cach_ly(ung_dung, monkeypatch):
    _bat(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok)
        tok2 = _dk(c, ten="Anh Ba", dn="ba@gmail.com")["token"]
        assert c.get(f"/api/m/con/{id_}/danh-gia", headers=_h(tok2)).status_code == 404     # con nhà khác
        monkeypatch.setattr(ag, "la_premium", lambda hv: False)
        r = c.get(f"/api/m/con/{id_}/danh-gia", headers=_h(tok))
        assert r.status_code == 402 and r.json()["error"] == "can_premium"


def test_du_lieu_con_chua_hoc_rong(ung_dung):
    import kho
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok)
    assert ag.du_lieu(kho.doc_hv(id_)) == []


# ---------------------------------------------------------------- Codex P1 #177

DIEM_CO_CHU = {"tieu_chi": {"phat_am": {"diem": 80, "dan_chung": "Con nói «I am Nguyen Thi Na» rất rõ"}}, "tong": 80, "dat": True,
               "nhan_xet": "Na làm tốt", "can_luyen_them": ["âm cuối của Na"], "dut_ket": "Hôm nay Na học ở nhà bà ngoại số 12",
               "ban": 3, "nguon": "ai_nguoi_dung", "luc": "2026-10-20 19:00:00", "khoa": "rv-x"}


def test_diem_gui_ai_chi_so_lieu_khong_chu_tu_do():
    assert ag._diem_an_toan(DIEM_CO_CHU) == {"tong": 80, "dat": True, "ngay": "2026-10-20", "tieu_chi": {"phat_am": 80}}
    assert ag._diem_an_toan({"tong": "80", "tieu_chi": "rác"}) == {"dat": False}


def test_du_lieu_gui_ai_khong_co_loi_con_tu_viet(ung_dung):
    import json
    import kho
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok)
        assert c.post(f"/api/m/con/{id_}/khoa", json={"ma": "EN-T"}, headers=_h(tok)).status_code == 200
    kho.ghi_td(id_, "EN-T", 1, False, {"nut": "n01", "nhan": "dung", "luc": "2026-10-20 19:00:00"})
    kho.ghi_diem(id_, "EN-T", DIEM_CO_CHU, khoa="rv-x")
    s = json.dumps(ag.du_lieu(kho.doc_hv(id_)), ensure_ascii=False)
    assert '"tong": 80' in s
    for bi_mat in ("bà ngoại", "Nguyen Thi Na", "Na làm tốt", "âm cuối", "dut_ket", "dan_chung", "nhan_xet"):
        assert bi_mat not in s, bi_mat


def test_goi_ai_hong_thi_tra_lai_luot(ung_dung, monkeypatch):
    """Lượt được GIỮ trước khi gọi AI (kiểm + trừ trong khoá — song song không vượt giới hạn); gọi hỏng thì trả lại."""
    _bat(monkeypatch, luot=1)

    def hong(prompt):
        raise ag.LoiAi("ai_loi", "Dịch vụ AI trả lỗi 503 — thử lại sau", 502)
    monkeypatch.setattr(ag, "_goi_ai", hong)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        u = f"/api/m/con/{_con(c, tok)}/danh-gia"
        assert c.get(u, headers=_h(tok)).status_code == 502
        monkeypatch.setattr(ag, "_goi_ai", lambda prompt: ("Nhận xét: ổn", "m"))
        j = c.get(u, headers=_h(tok)).json()
        assert j["moi"] is True and j["luotCon"] == 0           # lượt hỏng đã trả lại ⇒ lần này vẫn gọi được
        assert c.post(u, json={"lamMoi": True}, headers=_h(tok)).status_code == 429


def test_dang_giu_khoa_luot_thi_bao_ban_khong_goi_ai(ung_dung, monkeypatch):
    import luu_tru
    goi = _bat(monkeypatch)
    monkeypatch.setattr(luu_tru, "KHOA_CHO_S", 0.2)
    with _tc(ung_dung) as c:
        d = _dk(c)
        u = f"/api/m/con/{_con(c, d['token'])}/danh-gia"
        assert luu_tru.dat_neu_chua(f"khoa:ai_luot:{d['ph']['id']}", 30)
        r = c.get(u, headers=_h(d["token"]))
        assert r.status_code == 503 and r.json()["error"] == "dang_ban" and goi == []


def test_tra_luot_gap_khoa_ban_van_giu_loi_goc(ung_dung, monkeypatch):
    """Master #213 điểm 5: gọi AI hỏng, lúc trả lượt khoá lại bận ⇒ người dùng vẫn nhận lỗi GỐC (502 ai_loi), không phải lỗi khoá."""
    import luu_tru
    _bat(monkeypatch)
    monkeypatch.setattr(luu_tru, "KHOA_CHO_S", 0.1)
    with _tc(ung_dung) as c:
        d = _dk(c)
        u = f"/api/m/con/{_con(c, d['token'])}/danh-gia"

        def hong(prompt):
            luu_tru.dat_neu_chua(f"khoa:ai_luot:{d['ph']['id']}", 30)    # lượt khác giữ khoá ngay lúc ta cần trả lượt
            raise ag.LoiAi("ai_loi", "Dịch vụ AI trả lỗi 503 — thử lại sau", 502)
        monkeypatch.setattr(ag, "_goi_ai", hong)
        r = c.get(u, headers=_h(d["token"]))
        assert r.status_code == 502 and r.json()["error"] == "ai_loi", r.text
