"""Khoá KIẾN THỨC (kịch bản bản 2): biểu thức, cổng kịch bản, chấm theo mã, thư viện phương
pháp, cổng kiểm trang, đạo diễn — và đi trọn luồng MCP như ChatGPT (get_step → render_page →
submit_checkpoint), kiểm tiến độ ghi vào đúng kho /admin đọc."""
import copy
import json
import pathlib

import pytest

import bieu_thuc
import cham_kt
import cong_kiem
import dao_dien
import kho
import kien_thuc
import phuong_phap

HERE = pathlib.Path(__file__).parent
TC = json.loads((HERE / "mau_kien_thuc" / "TC-CB.json").read_text())
YT = json.loads((HERE / "mau_kien_thuc" / "YT-01.json").read_text())


@pytest.fixture
def kho_tam(tmp_path, monkeypatch):
    for ten, p in [("DU_LIEU", tmp_path), ("SAN_PHAM", tmp_path / "san_pham"), ("TIEN_DO", tmp_path / "tien_do"),
                   ("BAN", tmp_path / "ban"), ("NHOM", tmp_path / "nhom")]:
        monkeypatch.setattr(kho, ten, p)
    monkeypatch.delenv("DULICH_KHO", raising=False)
    kho.seed_kien_thuc()
    return tmp_path


# ---------------------------------------------------------------- biểu thức: cùng ngữ pháp với widget

@pytest.mark.parametrize("s,bien,v", [
    ("2+3*4", {}, 14), ("(2+3)*4", {}, 20), ("2^3^2", {}, 512), ("-2^2", {}, -4), ("10/4", {}, 2.5),
    ("2^-1", {}, 0.5), ("(-2)^2", {}, 4), ("-(2)^2", {}, -4),
    ("P*(1+r/100)^n", {"P": 10_000_000, "r": 6, "n": 2}, 11_236_000),
    ("P*(1+r/100*n)", {"P": 10_000_000, "r": 6, "n": 2}, 11_200_000),
    ("W/(H/100)^2", {"W": 64, "H": 160}, 25),
])
def test_bieu_thuc_dung(s, bien, v):
    assert abs(bieu_thuc.tinh(s, bien) - v) < 1e-6


@pytest.mark.parametrize("s", ["2+", "a+1", "alert(1)", "2**3", "1;2", "(1+2", "2 3", "__import__('os')"])
def test_bieu_thuc_nem_loi(s):
    with pytest.raises(bieu_thuc.LoiBieuThuc):
        bieu_thuc.tinh(s, {})


# ---------------------------------------------------------------- cổng kịch bản

def test_khoa_mau_qua_cong_va_du_ban_dich():
    for sp in (TC, YT):
        assert kien_thuc.kiem(sp["giaotrinh"], "vi", phuong_phap.ma_co()) == []
        assert kien_thuc.thieu_ban_dich(sp, sp["giaotrinh"], "en") == []
        assert kien_thuc.thieu_ban_dich(sp, sp["giaotrinh"], "fr")          # tiếng Pháp chưa dịch
        assert kien_thuc.la_kien_thuc(sp)


def _gt_sua(ham):
    gt = copy.deepcopy(TC["giaotrinh"])
    ham(gt)
    return kien_thuc.kiem(gt, "vi", phuong_phap.ma_co())


def test_cong_kich_ban_bat_loi_cham_oan():
    """Điểm kiểm sai là lỗi tệ nhất: học viên làm đúng mà bị chấm sai, và trang vẫn vẽ bình thường."""
    assert any("không nằm trong" in e for e in _gt_sua(lambda g: g["nut"][1]["diem_kiem"][1].update(dap_an="z")))
    assert any("mỗi mã" in e for e in _gt_sua(lambda g: g["nut"][2]["diem_kiem"][1].update(dap_an=["a", "b"])))
    assert any("MỌI mục trái" in e for e in _gt_sua(lambda g: g["nut"][0]["diem_kiem"][1]["dap_an"].pop("t4")))
    assert any("phải là số" in e for e in _gt_sua(lambda g: g["nut"][1]["diem_kiem"][0].update(dap_an="11 triệu")))
    assert any("ít nhất một điểm kiểm" in e for e in _gt_sua(lambda g: g["nut"][0].update(diem_kiem=[])))
    assert any("biến chưa khai" in e for e in _gt_sua(lambda g: g["nut"][1]["mo_phong"][0]["ket_qua"][0].update(bieu_thuc="X*2")))
    assert any("**" in e for e in _gt_sua(lambda g: g["nut"][1]["mo_phong"][0]["ket_qua"][0].update(bieu_thuc="P**2")))
    assert any("phương pháp" in e for e in _gt_sua(lambda g: g["nut"][0].update(phuong_phap=["khong_co"])))
    yt = copy.deepcopy(YT["giaotrinh"])
    yt["nut"][2]["diem_kiem"][2]["de"]["en"] = "no blank here"
    assert any("___" in e for e in kien_thuc.kiem(yt))


