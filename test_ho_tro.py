"""Chat hỗ trợ trong app phụ huynh (ho_tro.py): /api/m/ho-tro* phía app, /admin/ho-tro/api/* hộp thư chung, AI tắt mặc định."""
import httpx

import ho_tro
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)


def _admin(c):
    assert c.post("/admin/dang-nhap", data={"mk": "mat-khau-admin"}, follow_redirects=False).status_code == 303


def test_phu_huynh_gui_admin_tra_loi_da_xem(ung_dung):
    with _tc(ung_dung) as c:
        h = _h(_dk(c)["token"])
        r = c.get("/api/m/ho-tro", headers=h).json()
        assert r["id"] is None and r["tin"] == []
        assert c.post("/api/m/ho-tro/gui", json={"noiDung": "  "}, headers=h).status_code == 400
        # kịch bản bỏ ngang màn gói: tin chào ghi kèm khi phụ huynh trả lời
        g = c.post("/api/m/ho-tro/gui", headers=h, json={
            "noiDung": "Gói năm có hoàn tiền không?", "kichHoat": "paywall", "chao": "Chưa sẵn sàng?", "phienBan": "1.0.0",
            "nen": "ios", "ngonNgu": "vi"}).json()
        assert [t["vai"] for t in g["tin"]] == ["tu_dong", "ph"]
        assert g["tin"][0]["luc"] < g["tin"][1]["luc"]

        # chưa đăng nhập admin thì không đọc được
        assert c.get("/admin/ho-tro/api/aiirob/ds").status_code == 401
        _admin(c)
        assert "Hộp thư hỗ trợ" in c.get("/admin/ho-tro").text
        ds = c.get("/admin/ho-tro/api/aiirob/ds?trangThai=mo").json()["ds"]
        assert len(ds) == 1 and ds[0]["chuaDoc"] == 1 and ds[0]["kichHoat"] == "paywall" and ds[0]["email"] == "an@gmail.com"
        id_ = ds[0]["id"]
        ct = c.get(f"/admin/ho-tro/api/aiirob/hoi-thoai/{id_}").json()
        assert ct["nen"] == "ios" and len(ct["tin"]) == 2
        assert c.get("/admin/ho-tro/api/aiirob/ds").json()["ds"][0]["chuaDoc"] == 0
        assert c.post(f"/admin/ho-tro/api/aiirob/hoi-thoai/{id_}/tra-loi", json={"noiDung": "Có ạ, trong 7 ngày."}).status_code == 200

        # phía app: thấy trả lời, chưa đọc = 1 rồi về 0 sau khi mở; «Đã xem» vì admin đã mở sau tin phụ huynh
        assert c.get("/api/m/ho-tro/chua-doc", headers=h).json() == {"n": 1}
        x = c.get("/api/m/ho-tro", headers=h).json()
        assert x["tin"][-1]["vai"] == "aiilab" and x["adminXemLuc"] >= g["tin"][-1]["luc"]
        assert c.get("/api/m/ho-tro/chua-doc", headers=h).json() == {"n": 0}
        # poll «sau=» chỉ trả tin mới
        assert c.get("/api/m/ho-tro", params={"sau": x["tin"][-1]["luc"]}, headers=h).json()["tin"] == []

        # đánh dấu xong → lọc «xong»; phụ huynh nhắn tiếp → mở lại
        c.post(f"/admin/ho-tro/api/aiirob/hoi-thoai/{id_}/xong", json={"xong": True})
        assert c.get("/admin/ho-tro/api/aiirob/ds?trangThai=mo").json()["ds"] == []
        assert len(c.get("/admin/ho-tro/api/aiirob/ds?trangThai=xong").json()["ds"]) == 1
        c.post("/api/m/ho-tro/gui", headers=h, json={"noiDung": "Cảm ơn"})
        assert len(c.get("/admin/ho-tro/api/aiirob/ds?trangThai=mo").json()["ds"]) == 1


