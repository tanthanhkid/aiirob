"""Lỗi cũ từng xảy ra mà chưa có test nào canh. Mỗi test ghi số issue và mô tả hành vi phải giữ, đã kiểm là đỏ khi bỏ chỗ sửa.

Lỗi mới sửa: thêm test tái hiện vào tệp test đúng chủ đề (hoặc vào đây khi không tệp nào hợp). Cách làm: docs/CI.md."""
import contextlib
import sys

import pytest

import can_giup
import kho
from test_chatgpt import chay, hv_cua, khach, lay_token, ma_cua, tool, ung_dung  # noqa: F401  (ung_dung là fixture)
from test_kien_thuc import ung_dung_kt  # noqa: F401  (fixture)


@contextlib.contextmanager
def _admin(app):
    from starlette.testclient import TestClient
    with TestClient(app, base_url="https://testserver") as tc:
        tc.post("/admin/dang-nhap", data={"mk": "mat-khau-admin"}, follow_redirects=False)
        with tc.websocket_connect("wss://testserver/ws-admin") as ws:
            def gui(d):
                ws.send_json(d)
                return ws.receive_json()
            yield gui


# ---------------------------------------------------------------- mất dữ liệu

def test_tao_san_pham_trung_ma_khong_de_san_pham_cu(ung_dung):  # noqa: F811
    """#1: bấm «tạo mới» với mã đã có thì báo lỗi; tên, prompt, giáo trình của sản phẩm đang chạy còn nguyên."""
    truoc = kho.doc_sp("EN-T")
    with _admin(ung_dung) as gui:
        m = gui({"type": "luu", "moi": True, "sp": {"ma": "EN-T", "ten": "Khoá khác", "master_prompt": "khác"}})
        assert m["type"] == "loi"
        assert kho.doc_sp("EN-T") == truoc
        assert gui({"type": "luu", "sp": {"ma": "EN-T", "ten": "Tên sửa"}})["type"] == "da_luu"     # sửa bình thường vẫn được
    sau = kho.doc_sp("EN-T")
    assert sau["ten"] == "Tên sửa" and sau["giaotrinh"] == truoc["giaotrinh"]


def test_save_progress_khong_keo_lui_vi_tri_do_duong_khac_vua_ghi(ung_dung, monkeypatch):  # noqa: F811
    """#254: trang học ghi tiến độ đúng lúc save_progress đang đọc–sửa–ghi: chỗ xa hơn không bị kéo lùi, không mất lượt bên nào."""
    import threading

    import mcp_hoc
    ma = ma_cua("An")
    hv, ban = hv_cua(ma), kho.doc_sp("EN-T")["ban"]
    cham_that, luong = mcp_hoc.cham, []

    def cham_xen(*a, **k):                    # save_progress đã đọc vị trí, chưa ghi: đường khác chen vào đúng lúc này
        if not luong:
            t = threading.Thread(target=lambda: kho.ghi_loat(hv, "EN-T", ban, [{"nut": "n02", "nhan": "dung"}], 2, False, khoa="duong-khac"))
            luong.append(t)
            t.start()
            t.join(0.5)                       # có khoá thì bên kia chờ (hết 0,5 giây); không khoá thì ghi xong ngay
        return cham_that(*a, **k)
    monkeypatch.setattr(mcp_hoc, "cham", cham_xen)

    async def x():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            await tool(c, tok, "save_progress", {"lesson": "EN-T", "idempotency_key": "khoa-0254",
                                                 "attempts": [{"node_id": "n01", "learner_said": "A table for two, please."}]})
    chay(x())
    luong[0].join(10)
    td = kho.doc_td(hv, "EN-T")
    assert td["nut_i"] == 2
    assert {l["nut"] for l in td["luot"]} == {"n01", "n02"}


