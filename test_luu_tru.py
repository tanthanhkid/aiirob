"""`kho` ở chế độ Redis: chạy trên một Redis giả nói đúng giao thức REST của Upstash
(POST lệnh dạng mảng, `/pipeline` cho nhiều lệnh). Chế độ file thì bộ test cũ đã phủ."""
import json
import time

import httpx
import pytest

import kho
import luu_tru


class RedisGia:
    def __init__(self):
        self.kv, self.het, self.so_lenh = {}, {}, 0

    def _song(self, k):
        if k in self.het and self.het[k] < time.time():
            self.kv.pop(k, None)
            self.het.pop(k, None)
        return k in self.kv

    def chay(self, a):
        self.so_lenh += 1
        c, k = a[0].upper(), (a[1] if len(a) > 1 else None)
        if c == "GET":
            return self.kv.get(k) if self._song(k) else None
        if c == "MGET":
            return [self.kv.get(x) if self._song(x) else None for x in a[1:]]
        if c == "SET":
            opt = [x.upper() for x in a[3:]]
            if "NX" in opt and self._song(k):
                return None
            self.kv[k] = a[2]
            if "EX" in opt:
                self.het[k] = time.time() + int(a[3 + opt.index("EX") + 1])
            return "OK"
        if c == "DEL":
            return int(self.kv.pop(k, None) is not None)
        if c == "EXISTS":
            return int(self._song(k))
        if c == "SADD":
            s = self.kv.setdefault(k, set())
            n = len(s)
            s.update(a[2:])
            return len(s) - n
        if c == "SREM":
            s = self.kv.get(k, set())
            n = len(s)
            s.difference_update(a[2:])
            return n - len(s)
        if c == "SMEMBERS":
            return sorted(self.kv.get(k, set()))
        if c == "INCR":
            if not self._song(k):
                self.kv[k] = "0"
            self.kv[k] = str(int(self.kv[k]) + 1)
            return int(self.kv[k])
        if c == "EVAL":                               # chỉ script so-và-xoá của luu_tru.nha_khoa
            assert a[1] == luu_tru._XOA_NEU_DUNG and str(a[2]) == "1", a
            k, tok = a[3], a[4]
            if self._song(k) and self.kv[k] == tok:
                self.kv.pop(k, None)
                self.het.pop(k, None)
                return 1
            return 0
        if c == "EXPIRE":
            if "NX" in [x.upper() for x in a[3:]] and k in self.het:
                return 0
            self.het[k] = time.time() + int(a[2])
            return 1
        raise AssertionError(f"lệnh chưa giả lập: {a}")

    def xu_ly(self, req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content)
        if req.url.path.endswith("/pipeline"):
            return httpx.Response(200, json=[{"result": self.chay(l)} for l in body])
        return httpx.Response(200, json={"result": self.chay(body)})


@pytest.fixture
def rg(monkeypatch, tmp_path):
    monkeypatch.setenv("DULICH_KHO", "redis")
    monkeypatch.setenv("KV_REST_API_URL", "https://gia.upstash.io")
    monkeypatch.setenv("KV_REST_API_TOKEN", "t")
    # đường dẫn trỏ vào thư mục KHÔNG tồn tại: lỡ đụng đĩa là lộ ngay
    goc = tmp_path / "khong_duoc_tao"
    for ten, p in [("DU_LIEU", goc), ("SAN_PHAM", goc / "san_pham"), ("TIEN_DO", goc / "tien_do"),
                   ("BAN", goc / "ban"), ("NHOM", goc / "nhom")]:
        monkeypatch.setattr(kho, ten, p)
    g = RedisGia()
    r = luu_tru._Redis()
    r.c = httpx.Client(transport=httpx.MockTransport(g.xu_ly))
    monkeypatch.setitem(luu_tru._R, "r", r)
    yield g
    assert not goc.exists(), "chế độ Redis mà vẫn ghi ra đĩa"


GT = {"ten": "Bài", "ket": "Hết", "nut": [{"id": "n01", "bot": "Nói: Hi.", "muc_tieu": "Hi."},
                                           {"id": "n02", "bot": "Nói: Bye.", "muc_tieu": "Bye."}]}


