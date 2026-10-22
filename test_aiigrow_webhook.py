"""Webhook AiiRob → AiiGrow (aiigrow_webhook.py): chữ ký đúng hợp đồng phía AiiGrow (`aiigrow/server/lib/aiirob.ts`), không gửi
khi chưa liên kết / thiếu khoá, lỗi mạng không ném ra ngoài, API lưu mã liên kết theo con (cách ly gia đình), và điểm gọi ở
học trong app. KHÔNG gọi mạng thật (thay `aiigrow_webhook.httpx`)."""
import asyncio
import hashlib
import hmac
import json
import time
import types

import httpx
import pytest

import aiigrow_webhook as aw
import goi_prompt
import kho
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)

KHOA = "khoa-thu-aiigrow"
# Vector tự tính NGOÀI Python (Node `crypto.createHmac`, đúng cách aiirob.ts kiểm): ts 1761100000, thân dưới đây.
THAN = '{"suKien":"bai_dat","giaDinh":"fam01","con":"con01","maBai":"EN-T:buoi-1","tenBai":"Bai thu - buoi 1","diemSo":90}'
CHU_KY = "sha256=462a58db05a8713cd450517465dade3ec5c1daae343f7192856ae399cc1a9f53"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for k in ("AIIROB_WEBHOOK_SECRET", "AIIGROW_WEBHOOK_URL", "AIIGROW_WEBHOOK_TIMEOUT",
              "LLM_API_KEY", "LLM_PROVIDER", "LLM_MODEL", "LLM_BASE_URL", "GIA_SU_LUOT_FREE", "GIA_SU_LUOT_PREMIUM"):
        monkeypatch.delenv(k, raising=False)


def _mang(monkeypatch, tra=200, nem: Exception | None = None):
    """Thay httpx của module: ghi lại mọi lượt gửi; `nem` ⇒ mô phỏng lỗi mạng."""
    goi = []

    tra_ds = list(tra) if isinstance(tra, (list, tuple)) else None

    def post(url, content=None, headers=None, timeout=None, **_k):
        try:
            asyncio.get_running_loop()
            trong_loop = True
        except RuntimeError:
            trong_loop = False
        goi.append({"url": url, "content": content, "headers": headers, "timeout": timeout, "trong_loop": trong_loop})
        if nem:
            raise nem
        return types.SimpleNamespace(status_code=tra_ds.pop(0) if tra_ds else tra)
    monkeypatch.setattr(aw, "httpx", types.SimpleNamespace(post=post))
    return goi


# ---------------------------------------------------------------- chữ ký + thân

def test_chu_ky_dung_vector_hop_dong():
    assert aw.ky(KHOA, "1761100000", THAN) == CHU_KY
    assert aw.than_bai_dat("fam01.con01", "EN-T:buoi-1", "Bai thu - buoi 1", 90) == THAN
    # tự kiểm lại bằng hmac thuần, đúng công thức "<ts>.<thân>"
    assert CHU_KY == "sha256=" + hmac.new(KHOA.encode(), f"1761100000.{THAN}".encode(), hashlib.sha256).hexdigest()
    assert aw.ky(KHOA, "1761100001", THAN) != CHU_KY and aw.ky("khoa-khac", "1761100000", THAN) != CHU_KY


def test_than_diem_kep_0_100_va_tach_ma():
    assert json.loads(aw.than_bai_dat("a.b", "X", "", 130))["diemSo"] == 100
    assert json.loads(aw.than_bai_dat("a.b", "X", "", -5))["diemSo"] == 0
    assert json.loads(aw.than_bai_dat("a.b", "X", "", "khong-so"))["diemSo"] == 0
    assert json.loads(aw.than_bai_dat("a.b", "X", "", 87.6))["diemSo"] == 88
    assert json.loads(aw.than_bai_dat("a.b", "X", "", 50))["tenBai"] == "X"
    assert aw.tach_ma(" 3f9a1c0e7b2d4a6f8e1c . c1d2e3f4a5b6c7d8e9f0\n") == ("3f9a1c0e7b2d4a6f8e1c", "c1d2e3f4a5b6c7d8e9f0")
    for sai in ("", "khongcodaucham", "a.b.c", ".b", "a.", "a b/c.d", None, 123):
        assert aw.tach_ma(sai) is None, sai


# ---------------------------------------------------------------- gửi

