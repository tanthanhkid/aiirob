"""Khoá loại trừ dùng chung `luu_tru.khoa` (iap_apple, thu_tien, ai_danh_gia, ho_tro): token chủ + so-và-xoá khi nhả; lấy khoá nguyên tử
ở chế độ tệp (O_CREAT|O_EXCL). Codex #211/#212: request treo quá hạn khoá (30 s) rồi mới nhả từng gỡ khoá của request sau ⇒ request
thứ ba vào cùng lúc ghi đè; chế độ tệp đọc-rồi-ghi thì hai tiến trình cùng lấy được khoá."""
import json
import threading
import time

import pytest

import luu_tru
import thu_tien as tt
from test_chatgpt import ung_dung  # noqa: F401  (fixture: _TEP_DEM riêng cho mỗi test)


def _het_han_ngay(k):
    """Giả lập khoá đã quá hạn (request giữ nó treo > KHOA_HET_S)."""
    p = luu_tru._p_dem(k)
    v = json.loads(p.read_text())
    v["het"] = time.time() - 1
    p.write_text(json.dumps(v))


def test_nha_khoa_chi_khi_con_dung_token(ung_dung):
    a = luu_tru.lay_khoa("khoa:x")
    assert a and luu_tru.lay_khoa("khoa:x") is None
    assert luu_tru.nha_khoa("khoa:x", "token-la") is False and luu_tru.lay_khoa("khoa:x") is None
    assert luu_tru.nha_khoa("khoa:x", a) is True
    assert luu_tru.lay_khoa("khoa:x")


def test_request_treo_qua_han_khong_go_khoa_cua_request_sau(ung_dung):
    """A giữ khoá, treo quá hạn; B lấy khoá đã hết hạn; A nhả muộn KHÔNG được gỡ khoá của B (C vẫn phải chờ)."""
    gio_b = {}
    with luu_tru.khoa("y"):                                  # A
        _het_han_ngay("khoa:y")
        gio_b["tok"] = luu_tru.lay_khoa("khoa:y")             # B vào được vì khoá A đã hết hạn
        assert gio_b["tok"]
    assert luu_tru.lay_khoa("khoa:y") is None                 # A vừa nhả (muộn) — khoá của B còn nguyên, C không vào
    assert luu_tru.nha_khoa("khoa:y", gio_b["tok"]) is True


def test_nha_khoa_che_do_tep_khong_co_khe_giua_doc_va_xoa(ung_dung, monkeypatch):
    """A đọc thấy token của mình; đúng lúc đó khoá «hết hạn» và B lấy lại. Không có khe: B phải chờ A xoá xong rồi mới tạo khoá
    mới — nếu B chen được vào giữa thì A xoá mất khoá của B (C vào cùng lúc với B)."""
    a = luu_tru.lay_khoa("khoa:g")
    doc_that = luu_tru._doc_dem
    kq, xong_b = {}, threading.Event()

    def b():
        kq["b"] = luu_tru.lay_khoa("khoa:g")
        xong_b.set()

    def doc_cham(k):
        v = doc_that(k)
        if k == "khoa:g" and "chay" not in kq:
            kq["chay"] = 1
            _het_han_ngay("khoa:g")                             # khoá A vừa quá hạn ngay sau khi A đọc
            threading.Thread(target=b).start()
            kq["b_chen_vao"] = xong_b.wait(0.3)                 # B KHÔNG được xong trong khi A đang giữa đọc và xoá
        return v
    monkeypatch.setattr(luu_tru, "_doc_dem", doc_cham)
    assert luu_tru.nha_khoa("khoa:g", a) is True
    assert xong_b.wait(2) and kq["b_chen_vao"] is False
    monkeypatch.setattr(luu_tru, "_doc_dem", doc_that)
    assert kq["b"] and luu_tru.lay_khoa("khoa:g") is None      # khoá của B còn nguyên
    assert luu_tru.nha_khoa("khoa:g", kq["b"]) is True


