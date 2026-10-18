"""Login hoàn thiện (mã lớp, giáo viên, ngôn ngữ ưa dùng, trang pháp lý) và lệnh admin của khoá
kiến thức (soạn, dịch, duyệt ngôn ngữ, xem thử, phương pháp, số đo, duyệt trang)."""
import copy
import json
import urllib.parse

import pytest

import kho
import kien_thuc
import soan_kt
from test_chatgpt import GOC, RU, _q, chay, dang_ky, goi, khach, lay_token, pkce, tool
from test_kien_thuc import TC, ung_dung_kt  # noqa: F401  (fixture)


def _admin(tc):
    assert tc.post("/admin/dang-nhap", data={"mk": "mat-khau-admin"}, follow_redirects=False).status_code == 303
    return tc.websocket_connect("wss://testserver/ws-admin")


# ---------------------------------------------------------------- L2: mã lớp

def test_hoc_vien_tu_vao_lop_bang_ma_lop(ung_dung_kt):
    lop = kho.tao_lop("Lớp tài chính K1", ["TC-CB"], so_cho=2, han="2099-12-31")
    kho.ghi_cau_hinh({"siet_quyen": True})

    async def f():
        async with khach(ung_dung_kt) as c:
            cid = (await dang_ky(c)).json()["client_id"]
            ver, chal = pkce()
            q = _q(cid, chal)
            r = await c.get("/authorize", params=q)
            assert "mã lớp" in r.text and "/quyen-rieng-tu" in r.text and "Mã học viên" not in r.text
            tk = {"ten_dn": "be.an", "mat_khau": "matkhau-an"}
            r = await c.post("/authorize", data={**q, "buoc": "lop", "ma_lop": "ZZZZ-ZZZZ", "ten": "An", **tk})
            assert r.status_code == 400 and "Mã lớp không đúng" in r.text
            r = await c.post("/authorize", data={**q, "buoc": "lop", "ma_lop": lop["ma"], "ten": "An",
                                                 "ten_dn": "Có Dấu", "mat_khau": "matkhau-an"})
            assert r.status_code == 400 and "Tên đăng nhập" in r.text and kho.doc_lop(lop["ma"])["da_dung"] == 0   # chưa ăn chỗ
            r = await c.post("/authorize", data={**q, "buoc": "lop", "ma_lop": lop["ma"].lower(), "ten": "Bé An", **tk})
            assert r.status_code == 200 and "bạn đã vào lớp" in r.text and "dulich_hv" in r.headers["set-cookie"]
            hv = kho.hv_cua_lop(lop["ma"])[0]
            # thấy TÊN ĐĂNG NHẬP vừa đặt (mã học viên bỏ hẳn 18/10); đăng nhập lại bằng tài khoản đó được
            assert hv["ten"] == "Bé An" and "be.an" in r.text and hv["ma"] not in r.text
            assert kho.dang_nhap_tk("be.an", "matkhau-an")["hv"] == hv["id"]
            r2 = await c.post("/authorize", data={**q, "buoc": "lop", "ma_lop": lop["ma"], "ten": "Khác", **tk})
            assert r2.status_code == 400 and "đã có người dùng" in r2.text      # tên đăng nhập trùng
            url = urllib.parse.unquote(r.text.split('class="nut" href="')[1].split('"')[0]).replace("&amp;", "&")
            tham = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
            assert url.startswith(RU) and tham["state"] == "st-1" and tham["iss"] == GOC
            r = await c.post("/token", data={"grant_type": "authorization_code", "code": tham["code"], "client_id": cid,
                                             "redirect_uri": RU, "code_verifier": ver, "resource": GOC + "/mcp"})
            tok = r.json()["access_token"]
            bai = (await tool(c, tok, "list_lessons"))["structuredContent"]["bai"]
            assert [b["ma"] for b in bai] == ["TC-CB"]                          # quyền theo lớp, siết quyền đang bật
            # L4: học bằng tiếng Anh một lần → lần sau list_lessons nhớ
            await tool(c, tok, "get_step", {"lesson": "TC-CB", "lang": "en-US"})
            assert (await tool(c, tok, "list_lessons"))["structuredContent"]["ngon_ngu_ua_dung"] == "en"
            # hết chỗ, lớp đóng
            r = await c.post("/authorize", data={**q, "buoc": "lop", "ma_lop": lop["ma"], "ten": "Bình",
                                                 "ten_dn": "binh", "mat_khau": "matkhau-b"})
            assert r.status_code == 200
            r = await c.post("/authorize", data={**q, "buoc": "lop", "ma_lop": lop["ma"], "ten": "Chi",
                                                 "ten_dn": "chi", "mat_khau": "matkhau-c"})
            assert r.status_code == 400 and "đủ chỗ" in r.text and not kho.doc_tk("chi")
            kho.sua_lop(lop["ma"], trang_thai="dong")
            r = await c.post("/authorize", data={**q, "buoc": "lop", "ma_lop": lop["ma"], "ten": "Dũng",
                                                 "ten_dn": "dung", "mat_khau": "matkhau-d"})
            assert "đóng đăng ký" in r.text
    chay(f())