def test_gui_dung_hop_dong(ung_dung, monkeypatch):
    hv = kho.tao_hv("Na")["id"]
    aw.dat_lien_ket(hv, "fam01.con01")
    monkeypatch.setenv("AIIROB_WEBHOOK_SECRET", KHOA)
    goi = _mang(monkeypatch)
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "Bài thử · buổi 1", 90, bay_gio=1761100000) is True
    assert len(goi) == 1
    g = goi[0]
    assert g["url"] == "https://aiigrow.aiilab.vn/api/aiirob"
    assert isinstance(g["timeout"], httpx.Timeout) and 0 < g["timeout"].read <= 2 and g["timeout"].connect <= 1
    h = {k.lower(): v for k, v in g["headers"].items()}
    assert h["x-aiirob-timestamp"] == "1761100000" and h["content-type"] == "application/json"
    than = g["content"].decode("utf-8")
    assert h["x-aiirob-signature"] == "sha256=" + hmac.new(KHOA.encode(), f"1761100000.{than}".encode(), hashlib.sha256).hexdigest()
    assert json.loads(than) == {"suKien": "bai_dat", "giaDinh": "fam01", "con": "con01", "maBai": "EN-T:buoi-1",
                                "tenBai": "Bài thử · buổi 1", "diemSo": 90}
    monkeypatch.setenv("AIIGROW_WEBHOOK_URL", "https://preview.example.test/api/aiirob")
    assert aw.gui_bai_dat(hv, "EN-T:buoi-2", "b2", 70) is True
    assert goi[-1]["url"] == "https://preview.example.test/api/aiirob"
    assert abs(int(goi[-1]["headers"]["x-aiirob-timestamp"]) - time.time()) < 5


def test_khong_gui_khi_chua_lien_ket_hoac_thieu_khoa(ung_dung, monkeypatch):
    hv = kho.tao_hv("Bin")["id"]
    goi = _mang(monkeypatch)
    monkeypatch.setenv("AIIROB_WEBHOOK_SECRET", KHOA)
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is False          # chưa liên kết
    assert aw.gui_bai_dat("", "EN-T:buoi-1", "x", 90) is False
    assert aw.gui_bai_dat("hv-khong-co", "EN-T:buoi-1", "x", 90) is False
    aw.dat_lien_ket(hv, "fam01.con01")
    monkeypatch.setenv("AIIROB_WEBHOOK_SECRET", "  ")
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is False          # thiếu khoá
    monkeypatch.delenv("AIIROB_WEBHOOK_SECRET")
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is False
    assert goi == []
    # bỏ liên kết ⇒ thôi gửi
    monkeypatch.setenv("AIIROB_WEBHOOK_SECRET", KHOA)
    assert aw.dat_lien_ket(hv, "") is None and aw.lien_ket(hv) is None
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is False and goi == []


@pytest.mark.parametrize("nem", [httpx.ConnectError("mất mạng"), httpx.ReadTimeout("hết giờ"), OSError("dns"), RuntimeError("lạ")])
def test_loi_mang_khong_nem_ra_ngoai(ung_dung, monkeypatch, capsys, nem):
    hv = kho.tao_hv("Na")["id"]
    aw.dat_lien_ket(hv, "fam01.con01")
    monkeypatch.setenv("AIIROB_WEBHOOK_SECRET", KHOA)
    goi = _mang(monkeypatch, nem=nem)
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is False
    assert aw.bao_bai_dat(hv, {"ma": "EN-T", "ten": "Bài thử"}, "buoi-1", "buổi 1", 90) is False
    assert len(goi) == (4 if isinstance(nem, (httpx.TransportError, OSError)) else 2)     # lỗi mạng: thử lại đúng 1 lần
    log = capsys.readouterr().out
    assert "aiigrow_webhook" in log and KHOA not in log and "sha256=" not in log     # log không lộ khoá / chữ ký


def test_aiigrow_tra_loi_loi_thi_bao_false(ung_dung, monkeypatch):
    hv = kho.tao_hv("Na")["id"]
    aw.dat_lien_ket(hv, "fam01.con01")
    monkeypatch.setenv("AIIROB_WEBHOOK_SECRET", KHOA)
    _mang(monkeypatch, tra=401)
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is False
    _mang(monkeypatch, tra=404)
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is False


# ---------------------------------------------------------------- API lưu mã theo con

def _con(c, tok, ten="Na", ma=None):
    id_ = c.post("/api/m/con", json={"ten": ten}, headers=_h(tok)).json()["moi"][0]["id"]
    if ma:
        assert c.post(f"/api/m/con/{id_}/khoa", json={"ma": ma}, headers=_h(tok)).status_code == 200
    return id_