# ---------------------------------------------------------------- chấm theo mã

@pytest.mark.parametrize("s,v", [
    ("11.236.000", 11236000), ("11,236,000", 11236000), ("11236000", 11236000), ("11 triệu 236 nghìn", 11236000),
    ("khoảng 11,24 triệu", 11240000), ("2.4tr", 2400000), ("111,6", 111.6), ("111.6 mg/dL", 111.6),
    ("25", 25), ("3 triệu đồng", 3000000), ("about 11.2 million", 11200000), (24000000, 24000000),
])
def test_doc_so(s, v):
    assert abs(cham_kt.doc_so(s) - v) < 1e-6


def test_chuan_chu_giu_moi_he_chu():
    assert cham_kt.chuan_chu("Xin chào!") == "xin chào" != cham_kt.chuan_chu("Xin chao")
    assert cham_kt.chuan_chu("コーヒーをください。") == "コーヒーをください"
    assert cham_kt.chuan_chu("我要一杯咖啡") == "我要一杯咖啡"


def test_cham_moi_loai_va_hieu_cau_noi():
    n2 = TC["giaotrinh"]["nut"][1]
    c1, c2 = n2["diem_kiem"]
    assert cham_kt.cham(c1, 11236000)["dung"] and cham_kt.cham(c1, "11.236.500")["dung"]
    assert not cham_kt.cham(c1, 11200000)["dung"]
    assert cham_kt.cham(c2, "a")["dung"] and not cham_kt.cham(c2, "b")["dung"]
    for noi, lang in [("B", "vi"), ("chọn b", "vi"), ("đáp án là b", "vi"), ("bằng nhau", "vi"), ("The same", "en")]:
        tra, _ = cham_kt.hieu(c2, noi, lang, "vi")
        assert tra == "b", noi
    assert cham_kt.hieu(c2, "Greater", "en", "vi")[0] == "a"
    assert cham_kt.hieu(c2, "a hoặc b", "vi", "vi")[0] is None      # một đáp án mà nhắc hai: hỏi lại
    n3 = TC["giaotrinh"]["nut"][2]
    xep = n3["diem_kiem"][1]
    assert cham_kt.cham(xep, ["a", "b", "c", "d", "e"])["dung"]
    assert cham_kt.cham(xep, ["b", "a", "c", "d", "e"])["diem"] == 0.6
    assert cham_kt.hieu(xep, "a, b, c, d, e", "vi", "vi")[0] == ["a", "b", "c", "d", "e"]
    ghep = TC["giaotrinh"]["nut"][0]["diem_kiem"][1]
    assert cham_kt.cham(ghep, {"t1": "p1", "t2": "p2", "t3": "p1", "t4": "p2"})["dung"]
    assert cham_kt.cham(ghep, {"t1": "p1", "t2": "p1", "t3": "p1", "t4": "p2"})["diem"] == 0.75
    assert cham_kt.hieu(ghep, "t1-p1, t2-p2, t3-p1, t4-p2", "vi", "vi")[0] == {"t1": "p1", "t2": "p2", "t3": "p1", "t4": "p2"}
    dien = YT["giaotrinh"]["nut"][2]["diem_kiem"][2]
    assert cham_kt.cham(dien, "tám", "vi")["dung"] and cham_kt.cham(dien, "Eight", "en")["dung"]
    assert not cham_kt.cham(dien, "eight", "vi")["dung"]            # đáp án khai theo từng ngôn ngữ


# ---------------------------------------------------------------- thư viện phương pháp

def test_phuong_phap_mac_dinh_hop_le_va_admin_sua_duoc(kho_tam):
    for ma in phuong_phap.MAC_DINH:
        assert phuong_phap.kiem(phuong_phap.doc(ma)) == [], ma
    loi = phuong_phap.kiem({"ma": "moi", "ten": {"vi": "Mới"}, "pha": [{"ma": "a", "khoi": ["giai_thich"]}]})
    assert any("diem_kiem" in e for e in loi)                         # không có pha kiểm = BR-12
    assert any("không có" in e for e in phuong_phap.kiem({"ma": "moi", "ten": {"vi": "M"}, "pha": [{"ma": "a", "khoi": ["video"]}]}))
    d = phuong_phap.doc("vi_du_mau")
    d["mo_ta"] = "Bản admin sửa"
    phuong_phap.ghi(d)
    assert phuong_phap.doc("vi_du_mau")["mo_ta"] == "Bản admin sửa"
    phuong_phap.ghi({"ma": "the_nhanh", "ten": {"vi": "Thẻ nhanh"},
                     "pha": [{"ma": "the", "khoi": ["the_lat"]}, {"ma": "kiem", "khoi": ["diem_kiem"], "cham": "server", "bat_buoc": True}]})
    assert "the_nhanh" in phuong_phap.ma_co()
    phuong_phap.xoa("vi_du_mau")
    assert phuong_phap.doc("vi_du_mau")["mo_ta"] != "Bản admin sửa"      # về bản trong mã
    n3 = TC["giaotrinh"]["nut"][2]
    assert "mo_phong" not in phuong_phap.phuong_phap_cua_nut(TC, {**n3, "phuong_phap": ["mo_phong", "tinh_huong"]})