def test_dem_cho_nguyen_tu_khi_hai_nguoi_cung_bam(ung_dung_kt):
    lop = kho.tao_lop("Lớp một chỗ", ["TC-CB"], so_cho=1)
    kq = [kho.vao_lop(lop["ma"], f"Người {i}") for i in range(3)]
    d = kho.doc_lop(lop["ma"])
    assert sum(1 for hv, _ in kq if hv) == 1 and d["da_dung"] == 1 and d["tu_choi"] == 2
    kho.sua_lop(lop["ma"], so_cho=2)                 # #149: nâng 1 chỗ là vào được ngay 1 người
    assert kho.vao_lop(lop["ma"], "Người mới")[0]


def test_bam_dup_vao_lop_khong_tao_hai_hoc_vien(ung_dung_kt):
    # #48: cùng mã `lan` của form gửi hai lần → đúng một học viên, đếm chỗ tăng 1
    lop = kho.tao_lop("Lớp bấm đúp", ["TC-CB"], so_cho=5)
    a, _ = kho.vao_lop(lop["ma"], "Bé An", lan="lan-mot")
    b, _ = kho.vao_lop(lop["ma"], "Bé An", lan="lan-mot")
    assert a and b and a["id"] == b["id"] and a["ma"] == b["ma"]
    assert len(kho.hv_cua_lop(lop["ma"])) == 1 and kho.doc_lop(lop["ma"])["da_dung"] == 1
    c, _ = kho.vao_lop(lop["ma"], "Bé An", lan="lan-hai")              # form mới = người mới, đúng ý
    assert c["id"] != a["id"]

    async def f():
        async with khach(ung_dung_kt) as cl:
            cid = (await dang_ky(cl)).json()["client_id"]
            q = _q(cid, pkce()[1])
            trang = (await cl.get("/authorize", params=q)).text
            lan = trang.split('name="lan" value="')[1].split('"')[0]
            assert lan != (await cl.get("/authorize", params=q)).text.split('name="lan" value="')[1].split('"')[0]
            du = {**q, "buoc": "lop", "ma_lop": lop["ma"], "ten": "Chị Lan", "lan": lan, "ten_dn": "chi.lan",
                  "mat_khau": "matkhau-lan"}
            r1, r2 = await cl.post("/authorize", data=du), await cl.post("/authorize", data=du)
            assert r1.status_code == r2.status_code == 200
            ten = [d for d in kho.hv_cua_lop(lop["ma"]) if d["ten"] == "Chị Lan"]
            assert len(ten) == 1 and "chi.lan" in r1.text and "chi.lan" in r2.text
            assert kho.doc_tk("chi.lan")["hv"] == ten[0]["id"]
    chay(f())


def _form(trang: str, buoc: str) -> str:
    """Khối HTML của form có `buoc` đó, kèm thẻ `details` bao nó (nếu có)."""
    i = trang.index(f'name="buoc" value="{buoc}"')
    dau = trang.rfind("<details", 0, i) if buoc in ("ma", "lop") else trang.rfind("<form", 0, i)
    return trang[dau:trang.index("</form>", i)]