def test_lay_khoa_che_do_tep_nguyen_tu(ung_dung):
    """20 luồng cùng lấy một khoá: đúng MỘT được (O_CREAT|O_EXCL), không như đọc-rồi-ghi."""
    cho = threading.Barrier(20)
    kq = []

    def lay():
        cho.wait()
        kq.append(luu_tru.lay_khoa("khoa:z"))
    ts = [threading.Thread(target=lay) for _ in range(20)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert sum(1 for x in kq if x) == 1, kq


def test_khoa_ban_thi_runtime_error_va_khong_gia_han_khoa_nguoi_khac(ung_dung, monkeypatch):
    monkeypatch.setattr(luu_tru, "KHOA_CHO_S", 0.2)
    tok = luu_tru.lay_khoa("khoa:w")
    with pytest.raises(RuntimeError, match="bận"):
        with luu_tru.khoa("w"):
            pass
    assert luu_tru.nha_khoa("khoa:w", tok) is True             # khoá của người giữ không bị lượt «bận» gỡ


def test_thu_tien_dung_chung_khoa_va_webhook_ban_thi_gui_lai_xu_ly_ngay(ung_dung, monkeypatch):
    """thu_tien._khoa là luu_tru.khoa (tiền tố tt_khoa:). Webhook gặp khoá bận: lỗi để SePay gửi lại, và lần gửi lại NGAY sau đó được xử
    lý (không bị coi là «request song song đang làm» rồi trả 200 «trung» — khoản tiền không bao giờ được áp; Codex #211)."""
    import datetime as dt
    import kho
    from test_chatgpt import ma_ph
    monkeypatch.setenv("SEPAY_WEBHOOK_KEY", "k")
    monkeypatch.setenv("SEPAY_SO_TK", "0123456789")
    monkeypatch.setenv("SEPAY_NGAN_HANG", "MBBank")
    monkeypatch.setattr(tt, "bay_gio", lambda: dt.datetime(2026, 11, 1, 9, 0, tzinfo=tt.VN))
    monkeypatch.setattr(tt, "KHOA_CHO_S", 0.2)
    chu = kho.doc_tk(ma_ph("Chị Lan"))["hv"]
    kho.them_ho_so(chu, "Na")
    tt.ghi_cau_hinh({"gia_thang": 100_000})
    tt.ghi_cau_hinh({"bat": True})
    don = tt.tao_don(chu, 1)
    g = tt.doc_gd({"id": 77, "gateway": "MBBank", "transactionDate": "2026-11-01 09:30:00", "accountNumber": "0123456789", "code": None,
                   "content": don["ma"], "transferType": "in", "transferAmount": 100_000, "accumulated": 0, "subAccount": None,
                   "referenceCode": "FT77", "description": ""})
    k = f"tt_khoa:don:{don['ma']}"
    tok = luu_tru.lay_khoa(k)
    with pytest.raises(RuntimeError):
        tt.nhan_gd(dict(g))
    assert luu_tru.nha_khoa(k, tok)
    assert tt.nhan_gd(dict(g))["ket_qua"] == "khop"           # cùng phút, không chờ 60 s
    assert tt.doc_don(don["ma"])["trang_thai"] == "da_tra"


def test_cho_khoa_khong_chan_event_loop(ung_dung, monkeypatch):
    """Master #213 điểm 4: luu_tru.khoa chờ bằng time.sleep (tới KHOA_CHO_S) — gọi thẳng trong handler async thì cả máy chủ đứng.
    Nay mọi đường có khoá chạy qua asyncio.to_thread: trong lúc một request chờ khoá ~1 s, coroutine khác vẫn chạy xong trước."""
    import asyncio
    from test_api_m import _dk, _h, _tc
    from test_chatgpt import chay, khach
    monkeypatch.setattr(luu_tru, "KHOA_CHO_S", 1.0)
    with _tc(ung_dung) as c:
        d = _dk(c)
    luu_tru.lay_khoa(f"khoa:ho_tro:{d['ph']['id']}")               # một lượt khác đang ghi hội thoại

    async def f():
        moc = {}
        async with khach(ung_dung) as c:
            async def goi_chat():
                r = await c.get("/api/m/ho-tro", headers=_h(d["token"]))
                moc["chat"] = time.monotonic()
                return r

            async def viec_khac():
                for _ in range(10):
                    await asyncio.sleep(0.03)
                moc["khac"] = time.monotonic()
            r, _ = await asyncio.gather(goi_chat(), viec_khac())
        return r, moc
    r, moc = chay(f())
    assert r.status_code == 503 and r.json()["error"] == "dang_ban"
    assert moc["khac"] < moc["chat"] - 0.3, moc                     # việc khác xong ~0.3 s, không phải đợi request chat (~1 s)


def test_tep_khoa_khong_bao_gio_rong_va_khong_de_tep_tam(ung_dung):
    """Codex P1 #214: tệp khoá được công bố khi ĐÃ đủ nội dung (tệp tạm + os.link), không còn khe «đã tạo, chưa ghi»."""
    tok = luu_tru.lay_khoa("khoa:du")
    v = json.loads(luu_tru._p_dem("khoa:du").read_text())
    assert v["v"] == tok and v["het"] > time.time()
    assert not list(luu_tru._TEP_DEM.glob(".*.tmp")), "không để lại tệp tạm"
    assert luu_tru.lay_khoa("khoa:du") is None and not list(luu_tru._TEP_DEM.glob(".*.tmp"))


def test_tep_khoa_rong_do_ban_cu_de_lai_cu_qua_han_thi_go_moi_thi_cho(ung_dung):
    """Tệp khoá rỗng (tiến trình chết giữa tạo và ghi — cách cũ) từng làm khoá kẹt vĩnh viễn. Cũ hơn KHOA_HET_S ⇒ gỡ và lấy được;
    còn mới ⇒ coi như đang có người giữ."""
    import os
    p = luu_tru._p_dem("khoa:ket")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("")
    assert luu_tru.lay_khoa("khoa:ket") is None                       # vừa tạo: có thể bên khác đang ghi
    cu = time.time() - luu_tru.KHOA_HET_S - 5
    os.utime(p, (cu, cu))
    tok = luu_tru.lay_khoa("khoa:ket")
    assert tok and json.loads(p.read_text())["v"] == tok
    assert luu_tru.nha_khoa("khoa:ket", tok) is True


def test_quet_het_han_go_ca_tep_khoa_hong_cu(ung_dung):
    import os
    p = luu_tru._p_dem("khoa:rac")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("{khong phai json")
    cu = time.time() - luu_tru.KHOA_HET_S - 5
    os.utime(p, (cu, cu))
    luu_tru._DON_LUC[0] = 0
    luu_tru._don_het_han()
    assert not p.exists()


def _chet_giua_chung(tmp_dem, buoc: str):
    """Chạy MỘT tiến trình thật, cho nó chết (os._exit, không dọn dẹp) đúng khe nguy hiểm:
    - "cu": cách cũ — tạo tệp khoá bằng O_CREAT|O_EXCL rồi chết trước khi ghi (tệp rỗng);
    - "moi": cách mới — đã ghi tệp tạm, chết trước os.link."""
    import os
    import subprocess
    import sys
    ma = {
        "cu": "import os,luu_tru; luu_tru._TEP_DEM.mkdir(parents=True, exist_ok=True); "
              "os.open(luu_tru._p_dem('khoa:chet'), os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o644); os._exit(9)",
        "moi": "import os,luu_tru; luu_tru.os.link = lambda *a: os._exit(9); luu_tru.lay_khoa('khoa:chet')",
    }[buoc]
    env = {**os.environ, "DULICH_DEM": str(tmp_dem)}
    env.pop("DULICH_KHO", None)
    r = subprocess.run([sys.executable, "-c", ma], env=env, cwd=os.path.dirname(os.path.abspath(luu_tru.__file__)), timeout=30)
    assert r.returncode == 9


def test_tien_trinh_that_chet_giua_chung_khong_lam_ket_khoa(ung_dung):
    """Tiến trình THẬT chết giữa chừng: (1) bản cũ để lại tệp rỗng ⇒ chặn tạm rồi được gỡ khi cũ; (2) bản mới chết trước link
    ⇒ khoá vẫn trống ngay, flock được nhả, chỉ còn tệp tạm và lượt quét dọn nó khi cũ."""
    import os
    dem = luu_tru._TEP_DEM
    _chet_giua_chung(dem, "cu")
    p = luu_tru._p_dem("khoa:chet")
    assert p.exists() and p.read_text() == ""
    assert luu_tru.lay_khoa("khoa:chet") is None
    cu = time.time() - luu_tru.KHOA_HET_S - 5
    os.utime(p, (cu, cu))
    tok = luu_tru.lay_khoa("khoa:chet")
    assert tok and luu_tru.nha_khoa("khoa:chet", tok) is True

    _chet_giua_chung(dem, "moi")
    assert not p.exists()
    tam = list(dem.glob(".*.tmp"))
    assert len(tam) == 1                                             # rác của tiến trình chết, không chặn ai
    tok = luu_tru.lay_khoa("khoa:chet")                              # flock của tiến trình chết đã nhả, khoá trống
    assert tok and luu_tru.nha_khoa("khoa:chet", tok) is True
    luu_tru._DON_LUC[0] = 0
    luu_tru._don_het_han()
    assert tam[0].exists()                                           # còn mới: để yên
    os.utime(tam[0], (cu, cu))
    luu_tru._DON_LUC[0] = 0
    luu_tru._don_het_han()
    assert not tam[0].exists()