def test_api_lien_ket_theo_con_va_cach_ly(ung_dung):
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        na = _con(c, tok)
        u = f"/api/m/con/{na}/aiigrow"
        assert c.get(u, headers=_h(tok)).json() == {"ma": None}
        r = c.post(u, json={"ma": "khong-dung-dang"}, headers=_h(tok))
        assert r.status_code == 400 and r.json()["error"] == "ma_sai"
        r = c.post(u, json={"ma": " fam01.con01 "}, headers=_h(tok))
        assert r.status_code == 200 and r.json() == {"ma": "fam01.con01"}
        assert c.get(u, headers=_h(tok)).json() == {"ma": "fam01.con01"}
        assert kho.doc_hv(na)["aiigrow"] == "fam01.con01" and kho.doc_hv(na)["ten"] == "Na"     # hồ sơ khác giữ nguyên
        # nhà khác: không xem, không sửa được (404 như không có)
        tok2 = _dk(c, ten="Chị Bình", dn="binh@gmail.com")["token"]
        assert c.get(u, headers=_h(tok2)).status_code == 404
        assert c.post(u, json={"ma": "fam02.con02"}, headers=_h(tok2)).status_code == 404
        assert aw.lien_ket(na) == "fam01.con01"
        assert c.get(u).status_code == 401
        # bỏ liên kết
        assert c.post(u, json={"ma": ""}, headers=_h(tok)).json() == {"ma": None}
        assert "aiigrow" not in kho.doc_hv(na)


# ---------------------------------------------------------------- điểm gọi: học trong app