def test_loi_dang_nhap_nam_trong_dung_form_va_giu_gia_tri(ung_dung_kt):
    # #47: lỗi ở NGAY form bị sai, form đó mở, giá trị giữ lại, ô sai có aria + focus
    lop = kho.tao_lop("Lớp lỗi", ["TC-CB"], so_cho=5)

    async def f():
        async with khach(ung_dung_kt) as c:
            q = _q((await dang_ky(c)).json()["client_id"], pkce()[1])
            trong = (await c.get("/authorize", params=q)).text
            assert "autofocus" not in trong and 'aria-invalid="true"' not in trong        # chưa lỗi: không bật bàn phím

            t = (await c.post("/authorize", data={**q, "buoc": "ma", "ma": "ZZZZZ-ZZZZZ"})).text
            k = _form(t, "ma")
            assert k.startswith("<details open>") and 'value="ZZZZZ-ZZZZZ"' in k and 'id="loi-ma"' in k
            assert 'aria-describedby="loi-ma" autofocus' in k and t.count("autofocus") == 1

            t = (await c.post("/authorize", data={**q, "buoc": "lop", "ma_lop": "QQQQ-QQQQ", "ten": "Bé Na",
                                                  "lan": "x"})).text
            k = _form(t, "lop")
            assert k.startswith("<details open>") and 'value="QQQQ-QQQQ"' in k and 'value="Bé Na"' in k
            assert 'id="ma_lop"' in k and t.count("autofocus") == 1 and "Mã lớp không đúng" in k
            assert "Mã lớp không đúng" not in _form(t, "tk")

            t = (await c.post("/authorize", data={**q, "buoc": "lop", "ma_lop": lop["ma"], "ten": " "})).text
            assert 'name="ten" type="text" required maxlength="60" autocomplete="name" placeholder="Ví dụ: Nguyễn Văn An" ' \
                   'value=" " aria-invalid="true" aria-describedby="loi-lop" autofocus' in t

            t = (await c.post("/authorize", data={**q, "buoc": "tk", "ten_dn": "khongco", "mat_khau": "x"})).text
            k = _form(t, "tk")
            assert "Sai tên đăng nhập" in k and 'value="khongco"' in k
            assert 'autocomplete="current-password" placeholder="Nhập mật khẩu" aria-invalid="true" ' \
                   'aria-describedby="loi-tk" autofocus' in k
    chay(f())


