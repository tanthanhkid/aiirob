"""`who_am_i` trả `goi_y` + `loi_mo` (#123): người dùng chỉ chào thì AiiRob đề xuất ngay việc cụ thể.

Đi đúng đường ChatGPT đi (OAuth → JSON-RPC). Fixture `ung_dung` của test_chatgpt: EN-T (2 nút, bản 2),
EN-KS (1 nút), EN-NHAP (nháp)."""
import copy
import json
import pathlib

import kho
import mcp_hoc
import mcp_soan
from test_chatgpt import chay, hv_cua, khach, lay_token, ma_cua, MK, tool, ung_dung  # noqa: F401  (fixture)
from test_soan_mcp import KICH_BAN, rpc, token_gv
from test_soan_mcp import tool as tool_soan


def _luot(nut, nhan, ban=2):
    return {"luc": "2026-10-01 09:00:00", "nut": nut, "nguoi": "x", "nhan": nhan, "ban": ban, "cach": "chatgpt", "giong": 1.0}


async def _who(c, hv):
    tok = (await lay_token(c, kho.doc_hv(hv)["ma"]))[0]["access_token"]
    r = await tool(c, tok, "who_am_i")
    assert not r.get("isError"), r
    return r["structuredContent"]


def _hv(ten):
    return hv_cua(ma_cua(ten))


def _den_han(hv, ma):
    td = kho.doc_td(hv, ma)
    for x in td["on_tap"]:
        x["den_ngay"] = "2020-01-01"
    kho._ghi_json(kho._p_td(hv, ma), td)
    return len(kho.den_han_on(hv, ma))


def _khoa_be():
    sp = kho.doc_sp("EN-KS")
    kho.ghi_sp({"ma": "EN-BE", "ten": "Tiếng Anh cho bé", "doi_tuong": "Bé 6 tuổi",
                "xung_ho": {"bot": "cô", "hoc_vien": "con"}, "giaotrinh": copy.deepcopy(sp["giaotrinh"])})
    kho.xuat_ban("EN-BE")


def test_hoc_vien_chua_hoc_bat_dau_khoa_dau(ung_dung):
    hv = _hv("Lan Anh")

    async def f():
        async with khach(ung_dung) as c:
            sc = await _who(c, hv)
            assert sc["vai"] == "hoc_vien" and sc["ten"] == "Lan Anh" and "quyen" not in sc
            gy = sc["goi_y"]
            assert [g["viec"] for g in gy] == ["bat_dau", "bat_dau"]
            assert {g["lesson"] for g in gy} == {"EN-T", "EN-KS"}                  # bài nháp không có
            assert gy[0]["nhan"].startswith("Bắt đầu ")
            assert sc["loi_mo"].startswith("Chào Lan Anh! Bạn bắt đầu học") and sc["loi_mo"].endswith("nhé?")
    chay(f())


def test_hoc_vien_dang_hoc_do_phan_n_tren_m(ung_dung):
    hv = _hv("Minh")
    kho.ghi_loat(hv, "EN-T", 2, [_luot("n01", "dung")], 1, False)

    async def f():
        async with khach(ung_dung) as c:
            sc = await _who(c, hv)
            assert sc["goi_y"][0] == {"viec": "hoc_tiep", "lesson": "EN-T", "nhan": "Học tiếp Bài thử — phần 2/2"}
            assert [g["viec"] for g in sc["goi_y"]] == ["hoc_tiep", "bat_dau", "xem_tien_do"]
            assert "học tiếp «Bài thử» (phần 2/2)" in sc["loi_mo"]
    chay(f())


def test_hoc_vien_co_cau_den_han_on(ung_dung):
    hv = _hv("Hà")
    kho.ghi_loat(hv, "EN-T", 2, [_luot("n01", "dung"), _luot("n02", "dung")], 2, True)
    n = _den_han(hv, "EN-T")
    assert n >= 1

    async def f():
        async with khach(ung_dung) as c:
            sc = await _who(c, hv)
            assert sc["goi_y"][0]["viec"] == "on_tap" and sc["goi_y"][0]["lesson"] == "EN-T"
            assert f"Ôn {n} câu đến hạn" in sc["goi_y"][0]["nhan"]
            assert [g["viec"] for g in sc["goi_y"]] == ["on_tap", "bat_dau", "xem_tien_do"]
    chay(f())