def test_bam_dup_mot_cau_chi_tinh_mot_lan(ung_dung, monkeypatch):  # noqa: F811
    """#254: hai lượt trả lời cùng một câu gửi sát nhau trong app: một lượt được tính, lượt kia báo câu đã qua; điểm không cộng đôi."""
    import threading

    import hoc_app
    import mcp_hoc
    hv = hv_cua(ma_cua("An"))
    con = {"id": hv, "ten": "An"}
    kho.them_khoa(hv, "EN-T")
    nut = hoc_app.buoc_cho_app(con)[1]
    gui = {"nodeId": nut["nodeId"], "traLoi": nut["mauCau"]}
    cham_that, luong, lan_hai = mcp_hoc.cham, [], []

    def tra_loi_lan_hai():
        try:
            lan_hai.append(hoc_app.tra_loi(con, gui)["dung"])
        except hoc_app.LoiHoc as e:
            lan_hai.append(e.ma)

    def cham_xen(*a, **k):                    # lượt đầu đã đọc vị trí, chưa ghi: lượt hai tới đúng lúc này
        if not luong:
            luong.append(threading.Thread(target=tra_loi_lan_hai))
            luong[0].start()
            luong[0].join(0.5)
        return cham_that(*a, **k)
    monkeypatch.setattr(mcp_hoc, "cham", cham_xen)
    lan_dau = hoc_app.tra_loi(con, gui)
    luong[0].join(10)
    assert lan_dau["dung"] is True and lan_hai == ["lech_buoc"]
    assert hoc_app.diem_thuong(hv) == lan_dau["diemThuong"]["cong"]


