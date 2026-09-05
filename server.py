"""WebSocket + trang tĩnh trên cùng một cổng. Giao thức: README.md."""
import asyncio
import json
import pathlib
import sys
from http import HTTPStatus

from websockets.asyncio.server import serve
from websockets.datastructures import Headers
from websockets.http11 import Response

import engine
import nghe

HERE = pathlib.Path(__file__).parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8877


def trang(conn, request):
    if request.path.startswith("/ws"):
        return None                                   # nâng cấp lên WebSocket
    body = (HERE / "index.html").read_bytes()
    return Response(HTTPStatus.OK, "OK", Headers({"Content-Type": "text/html; charset=utf-8",
                                                  "Content-Length": str(len(body))}), body)


class KetNoi:
    """Một trình duyệt = một phiên học + một kênh nghe + một bộ canh im lặng."""

    def __init__(self, ws):
        self.ws = ws
        self.phien = self.tai = self.canh = None
        self.nut_cu = 0                 # nút đang học lúc tạm nghỉ, để mở lại đúng chỗ
        self.dang_luot = False          # lượt đang được xử lý → bỏ het_noi tới muộn

    async def gui(self, *msgs):
        for m in msgs:
            await self.ws.send(m if isinstance(m, bytes) else json.dumps(m))

    # ---- canh im lặng ------------------------------------------------------

    def canh_im_lang(self):
        self.thoi_canh()
        self.canh = asyncio.create_task(self._canh())

    def thoi_canh(self):
        if self.canh:
            self.canh.cancel()
            self.canh = None

    async def _canh(self):
        await asyncio.sleep(engine.NHAC_SAU)
        await self.gui(*await self.phien.nhac())
        await asyncio.sleep(engine.TAM_NGHI_SAU - engine.NHAC_SAU)
        self.nut_cu = self.phien.i          # ghi TRƯỚC mọi await: bat_dau tới giữa lúc TTS là huỷ task này
        phien, tai = self.phien, self.tai
        self.phien = self.tai = None
        await self.gui(*await phien.tam_nghi(), {"type": "tam_nghi"})
        await tai.dong()

    # ---- lượt --------------------------------------------------------------

    async def tra_loi(self, noi, stt_ms=0.0, stt_cach="gõ chữ"):
        noi, do, bot, mp3, het, them = await self.phien.luot(noi, stt_ms, stt_cach)
        await self.gui({"type": "nguoi", "text": noi}, do, bot, mp3)
        if them is not None:                             # đường đầy đủ: các câu trả lời nối sau câu đệm
            async for text, mp3 in them:
                await self.gui({"type": "bot_them", "text": text}, mp3)
            await self.gui({"type": "bot_het"})
        if het:
            await self.gui({"type": "ket_thuc"})

    async def ket_luot(self, cach_ket):
        """Kết lượt từ het_noi của trình duyệt HOẶC từ chữ tạm đã khớp (server tự kết)."""
        if self.dang_luot:
            return
        self.dang_luot = True
        try:
            noi, stt_ms, cach = await self.tai.ket_thuc(khop=self.phien.khop_chuoi)
            if not noi:
                self.phien.log("STT", "không nghe được gì", cach)
                await self.gui({"type": "trang_thai", "text": "Không nghe được, thử lại nhé"})
                return
            await self.tra_loi(noi, stt_ms, f"{cach}; {cach_ket}")
        finally:
            self.dang_luot = False

    async def chu_tam(self, t):
        """Chữ tạm về trong lúc bé còn nói. Khớp câu mục tiêu rồi thì kết lượt NGAY —
        đây là lớp kết thúc mà chỉ concept này có: không chờ lặng 800 ms, không chờ thả nút."""
        await self.gui({"type": "nguoi_tam", "text": t})
        if not self.dang_luot and self.phien.khop_chuoi(t) is not None:
            self.phien.log("KHOP_TAM", self.phien.nut()["id"], f"«{t}»", "kết lượt sớm")
            await self.gui({"type": "nghe_xong"})
            asyncio.create_task(self.ket_luot("chữ tạm khớp, server kết sớm"))

    async def xu_ly(self, msg):
        if isinstance(msg, bytes):                       # một khối PCM16 16 kHz đang nói
            # KHÔNG dừng đếm im lặng ở đây: VAD trình duyệt kích nhầm mỗi 20-40 s trong phòng im,
            # và mỗi lần như vậy từng xoá bộ đếm nên 10 s nhắc không bao giờ tới. Chỉ tin
            # ACTIVITY_START của Gemini (xem `on_tieng`).
            if self.tai is not None:
                await self.tai.day(msg)
            return
        m = json.loads(msg)
        loai = m.get("type")
        if loai == "bat_dau":
            self.thoi_canh()
            if self.tai is not None:
                await self.tai.dong()
            if self.phien is not None:
                self.nut_cu = self.phien.i
            self.phien = engine.Phien(bat_dau_tu=self.nut_cu if m.get("tiep") else 0)
            self.tai = nghe.NgheLive(self.phien.log, on_tam=self.chu_tam, on_tieng=self.thoi_canh)
            asyncio.create_task(self.tai.mo())           # mở kênh nghe trong lúc bot chào
            await self.gui(*await self.phien.bat_dau())
        elif self.phien is None:
            return
        elif loai == "het_noi":
            await self.ket_luot("trình duyệt báo lặng")
        elif loai == "huy_noi":
            await self.tai.huy()
        elif loai == "chu":
            self.thoi_canh()
            await self.tra_loi(m["text"])
        elif loai == "bot_xong":                         # bot nói xong → bắt đầu đếm im lặng
            if self.canh is not None and not self.canh.done():
                return                                   # bot_xong của chính câu NHẮC: đừng đếm lại từ đầu
            self.phien.log("BOT_XONG", self.phien.nut()["id"], f"đếm im lặng: nhắc sau {engine.NHAC_SAU} s, nghỉ sau {engine.TAM_NGHI_SAU} s")
            self.canh_im_lang()
        elif loai == "ngat":
            self.phien.log("NGAT", self.phien.nut()["id"], f"bé bấm ngắt lúc bot đọc tới {m.get('giay', '?')} s", "mở mic ngay")
            self.canh_im_lang()

    async def chay(self):
        try:
            async for msg in self.ws:
                try:
                    await self.xu_ly(msg)
                except Exception as e:
                    if self.phien:
                        self.phien.log("LOI", repr(e))
                    await self.gui({"type": "trang_thai", "text": f"Lỗi: {e}"})
        finally:
            self.thoi_canh()
            if self.tai is not None:
                await self.tai.dong()


async def main():
    async with serve(lambda ws: KetNoi(ws).chay(), "0.0.0.0", PORT, process_request=trang,
                     max_size=20 * 1024 * 1024):
        print(f"mở http://127.0.0.1:{PORT}/   (log: log/phien-*.txt)")
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
