"""Trang tiến độ học viên (#121): tool `show_progress` + widget `ui://aiirob/tien-do-v2.html`.

Đi đúng đường ChatGPT đi (OAuth → JSON-RPC `/mcp`), dùng fixture `ung_dung` của test_chatgpt
(EN-T: 2 nút bản 2, EN-KS: 1 nút, EN-NHAP: nháp)."""
import json
import pathlib
import re

import pytest

import kho
import mcp_hoc
from test_chatgpt import chay, goi, khach, lay_token, ma_cua, tool, ung_dung  # noqa: F401  (fixture)

URI = "ui://aiirob/tien-do-v2.html"


def _luot(nut, nhan, luc, ban=2, **them):
    return {"luc": luc, "nut": nut, "nguoi": "x", "nhan": nhan, "ban": ban, "cach": "chatgpt", "giong": 1.0, **them}


def _hoc(hv, ma, luot, nut_i, xong=False, ban=2):
    kho.ghi_loat(hv, ma, ban, luot, nut_i, xong)


def test_tool_va_resource_dang_ky(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Bé An")))[0]["access_token"]
            ds = {t["name"]: t for t in (await goi(c, tok, "tools/list")).json()["result"]["tools"]}
            t = ds["show_progress"]
            assert t["title"] == "Xem tiến độ"
            assert t["annotations"]["readOnlyHint"] is True and t["annotations"]["destructiveHint"] is False
            assert t["inputSchema"].get("properties", {}) == {}                  # không tham số
            assert t["_meta"]["openai/outputTemplate"] == URI
            assert t["_meta"]["ui"]["resourceUri"] == URI
            assert t["_meta"]["securitySchemes"] == mcp_hoc.OAUTH
            assert t["_meta"]["openai/toolInvocation/invoking"] and t["_meta"]["openai/toolInvocation/invoked"]
            props = t["outputSchema"]["properties"]
            assert {"hoc_vien", "chu_cai", "xep_loai", "ngay_bat_dau", "tong_buoi", "khoa", "cau_thuoc",
                    "cau_hay_sai", "den_han_on", "lich_su", "rong"} <= set(props)

            uris = {r["uri"] for r in (await goi(c, tok, "resources/list")).json()["result"]["resources"]}
            assert URI in uris and mcp_hoc.WIDGET_URI in uris
            nd = (await goi(c, tok, "resources/read", {"uri": URI})).json()["result"]["contents"][0]
            assert nd["mimeType"] == "text/html;profile=mcp-app"
            html = nd["text"]
            assert "ui/initialize" in html and "toolOutput" in html and "tool-result" in html
            assert not re.search(r"(?:src|href)\s*=\s*[\"']https?:", html) and "fetch(" not in html
            assert nd["_meta"]["ui"]["csp"] == {"connectDomains": [], "resourceDomains": []}
    chay(f())


def test_instructions_nhac_goi_show_progress():
    assert "show_progress" in mcp_hoc.HUONG_DAN and "xem tiến độ" in mcp_hoc.HUONG_DAN


def test_phai_dang_nhap(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            r = await goi(c, "", "tools/call", {"name": "show_progress", "arguments": {}})
            assert r.status_code == 401                                          # chặn ngay ở cửa
    chay(f())
    kq = mcp_hoc.show_progress()                                                  # không có danh tính trong ngữ cảnh
    assert kq.is_error and "đăng nhập" in kq.content[0].text.lower()


def test_hoc_vien_moi_du_lieu_rong(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Khánh Linh")))[0]["access_token"]
            r = await tool(c, tok, "show_progress")
            assert not r.get("isError")
            sc = r["structuredContent"]
            assert sc["rong"] is True and sc["hoc_vien"] == "Khánh Linh" and sc["chu_cai"] == "K"
            assert sc["tong_buoi"] == 0 and sc["ngay_bat_dau"] == "" and sc["lich_su"] == []
            assert sc["cau_thuoc"] == sc["cau_hay_sai"] == sc["den_han_on"] == []
            assert {k["ma"] for k in sc["khoa"]} == {"EN-T", "EN-KS"}               # bài nháp không có
            assert all(k["phan_tram"] == 0 and not k["da_hoc"] and not k["xong"] for k in sc["khoa"])
            assert "chưa học" in r["content"][0]["text"]
    chay(f())


def test_nhieu_khoa_so_lieu_va_khong_lo_nguoi_khac(ung_dung):
    an = kho.hv_tu_ma(ma_cua("Bé An"))[0]
    binh = kho.hv_tu_ma(ma_cua("Bé Bình"))[0]
    # An: EN-T đang dở (đúng n01 sau một lần sai), EN-KS xong
    _hoc(an, "EN-T", [_luot("n01", "sai", "2026-10-01 09:00:00"), _luot("n01", "dung", "2026-10-01 09:01:00"),
                      _luot("n02", "sai", "2026-10-03 10:00:00"), _luot("n02", "sai", "2026-10-03 10:01:00")], 1)
    _hoc(an, "EN-KS", [_luot("n01", "dung", "2026-10-02 08:00:00", ban=1)], 1, xong=True, ban=1)
    kho.ghi_diem(an, "EN-KS", {"tong": 88, "dat": True})
    # đến hạn ôn n01 của EN-T
    td = kho.doc_td(an, "EN-T")
    for x in td["on_tap"]:
        if x["nut"] == "n01":
            x["den_ngay"] = "2020-01-01"
    kho._ghi_json(kho._p_td(an, "EN-T"), td)
    # Bình: dữ liệu RIÊNG, không được lọt vào trang của An
    _hoc(binh, "EN-T", [_luot("n01", "dung", "2026-09-20 07:00:00", ban=2)], 1)

    async def f():
        async with khach(ung_dung) as c:
            # `ma_cua` tạo học viên MỚI cùng tên, nên đăng nhập bằng mã của chính `an`
            tok = (await lay_token(c, kho.doc_hv(an)["ma"]))[0]["access_token"]
            r = await tool(c, tok, "show_progress", {})
            sc = r["structuredContent"]
            khoa = {k["ma"]: k for k in sc["khoa"]}
            assert khoa["EN-T"]["phan_tram"] == 50 and not khoa["EN-T"]["xong"] and khoa["EN-T"]["so_luot"] == 4
            assert khoa["EN-T"]["so_dung"] == 1 and khoa["EN-T"]["diem_gan_nhat"] is None
            assert khoa["EN-KS"]["xong"] and khoa["EN-KS"]["phan_tram"] == 100
            assert khoa["EN-KS"]["diem_gan_nhat"] == 88 and khoa["EN-KS"]["dat"] is True
            assert sc["rong"] is False and sc["ngay_bat_dau"] == "2026-10-01" and sc["tong_buoi"] == 3
            assert [b["ngay"] for b in sc["lich_su"]] == ["2026-10-03", "2026-10-02", "2026-10-01"]
            assert sc["lich_su"][0] == {"ngay": "2026-10-03", "khoa": "Bài thử", "so_cau": 2, "so_dung": 0, "on_tap": False}
            thuoc = {x["cau"] for x in sc["cau_thuoc"]}
            assert "A table for two, please." in thuoc and "Hello." in thuoc
            sai = sc["cau_hay_sai"]
            assert [x["cau"] for x in sai] == ["The menu, please."] and sai[0]["so_lan_sai"] == 2
            assert [x["cau"] for x in sc["den_han_on"]] == ["A table for two, please."]
            assert "Bé An" in r["content"][0]["text"] and "3 buổi" in r["content"][0]["text"]
            # không rò dữ liệu của Bình
            assert "Bình" not in json.dumps(sc, ensure_ascii=False)
            assert "2026-09-20" not in json.dumps(sc)
    chay(f())


def test_hoc_thu_cua_giao_vien_chay_duoc(ung_dung):
    gv = kho.tao_gv("Cô Lan")
    hv = "thu-" + gv["id"] if gv.get("id") else "thu-x"
    t = mcp_hoc.tien_do_cua(hv, gv)
    assert t.rong is True and {k.ma for k in t.khoa} >= {"EN-T", "EN-KS"}
    assert t.hoc_vien == "Cô Lan" and t.chu_cai == "C"
    assert mcp_hoc.tom_tat_tien_do(t)


def test_tom_tat_cho_giong_noi_ngan_gon():
    t = mcp_hoc.TienDo(hoc_vien="An", chu_cai="A", tong_buoi=2, khoa=[], cau_thuoc=[], cau_hay_sai=[],
                       den_han_on=[], lich_su=[], rong=True)
    assert "chưa thấy bài" in mcp_hoc.tom_tat_tien_do(t)


# ---------------------------------------------------------------- #127: tên phần, «Làm đúng», xưng hô

def _them_khoa_kt():
    from pathlib import Path
    sp = json.loads((Path(__file__).parent / "mau_kien_thuc" / "TC-CB.json").read_text())
    kho.ghi_sp(sp)
    kho.xuat_ban("TC-CB")


def _hoc_kt(hv):
    """Khoá kiến thức: n01 đã đạt, n02 đang luyện và đến hạn ôn."""
    d = kho.doc_td(hv, "TC-CB")
    d.update(ban=1, nut_i=1, sua_luc=kho.bay_gio(),
             nang_luc={"n01": "da_dat", "n02": "da_dat"},
             luot=[{"luc": "2026-10-03 09:00:00", "nut": "n01", "nhan": "dung"},
                   {"luc": "2026-10-03 09:01:00", "nut": "n02", "nhan": "dung"}],
             on_tap=[{"nut": "n02", "den_ngay": "2020-01-01"}])
    kho._ghi_json(kho._p_td(hv, "TC-CB"), d)


def test_khoa_kien_thuc_hien_ten_phan_khong_hien_ma_nut(ung_dung):
    _them_khoa_kt()
    hv = kho.hv_tu_ma(ma_cua("Cô Lan"))[0]
    _hoc_kt(hv)
    t = mcp_hoc.tien_do_cua(hv)
    gt = kho.doc_sp("TC-CB")["giaotrinh"]["nut"]
    ten = {n["id"]: n["ten"]["vi"] for n in gt}
    cau = {c.cau for c in t.cau_thuoc + t.den_han_on}
    assert ten["n01"] in cau and ten["n02"] in cau
    assert not cau & {"n01", "n02"}
    assert [c.cau for c in t.den_han_on] == [ten["n02"]]
    assert all(not re.fullmatch(r"n\d+", c) for c in cau)


def test_ten_cau_khong_bao_gio_tra_ma_nut():
    assert mcp_hoc._ten_cau({"id": "n07"}, True, "vi", 7) == "Phần 7"
    assert mcp_hoc._ten_cau({"id": "n07", "muc_tieu_hoc": "Hiểu lãi kép"}, True) == "Hiểu lãi kép"
    assert mcp_hoc._ten_cau({"id": "n07", "ten": {"vi": "Lãi kép", "en": "Compound"}}, True) == "Lãi kép"
    assert mcp_hoc._ten_cau({"id": "n01", "muc_tieu": "Hello.", "ten": "x"}) == "Hello."     # bài nói giữ câu mục tiêu
    assert mcp_hoc._ten_cau({"id": "n01"}) == "Phần học"


def test_widget_ghi_lam_dung_cho_khoa_kien_thuc_va_noi_dung_cho_luyen_noi():
    html = (pathlib.Path(__file__).parent / "widget" / "tien_do.html").read_text()
    assert 'k.kieu === "kien_thuc" ? "Làm đúng " : "Nói đúng "' in html
    assert "diem_gan_nhat" in html


def test_xung_ho_nguoi_lon_la_ban_tre_em_la_con(ung_dung):
    _them_khoa_kt()
    # người lớn: không dấu vết trẻ em
    lon = kho.hv_tu_ma(ma_cua("Cô Lan"))[0]
    _hoc_kt(lon)
    t = mcp_hoc.tien_do_cua(lon)
    assert t.xung_ho.model_dump() == {"goi": "bạn", "bot": "mình", "tre_em": False}
    chu = mcp_hoc.tom_tat_tien_do(t)
    assert "Con " not in chu and " con " not in chu
    assert "Bạn đã học" in chu
    # trẻ em: khoá trẻ em gần nhất
    sp = kho.doc_sp("EN-T")
    sp.update(doi_tuong="Trẻ em 6-8 tuổi", xung_ho={"bot": "cô", "hoc_vien": "con"})
    kho.ghi_sp(sp)
    kho.xuat_ban("EN-T")
    be = kho.hv_tu_ma(ma_cua("Bé An"))[0]
    _hoc(be, "EN-T", [_luot("n01", "dung", "2026-10-01 09:00:00")], 1)
    tb = mcp_hoc.tien_do_cua(be)
    assert tb.xung_ho.model_dump() == {"goi": "con", "bot": "cô", "tre_em": True}
    assert "Con đã học" in mcp_hoc.tom_tat_tien_do(tb)


def test_xung_ho_nam_trong_structured_output(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Cô Lan")))[0]["access_token"]
            r = await tool(c, tok, "show_progress")
            assert r["structuredContent"]["xung_ho"] == {"goi": "bạn", "bot": "mình", "tre_em": False}
            ds = {t["name"]: t for t in (await goi(c, tok, "tools/list")).json()["result"]["tools"]}
            assert "xung_ho" in ds["show_progress"]["outputSchema"]["properties"]
    chay(f())


def test_mau_widget_co_ca_nguoi_lon_va_khoa_kien_thuc():
    ds = json.loads((pathlib.Path(__file__).parent / "widget" / "mau_tien_do.json").read_text())
    ld = [m for m in ds if m.get("xung_ho", {}).get("tre_em") is False]
    assert ld and any(k["kieu"] == "kien_thuc" for k in ld[0]["khoa"])
    assert all("xung_ho" in m for m in ds)
    for m in ds:
        mcp_hoc.TienDo.model_validate(m)