def test_trang_giao_vien_giu_ten_dang_nhap_khi_sai(ung_dung_kt):
    from starlette.testclient import TestClient
    kho.tao_tk("hv-mot", "matkhau1", "hoc_vien", "Học viên Một")
    with TestClient(ung_dung_kt, base_url="https://testserver") as tc:
        assert "autofocus" not in tc.get("/giao-vien").text
        t = tc.post("/giao-vien", data={"ten_dn": "hv-mot", "mat_khau": "sai-mat-khau"}).text
        assert "Sai tên đăng nhập hoặc mật khẩu giáo viên." in t and 'value="hv-mot"' in t
        # tài khoản học viên ĐÚNG mật khẩu vào nhầm cửa giáo viên: tự chuyển sang trang học viên (Thanh 18/10)
        r = tc.post("/giao-vien", data={"ten_dn": "hv-mot", "mat_khau": "matkhau1"}, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/chon-khoa?nham=1"
        t = tc.post("/giao-vien", data={"ma": "SAIS-AISAI"}).text
        assert "Mã giáo viên không đúng." in t and "<details open>" in t


def test_lan_khong_tra_nguoi_cu_khi_lech_lop_ten_va_lan_hong_khong_giu_dau(ung_dung_kt):
    # #149: gửi lại cùng `lan` mà đổi tên = người mới; lượt hỏng (lớp đủ chỗ) không giữ dấu `lan`
    lop = kho.tao_lop("Lớp lan", ["TC-CB"], so_cho=5)
    a, _ = kho.vao_lop(lop["ma"], "Bé An", lan="lan-a")
    b, _ = kho.vao_lop(lop["ma"], "Bé Bình", lan="lan-a")
    assert a and b and a["id"] != b["id"] and b["ten"] == "Bé Bình"
    day = kho.tao_lop("Lớp đầy", ["TC-CB"], so_cho=1)
    assert kho.vao_lop(day["ma"], "Người một")[0]
    assert kho.vao_lop(day["ma"], "Người hai", lan="lan-b") == (None, "Lớp đã đủ chỗ")
    assert kho.vao_lop(day["ma"], "Người hai", lan="lan-b") == (None, "Lớp đã đủ chỗ")   # không phải "đang xử lý"


def test_trang_dang_nhap_vong_3(ung_dung_kt):
    # #146 mã sai không tính nhiều lần, #147 giữ thẻ nhớ khi lỗi, #148 [hidden] thắng display:flex,
    # #150 viền ô sai, placeholder không giả làm mã
    import oauth
    import luu_tru
    kho.tao_tk("be.nho", "matkhau-nho", "hoc_vien", "Bé Nhớ")

    async def f():
        async with khach(ung_dung_kt) as c:
            q = _q((await dang_ky(c)).json()["client_id"], pkce()[1])
            for _ in range(3):
                await c.post("/authorize", data={**q, "buoc": "ma", "ma": "ZZZZZ-ZZZZZ"})
            assert luu_tru.doc_so(f"sai_ma:ip:{oauth.bam(oauth.ip_cua(_Gia()))}") == 1

            await c.post("/chon-khoa", data={"buoc": "tk", "ten_dn": "be.nho", "mat_khau": "matkhau-nho"})   # đặt cookie nhớ
            for buoc, them in (("ma", {"ma": "ZZZZZ-ZZZZZ"}), ("tk", {"ten_dn": "khongco", "mat_khau": "x"}),
                               ("lop", {"ma_lop": "QQQQ-QQQQ", "ten": "X"})):
                t = (await c.post("/authorize", data={**q, "buoc": buoc, **them})).text
                assert "Tiếp tục với tên Bé Nhớ" in t, buoc
            assert "[hidden]{display:none!important}" in t and ".o[aria-invalid=true]{border-color" in t
            assert 'placeholder="ABCD' not in t
    chay(f())


class _Gia:
    """Request giả cho `oauth.ip_cua`: httpx ASGITransport đặt client = 127.0.0.1."""
    headers = {}

    class client:
        host = "127.0.0.1"


def test_duong_mat_khau_giu_tran_ip_5(ung_dung_kt):
    # trần 20 của đường mã (#146) không được nới cho dò mật khẩu nhiều tài khoản từ một IP
    import oauth

    async def f():
        async with khach(ung_dung_kt) as c:
            q = _q((await dang_ky(c)).json()["client_id"], pkce()[1])
            ma = [(await c.post("/authorize", data={**q, "buoc": "tk", "ten_dn": f"tk{i}", "mat_khau": "x"})).status_code
                  for i in range(oauth.SAI_TOI_DA + 1)]
            assert ma == [400] * oauth.SAI_TOI_DA + [429]
    chay(f())


def test_admin_va_giao_vien_bao_loi_dung_o(ung_dung_kt, monkeypatch):
    # #150: /admin chỉ autofocus khi lỗi và ô có aria-invalid; /giao-vien giữ mã vừa gõ sai
    from starlette.testclient import TestClient
    monkeypatch.setenv("ADMIN_MAT_KHAU", "mat-khau-admin")
    with TestClient(ung_dung_kt, base_url="https://testserver") as tc:
        t = tc.get("/admin").text
        assert "autofocus" not in t and 'aria-invalid="true"' not in t
        t = tc.post("/admin/dang-nhap", data={"mk": "sai"}).text
        assert 'aria-invalid="true" aria-describedby="loi" autofocus' in t
        t = tc.post("/giao-vien", data={"ma": "SAISA-ISAIS"}).text
        assert 'value="SAISA-ISAIS"' in t


def test_quyen_rieng_tu_noi_dung_ve_mat_khau():
    import trang_phu
    assert "không hỏi email, số điện thoại hay mật khẩu" not in trang_phu.QUYEN_RIENG_TU
    assert "bản băm" in trang_phu.QUYEN_RIENG_TU


# ---------------------------------------------------------------- L3, L5: giáo viên, trang pháp lý

def test_giao_vien_chi_xem_lop_duoc_giao_khong_thay_ma(ung_dung_kt):
    from starlette.testclient import TestClient
    gv = kho.tao_gv("Cô Hoa")
    lop = kho.tao_lop("Lớp y tế", ["YT-01"], so_cho=10, giao_vien=[gv["ma"]])
    kho.tao_lop("Lớp khác", ["TC-CB"], so_cho=10)
    hv, _ = kho.vao_lop(lop["ma"], "Ông Tư")
    with TestClient(ung_dung_kt, base_url="https://testserver") as tc:
        assert "Mã giáo viên" in tc.get("/giao-vien").text
        assert tc.post("/giao-vien", data={"ma": "SAI-SAI"}, follow_redirects=False).status_code == 401
        r = tc.post("/giao-vien", data={"ma": gv["ma"].lower()}, follow_redirects=False)
        assert r.status_code == 303 and "samesite=strict" in r.headers["set-cookie"].lower()
        t = tc.get("/giao-vien").text
        assert "Lớp y tế" in t and "Ông Tư" in t and "Lớp khác" not in t and hv["ma"] not in t
        kho.dat_trang_thai_gv(gv["ma"], "khoa")
        assert "Mã giáo viên" in tc.get("/giao-vien").text                  # khoá là mất quyền ngay
        assert tc.get("/healthz/tep").json() == {"widget": True, "mau_kien_thuc": 3, "giaotrinh": True}
        for duong, chu in [("/quyen-rieng-tu", "Upstash"), ("/dieu-khoan", "115")]:
            r = tc.get(duong)
            assert r.status_code == 200 and chu in r.text


# ---------------------------------------------------------------- bản dịch phải được DUYỆT

def test_ban_dich_chua_duyet_khong_toi_hoc_vien(ung_dung_kt):
    sp = kho.doc_sp("TC-CB")
    nut = sp["giaotrinh"]["nut"][1]
    nut["diem_kiem"][0]["de"]["fr"] = "Vous déposez 10 000 000 VND…"
    import cong_kiem
    import dao_dien
    b = dao_dien.buoc(sp, sp["giaotrinh"], {}, sp["ban"], None)
    b = {**b, "nut": nut, "pp": "vi_du_mau"}
    trang, loi, cb = cong_kiem.kiem_trang(sp, b, "fr", [{"type": "diem_kiem", "ref": "C1"}], [])
    dk = [x for x in trang["blocks"] if x["type"] == "diem_kiem"][0]
    assert not kien_thuc.da_duyet(sp, "fr") and dk["de"].startswith("Gửi")      # fr chưa duyệt: hiện tiếng gốc


# ---------------------------------------------------------------- lệnh admin

def test_admin_kt_du_luong(ung_dung_kt):
    from starlette.testclient import TestClient

    with TestClient(ung_dung_kt, base_url="https://testserver") as tc, _admin(tc) as ws:
        def gui(d):
            ws.send_json(d)
            m = ws.receive_json()
            while m.get("type") == "dang":
                m = ws.receive_json()
            return m
        # ô mã sản phẩm: không nhận "tài chính"
        assert "Mã sản phẩm" in gui({"type": "luu", "moi": True, "sp": {"ma": "tài chính", "ten": ""}})["text"]
        m = gui({"type": "luu", "moi": True, "sp": {"ma": "TC-2", "ten": "Tài chính 2", "kieu": "kien_thuc", "nhom": "TC",
                                                     "linh_vuc": "tai_chinh", "so_nut": 3, "master_prompt": "Tài chính nhập môn.",
                                                     "an_toan": "Để học thôi."}})
        assert m["type"] == "da_luu" and m["sp"]["ngon_ngu_ho_tro"] == ["vi"]
        # #153: /admin không gọi AI nào — soạn/dịch bằng ChatGPT/Claude Code của giáo viên qua /mcp-soan
        assert "mcp-soan" in gui({"type": "sinh", "ma": "TC-2"})["text"]
        assert "mcp-soan" in gui({"type": "kt_dich", "ma": "TC-2", "lang": "en"})["text"]
        # kịch bản do giáo viên soạn (ở đây: dán tay) qua cổng kien_thuc
        m = gui({"type": "kt_kich_ban_luu", "ma": "TC-2", "giaotrinh": copy.deepcopy(TC["giaotrinh"])})
        assert m["type"] == "da_luu" and m["sp"]["kieu"] == "kien_thuc" and len(m["sp"]["giaotrinh"]["nut"]) == 3
        assert gui({"type": "xuat_ban", "ma": "TC-2"})["sp"]["ban"] == 1              # cổng kien_thuc, không phải soan
        m = gui({"type": "kt_thieu_dich", "ma": "TC-2", "lang": "fr"})
        assert m["thieu"]
        m = gui({"type": "kt_duyet_ngon_ngu", "ma": "TC-2", "lang": "fr"})
        assert m["type"] == "loi" and "chưa dịch" in m["text"]                          # thiếu bản dịch: không duyệt được
        # bản dịch nháp do AI của giáo viên nộp (save_translation): ghi thẳng, về «chờ duyệt»
        sp = kho.doc_sp("TC-2")
        goc = {"an_toan": sp.get("an_toan"), **copy.deepcopy(sp["giaotrinh"])}
        for k, v in soan_kt.can_dich(sp, sp["giaotrinh"], "fr").items():
            soan_kt._dat(goc, k, "fr", "vi", "[fr] " + (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)))
        sp["an_toan"] = goc.pop("an_toan")
        sp["giaotrinh"] = goc
        sp.setdefault("ban_dich", {})["fr"] = {"trang_thai": "cho_duyet", "luc": kho.bay_gio()}
        kho.ghi_sp(sp)
        assert "fr" not in kho.doc_sp("TC-2")["ngon_ngu_ho_tro"]                         # dịch nháp ≠ duyệt
        assert gui({"type": "kt_thieu_dich", "ma": "TC-2", "lang": "fr"})["thieu"] == []
        m = gui({"type": "kt_duyet_ngon_ngu", "ma": "TC-2", "lang": "fr"})
        assert "fr" in m["sp"]["ngon_ngu_ho_tro"]
        # xem thử: trang máy dựng, qua cổng kiểm, không đáp án
        m = gui({"type": "kt_xem_thu", "ma": "TC-2", "node_id": "n02", "lang": "fr", "pp": "mo_phong"})
        assert m["loi"] == [] and m["trang"]["blocks"][0]["type"] == "an_toan"
        assert any(b["type"] == "mo_phong" for b in m["trang"]["blocks"]) and '"dap_an":' not in json.dumps(m["trang"])
        # sửa tay kịch bản hỏng → bị chặn
        gt = copy.deepcopy(m and kho.doc_sp("TC-2")["giaotrinh"])
        gt["nut"][0]["diem_kiem"][0]["dap_an"] = "khong-phai-so"
        assert gui({"type": "kt_kich_ban_luu", "ma": "TC-2", "giaotrinh": gt})["type"] == "loi"
        # phương pháp
        m = gui({"type": "pp_ds"})
        assert "vi_du_mau" in [d["ma"] for d in m["ds"]] and "diem_kiem" in m["khoi"]
        m = gui({"type": "pp_ghi", "pp": {"ma": "thu", "ten": {"vi": "Thử"}, "pha": [{"ma": "a", "khoi": ["giai_thich"]}]}})
        assert m["type"] == "loi"
        # lớp, giáo viên
        m = gui({"type": "gv_tao", "ten": "Thầy Nam"})
        gv = m["gv"][0]["ma"]
        m = gui({"type": "lop_tao", "ten": "K2", "bai": ["TC-2"], "so_cho": 30, "han": "", "giao_vien": [gv]})
        assert m["ds"][0]["ten"] == "K2" and m["ds"][0]["giao_vien"] == [gv]
        assert gui({"type": "lop_tao", "ten": "", "bai": [], "so_cho": 0})["type"] == "loi"
        # số đo, trang, báo lỗi
        m = gui({"type": "kt_so_lieu", "ma": "TC-CB"})
        assert m["type"] == "kt_so_lieu" and len(m["nut"]) == 3
        assert gui({"type": "trang_ds"})["type"] == "trang_ds"
        assert gui({"type": "bao_loi_ds"})["ds"] == []
        # widget cho khung xem thử chỉ mở khi đã đăng nhập admin
        assert tc.get("/admin/widget").status_code == 200