# ---------------------------------------------------------------- cổng kiểm trang

def _buoc(sp, i=1, pp=None):
    nut = sp["giaotrinh"]["nut"][i]
    ds = phuong_phap.phuong_phap_cua_nut(sp, nut)
    return {"i": i, "tong": len(sp["giaotrinh"]["nut"]), "nut": nut, "pp": pp or ds[0], "pp_ds": ds,
            "da_dat": [], "on_tap": False, "xong_khoa": False, "doi_pp": 0}


TRANG_TOT = [
    {"type": "giai_thich", "noi_dung": "Compound interest adds each year's interest to the principal.", "nguon": ["K1"]},
    {"type": "buoc_giai", "de": "5,000,000 VND at 8% for 3 years", "buoc": ["5,400,000", "5,832,000", "6,298,560"], "nguon": ["K2"]},
    {"type": "dien_khuyet", "de": "20,000,000 VND at 5%, year 2?", "dap_an": 22050000, "sai_so": 1000, "nguon": ["K2"]},
    {"type": "diem_kiem", "ref": "C1"},
]


def test_trang_tot_qua_cong_va_khong_lo_dap_an(kho_tam):
    trang, loi, cb = cong_kiem.kiem_trang(TC, _buoc(TC, 1, "vi_du_mau"), "en", copy.deepcopy(TRANG_TOT), [])
    assert loi == [] and trang
    assert trang["blocks"][0]["type"] == "an_toan" and trang["blocks"][0]["server"]      # server chèn đầu trang
    dk = [b for b in trang["blocks"] if b["type"] == "diem_kiem"][0]
    assert dk["de"].startswith("You deposit") and dk["don_vi"] == "VND"
    s = json.dumps([b for b in trang["blocks"] if b["type"] == "diem_kiem"])
    assert "dap_an" not in s and "11236000" not in s and "giai_thich" not in s
    assert trang["thuat_ngu"][0] == {"goc": "lãi kép", "dich": "compound interest"}


@pytest.mark.parametrize("sua,chu", [
    (lambda t: t.insert(0, {"type": "tinh_huong", "mo_ta": "x", "nguon": ["K1"],
                            "lua_chon": [{"noi_dung": "a", "hop_ly": True, "phan_hoi": "b"}, {"noi_dung": "c", "hop_ly": False, "phan_hoi": "d"}]}),
     "không thuộc phương pháp"),
    (lambda t: t[0].update(nguon=[]), "cần «nguon»"),
    (lambda t: t[0].update(nguon=["K9"]), "K9"),
    (lambda t: t[3].update(ref="C7"), "không có trong nút"),
    (lambda t: t.append({"type": "diem_kiem", "ref": "C1"}), "hai lần"),
    (lambda t: t[0].update(noi_dung="Answer: 11,236,000 VND"), "lộ đáp án"),
    (lambda t: t[0].update(noi_dung="Kết quả 11.236.000 đ"), "lộ đáp án"),
    (lambda t: t[2].update(dap_an=11236000), "trùng đáp án"),
    (lambda t: t.insert(0, {"type": "an_toan", "noi_dung": "x"}), "server chèn"),
    (lambda t: t.extend([{"type": "giai_thich", "noi_dung": "x", "nguon": ["K1"]}] * 6), "tối đa"),
    (lambda t: t[0].update(noi_dung="x" * 2100), "tối đa 2000"),
])
def test_cong_kiem_chan(kho_tam, sua, chu):
    t = copy.deepcopy(TRANG_TOT)
    sua(t)
    trang, loi, _ = cong_kiem.kiem_trang(TC, _buoc(TC, 1, "vi_du_mau"), "en", t, [])
    assert trang is None and any(chu in e for e in loi), loi


