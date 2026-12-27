"""#251 Rob nhận xét buổi học cho Ba Mẹ (noi_chuyen.chi_tiet_buoi, GET /api/m/con/:id/buoi-noi[/<mã>]). KHÔNG gọi mạng (giả lập `_goi_l1`).

Bắt buộc: nhận xét trích đúng ít nhất 1 câu con thật sự nói trong buổi (L1 không trích đúng ⇒ bỏ, dùng nhận xét dựng sẵn cũng trích câu thật);
không lưu tệp âm thanh nào; L1 chỉ được gọi một lần cho một buổi (có rồi thì trả bản đã lưu); tên thật của con không gửi cho L1;
«Ba Mẹ ở nhà thử nhé» lấy từ giáo trình; có dòng «không ghi âm»."""
import json

import kho
import hoi_thoai as H
import noi_chuyen as NC
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)
from test_noi_chuyen import _App, _env, _l1, aiigrow  # noqa: F401  (fixture)


def _nx_l1(monkeypatch, *tra):
    """Giả lập L1: lượt nói (schema mặc định) trả lời «hỏi Rob»; nhận xét (schema nhan_xet) trả lần lượt `tra`."""
    goi, ds = [], list(tra)
    hoi = json.dumps({"loai": "hop_le", "dung_ngon_ngu": False, "sua": "", "gop_y": "", "noi": "«Mẹ» là «mom» đó.", "nghia": "", "bang": ""},
                     ensure_ascii=False)

    def f(he, tin, schema=None, ten_schema="luot", han=None, nghi=None, nhiet=None, im=None):
        if ten_schema != "nhan_xet":
            return hoi
        goi.append((he, json.loads(tin)))
        x = ds.pop(0) if len(ds) > 1 else ds[0]
        if isinstance(x, Exception):
            raise x
        return x
    monkeypatch.setattr(H, "_goi_l1", f)
    return goi


def _nx(chu, trich):
    return json.dumps({"nhan_xet": chu, "trich": trich}, ensure_ascii=False)


def _buoi_1(a):
    assert a.noi("Hello Rob").json()["ket"] == "dung"
    assert a.noi("mẹ tiếng anh nói sao vậy").json()["ket"] == "hoi_rob"
    assert a.noi("this is my").json()["ket"] == "gan_dung"                          # nói lại 1 lần
    assert a.noi("this is my mom and she is very kind").json()["ket"] == "dung"
    assert a.noi("This is my father.").json()["ket"] == "dung"
    assert a.noi("I love my family.").json()["xongBuoi"]


def _get(a, duoi=""):
    return a.c.get(f"/api/m/con/{a.id}/buoi-noi{duoi}", headers=_h(a.tok))


def test_nhan_xet_l1_trich_cau_con_noi_mot_lan_khong_ten_that(ung_dung, monkeypatch, aiigrow):
    goi = _nx_l1(monkeypatch, _nx("{ten} mạnh dạn tự nói thêm «this is my mom and she is very kind». Con còn hay quên chữ «mom».",
                                  "this is my mom and she is very kind"))
    with _tc(ung_dung) as c:
        a = _App(c)
        assert _get(a).json() == {"khoa": "Tiếng Anh cho bé", "buoi": []}
        _buoi_1(a)
        ds = _get(a).json()["buoi"]
        assert len(ds) == 1 and (ds[0]["buoi"], ds[0]["soXong"], ds[0]["soMuc"], ds[0]["diem"]) == (1, 4, 4, 40)
        r = _get(a, f"/{ds[0]['ma']}")
        assert r.status_code == 200, r.text
        x = r.json()
        assert x["nhanXet"]["ai"] and " câu. Nguyễn Thị Na mạnh dạn" in x["nhanXet"]["chu"] and "{ten}" not in x["nhanXet"]["chu"]
        assert x["baMeThu"] == "Hỏi con «Who is this?»" and "không ghi âm" in x["khongGhiAm"]
        cc = {m["id"]: m for m in x["cauCon"]}
        assert cc["b1-2"]["noi"] == "this is my mom and she is very kind" and cc["b1-2"]["noiLai"] == 1 and cc["b1-2"]["goiY"]
        assert cc["b1-1"]["noiLai"] == 0 and not cc["b1-1"]["goiY"] and all(m["xong"] for m in x["cauCon"])
        assert _get(a, f"/{ds[0]['ma']}").json()["nhanXet"] == x["nhanXet"]       # lần hai: bản đã lưu, không gọi L1 nữa
        tk = kho.doc_td(a.id, "EN-BE")["noi_chuyen_xong"][-1]
        assert "nxBaMe" not in tk and NC._doc_nx_tep(a.id, tk["id"])["chu"].startswith("{ten}")   # lưu RIÊNG tệp, không ghi tệp tiến độ
    assert len(goi) == 1
    he, tin = goi[0]
    gui = json.dumps(tin, ensure_ascii=False) + he
    assert "Nguyễn" not in gui and "this is my mom and she is very kind" in gui and "AN TOÀN" not in he
    assert [b["be_noi"] for b in tin["ban_chu"]][0] == "Hello Rob"


