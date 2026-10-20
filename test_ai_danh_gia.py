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