def test_cong_kiem_mo_phong_chi_theo_kich_ban(kho_tam):
    b = _buoc(TC, 1, "mo_phong")
    ok = [{"type": "mo_phong", "ref": "lai_kep", "gia_tri_dau": {"n": 20}}, {"type": "diem_kiem", "ref": "C2"}]
    trang, loi, _ = cong_kiem.kiem_trang(TC, b, "vi", ok, [])
    mp = [x for x in trang["blocks"] if x["type"] == "mo_phong"][0]
    assert loi == [] and mp["ket_qua"][0]["bieu_thuc"] == "P*(1+r/100)^n"
    assert [x["gia_tri"] for x in mp["bien"]] == [10000000, 6, 20]
    for sai, chu in [({"ref": "tu_che"}, "không có trong kịch bản"), ({"ref": "lai_kep", "gia_tri_dau": {"n": 99}}, "ngoài khoảng"),
                     ({"ref": "lai_kep", "gia_tri_dau": {"X": 1}}, "không có trong mô phỏng")]:
        _, loi, _ = cong_kiem.kiem_trang(TC, b, "vi", [{"type": "mo_phong", **sai}], [])
        assert any(chu in e for e in loi), loi


def test_ngon_ngu_chua_dich_theo_chinh_sach_khoa(kho_tam):
    """Y tế chặn (ẩn điểm kiểm), tài chính hiện đề đã duyệt bằng tiếng gốc — không bao giờ để
    ChatGPT tự dịch đề rồi chấm theo bản dịch đó."""
    trang, loi, cb = cong_kiem.kiem_trang(YT, _buoc(YT, 0, "tinh_huong"), "fr", [
        {"type": "tinh_huong", "mo_ta": "x", "nguon": ["K2"], "lua_chon": [
            {"noi_dung": "a", "hop_ly": True, "phan_hoi": "b"}, {"noi_dung": "c", "hop_ly": False, "phan_hoi": "d"}]},
        {"type": "diem_kiem", "ref": "C1"}], [])
    assert loi == [] and not any(b["type"] == "diem_kiem" for b in trang["blocks"])
    assert any(b["type"] == "thong_bao" for b in trang["blocks"]) and any("đã ẩn" in c for c in cb)
    assert trang["blocks"][0]["type"] == "an_toan" and any("an toàn" in c for c in cb)
    trang, loi, cb = cong_kiem.kiem_trang(TC, _buoc(TC, 1, "vi_du_mau"), "fr", copy.deepcopy(TRANG_TOT), [])
    dk = [b for b in trang["blocks"] if b["type"] == "diem_kiem"][0]
    assert dk["de"].startswith("Gửi 10.000.000") and any("hiện bằng" in c for c in cb)


def test_canh_bao_thuat_ngu_chua_dich(kho_tam):
    t = copy.deepcopy(TRANG_TOT)
    t[0]["noi_dung"] = "Lãi kép means interest on interest."
    _, loi, cb = cong_kiem.kiem_trang(TC, _buoc(TC, 1, "vi_du_mau"), "en", t, [])
    assert loi == [] and any("compound interest" in c for c in cb)


# ---------------------------------------------------------------- đạo diễn

def test_dao_dien_qua_nut_doi_phuong_phap_va_xong(kho_tam):
    sp = kho.doc_sp("TC-CB")
    gt, ban = sp["giaotrinh"], sp["ban"]
    hv = "hv-dao-dien"

    def nop(nut, dk, dung, khoa=None):
        return kho.sua_td(hv, "TC-CB", ban, lambda d: dao_dien.ap_nop(sp, gt, d, ban, nut, dk, dung, lang="vi", cach="thu"),
                          khoa=khoa)[0]

    assert dao_dien.buoc(sp, gt, kho.doc_td(hv, "TC-CB"), ban)["nut"]["id"] == "n01"
    with pytest.raises(ValueError, match="chưa mở"):
        nop("n02", "C1", True)                                   # ChatGPT không tự nhảy bước
    assert nop("n01", "C1", True)["hanh_dong"] == "lam_tiep"      # đúng, còn C2: làm tiếp trên cùng trang
    assert nop("n01", "C2", False)["hanh_dong"] == "o_lai"
    r = nop("n01", "C2", False)                                    # sai hai lần liền → đổi phương pháp
    assert r["hanh_dong"] == "doi_phuong_phap" and r["phuong_phap"] == "mo_phong"
    assert dao_dien.buoc(sp, gt, kho.doc_td(hv, "TC-CB"), ban)["pp"] == "mo_phong"
    r = nop("n01", "C2", True, khoa="k-0001")
    assert r["hanh_dong"] == "sang_nut" and r["buoc_ke"]["node_id"] == "n02"
    assert nop("n01", "C2", True, khoa="k-0001") == r                # gửi lại cùng khoá: không nộp lần hai
    td = kho.doc_td(hv, "TC-CB")
    assert td["nut_i"] == 1 and td["nang_luc"]["n01"] == "da_dat"
    # 4 lần nộp: lần vào nút chưa mở bị chặn, lần gửi lại cùng khoá không tính
    assert sum(1 for l in td["luot"] if l["kieu"] == "diem_kiem") == 4
    for nut, dks in [("n02", ["C1", "C2"]), ("n03", ["C1", "C2", "C3"])]:
        for dk in dks:
            r = nop(nut, dk, True)
    assert r["hanh_dong"] == "xong_khoa" and kho.doc_td(hv, "TC-CB")["xong"] is True
    b = dao_dien.buoc(sp, gt, kho.doc_td(hv, "TC-CB"), ban, "n01")
    assert b["on_tap"] and b["nut"]["id"] == "n01"