def test_san_pham_ban_tien_do_qua_redis(rg):
    kho.seed()                                        # nạp giaotrinh.json + khoá kiến thức mẫu từ ĐĨA vào Redis
    assert {d["ma"] for d in kho.ds_san_pham()} == {"EN-DL", "TC-CB", "YT-01"}
    assert kho.doc_nhom("EN")["khoi"] and kho.doc_nhom("YT")["khoi"]
    assert kho.doc_sp("TC-CB")["ban"] == 1 and kho.doc_ban("YT-01", 1)["giaotrinh"]["nut"]
    kho.seed()                                        # lần khởi động lạnh thứ hai: không nạp lại
    assert len(kho.ds_san_pham()) == 3
    kho.ghi_sp({"ma": "EN-R", "ten": "Redis", "giaotrinh": GT})
    kho.xuat_ban("EN-R")
    gt, ban, _ = kho.giao_trinh_cho("Bé An", "EN-R")
    assert ban == 1 and gt["nut"][0]["id"] == "n01"
    kho.ghim_ban("Bé An", "EN-R", 1)
    kho.ghi_td("Bé An", "EN-R", 1, False, luot={"nut": "n01", "nhan": "dung"})
    kho.cap_nhat_hoc("Bé An", "EN-R", "n01", "dung")
    td = kho.doc_td("Bé An", "EN-R")
    assert td["nut_i"] == 1 and td["ban"] == 1 and td["nang_luc"]["n01"] == "da_dat"
    assert [d["ten"] for d in kho.ds_td("EN-R")] == ["Bé An"]
    # sửa rồi xuất bản lại: học viên đang học dở vẫn ở bản 1
    sp = kho.doc_sp("EN-R")
    sp["giaotrinh"]["ten"] = "Bài mới"
    kho.ghi_sp(sp)
    kho.xuat_ban("EN-R")
    assert kho.giao_trinh_cho("Bé An", "EN-R")[0]["ten"] == "Bài"
    co, n = kho.xoa_sp("EN-R")
    assert co and n == 1 and kho.doc_sp("EN-R") is None and not kho.ds_td("EN-R")
    assert "EN-R" not in [d["ma"] for d in kho.ds_san_pham()]


def test_hoc_vien_va_ma_qua_redis(rg):
    d = kho.tao_hv("Bé An")
    assert kho.hv_tu_ma(d["ma"])[0] == d["id"]
    moi = kho.doi_ma(d["id"])["ma"]
    assert kho.hv_tu_ma(d["ma"])[0] is None and kho.hv_tu_ma(moi)[0] == d["id"]
    assert [x["ten"] for x in kho.ds_hv()] == ["Bé An"] and kho.bang_ten() == {d["id"]: "Bé An"}


def test_quyen_canh_bao_cau_hinh_qua_redis(rg):
    kho.ghi_cau_hinh({"siet_quyen": True})
    assert kho.co_quyen("An", "X")[0] is False
    kho.ghi_quyen("An", [{"ma": "X"}])
    assert kho.co_quyen("An", "X")[0] is True
    kho.them_canh_bao("al_b09", "Chậm", "4000 ms", "An", "X")
    assert kho.ds_canh_bao()[0]["ma"] == "al_b09"
    kho.dong_canh_bao(0)
    assert kho.ds_canh_bao()[0]["trang_thai"] == "da_xu_ly"


def test_bo_dem_co_han(rg):
    assert luu_tru.dat_neu_chua("ma:1", 60) is True
    assert luu_tru.dat_neu_chua("ma:1", 60) is False
    assert [luu_tru.dem("sai:x", 60) for _ in range(3)] == [1, 2, 3]
    assert luu_tru.doc_so("sai:x") == 3


def test_ds_tien_do_mot_vong_mang(rg):
    """ds_td đọc N tiến độ bằng MGET, không phải N lần GET — admin mở bảng Tiến độ là đọc hết."""
    kho.ghi_sp({"ma": "EN-R", "ten": "R", "giaotrinh": GT})
    for i in range(20):
        kho.ghi_td(f"hv{i}", "EN-R", 0, False)
    truoc = rg.so_lenh
    assert len(kho.ds_td("EN-R")) == 20
    assert rg.so_lenh - truoc < 10


def test_khoa_token_so_va_xoa_qua_redis(rg):
    """Chế độ Redis: lấy bằng SET NX EX (token), nhả bằng EVAL so-và-xoá — token lạ/khoá hết hạn đã thuộc người khác không bị gỡ."""
    a = luu_tru.lay_khoa("khoa:r")
    assert a and luu_tru.lay_khoa("khoa:r") is None
    assert luu_tru.nha_khoa("khoa:r", "token-la") is False and rg.kv["he:khoa:r"] == a
    rg.het["he:khoa:r"] = time.time() - 1                    # A treo quá hạn
    b = luu_tru.lay_khoa("khoa:r")
    assert b and b != a
    assert luu_tru.nha_khoa("khoa:r", a) is False             # A nhả muộn: khoá của B còn nguyên
    assert luu_tru.lay_khoa("khoa:r") is None
    assert luu_tru.nha_khoa("khoa:r", b) is True and "he:khoa:r" not in rg.kv
    with luu_tru.khoa("r2"):
        assert luu_tru.lay_khoa("khoa:r2") is None
    assert "he:khoa:r2" not in rg.kv