def test_hoc_trong_app_xong_ngay_bao_aiigrow_loi_mang_khong_hong_luot(ung_dung, monkeypatch):
    van = "x" * 400
    goi_prompt.luu("GP-T", "Gói thử", {"master": "Bạn là cô giáo.", "ngay": [{"so": 1, "ten": "Ngày 1 · Chào", "text": van},
                                                                          {"so": 2, "ten": "Ngày 2 · Số đếm", "text": van},
                                                                          {"so": 3, "ten": "Ngày 3 · Màu", "text": van}]})
    monkeypatch.setenv("AIIROB_WEBHOOK_SECRET", KHOA)
    goi = _mang(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        id_ = _con(c, tok, ma="GP-T")
        u = f"/api/m/con/{id_}/hoc"
        # chưa liên kết: xong ngày 1 không gửi gì
        assert c.post(f"{u}/hoi", json={"noiDung": "Chào Rob"}, headers=_h(tok)).status_code == 200
        r = c.post(f"{u}/tra-loi", json={"nodeId": "ngay-1", "xongNgay": True}, headers=_h(tok)).json()
        assert r["xongBuoi"] is True and goi == []
        # liên kết rồi: xong ngày 2 ⇒ đúng MỘT webhook, maBai theo khoá + ngày
        assert c.post(f"/api/m/con/{id_}/aiigrow", json={"ma": "fam01.con01"}, headers=_h(tok)).status_code == 200
        assert c.post(f"{u}/hoi", json={"noiDung": "Học số đếm"}, headers=_h(tok)).status_code == 200
        r = c.post(f"{u}/tra-loi", json={"nodeId": "ngay-2", "xongNgay": True}, headers=_h(tok)).json()
        assert r["xongBuoi"] is True and len(goi) == 1
        b = json.loads(goi[0]["content"])
        assert b["giaDinh"] == "fam01" and b["con"] == "con01" and b["maBai"] == "GP-T:ngay-2" and b["diemSo"] == 100
        assert "Số đếm" in b["tenBai"]
        # mạng hỏng: lượt học vẫn trả kết quả bình thường
        goi_loi = _mang(monkeypatch, nem=httpx.ConnectError("mất mạng"))
        assert c.post(f"{u}/hoi", json={"noiDung": "Học màu"}, headers=_h(tok)).status_code == 200
        r = c.post(f"{u}/tra-loi", json={"nodeId": "ngay-3", "xongNgay": True}, headers=_h(tok))
        assert r.status_code == 200 and r.json()["xongBuoi"] is True and len(goi_loi) == 2     # 1 lần + 1 lần thử lại
    assert goi and not any(g["trong_loop"] for g in goi + goi_loi)    # api_m chạy _hoc_tra_loi trong to_thread


# ---------------------------------------------------------------- thử lại + timeout

def _lk(monkeypatch):
    hv = kho.tao_hv("Na")["id"]
    aw.dat_lien_ket(hv, "fam01.con01")
    monkeypatch.setenv("AIIROB_WEBHOOK_SECRET", KHOA)
    return hv


def test_thu_lai_mot_lan_khi_5xx(ung_dung, monkeypatch):
    hv = _lk(monkeypatch)
    goi = _mang(monkeypatch, tra=[503, 200])
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is True and len(goi) == 2
    assert goi[0]["content"] == goi[1]["content"] and goi[0]["headers"] == goi[1]["headers"]   # cùng byte, cùng chữ ký
    goi = _mang(monkeypatch, tra=[502, 500, 200])
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is False and len(goi) == 2               # chỉ thử lại MỘT lần
    goi = _mang(monkeypatch, tra=[404, 200])
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is False and len(goi) == 1               # 4xx không thử lại
    goi = _mang(monkeypatch, nem=RuntimeError("lạ"))
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is False and len(goi) == 1


def test_timeout_env_kep_va_ngan_sach_thu_lai(ung_dung, monkeypatch):
    hv = _lk(monkeypatch)
    for gt, mong in (("0.1", 0.5), ("99", 10.0), ("khong-so", 2.0), ("3", 3.0)):
        monkeypatch.setenv("AIIGROW_WEBHOOK_TIMEOUT", gt)
        assert aw._timeout() == mong
    monkeypatch.setenv("AIIGROW_WEBHOOK_TIMEOUT", "2")
    goi = _mang(monkeypatch, tra=[503, 200])
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is True
    t1, t2 = goi[0]["timeout"], goi[1]["timeout"]
    assert t1.read == 2 and t1.connect == 1 and t2.read <= 2 and t2.connect <= 1
    # lượt đầu đã ăn gần hết ngân sách (timeout + 1 s) ⇒ không thử lại
    dong_ho = iter([0.0, 0.0, 2.8, 2.8, 2.8])
    monkeypatch.setattr(aw.time, "monotonic", lambda: next(dong_ho, 2.8))
    goi = _mang(monkeypatch, tra=[503, 200])
    assert aw.gui_bai_dat(hv, "EN-T:buoi-1", "x", 90) is False and len(goi) == 1


# ---------------------------------------------------------------- đường MCP: cùng maBai với app, không chặn loop

def test_mcp_review_dung_maBai_buoi_nhu_app(ung_dung, monkeypatch):
    from test_chatgpt import chay, hv_cua, khach, lay_token, ma_cua, tool

    async def f():
        ma = ma_cua("An")
        hv = hv_cua(ma)
        aw.dat_lien_ket(hv, "fam01.con01")
        monkeypatch.setenv("AIIROB_WEBHOOK_SECRET", KHOA)
        goi = _mang(monkeypatch)
        tham = {"lesson": "EN-T", "comment": "Tốt.",
                "criteria": [{"code": "dung_mau", "score": 90, "evidence": "A table for two, please."},
                             {"code": "tu_luc", "score": 80, "evidence": "tự nói"},
                             {"code": "tham_gia", "score": 80, "evidence": "trả lời mọi câu"}]}
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            await tool(c, tok, "start_lesson", {"lesson": "EN-T"})
            r = await tool(c, tok, "submit_session_review", tham)              # chưa lưu lượt nào ⇒ không báo
            assert _sc(r)["dat"] is True and goi == []
            s = await tool(c, tok, "save_progress", {"lesson": "EN-T", "idempotency_key": "khoa-aig1",
                                                     "attempts": [{"node_id": "n01", "learner_said": "A table for two, please"}]})
            assert not s.get("isError")
            r = await tool(c, tok, "submit_session_review", {**tham, "comment": "Tốt lắm."})
            assert _sc(r)["dat"] is True and len(goi) == 1
            b = json.loads(goi[0]["content"])
            assert b["maBai"] == "EN-T:buoi-1" and b["diemSo"] == _sc(r)["tong"]     # KHÔNG theo ngày lịch
            assert goi[0]["trong_loop"] is False                                      # tool sync chạy trong thread
    chay(f())


def _sc(r):
    return r.get("structuredContent") or {}


def test_finish_day_kho_loi_khi_lay_ten_khong_hong_tool(ung_dung, monkeypatch):
    from test_chatgpt import chay, hv_cua, khach, lay_token, ma_cua, tool
    from test_goi_prompt import MAU
    goi_prompt.luu("DE-TEST", "German A1 (thử)", goi_prompt.tach(MAU), tu_khoa=["German"])

    async def f():
        ma = ma_cua("An")
        aw.dat_lien_ket(hv_cua(ma), "fam01.con01")
        monkeypatch.setenv("AIIROB_WEBHOOK_SECRET", KHOA)
        goi = _mang(monkeypatch)
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            assert not (await tool(c, tok, "start_lesson", {"lesson": "DE-TEST"})).get("isError")

            def hong(*_a, **_k):
                raise OSError("kho lỗi")
            monkeypatch.setattr(goi_prompt, "doc_ngay", hong)
            r = await tool(c, tok, "finish_day", {"lesson": "DE-TEST", "day": 1, "passed": True,
                                                  "decision": "DAY DECISION: PASSED (Day 1)",
                                                  "card": "DAY DECISION: PASSED (Day 1)\nSätze: Hallo!"})
            assert not r.get("isError") and _sc(r)["ngay_dang_hoc"] == 2 and goi == []
    chay(f())
