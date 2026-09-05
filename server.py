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


async def ket_noi(ws):
    phien = tai = None

    async def gui(*msgs):
        for m in msgs:
            await ws.send(m if isinstance(m, bytes) else json.dumps(m))

    async def tra_loi(noi, stt_ms=0.0, stt_cach="gõ chữ"):
        noi, do, bot, mp3, het = await phien.luot(noi, stt_ms, stt_cach)
        await gui({"type": "nguoi", "text": noi}, do, bot, mp3)
        if het:
            await gui({"type": "ket_thuc"})

    try:
        async for msg in ws:
            try:
                if isinstance(msg, bytes):                       # một khối PCM16 16 kHz đang nói
                    if tai is not None:
                        await tai.day(msg)
                    continue
                m = json.loads(msg)
                loai = m.get("type")
                if loai == "bat_dau":
                    if tai is not None:
                        await tai.dong()
                    phien = engine.Phien()
                    tai = nghe.NgheLive(phien.log, on_tam=lambda t: gui({"type": "nguoi_tam", "text": t}))
                    asyncio.create_task(tai.mo())                # mở kênh nghe trong lúc bot chào
                    bot, mp3 = await phien.bat_dau()
                    await gui(bot, mp3)
                elif phien is None:
                    continue
                elif loai == "het_noi":
                    noi, stt_ms, cach = await tai.ket_thuc(khop=phien.khop_chuoi)
                    if not noi:
                        phien.log("STT", "không nghe được gì")
                        await gui({"type": "trang_thai", "text": "Không nghe được, thử lại nhé"})
                        continue
                    await tra_loi(noi, stt_ms, cach)
                elif loai == "huy_noi":
                    await tai.huy()
                elif loai == "chu":
                    await tra_loi(m["text"])
            except Exception as e:
                if phien:
                    phien.log("LOI", repr(e))
                await gui({"type": "trang_thai", "text": f"Lỗi: {e}"})
    finally:
        if tai is not None:
            await tai.dong()


async def main():
    async with serve(ket_noi, "0.0.0.0", PORT, process_request=trang, max_size=20 * 1024 * 1024):
        print(f"mở http://127.0.0.1:{PORT}/   (log: log/phien-*.txt)")
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