def test_hoc_tiep_uu_tien_hon_on_tap(ung_dung):
    hv = _hv("Bận")
    kho.ghi_loat(hv, "EN-T", 2, [_luot("n01", "dung")], 1, False)
    assert _den_han(hv, "EN-T") >= 1

    async def f():
        async with khach(ung_dung) as c:
            sc = await _who(c, hv)
            assert [g["viec"] for g in sc["goi_y"]][:2] == ["hoc_tiep", "on_tap"]
    chay(f())


def test_hoc_vien_xong_het_thi_hoc_lai(ung_dung):
    hv = _hv("Giỏi")
    kho.ghi_loat(hv, "EN-T", 2, [_luot("n01", "dung")], 2, True)
    ban = kho.doc_sp("EN-KS")["ban"]
    kho.ghi_loat(hv, "EN-KS", ban, [_luot("n01", "dung", ban=ban)], 1, True)

    async def f():
        async with khach(ung_dung) as c:
            sc = await _who(c, hv)
            assert [g["viec"] for g in sc["goi_y"]] == ["hoc_lai", "xem_tien_do"]
    chay(f())


def test_be_chi_mot_goi_y_xung_co_con(ung_dung):
    _khoa_be()
    hv = _hv("Bé Na")
    kho.ghi_loat(hv, "EN-BE", kho.doc_sp("EN-BE")["ban"], [_luot("n01", "dung", ban=1)], 0, False)
    assert _den_han(hv, "EN-BE") >= 0

    async def f():
        async with khach(ung_dung) as c:
            sc = await _who(c, hv)
            assert len(sc["goi_y"]) == 1 and sc["goi_y"][0]["lesson"] == "EN-BE"
            assert sc["goi_y"][0]["viec"] in ("hoc_tiep", "on_tap")
            assert sc["loi_mo"].startswith("Chào Bé Na! Cô với con") and sc["loi_mo"].endswith("nhé?")
            assert "start_lesson" in sc["tiep_theo"] and "không bắt bé chọn" in sc["tiep_theo"]
            assert "list_lessons" in sc["tiep_theo"] and "ĐỦ tên" in sc["tiep_theo"]      # chọn khoá: đọc đủ tên, không bịa
    chay(f())


def test_be_moi_van_chi_mot_goi_y(ung_dung):
    _khoa_be()
    hv = _hv("Bé Mới")
    kho.ghi_quyen(hv, [{"ma": "EN-BE", "trang_thai": "hoat_dong"}])

    async def f():
        async with khach(ung_dung) as c:
            sc = await _who(c, hv)
            assert len(sc["goi_y"]) == 1 and sc["goi_y"][0]["viec"] == "bat_dau"
            assert sc["goi_y"][0]["lesson"] == "EN-BE"
            assert "Cô với con bắt đầu học" in sc["loi_mo"]
    chay(f())


def test_hoc_vien_quyen_rong_khong_co_goi_y(ung_dung):
    kho.ghi_cau_hinh({**kho.doc_cau_hinh(), "siet_quyen": True})
    hv = _hv("Không Quyền")

    async def f():
        async with khach(ung_dung) as c:
            sc = await _who(c, hv)
            assert sc["vai"] == "hoc_vien" and sc["goi_y"] == []
            assert "chưa thấy bài nào" in sc["loi_mo"] and "đừng gọi start_lesson" in sc["tiep_theo"]
    chay(f())


