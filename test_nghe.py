"""Test `nghe.py` — chữ cuối của lượt đã kết (KHOP_TAM / hết giờ chờ) KHÔNG được dồn sang lượt kế (#96).
Kênh Live giả: không mạng, ta tự đẩy sự kiện vào `_doc`."""
import asyncio
import json

import nghe


class WsGia:
    def __init__(self):
        self.q = asyncio.Queue()
        self.gui = []

    async def send(self, m):
        self.gui.append(json.loads(m))

    def __aiter__(self):
        return self

    async def __anext__(self):
        return json.dumps(await self.q.get())


def tam(t):
    return {"serverContent": {"interimInputTranscription": {"text": t}}}


def cuoi(t):
    return {"serverContent": {"inputTranscription": {"text": t}}}


async def xong():
    for _ in range(5):
        await asyncio.sleep(0)


async def dung_kenh():
    n = nghe.NgheLive(lambda *a: None)
    n.ws = WsGia()
    n.doc_task = asyncio.create_task(n._doc())
    return n


def chay(coro):
    return asyncio.run(coro)


def test_khop_tam_chu_cuoi_ve_muon_khong_dinh_sang_luot_sau():
    async def f():
        n = await dung_kenh()
        await n.day(b"\0\0")
        await n.ws.q.put(tam("I am six")); await xong()
        chu, ms, cach = await n.ket_thuc(khop=lambda c: "six" in c)
        assert chu == "I am six" and ms == 0.0 and cach.startswith("khớp")
        await n.ws.q.put(cuoi("I am six.")); await xong()      # chữ cuối cũ về muộn, trước audio mới
        await n.day(b"\0\0")
        await n.ws.q.put(tam("red")); await xong()
        await n.ws.q.put(cuoi("red")); await xong()
        chu, _, _ = await n.ket_thuc()
        assert chu == "red"
    chay(f())


def test_chu_cuoi_cu_ve_sau_khi_luot_moi_da_mo():
    async def f():
        n = await dung_kenh()
        await n.day(b"\0\0")
        await n.ws.q.put(tam("I am six")); await xong()
        await n.ket_thuc(khop=lambda c: True)
        await n.day(b"\0\0")                                    # lượt mới mở TRƯỚC khi chữ cuối cũ về
        await n.ws.q.put(cuoi("I am six.")); await xong()
        await n.ws.q.put(cuoi("red")); await xong()
        chu, _, _ = await n.ket_thuc()
        assert chu == "red"
    chay(f())


def test_het_gio_cho_chu_cuoi_ve_muon_cung_bi_bo():
    async def f():
        n = await dung_kenh()
        await n.day(b"\0\0")
        await n.ws.q.put(tam("hello")); await xong()
        chu, _, cach = await n.ket_thuc(cho_toi_da=0.05)
        assert chu == "hello" and cach.startswith("hết")
        await n.ws.q.put(cuoi("hello there")); await xong()
        await n.day(b"\0\0")
        await n.ws.q.put(cuoi("red")); await xong()
        chu, _, _ = await n.ket_thuc()
        assert chu == "red"
    chay(f())


def test_luot_thuong_van_chay_khong_mat_chu():
    async def f():
        n = await dung_kenh()
        for cau in ("one two", "three"):
            await n.day(b"\0\0")
            await n.ws.q.put(tam(cau)); await xong()
            await n.ws.q.put(cuoi(cau)); await xong()
            chu, _, cach = await n.ket_thuc()
            assert chu == cau and cach.startswith("chữ cuối")
    chay(f())


def test_cau_ngan_van_cho_chu_cuoi():
    """ACTIVITY_START có, chữ tạm chưa về lúc thả nút: vẫn chờ chữ cuối (bẫy câu 2-3 chữ)."""
    async def f():
        n = await dung_kenh()
        await n.day(b"\0\0")
        await n.ws.q.put({"voiceActivity": {"type": "ACTIVITY_START"}}); await xong()
        asyncio.get_running_loop().call_later(0.05, n.ws.q.put_nowait, cuoi("red"))
        chu, ms, cach = await n.ket_thuc()
        assert chu == "red" and cach == "chữ cuối" and ms > 0
    chay(f())


def test_chu_cuoi_cu_khong_bao_gio_ve_thi_het_han():
    async def f():
        n = await dung_kenh()
        await n.day(b"\0\0")
        await n.ws.q.put(tam("I am six")); await xong()
        await n.ket_thuc(khop=lambda c: True)
        n.cu_den = 0.0                                          # quá hạn
        await n.day(b"\0\0")
        await n.ws.q.put(cuoi("red")); await xong()
        chu, _, _ = await n.ket_thuc()
        assert chu == "red"
    chay(f())