# ---------------------------------------------------------------- trọn luồng MCP như ChatGPT

@pytest.fixture
def ung_dung_kt(tmp_path, monkeypatch):
    for ten, p in [("DU_LIEU", tmp_path), ("SAN_PHAM", tmp_path / "san_pham"), ("TIEN_DO", tmp_path / "tien_do"),
                   ("BAN", tmp_path / "ban"), ("NHOM", tmp_path / "nhom")]:
        monkeypatch.setattr(kho, ten, p)
    import luu_tru
    monkeypatch.setattr(luu_tru, "_TEP_DEM", tmp_path / "_dem")
    monkeypatch.setenv("BASE_URL", "https://hoc.example.test")
    monkeypatch.setenv("BI_MAT", "b" * 40)
    monkeypatch.setenv("ADMIN_MAT_KHAU", "mat-khau-admin")
    for k in ("DULICH_KHO", "CHO_LOCALHOST"):
        monkeypatch.delenv(k, raising=False)
    import oauth
    oauth._MA_RAM.clear()
    import server
    return server.tao_app()


def test_tron_luong_chatgpt_khoa_kien_thuc(ung_dung_kt):
    from test_chatgpt import chay, goi, khach, lay_token, ma_cua, tool

    async def f():
        ma = ma_cua("Chị Lan")
        hv = kho.hv_tu_ma(ma)[0]
        async with khach(ung_dung_kt) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            ds_tool = (await goi(c, tok, "tools/list")).json()["result"]["tools"]
            rp = next(t for t in ds_tool if t["name"] == "render_page")
            assert rp["_meta"]["ui"]["resourceUri"] == "ui://aiirob/hoc-v1.html"
            sc = next(t for t in ds_tool if t["name"] == "submit_checkpoint")
            assert sc["_meta"]["ui"]["visibility"] == ["app"]
            assert "discriminator" in json.dumps(rp["inputSchema"]) or "oneOf" in json.dumps(rp["inputSchema"])

            bai = (await tool(c, tok, "list_lessons"))["structuredContent"]["bai"]
            assert {b["ma"]: b["kieu"] for b in bai} == {"TC-CB": "kien_thuc", "YT-01": "kien_thuc", "EN-DL": "noi"}
            s = (await tool(c, tok, "start_lesson", {"lesson": "TC-CB", "lang": "en"}))["structuredContent"]
            assert s["kieu"] == "kien_thuc" and s["nut"] == [] and len(s["muc_luc"]) == 3
            assert s["muc_luc"][1]["ten"] == "Compound interest"

            b = (await tool(c, tok, "get_step", {"lesson": "TC-CB", "lang": "en"}))["structuredContent"]
            assert b["nut"]["id"] == "n01" and b["phuong_phap"]["ma"] == "vi_du_mau"
            assert b["nut"]["diem_kiem"][0]["de"].startswith("Your after-tax income") and b["mau_trang"]
            # đáp án điểm kiểm không bao giờ tới ChatGPT (dap_an trong mau_trang là của bài luyện dien_khuyet)
            assert '"dap_an":' not in json.dumps(b["nut"]) and "3000000" not in json.dumps(b["nut"]["diem_kiem"])
            assert "Không khuyên mua bán" in b["chinh_sach"]            # khối SAFETY (LOCK) của nhóm TC

            # trang lạc phương pháp bị trả lỗi để ChatGPT tự sửa
            e = await tool(c, tok, "render_page", {"lesson": "TC-CB", "node_id": "n01", "lang": "en", "blocks": [
                {"type": "mo_phong", "ref": "ngan_sach"}]})
            assert e["isError"] and "không thuộc phương pháp" in e["content"][0]["text"]
            e = await tool(c, tok, "render_page", {"lesson": "TC-CB", "node_id": "n02", "lang": "en", "blocks": [
                {"type": "diem_kiem", "ref": "C1"}]})
            assert e["isError"] and "chưa mở" in e["content"][0]["text"]
            r = await tool(c, tok, "render_page", {"lesson": "TC-CB", "node_id": "n01", "lang": "en", "blocks": [
                {"type": "giai_thich", "noi_dung": "Split after-tax income 50/30/20.", "nguon": ["K1"]},
                {"type": "diem_kiem", "ref": "C1"}, {"type": "diem_kiem", "ref": "C2"}]})
            trang = r["structuredContent"]["trang"]
            assert not r.get("isError") and trang["lang"] == "en" and trang["linh_vuc"] == "tai_chinh"
            assert [x["type"] for x in trang["blocks"]] == ["an_toan", "giai_thich", "diem_kiem", "diem_kiem"]
            assert '"dap_an":' not in json.dumps(trang)
            assert kho.doc_trang(trang["id"])["hv"] == hv
            # dựng lại cùng nút: bị chặn (lần lỗi cổng ở trên KHÔNG tính); again=true thì được
            lai = {"lesson": "TC-CB", "node_id": "n01", "lang": "en", "blocks": [
                {"type": "giai_thich", "noi_dung": "Split after-tax income 50/30/20.", "nguon": ["K1"]},
                {"type": "diem_kiem", "ref": "C1"}]}
            e = await tool(c, tok, "render_page", lai)
            assert e["isError"] and "ĐỪNG dựng lại" in e["content"][0]["text"]
            assert not (await tool(c, tok, "render_page", {**lai, "again": True})).get("isError")

            # widget nộp: sai rồi đúng; gửi lại cùng khoá không nộp đôi
            base = {"lesson": "TC-CB", "node_id": "n01", "lang": "en", "page_id": trang["id"]}
            k = (await tool(c, tok, "submit_checkpoint", {**base, "checkpoint_id": "C1", "answer": 2000000,
                                                          "idempotency_key": "nop-00001"}))["structuredContent"]
            assert k["dung"] is False and k["phan_hoi"] is None and k["thong_diep"].startswith("Checkpoint C1: not yet")
            k = (await tool(c, tok, "submit_checkpoint", {**base, "checkpoint_id": "C1", "answer": 3000000,
                                                          "idempotency_key": "nop-00002"}))["structuredContent"]
            assert k["dung"] and k["phan_hoi"].startswith("20% of") and k["hanh_dong"] == "lam_tiep"
            k2 = (await tool(c, tok, "submit_checkpoint", {**base, "checkpoint_id": "C1", "answer": 3000000,
                                                           "idempotency_key": "nop-00002"}))["structuredContent"]
            assert k2 == k
            k = (await tool(c, tok, "submit_checkpoint", {**base, "checkpoint_id": "C2", "idempotency_key": "nop-00003",
                                                          "answer": {"t1": "p1", "t2": "p2", "t3": "p1", "t4": "p2"}}))["structuredContent"]
            assert k["hanh_dong"] == "sang_nut" and k["buoc_ke"] == {"node_id": "n02", "tieu_de": "Compound interest"}
            td = kho.doc_td(hv, "TC-CB")
            assert td["nut_i"] == 1 and {l["cach"] for l in td["luot"]} == {"chatgpt-ui"} and len(td["luot"]) == 3

            # đường chat/Voice: check_answer không lưu, save_progress lưu và qua nút
            b = (await tool(c, tok, "get_step", {"lesson": "TC-CB", "lang": "vi"}))["structuredContent"]
            assert b["nut"]["id"] == "n02" and b["phuong_phap"]["ma"] == "mo_phong"
            k = (await tool(c, tok, "check_answer", {"lesson": "TC-CB", "node_id": "n02", "checkpoint_id": "C1",
                                                     "learner_said": "khoảng 11 triệu 236 nghìn", "lang": "vi"}))["structuredContent"]
            assert k["ket_qua"] == "dung" and k["giai_thich"] and kho.doc_td(hv, "TC-CB")["nut_i"] == 1
            k = (await tool(c, tok, "check_answer", {"lesson": "TC-CB", "node_id": "n02", "checkpoint_id": "C2",
                                                     "learner_said": "chọn B", "lang": "vi"}))["structuredContent"]
            assert k["ket_qua"] == "sai" and k["hieu_la"] == "chọn b"
            s = (await tool(c, tok, "save_progress", {"lesson": "TC-CB", "idempotency_key": "luu-00001", "lang": "vi",
                                                      "attempts": [
                                                          {"node_id": "n02", "checkpoint_id": "C1", "learner_said": "11.236.000"},
                                                          {"node_id": "n02", "checkpoint_id": "C2", "learner_said": "lớn hơn"},
                                                          {"node_id": "n03", "checkpoint_id": "C1", "learner_said": "24 triệu"}],
                                                      "evidence": [{"node_id": "n02", "loai": "giang_lai", "dat": True,
                                                                    "tom_tat": "Lãi được cộng vào gốc mỗi năm"}]}))["structuredContent"]
            assert s["vi_tri_tiep"] == 2 and s["so_luot_moi"] == 3 and s["hanh_dong"] == "lam_tiep"
            td = kho.doc_td(hv, "TC-CB")
            assert td["kt"]["n03"]["dat"] == ["C1"] and td["bang_chung"][0]["loai"] == "giang_lai"

            # báo nội dung sai → hàng duyệt của admin
            ok = (await tool(c, tok, "report_content", {"page_id": trang["id"], "ly_do": "Sai số", "block_index": 1}))
            assert ok["structuredContent"]["da_ghi"] and kho.ds_bao_loi()[0]["trang"] == trang["id"]

            # khoá kiến thức không lọt vào đường luyện nói, và ngược lại
            e = await tool(c, tok, "get_step", {"lesson": "TC-CB", "lang": "vi", "node_id": "n99"})
            assert e["isError"]
    chay(f())


