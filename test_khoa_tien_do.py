"""#254: tệp tiến độ một con được nhiều đường ghi (trang học, nói chuyện, MCP/ChatGPT, gói giáo trình). Mọi đường ĐỌC–SỬA–GHI đi qua
`kho.khoa_td(<id con>)` — ghi đồng thời (luồng lẫn tiến trình) không được làm mất lượt của nhau.

Để khe đua chắc chắn mở, `doc_td` bị làm chậm sau khi đọc: không có khoá thì bên ghi sau luôn đè mất phần bên kia (test ngược ở cuối
chứng minh bộ test có răng)."""
import contextlib
import multiprocessing as mp
import threading
import time

import pytest

import goi_prompt
import hoc_app
import kho
import luu_tru

HV, MA = "con-an", "EN-K"


def _dat_kho(goc):
    for ten, p in [("DU_LIEU", goc), ("SAN_PHAM", goc / "san_pham"), ("TIEN_DO", goc / "tien_do"),
                   ("BAN", goc / "ban"), ("NHOM", goc / "nhom")]:
        setattr(kho, ten, p)
    luu_tru._TEP_DEM = goc / "_dem"
    kho._mkdir()


def _doc_cham(tre=0.02):
    doc_that = kho.doc_td

    def doc(hv, ma):
        d = doc_that(hv, ma)
        time.sleep(tre)                       # mở rộng khe giữa ĐỌC và GHI
        return d
    return doc


@pytest.fixture
def kho_tam(tmp_path, monkeypatch):
    for ten in ("DU_LIEU", "SAN_PHAM", "TIEN_DO", "BAN", "NHOM"):
        monkeypatch.setattr(kho, ten, getattr(kho, ten))
    monkeypatch.setattr(luu_tru, "_TEP_DEM", luu_tru._TEP_DEM)
    monkeypatch.delenv("DULICH_KHO", raising=False)
    _dat_kho(tmp_path)
    monkeypatch.setattr(kho, "doc_td", _doc_cham())
    return tmp_path


def _chay_song_song(ham_ds):
    loi = []

    def boc(f):
        try:
            f()
        except Exception as e:                # noqa: BLE001 — gom lại để assert, luồng không được nuốt lỗi
            loi.append(e)
    ts = [threading.Thread(target=boc, args=(f,)) for f in ham_ds]
    for t in ts:
        t.start()
    for t in ts:
        t.join(30)
    assert not loi, loi


def test_nhieu_duong_ghi_cung_luc_khong_mat_luot(kho_tam):
    """Trang học (ghi_td), buổi ôn (them_luot), chấm cuối buổi (ghi_diem), MCP (sua_td), học trong app (hoc_app._ghi_noi) cùng ghi
    một con: đủ mọi lượt, đủ mọi điểm, mọi thay đổi của sua_td còn."""
    n = 6
    ham_ds = []
    for i in range(n):
        ham_ds += [
            lambda i=i: kho.ghi_td(HV, MA, i, False, luot={"nut": f"td{i}", "nhan": "dung"}),
            lambda i=i: kho.them_luot(HV, MA, {"nut": f"on{i}", "nhan": "dung"}),
            lambda i=i: kho.ghi_diem(HV, MA, {"diem": i}, khoa=f"k{i}"),
            lambda i=i: kho.sua_td(HV, MA, 1, lambda d, i=i: d.setdefault("dem_mcp", []).append(i)),
            lambda i=i: hoc_app._ghi_noi(HV, MA, 1, {"nut": f"app{i}", "nhan": "dung"}, 0, False, {"i": 0}),
        ]
    _chay_song_song(ham_ds)
    d = kho.doc_td(HV, MA)
    nut = sorted(l["nut"] for l in d["luot"])
    assert nut == sorted([f"td{i}" for i in range(n)] + [f"on{i}" for i in range(n)] + [f"app{i}" for i in range(n)])
    assert sorted(x["diem"] for x in d["diem"]) == list(range(n))
    assert sorted(d["dem_mcp"]) == list(range(n))


def test_goi_giao_trinh_ghi_cung_luc_voi_trang_hoc(kho_tam):
    """Gói giáo trình (goi_prompt.ghi_ket_qua: thẻ buổi) ghi xen với trang học: không đường nào đè đường nào."""
    sp = {"ma": MA, "ban": 1, "giaotrinh": {"nut": [{"id": "ngay-1"}, {"id": "ngay-2"}, {"id": "ngay-3"}]}}
    n = 5
    ham_ds = []
    for i in range(n):
        ham_ds += [
            lambda i=i: goi_prompt.ghi_ket_qua(HV, sp, 1, False, "REPEAT", f"thẻ {i}", ""),
            lambda i=i: kho.them_luot(HV, MA, {"nut": f"on{i}", "nhan": "dung"}),
        ]
    _chay_song_song(ham_ds)
    d = kho.doc_td(HV, MA)
    assert sorted(l["nut"] for l in d["luot"] if l["nut"].startswith("on")) == sorted(f"on{i}" for i in range(n))
    assert len([l for l in d["luot"] if l.get("cach") == "chatgpt-goi"]) == n      # mỗi thẻ (khác nhau) một lượt, không mất lượt nào