def test_so_lieu_kt_dem_lan_dau_va_theo_phuong_phap(ung_dung_kt):
    import dao_dien
    import so_lieu_kt
    sp = kho.doc_sp("TC-CB")
    gt, ban = sp["giaotrinh"], sp["ban"]
    for i, (dung_c1, pp) in enumerate([(True, None), (False, None), (False, None)]):
        hv = f"hv-sl-{i}"
        kho.sua_td(hv, "TC-CB", ban, lambda d, dc=dung_c1: dao_dien.ap_nop(sp, gt, d, ban, "n01", "C1", dc, lang="vi" if i else "en", cach="thu"))
    kho.sua_td("hv-sl-1", "TC-CB", ban, lambda d: dao_dien.ap_nop(sp, gt, d, ban, "n01", "C1", True, lang="vi", cach="thu"))
    kq = so_lieu_kt.tong_hop("TC-CB")
    c1 = kq["nut"][0]["diem_kiem"][0]
    assert (c1["hv_nop"], c1["dung_lan_dau"], c1["nop"], c1["dung"]) == (3, 1, 4, 2)
    assert c1["ti_le_dung_lan_dau"] == round(1 / 3, 3) and c1["it_mau"] is True
    assert {x["lang"]: x["hoc_vien"] for x in kq["theo_ngon_ngu"]} == {"en": 1, "vi": 2}
    assert kq["nut"][0]["theo_phuong_phap"][0]["phuong_phap"] == "vi_du_mau"