def test_widget_la_tai_nguyen_mcp_apps(ung_dung_kt):
    import mcp_hoc
    if not mcp_hoc.WIDGET_FILE.exists():
        pytest.skip("widget/hoc.html chưa có")
    from test_chatgpt import chay, goi, khach, lay_token, ma_cua

    async def f():
        async with khach(ung_dung_kt) as c:
            tok = (await lay_token(c, ma_cua("Xem Widget")))[0]["access_token"]
            r = (await goi(c, tok, "resources/read", {"uri": "ui://aiirob/hoc-v1.html"})).json()["result"]
            nd = r["contents"][0]
            assert nd["mimeType"] == "text/html;profile=mcp-app" and "ui/initialize" in nd["text"]
            # cấm eval/new Function THẬT (bỏ chú thích trước khi dò — widget có ghi chú nói về chúng)
            import re
            ma_js = re.sub(r"/\*.*?\*/", "", nd["text"], flags=re.S)
            ma_js = re.sub(r"(?m)(^|[^:\\])//.*$", r"\1", ma_js)
            assert not re.search(r"(?<![\w.])eval\s*\(", ma_js) and not re.search(r"new\s+Function\s*\(", ma_js)
    chay(f())


def test_web_giong_noi_khong_nhan_khoa_kien_thuc(ung_dung_kt):
    """Engine giọng nói cần câu mẫu `muc_tieu`; khoá kiến thức chỉ học qua ChatGPT."""
    from starlette.testclient import TestClient

    from test_chatgpt import ma_cua
    ma = ma_cua("Web Giọng")
    with TestClient(ung_dung_kt) as tc, tc.websocket_connect("/ws") as ws:
        ws.send_json({"type": "ds_hoc", "ma_moi": ma})
        m = ws.receive_json()
        assert m["type"] == "ds_hoc" and {d["ma"] for d in m["ds"]} == {"EN-DL"}
        ws.send_json({"type": "bat_dau", "san_pham": "TC-CB", "ma_moi": ma})
        m = ws.receive_json()
        while m.get("type") != "trang_thai":
            m = ws.receive_json()
        assert "giáo viên AI" in m["text"]