def test_l1_khong_trich_dung_thi_dung_nhan_xet_dung_san(ung_dung, monkeypatch, aiigrow):
    goi = _nx_l1(monkeypatch, _nx("Con học rất ngoan và chăm chỉ.", "con rất ngoan"))         # không trích câu nào con nói
    with _tc(ung_dung) as c:
        a = _App(c)
        _buoi_1(a)
        ma = _get(a).json()["buoi"][0]["ma"]
        for _ in range(NC.NX_THU + 2):
            x = _get(a, f"/{ma}").json()
            assert not x["nhanXet"]["ai"]
            assert "«This is my mom and she is very kind»" in x["nhanXet"]["chu"] and " câu. Nguyễn Thị Na " in x["nhanXet"]["chu"]
    assert len(goi) == NC.NX_THU                                                  # hỏng thì thử lại có trần


def test_l1_tat_khong_goi_l1_van_co_nhan_xet_trich_cau_that(ung_dung, monkeypatch, aiigrow):
    goi = _nx_l1(monkeypatch, _nx("x", "x"))
    with _tc(ung_dung) as c:
        a = _App(c)
        for cau in ("Hi Rob!", "This is my mother.", "this is my dad", "I love my family."):
            assert a.noi(cau).json()["ket"] == "dung"
        monkeypatch.delenv("HOI_THOAI_BAT")
        x = _get(a, f"/{_get(a).json()['buoi'][0]['ma']}").json()
    assert not goi and not x["nhanXet"]["ai"] and "«" in x["nhanXet"]["chu"] and "đúng ngay lần đầu" in x["nhanXet"]["chu"]
    assert any(m["noi"] and m["noi"].lower().rstrip(".!") in x["nhanXet"]["chu"].lower() for m in x["cauCon"])


def test_khong_luu_tep_am_thanh(ung_dung, monkeypatch, aiigrow):
    _nx_l1(monkeypatch, _nx("{ten} nói được «I love my family».", "I love my family"))
    with _tc(ung_dung) as c:
        a = _App(c)
        _buoi_1(a)
        _get(a, f"/{_get(a).json()['buoi'][0]['ma']}")
    am = [p for p in kho.DU_LIEU.rglob("*") if p.suffix.lower() in (".m4a", ".wav", ".mp3", ".webm", ".aac", ".ogg", ".caf")]
    assert am == []


def test_ma_la_va_con_nha_khac_404(ung_dung, monkeypatch, aiigrow):
    _nx_l1(monkeypatch, _nx("x", "x"))
    with _tc(ung_dung) as c:
        a = _App(c)
        _buoi_1(a)
        ma = _get(a).json()["buoi"][0]["ma"]
        assert _get(a, "/khongco123").status_code == 404
        tok2 = _dk(c, dn="khac@gmail.com")["token"]
        assert c.get(f"/api/m/con/{a.id}/buoi-noi/{ma}", headers=_h(tok2)).status_code == 404
        assert c.get(f"/api/m/con/{a.id}/buoi-noi", headers=_h(tok2)).status_code == 404