def test_soan_kt_dat_ban_dich_dung_cho(ung_dung_kt):
    sp = copy.deepcopy(TC)
    bang = soan_kt.can_dich(sp, sp["giaotrinh"], "ja")
    assert "an_toan" in bang and "nut.1.diem_kiem.0.de" in bang and "nut.1.thuat_ngu.0" in bang
    assert "nut.1.mo_phong.0.bien.0.nhan" in bang
    goc = {"an_toan": sp["an_toan"], **sp["giaotrinh"]}
    for k in bang:
        soan_kt._dat(goc, k, "ja", "vi", "〔ja〕")
    n1 = goc["nut"][1]
    assert n1["diem_kiem"][0]["de"]["ja"] == "〔ja〕" and n1["thuat_ngu"][0]["dich"]["ja"] == "〔ja〕"
    assert goc["an_toan"]["ja"] == "〔ja〕" and n1["diem_kiem"][0]["de"]["vi"].startswith("Gửi")
    sp["an_toan"] = goc.pop("an_toan")
    sp["giaotrinh"] = goc
    assert kien_thuc.thieu_ban_dich(sp, sp["giaotrinh"], "ja") == []


# ---------------------------------------------------------------- #107: server không nhận giá trị vô lý

def test_nguong_doc_bo_qua_null_da_luu(ung_dung_kt):
    # production có thể đã lưu null từ trước khi có kiểm tra: nguong() phải rơi về mặc định
    kho.ghi_cau_hinh({"nguong": {"al_b09_tre_ms": None, "al_b06_sai_lien_tiep": "x", "al_b01_lech_ti_le": 7,
                                 "al_b01_lech_so_lan": 5}})
    ng = kho.nguong()
    assert ng["al_b09_tre_ms"] == kho.NGUONG_MAC_DINH["al_b09_tre_ms"]
    assert ng["al_b06_sai_lien_tiep"] == kho.NGUONG_MAC_DINH["al_b06_sai_lien_tiep"]
    assert ng["al_b01_lech_ti_le"] == kho.NGUONG_MAC_DINH["al_b01_lech_ti_le"]
    assert ng["al_b01_lech_so_lan"] == 5 and all(v is not None for v in ng.values())


