"""Chat hỗ trợ trong app phụ huynh (ho_tro.py): /api/m/ho-tro* phía app, /admin/ho-tro/api/* hộp thư chung, không có trả lời AI."""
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


def test_y_kien_co_tiep_va_khong_co_tra_loi_ai(ung_dung, monkeypatch):
    monkeypatch.setenv("AI_API_KEY", "khoa-gia")
    goi = []
    monkeypatch.setattr("ai_danh_gia._goi_ai", lambda p: goi.append(p) or ("AI đây", "m"))
    with _tc(ung_dung) as c:
        h = _h(_dk(c)["token"])
        g = c.post("/api/m/ho-tro/gui", headers=h, json={"noiDung": "👍 Ổn lắm", "kichHoat": "y_kien", "chao": "Ổn không?", "tiep": "Cảm ơn!"}).json()
        assert [t["vai"] for t in g["tin"]] == ["tu_dong", "ph", "tu_dong"]
        g = c.post("/api/m/ho-tro/gui", headers=h, json={"noiDung": "Làm sao thêm con?"}).json()
        assert [t["vai"] for t in g["tin"]] == ["ph"] and goi == []
        assert "aiLamViec" not in c.get("/api/m/ho-tro", headers=h).json()
        _admin(c)
        assert c.get("/admin/ho-tro/api/aiirob/cau-hinh").status_code == 404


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


def test_ghi_hoi_thoai_trong_khoa_khong_ghi_de_mat_tin(ung_dung, monkeypatch):
    """Codex P1 #180: app poll 5 giây/lần ghi `ph_xem` trên bản đọc cũ từng xoá mất tin vừa gửi / vừa trả lời. Nay mọi lượt đọc–sửa–ghi
    hội thoại nằm trong khoá theo hội thoại: lượt đang chờ khoá báo bận (503), không ghi chồng."""
    import luu_tru
    monkeypatch.setattr(luu_tru, "KHOA_CHO_S", 0.2)
    with _tc(ung_dung) as c:
        d = _dk(c)
        h = _h(d["token"])
        assert c.post("/api/m/ho-tro/gui", json={"noiDung": "Tin một"}, headers=h).status_code == 200
        k = f"khoa:ho_tro:{d['ph']['id']}"
        assert luu_tru.dat_neu_chua(k, 30)                         # một lượt khác đang ghi hội thoại
        r = c.get("/api/m/ho-tro", headers=h)
        assert r.status_code == 503 and r.json()["error"] == "dang_ban"
        assert c.post("/api/m/ho-tro/gui", json={"noiDung": "Tin hai"}, headers=h).status_code == 503
        luu_tru.bo_tam(k)
        assert c.post("/api/m/ho-tro/gui", json={"noiDung": "Tin hai"}, headers=h).status_code == 200
        assert [t["noiDung"] for t in c.get("/api/m/ho-tro", headers=h).json()["tin"]] == ["Tin một", "Tin hai"]
        # phía admin (hộp thư chung): khoá bận ⇒ 503 `dang_ban`, không 500, không ghi chồng
        _admin(c)
        assert luu_tru.dat_neu_chua(k, 30)
        r = c.post(f"/admin/ho-tro/api/aiirob/hoi-thoai/{d['ph']['id']}/tra-loi", json={"noiDung": "Trả lời"})
        assert r.status_code == 503 and r.json()["error"] == "dang_ban"
        luu_tru.bo_tam(k)
        assert [t["noiDung"] for t in c.get("/api/m/ho-tro", headers=h).json()["tin"]] == ["Tin một", "Tin hai"]