def test_co_trich_chi_nhan_doan_con_that_noi():
    loi = ["This is my mom and she is very kind", "Hi"]
    assert NC._co_trich("Na nói «my mom and she».", "", loi)
    assert not NC._co_trich("Na nói «my dad».", "my dad", loi)
    assert not NC._co_trich("Na nói «mom».", "mom", loi)                            # một chữ lẻ không tính
    assert NC._co_trich("Na chào «Hi» rất to.", "Hi", loi)                           # nguyên câu một chữ thì tính
    assert not NC._co_trich("Na giỏi lắm.", "this is my mom", loi)                   # trích nhưng không có trong nhận xét


def test_het_luot_hoi_thoai_khong_tinh_lan_thu_va_ba_me_thu_dien_ten(ung_dung, monkeypatch, aiigrow):
    goi = _nx_l1(monkeypatch, _nx("{ten} nói «I love my family» rõ lắm.", "I love my family"))
    with _tc(ung_dung) as c:
        a = _App(c)
        _buoi_1(a)
        d = kho.doc_td(a.id, "EN-BE")
        d["noi_chuyen_xong"][-1]["baMeThu"] = "Hỏi {ten} «Who is this?»"
        kho._ghi_json(kho._p_td(a.id, "EN-BE"), d)
        ma = _get(a).json()["buoi"][0]["ma"]
        monkeypatch.setenv("HOI_THOAI_NGAY", "0")                                      # gia đình hết lượt hội thoại hôm nay
        for _ in range(NC.NX_THU + 1):
            x = _get(a, f"/{ma}").json()
            assert not x["nhanXet"]["ai"] and x["baMeThu"] == "Hỏi Nguyễn Thị Na «Who is this?»"
        assert not goi and int(NC._doc_nx_tep(a.id, ma).get("thu") or 0) == 0
        monkeypatch.delenv("HOI_THOAI_NGAY")                                           # hôm sau: vẫn viết được
        assert _get(a, f"/{ma}").json()["nhanXet"]["ai"] and len(goi) == 1


def test_loi_la_van_mo_duoc_trang(ung_dung, monkeypatch, aiigrow):
    _nx_l1(monkeypatch, RuntimeError("lạ"))
    with _tc(ung_dung) as c:
        a = _App(c)
        _buoi_1(a)
        r = _get(a, f"/{_get(a).json()['buoi'][0]['ma']}")
    assert r.status_code == 200 and not r.json()["nhanXet"]["ai"]


def test_buoi_dai_van_giu_cau_dau_buoi(ung_dung, monkeypatch, aiigrow):
    _nx_l1(monkeypatch, _nx("x", "x"))
    monkeypatch.setattr(NC, "TOI_DA_TIN", 6)                                            # bản chữ cắt ngắn: mục đầu buổi rơi khỏi `tin`
    with _tc(ung_dung) as c:
        a = _App(c)
        _buoi_1(a)
        monkeypatch.delenv("HOI_THOAI_BAT")
        x = _get(a, f"/{_get(a).json()['buoi'][0]['ma']}").json()
    cc = {m["id"]: m for m in x["cauCon"]}
    assert cc["b1-1"]["noi"] == "Hello Rob" and cc["b1-2"]["noiLai"] == 1 and cc["b1-2"]["goiY"]


def test_co_trich_tieng_nhat_khong_dau_cach():
    loi = ["これはわたしのははです"]
    assert NC._co_trich("{ten}は「わたしのはは」と言えました。«わたしのはは»", "わたしのはは", loi)
    assert not NC._co_trich("«はは»", "はは", loi)                                    # quá ngắn