# ---------------------------------------------------------------- «con không biết» ở điểm kiểm (#117)

def test_la_bi_dung_chung_bo_nhan_dien_voi_bai_noi():
    import can_giup
    import engine
    assert engine.la_can_giup is can_giup.la_can_giup          # một bộ nhận diện, bài nói giữ nguyên hành vi
    tn = next(d for d in TC["giaotrinh"]["nut"][1]["diem_kiem"] if d["loai"] == "trac_nghiem")
    ts = TC["giaotrinh"]["nut"][0]["diem_kiem"][0]
    for dk in (ts, tn):
        for noi in ("con không biết", "Con chưa biết ạ", "khó quá", "I don't know", "no idea"):
            tra, _ = cham_kt.hieu(dk, noi, "vi", "vi")
            assert tra is None and cham_kt.la_bi(dk, noi, tra), (dk["id"], noi)
    # hiểu được câu trả lời thì chấm như thường: «a» là lựa chọn A, không phải tiếng đệm
    tra, _ = cham_kt.hieu(tn, "a", "vi", "vi")
    assert tra == "a" and not cham_kt.la_bi(tn, "a", tra)
    tra, _ = cham_kt.hieu(ts, "không biết, chắc 3 triệu", "vi", "vi")
    assert tra == 3000000 and not cham_kt.la_bi(ts, "không biết, chắc 3 triệu", tra)
    # rác số vẫn là «không đọc được số», không phải can_giup
    for noi in ("blah blah", "hai trăm", "con muốn hỏi lãi suất là gì"):
        tra, hl = cham_kt.hieu(ts, noi, "vi", "vi")
        assert tra is None and hl == "không đọc được số" and not cham_kt.la_bi(ts, noi, tra)