def test_cach_ly_theo_phu_huynh_va_xoa_tai_khoan(ung_dung):
    with _tc(ung_dung) as c:
        ha = _h(_dk(c)["token"])
        hb = _h(_dk(c, "Anh Bình", "binh@gmail.com")["token"])
        c.post("/api/m/ho-tro/gui", headers=ha, json={"noiDung": "Tin của An"})
        assert c.get("/api/m/ho-tro", headers=hb).json()["tin"] == []
        assert c.post("/api/m/xoa-tai-khoan", json={"dongY": True}, headers=ha).status_code == 200
        _admin(c)
        assert c.get("/admin/ho-tro/api/aiirob/ds").json()["ds"] == []


def test_y_kien_co_tiep_thi_ai_khong_chen(ung_dung, monkeypatch):
    monkeypatch.setenv("AI_API_KEY", "khoa-gia")
    ho_tro.luu_cau_hinh(ai_bat=True)
    goi = []
    with _tc(ung_dung) as c:
        h = _h(_dk(c)["token"])
        monkeypatch.setattr("ai_danh_gia._goi_ai", lambda p: goi.append(p) or ("AI đây", "m"))
        g = c.post("/api/m/ho-tro/gui", headers=h, json={"noiDung": "👍 Ổn lắm", "kichHoat": "y_kien", "chao": "Ổn không?", "tiep": "Cảm ơn!"}).json()
        assert [t["vai"] for t in g["tin"]] == ["tu_dong", "ph", "tu_dong"] and goi == []
        g = c.post("/api/m/ho-tro/gui", headers=h, json={"noiDung": "Làm sao thêm con?"}).json()
        assert [t["vai"] for t in g["tin"]] == ["ph", "ai"] and "AI đây" == g["tin"][1]["noiDung"]
        assert "Làm sao thêm con?" in goi[0]


def test_ai_tat_mac_dinh_va_khong_bat_duoc_khi_thieu_khoa(ung_dung, monkeypatch):
    monkeypatch.delenv("AI_API_KEY", raising=False)
    with _tc(ung_dung) as c:
        _admin(c)
        ch = c.get("/admin/ho-tro/api/aiirob/cau-hinh").json()
        assert ch["aiBat"] is False and ch["coKhoaAi"] is False and "AiiRob" in ch["triThuc"]
        assert c.post("/admin/ho-tro/api/aiirob/cau-hinh", json={"aiBat": True}).status_code == 409
        r = c.post("/admin/ho-tro/api/aiirob/cau-hinh", json={"triThuc": "Chỉ trả lời về giá."}).json()
        assert r["triThuc"] == "Chỉ trả lời về giá." and r["triThucSua"]
        assert c.post("/admin/ho-tro/api/aiirob/cau-hinh", json={"triThuc": None}).json()["triThucSua"] is False
        h = _h(_dk(c)["token"])
        g = c.post("/api/m/ho-tro/gui", headers=h, json={"noiDung": "Xin chào"}).json()
        assert [t["vai"] for t in g["tin"]] == ["ph"]


def test_hop_thu_aiicontrol_qua_proxy(ung_dung, monkeypatch):
    goi = {}

    def gia(phuong, url, params=None, json=None, timeout=None, headers=None):
        goi.update(phuong=phuong, url=url, params=params, auth=headers["authorization"])
        return httpx.Response(200, json={"app": "aiicontrol", "ds": []})

    monkeypatch.setattr(httpx, "request", gia)
    monkeypatch.setenv("AIICONTROL_URL", "https://aiic.test/")
    with _tc(ung_dung) as c:
        _admin(c)
        assert c.get("/admin/ho-tro/api/aiicontrol/ds?trangThai=mo").json() == {"app": "aiicontrol", "ds": []}
        assert goi == {"phuong": "GET", "url": "https://aiic.test/api/admin/ho-tro/ds", "params": {"trangThai": "mo"},
                       "auth": "Bearer mat-khau-admin"}
        assert c.get("/admin/ho-tro/api/khac/ds").status_code == 404
        monkeypatch.delenv("ADMIN_MAT_KHAU")
        r = c.get("/admin/ho-tro/api/aiicontrol/ds")
        assert r.status_code in (401, 503)