def test_admin_server_tu_choi_gia_tri_vo_ly(ung_dung_kt):
    from starlette.testclient import TestClient
    with TestClient(ung_dung_kt, base_url="https://testserver") as tc, _admin(tc) as ws:
        def gui(d):
            ws.send_json(d)
            m = ws.receive_json()
            while m.get("type") == "dang":
                m = ws.receive_json()
            return m
        mac_dinh = kho.nguong()

        # 1. phương pháp «mới» trùng mã có sẵn không được đè bản gốc
        goc = json.dumps([d for d in gui({"type": "pp_ds"})["ds"] if d["ma"] == "luyen_noi"][0], sort_keys=True)
        pp = {"ma": "luyen_noi", "ten": {"vi": "Đè"}, "chi_kich_ban_1": True, "pha": [{"ma": "a", "khoi": ["giai_thich"]}]}
        m = gui({"type": "pp_ghi", "moi": True, "pp": pp})
        assert m["type"] == "loi" and "Đã có phương pháp" in m["text"]
        assert json.dumps([d for d in gui({"type": "pp_ds"})["ds"] if d["ma"] == "luyen_noi"][0], sort_keys=True) == goc
        assert gui({"type": "pp_ghi", "pp": pp})["type"] == "pp_ds"          # đường «sửa» vẫn được

        # 2. ngưỡng: ngoài khoảng bị từ chối, trống = mặc định và KHÔNG lưu null
        for xau in ({"al_b09_tre_ms": 7}, {"al_b09_tre_ms": -5}, {"al_b01_lech_ti_le": 3}, {"al_b01_lech_ti_le": 0},
                    {"al_b06_sai_lien_tiep": 0}, {"al_b06_sai_lien_tiep": 2.5}, {"al_b09_tre_ms": "abc"}, {"la": 1}):
            assert gui({"type": "nguong_ghi", "nguong": xau})["type"] == "loi", xau
        assert kho.nguong() == mac_dinh
        m = gui({"type": "nguong_ghi", "nguong": {"al_b09_tre_ms": 4500, "al_b06_sai_lien_tiep": 3}})
        assert m["nguong"]["al_b09_tre_ms"] == 4500
        m = gui({"type": "nguong_ghi", "nguong": {"al_b09_tre_ms": None, "al_b06_sai_lien_tiep": ""}})
        assert m["type"] == "canh_bao_ds" and m["nguong"] == mac_dinh
        assert None not in (kho.doc_cau_hinh().get("nguong") or {}).values()

        # 3. tên rỗng: mọi lần lưu, kể cả sửa sản phẩm đã có
        assert gui({"type": "luu", "sp": {"ma": "TC-CB", "ten": "  "}})["text"] == "Thiếu tên sản phẩm"
        assert kho.doc_sp("TC-CB")["ten"].strip()

        # 4. số nút: lấy từ giáo trình thật; chưa có thì phải 2..20
        thuc = len(kho.doc_sp("TC-CB")["giaotrinh"]["nut"])
        assert gui({"type": "luu", "sp": {"ma": "TC-CB", "ten": "TC", "so_nut": 0}})["sp"]["so_nut"] == thuc
        assert gui({"type": "luu", "sp": {"ma": "TC-CB", "ten": "TC", "so_nut": 99}})["sp"]["so_nut"] == thuc
        for xau in (0, 1, 21, "8", 2.5, True):
            assert gui({"type": "luu", "moi": True, "sp": {"ma": "NH-1", "ten": "N", "so_nut": xau}})["type"] == "loi", xau
        assert kho.doc_sp("NH-1") is None
        assert gui({"type": "luu", "moi": True, "sp": {"ma": "NH-1", "ten": "N", "so_nut": 6}})["sp"]["so_nut"] == 6

        # 5. hạn lớp trong quá khứ
        for han in ("2020-01-01", "2026-13-45"):
            m = gui({"type": "lop_tao", "ten": "Cũ", "bai": ["TC-CB"], "so_cho": 5, "han": han})
            assert m["type"] == "loi" and "Hạn dùng" in m["text"], han
        m = gui({"type": "lop_tao", "ten": "Mới", "bai": ["TC-CB"], "so_cho": 5, "han": "2099-01-01"})
        assert m["type"] == "lop_ds"
        ma = m["ds"][0]["ma"]
        assert gui({"type": "lop_sua", "ma": ma, "han": "2020-01-01"})["type"] == "loi"
        assert gui({"type": "lop_sua", "ma": ma, "han": "2098-01-01"})["type"] == "lop_ds"