def test_goi_long_trong_cung_luong_khong_tu_khoa_minh(kho_tam):
    """Khối ngoài giữ khoá (đọc–tính như hoc_app.tra_loi / save_progress) rồi gọi các hàm ghi của cùng con: không chờ chính mình
    tới hết hạn, mọi lần ghi lồng đều còn, và khoá được nhả sau khối ngoài."""
    bat_dau = time.monotonic()
    with kho.khoa_td(HV):
        kho.doc_td(HV, MA)
        kho.ghi_diem(HV, MA, {"diem": 9})
        kho.ghi_td(HV, MA, 2, False, luot={"nut": "n02", "nhan": "dung"})
    assert time.monotonic() - bat_dau < 2
    d = kho.doc_td(HV, MA)
    assert [x["diem"] for x in d["diem"]] == [9] and [l["nut"] for l in d["luot"]] == ["n02"] and d["nut_i"] == 2
    assert luu_tru.lay_khoa("khoa-td:" + kho.an_toan(HV))    # đã nhả khoá sau khối ngoài


def test_khoa_ban_qua_han_cho_thi_bao_dang_ban(kho_tam, monkeypatch):
    """Khoá bị giữ quá KHOA_CHO_S ⇒ RuntimeError (route trả 503 «đang bận»), thông điệp không mang id con."""
    monkeypatch.setattr(luu_tru, "KHOA_CHO_S", 0.1)
    assert luu_tru.lay_khoa("khoa-td:" + kho.an_toan(HV))   # tiến trình khác đang giữ
    with pytest.raises(RuntimeError) as e:
        kho.them_luot(HV, MA, {"nut": "n01", "nhan": "dung"})
    assert HV not in str(e.value)


def test_khoa_theo_con_khac_nhau_khong_chan_nhau(kho_tam):
    """Hai con khác nhau không chờ nhau: con B ghi được trong lúc khoá của con A đang bị giữ."""
    with kho.khoa_td("con-a"):
        xong = []
        t = threading.Thread(target=lambda: (kho.ghi_td("con-b", MA, 1, False), xong.append(1)))
        t.start()
        t.join(5)
        assert xong == [1]


def _tien_trinh_ghi(goc, k, n):
    _dat_kho(goc)
    kho.doc_td = _doc_cham(0.01)
    for i in range(n):
        kho.ghi_td(HV, MA, i, False, luot={"nut": f"p{k}-{i}", "nhan": "dung"})


def test_nhieu_tien_trinh_ghi_cung_luc(kho_tam):
    """Nhiều tiến trình (như nhiều worker/instance) cùng ghi một con: khoá giữ qua tiến trình (chế độ tệp; Redis SET NX trên Vercel)."""
    ctx = mp.get_context("spawn")
    so_tt, n = 3, 5
    ps = [ctx.Process(target=_tien_trinh_ghi, args=(kho_tam, k, n)) for k in range(so_tt)]
    for p in ps:
        p.start()
    for p in ps:
        p.join(60)
        assert p.exitcode == 0
    d = kho.doc_td(HV, MA)
    assert sorted(l["nut"] for l in d["luot"]) == sorted(f"p{k}-{i}" for k in range(so_tt) for i in range(n))


def test_nguoc_khong_khoa_thi_mat_luot(kho_tam, monkeypatch):
    """Test ngược: tắt khoá thì chính kịch bản trên mất lượt — chứng minh các test trên bắt được lỗi #254."""
    monkeypatch.setattr(kho, "khoa_td", lambda hv: contextlib.nullcontext())
    n = 8
    _chay_song_song([lambda i=i: kho.them_luot(HV, MA, {"nut": f"on{i}", "nhan": "dung"}) for i in range(n)])
    assert len(kho.doc_td(HV, MA)["luot"]) < n


def test_khong_con_duong_ghi_tien_do_ngoai_khoa():
    """Mọi chỗ ghi tệp tiến độ trong mã chạy đi qua `kho._ghi_td` (có khoá). Ngoại lệ: noi_chuyen.py — chờ PR #259 (#248) gộp rồi
    chuyển nốt (Refs #254)."""
    import pathlib
    import re
    goc = pathlib.Path(kho.__file__).parent
    mau = re.compile(r"_ghi_json\(\s*(kho\.)?_p_td\(")
    dem = {p.name: len(mau.findall(p.read_text())) for p in goc.glob("*.py")
           if not p.name.startswith("test_") and p.name != "noi_chuyen.py"}
    assert dem.pop("kho.py") == 1                     # chỉ thân `kho._ghi_td`
    assert not {k: v for k, v in dem.items() if v}, dem