def test_giao_vien_nhap_tham_dinh_xuat_ban(ung_dung):
    gv = kho.tao_gv("Cô Lan", ["soan", "xuat_ban"])

    async def f():
        async with khach(ung_dung) as c:
            t = (await token_gv(c, gv["ma"]))["access_token"]
            sc = (await tool_soan(c, t, "who_am_i"))["structuredContent"]
            assert sc["vai"] == "giao_vien" and sc["quyen"] == ["soan", "xuat_ban"]
            assert [(g["viec"], g["lesson"]) for g in sc["goi_y"]] == [("soan_khoa", None)]    # chưa có khoá của cô
            assert sc["loi_mo"] == "Chào Cô Lan! Mình soạn một khoá mới nhé?"
            k = await tool_soan(c, t, "create_course", title="Khoá thử", master_prompt="Dạy ngân sách.",
                                field="tai_chinh", source_material="Quy tắc 50/30/20.", nodes=3)
            ma = k["structuredContent"]["ma"]
            sc = (await tool_soan(c, t, "who_am_i"))["structuredContent"]
            assert sc["goi_y"][0] == {"viec": "soan_khoa", "lesson": ma, "nhan": "Soạn kịch bản cho khoá «Khoá thử»"}
            r = await tool_soan(c, t, "save_course", course=ma, script=KICH_BAN)
            assert not r["isError"], r["chu"]
            sc = (await tool_soan(c, t, "who_am_i"))["structuredContent"]
            assert [g["viec"] for g in sc["goi_y"]] == ["tham_dinh", "hoc_thu", "soan_khoa"]
            assert sc["goi_y"][0]["lesson"] == ma and "thẩm định khoá «Khoá thử»" in sc["loi_mo"]
            import tham_dinh
            sp = kho.doc_sp(ma)
            tham_dinh.ghi_bao_cao(sp, {"phien_ban": tham_dinh.phien_ban(sp), "ket_luan": "dat", "tieu_chi": []},
                                  {"loai": "giao_vien"})
            kho.ghi_sp(sp)
            sc = (await tool_soan(c, t, "who_am_i"))["structuredContent"]
            assert sc["goi_y"][0]["viec"] == "xuat_ban" and sc["goi_y"][0]["lesson"] == ma
    chay(f())


def test_giao_vien_khong_quyen_chi_hoc_thu(ung_dung):
    gv = kho.tao_gv("Thầy Rỗng", [])

    async def f():
        async with khach(ung_dung) as c:
            t = (await token_gv(c, gv["ma"]))["access_token"]
            sc = (await tool_soan(c, t, "who_am_i"))["structuredContent"]
            assert sc["quyen"] == []
            assert [g["viec"] for g in sc["goi_y"]] == ["hoc_thu"]                  # không có việc soạn nào
    chay(f())


def test_output_schema_va_huong_dan(ung_dung):
    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("X")))[0]["access_token"]
            ds = {t["name"]: t for t in (await rpc(c, tok, "tools/list", duong="/mcp")).json()["result"]["tools"]}
            assert {"vai", "ten", "tiep_theo", "goi_y", "loi_mo"} <= set(ds["who_am_i"]["outputSchema"]["properties"])
            assert "list_lessons" in ds["who_am_i"]["description"] and "EVERY name" in ds["who_am_i"]["description"]
    chay(f())
    assert "mo_buoi" in mcp_hoc.HUONG_DAN
    for h in (mcp_hoc.HUONG_DAN, mcp_soan.HUONG_DAN):
        assert "who_am_i" in h and "loi_mo" in h and "«ừ»" in h and "«chào»" in h


def test_skill_va_plugin_co_loi_chao():
    g = pathlib.Path(__file__).parent / "chatgpt" / "plugin"
    for ten in ("hoc-theo-khoa", "soan-khoa"):
        sk = (g / "skills" / ten / "SKILL.md").read_text()
        assert "chào" in sk.split("---")[1] and "loi_mo" in sk and "who_am_i" in sk
    pj = json.loads((g / "plugin.json").read_text())
    gd = pj["extensions"]["com.openai"]["interface"]
    assert tuple(map(int, pj["version"].split("."))) >= (1, 3, 2)
    assert any("Chào" in x for x in gd["defaultPrompt"]) and "chào AiiRob" in gd["longDescription"]