def test_noi_lai_khong_doi_theo_luot_hoi_rob(ung_dung, monkeypatch, aiigrow):
    _nx_l1(monkeypatch, _nx("x", "x"))
    with _tc(ung_dung) as c:
        a = _App(c)
        assert a.noi("Hello Rob").json()["ket"] == "dung"
        assert a.noi("this is my mom and she is very kind").json()["ket"] == "dung"
        r = a.noi("this is my dog").json()["ket"]                                     # gần câu «This is my dad.» nhưng lệch
        assert a.noi("mẹ tiếng anh nói sao vậy").json()["ket"] == "hoi_rob"          # câu hỏi: không tính nói lại
        a.noi("This is my dad.")
        a.noi("I love my family.")
        monkeypatch.delenv("HOI_THOAI_BAT")
        x = _get(a, f"/{_get(a).json()['buoi'][0]['ma']}").json()
    assert r in ("gan_dung", "hoi_rob") and {m["id"]: m["noiLai"] for m in x["cauCon"]}["b1-3"] == 1


def test_buoi_mo_truoc_ban_nay_dung_bo_dem_tu_ban_chu(ung_dung, monkeypatch, aiigrow):
    _nx_l1(monkeypatch, _nx("x", "x"))
    with _tc(ung_dung) as c:
        a = _App(c)
        assert a.noi("Hello Rob").json()["ket"] == "dung"
        assert a.noi("this is my").json()["ket"] == "gan_dung"
        d = kho.doc_td(a.id, "EN-BE")
        d["noi_chuyen"].pop("theo_muc")                                               # như buổi mở trước khi triển khai
        kho._ghi_json(kho._p_td(a.id, "EN-BE"), d)
        for cau in ("This is my mom.", "This is my dad.", "I love my family."):
            a.noi(cau)
        monkeypatch.delenv("HOI_THOAI_BAT")
        x = _get(a, f"/{_get(a).json()['buoi'][0]['ma']}").json()
    cc = {m["id"]: m for m in x["cauCon"]}
    assert cc["b1-1"]["noi"] == "Hello Rob" and cc["b1-2"]["noiLai"] == 1 and cc["b1-2"]["noi"] == "This is my mom."


def test_trich_phai_trong_ngoac_va_khong_tinh_cau_hoi_rob():
    assert not NC._co_trich("Na học tiếng anh rất chăm.", "tiếng anh", ["mẹ tiếng anh nói sao vậy"])   # không đặt trong «…»
    assert not NC._co_trich("Na hỏi «tiếng anh».", "tiếng anh", [])                                      # câu hỏi Rob không có trong ds


def test_cau_hoi_rob_khong_thanh_cau_con_noi_va_het_han_khong_goi_l1(ung_dung, monkeypatch, aiigrow):
    import api_m
    goi = _nx_l1(monkeypatch, _nx("{ten} nói «I love my family».", "I love my family"))
    with _tc(ung_dung) as c:
        a = _App(c)
        assert a.noi("Hello Rob").json()["ket"] == "dung"
        assert a.noi("mẹ tiếng anh nói sao vậy").json()["ket"] == "hoi_rob"
        for cau in ("This is my mom.", "This is my dad.", "I love my family."):
            a.noi(cau)
        monkeypatch.setattr(api_m, "_het_han", lambda id_: True)
        x = _get(a, f"/{_get(a).json()['buoi'][0]['ma']}").json()
        assert not goi and not x["nhanXet"]["ai"] and "4/4" in x["nhanXet"]["chu"]
        assert {m["id"]: m for m in x["cauCon"]}["b1-2"]["noi"] == "This is my mom."
        tin = [t for t in kho.doc_td(a.id, "EN-BE")["noi_chuyen"]["tin"] if t.get("ket") == "hoi_rob"]
        a2 = NC.cau_con({"muc": [{"id": "b", "muc_tieu": "This is my dad."}], "tin": [{**tin[0], "muc": "b"}], "xong": []})
    assert a2[0]["noi"] == ""                                                         # chỉ có câu hỏi Rob ⇒ không có «câu con nói»