def test_lop_qua_han_van_dong_duoc(ung_dung_kt):
    # lớp đã quá hạn từ trước: đóng / đổi tên không bị chặn bởi hạn cũ (chỉ chặn khi ĐẶT hạn mới trong quá khứ)
    lop = kho.tao_lop("Lớp cũ", ["TC-CB"], so_cho=3, han="2099-01-01")
    d = kho.doc_lop(lop["ma"])
    d["han"] = "2020-01-01"
    kho._ghi_json(kho._p_lop(kho.chuan_ma(lop["ma"])), d)
    assert kho.sua_lop(lop["ma"], trang_thai="dong")["trang_thai"] == "dong"
    with pytest.raises(ValueError):
        kho.sua_lop(lop["ma"], han="2021-01-01")


# ---------------------------------------------------------------- #108: chữ thông báo cho admin, favicon

def test_thong_bao_admin_bang_tieng_viet_va_favicon(ung_dung_kt):
    from starlette.testclient import TestClient
    with TestClient(ung_dung_kt, base_url="https://testserver") as tc, _admin(tc) as ws:
        def gui(d):
            ws.send_json(d)
            m = ws.receive_json()
            while m.get("type") == "dang":
                m = ws.receive_json()
            return m
        # khoá / mở tài khoản: không in mã thô «khoa» / «hoat_dong»
        gui({"type": "tk_tao", "ten_dang_nhap": "be.an", "mat_khau": "matkhau1", "vai": "hoc_vien", "ten": "Bé An"})
        t = gui({"type": "tk_trang_thai", "ten_dang_nhap": "be.an", "trang_thai": "khoa"})["text"]
        assert "Đã khoá tài khoản «be.an»" in t and "khoa" not in t.replace("khoá", "")
        t = gui({"type": "tk_trang_thai", "ten_dang_nhap": "be.an", "trang_thai": "hoat_dong"})["text"]
        assert "Đã mở lại tài khoản «be.an»" in t and "hoat_dong" not in t
        # gỡ xuất bản / xuất bản báo đúng việc, không phải «Đã lưu.»
        assert "Đã gỡ xuất bản «TC-CB»" in gui({"type": "xuat_ban", "ma": "TC-CB", "bat": False})["text"]
        assert "Đã xuất bản «TC-CB»" in gui({"type": "xuat_ban", "ma": "TC-CB", "bat": True})["text"]
        # lỗi phương pháp: lời cho admin, không in JSON mẫu
        m = gui({"type": "pp_ghi", "moi": True, "pp": {"ma": "thu_moi", "ten": {}, "pha": [{"ma": "a", "khoi": ["diem_kiem"], "bat_buoc": True}]}})
        assert m["type"] == "loi" and "tên tiếng Việt" in m["text"] and '{"vi"' not in m["text"]
    # favicon: cả hai đường, đúng kiểu nội dung
    with TestClient(ung_dung_kt, base_url="https://testserver") as tc:
        for duong in ("/favicon.ico", "/favicon.svg"):
            r = tc.get(duong)
            assert r.status_code == 200 and r.headers["content-type"].startswith("image/svg+xml") and "<svg" in r.text