def test_can_giup_diem_kiem_qua_mcp_khong_lo_dap_an_va_khong_tinh_sai(ung_dung_kt):
    from test_chatgpt import chay, khach, lay_token, ma_cua, tool
    import so_lieu_kt

    async def f():
        ma = ma_cua("Chị Lan")
        hv = kho.hv_tu_ma(ma)[0]
        async with khach(ung_dung_kt) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            args = {"lesson": "TC-CB", "node_id": "n01", "checkpoint_id": "C1"}
            for lang, noi in [("vi", "con không biết"), ("vi", "khó quá"), ("en", "I don't know"), ("en", "this is too hard")]:
                r = await tool(c, tok, "check_answer", {**args, "learner_said": noi, "lang": lang})
                k = r["structuredContent"]
                assert not r.get("isError") and k["ket_qua"] == "can_giup" and k["checkpoint_id"] == "C1", (lang, noi)
                assert k["diem"] == 0 and k["giai_thich"] is None and k["huong_dan"]
                assert ("Học viên nói chưa biết" in k["huong_dan"]) == (lang == "vi")
                assert "KHÔNG phải câu trả lời sai" in k["huong_dan"] or "NOT a wrong answer" in k["huong_dan"]
                assert "3000000" not in json.dumps(r) and "3.000.000" not in json.dumps(r)
            assert kho.doc_td(hv, "TC-CB").get("luot", []) == []          # check_answer là tool đọc: không ghi gì
            # rác số: vẫn là lỗi cũ
            r = await tool(c, tok, "check_answer", {**args, "learner_said": "blah blah", "lang": "vi"})
            assert r["isError"] and "không đọc được số" in r["content"][0]["text"]
            # đúng / sai số bình thường không đổi
            r = await tool(c, tok, "check_answer", {**args, "learner_said": "3 triệu", "lang": "vi"})
            assert r["structuredContent"]["ket_qua"] == "dung"

            # save_progress: hai lần «không biết» liền ở C2 → đạo diễn đổi phương pháp, nhưng KHÔNG là «sai» trong số liệu
            s = (await tool(c, tok, "save_progress", {"lesson": "TC-CB", "idempotency_key": "luu-kb-001", "lang": "vi",
                                                      "attempts": [
                                                          {"node_id": "n01", "checkpoint_id": "C1", "learner_said": "3 triệu"},
                                                          {"node_id": "n01", "checkpoint_id": "C2", "learner_said": "con không biết"},
                                                          {"node_id": "n01", "checkpoint_id": "C2", "learner_said": "khó quá"}]}))["structuredContent"]
            assert s["so_luot_moi"] == 3 and s["hanh_dong"] == "doi_phuong_phap" and s["vi_tri_tiep"] == 0
            td = kho.doc_td(hv, "TC-CB")
            assert [l["nhan"] for l in td["luot"]] == ["dung", "can_giup", "can_giup"]
            assert td["kt"]["n01"]["pp"] == "mo_phong" and td["kt"]["n01"]["doi_pp"] == 1 and td["kt"]["n01"]["dat"] == ["C1"]
            n1 = so_lieu_kt.tong_hop("TC-CB")["nut"][0]["diem_kiem"]
            assert (n1[1]["nop"], n1[1]["dung"], n1[1]["hv_nop"], n1[1]["can_giup"]) == (0, 0, 0, 2)
            assert (n1[0]["nop"], n1[0]["dung"]) == (1, 1)
    chay(f())


def test_can_giup_trac_nghiem_o_nut_mo(ung_dung_kt):
    """trac_nghiem (n02 C2) cũng nhận «không biết», vi và en; chọn bình thường vẫn chấm."""
    from test_chatgpt import chay, khach, lay_token, ma_cua, tool

    async def f():
        ma = ma_cua("Chị Lan")
        hv = kho.hv_tu_ma(ma)[0]
        sp = kho.doc_sp("TC-CB")
        kho.sua_td(hv, "TC-CB", sp["ban"], lambda d: d.update(nut_i=1))
        dk = next(d for d in sp["giaotrinh"]["nut"][1]["diem_kiem"] if d["id"] == "C2")
        assert dk["loai"] == "trac_nghiem"
        async with khach(ung_dung_kt) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            for lang, noi in [("vi", "con không biết"), ("en", "I don't know"), ("vi", "khó quá")]:
                r = await tool(c, tok, "check_answer", {"lesson": "TC-CB", "node_id": "n02", "checkpoint_id": "C2",
                                                        "learner_said": noi, "lang": lang})
                k = r["structuredContent"]
                assert not r.get("isError") and k["ket_qua"] == "can_giup", (lang, noi)
                assert "dap_an" not in json.dumps(r) and not k["giai_thich"] and k["hieu_la"]
            r = await tool(c, tok, "check_answer", {"lesson": "TC-CB", "node_id": "n02", "checkpoint_id": "C2",
                                                    "learner_said": "chọn B", "lang": "vi"})
            assert r["structuredContent"]["ket_qua"] in ("dung", "sai")
    chay(f())