def test_ghi_dut_giua_chung_khong_mat_ban_cu(ung_dung, monkeypatch):  # noqa: F811
    """#4: máy chết / đĩa đầy giữa lúc ghi thì bản đang có vẫn đọc được nguyên vẹn, không còn tệp dở."""
    import pathlib
    truoc = kho.doc_sp("EN-T")
    ghi_that = pathlib.Path.write_text

    def dut(self, s, *a, **k):
        ghi_that(self, s[:len(s) // 2], *a, **k)
        raise OSError("đĩa đầy")
    with monkeypatch.context() as mp:
        mp.setattr(pathlib.Path, "write_text", dut)
        with pytest.raises(OSError):
            kho.ghi_sp({**truoc, "ten": "Tên mới"})
    assert kho.doc_sp("EN-T") == truoc
    assert [p.name for p in kho.SAN_PHAM.iterdir() if p.suffix != ".json"] == []


def test_hoc_lai_tu_dau_bo_con_tro_phien(ung_dung):  # noqa: F811
    """#114: «Học lại từ đầu» thì về câu đầu thật — con trỏ của phiên trước không kéo học viên vào giữa bài."""
    ban = kho.doc_sp("EN-T")["ban"]
    kho.ghi_con_tro("hv1", "EN-T", ban, 1)
    assert kho.doc_con_tro("hv1", "EN-T", ban) == 1
    kho.hoc_lai_tu_dau("hv1", "EN-T")
    assert kho.doc_con_tro("hv1", "EN-T", ban) == 0


# ---------------------------------------------------------------- bảo mật, kiểm đầu vào, vận hành

@pytest.mark.parametrize("doi, chi_may_nay", [([], True), (["--lan"], False)])
def test_may_chu_mac_dinh_chi_nghe_may_nay(monkeypatch, doi, chi_may_nay):
    """#5: chạy tay thì chỉ máy này vào được /admin; mở ra mạng LAN phải nêu rõ."""
    import uvicorn

    import server
    goi = {}
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: goi.update(k))
    monkeypatch.setattr(sys, "argv", ["server.py", *doi])
    server.main()
    assert (goi["host"] in ("127.0.0.1", "localhost", "::1")) is chi_may_nay


@pytest.mark.parametrize("v", [float("nan"), float("inf"), float("-inf"), -1, True, "5"])
def test_nguong_vo_ly_bi_tu_choi_va_khong_dung_khi_da_luu(ung_dung, v):  # noqa: F811
    """#107: ngưỡng cảnh báo NaN / vô cực / âm / sai kiểu không lưu được; bản đã lưu hỏng từ trước thì dùng mặc định."""
    k = "al_b09_tre_ms"
    dat, loi = kho.kiem_nguong({k: v})
    assert loi and k not in dat
    macdinh = kho.nguong()[k]
    kho.ghi_cau_hinh({"nguong": {k: v}})
    assert kho.nguong()[k] == macdinh


def test_loi_kenh_admin_vao_nhat_ky(ung_dung, monkeypatch):  # noqa: F811
    """#10: lệnh admin hỏng thì người vận hành tra được trong nhật ký, và kênh vẫn dùng tiếp."""
    import server
    ghi = []
    monkeypatch.setattr(server.Log, "__call__", lambda self, *a: ghi.append(" ".join(map(str, a))))

    def hong(*a, **k):
        raise RuntimeError("kho-hong-thu")
    with _admin(ung_dung) as gui:
        with monkeypatch.context() as mp:
            mp.setattr(kho, "ghi_sp", hong)
            assert gui({"type": "luu", "sp": {"ma": "EN-T", "ten": "x"}})["type"] == "loi"
        assert any("kho-hong-thu" in d for d in ghi)
        assert gui({"type": "luu", "sp": {"ma": "EN-T", "ten": "y"}})["type"] == "da_luu"


def test_trang_dang_nhap_khong_lo_ten_noi_bo(ung_dung, monkeypatch):  # noqa: F811
    """#91: phụ huynh thấy tên sản phẩm, không thấy tên mã nội bộ của repo."""
    import re

    import trang_oauth
    monkeypatch.delenv("TEN_TRO_LY", raising=False)
    for trang in (trang_oauth.nhap_ma({}), trang_oauth.nhap_ma_gv({}), trang_oauth.loi("x")):
        chu = re.sub(r"<(script|style)\b.*?</\1>|<[^>]+>", " ", trang, flags=re.S)
        assert "AiiRob" in chu and "dulich" not in chu.lower()


def test_khong_co_js_thi_khong_hien_nut_bam_khong_an(ung_dung):  # noqa: F811
    """#148: nút Hiện/Ẩn mật khẩu chỉ chạy bằng JS nên máy chủ phải gửi ở trạng thái ẩn, JS mới bật lên."""
    import re

    import trang_oauth
    nut = re.findall(r'<button\b[^>]*class="hien"[^>]*>', trang_oauth.nhap_ma({}))
    assert nut and all(re.search(r"\shidden(\s|>|=)", n) for n in nut)


# ---------------------------------------------------------------- bé đang bí, ChatGPT gọi thiếu trường

def test_khoa_kien_thuc_thieu_node_id_thi_cham_phan_dang_hoc(ung_dung_kt):  # noqa: F811
    """#79: ChatGPT hay bỏ node_id: chấm đúng phần đang học thay vì báo lỗi bắt gọi lại."""
    async def f():
        async with khach(ung_dung_kt) as c:
            tok = (await lay_token(c, ma_cua("Lan")))[0]["access_token"]
            args = {"lesson": "TC-CB", "checkpoint_id": "C1", "learner_said": "3 triệu", "lang": "vi"}
            du = await tool(c, tok, "check_answer", {**args, "node_id": "n01"})
            thieu = await tool(c, tok, "check_answer", args)
            assert not thieu.get("isError")
            assert thieu["structuredContent"]["ket_qua"] == du["structuredContent"]["ket_qua"] == "dung"
    chay(f())


@pytest.mark.parametrize("noi, bi", [
    ("dạ", True), ("Dạ vâng ạ", True), ("con không biết", True), ("khó quá", True), ("I don't know", True),
    ("I am fine", False), ("dạ con là An", False), ("con không biết câu này nghĩa là gì", False), ("", False)])
def test_nhan_ra_be_dang_bi(noi, bi):
    """#63, #81: ậm ừ hoặc «không biết» là đang bí (cần giúp), không phải câu trả lời; câu có nội dung và câu hỏi thì không."""
    assert can_giup.la_can_giup(noi) is bi
