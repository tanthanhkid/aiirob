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

HERE = pathlib.Path(__file__).parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765


def trang(conn, request):
    if request.path.startswith("/ws"):
        return None                                   # nâng cấp lên WebSocket
    body = (HERE / "index.html").read_bytes()
    return Response(HTTPStatus.OK, "OK", Headers({"Content-Type": "text/html; charset=utf-8",
                                                  "Content-Length": str(len(body))}), body)


async def ket_noi(ws):
    phien = None
    async for msg in ws:
        try:
            if isinstance(msg, bytes):
                if phien is None:
                    continue
                noi, do, bot, mp3, het = await phien.luot(wav=msg)
                await ws.send(json.dumps({"type": "nguoi", "text": noi}))
            else:
                m = json.loads(msg)
                if m.get("type") == "bat_dau":
                    phien = engine.Phien()
                    bot, mp3 = await phien.bat_dau()
                    await ws.send(json.dumps(bot)); await ws.send(mp3)
                    continue
                if m.get("type") == "chu" and phien is not None:
                    noi, do, bot, mp3, het = await phien.luot(chu=m["text"])
                    await ws.send(json.dumps({"type": "nguoi", "text": noi}))
                else:
                    continue
            await ws.send(json.dumps(do)); await ws.send(json.dumps(bot)); await ws.send(mp3)
            if het:
                await ws.send(json.dumps({"type": "ket_thuc"}))
        except Exception as e:
            if phien:
                phien.log("LOI", repr(e))
            await ws.send(json.dumps({"type": "trang_thai", "text": f"Lỗi: {e}"}))


async def main():
    async with serve(ket_noi, "0.0.0.0", PORT, process_request=trang, max_size=20 * 1024 * 1024):
        print(f"mở http://127.0.0.1:{PORT}/   (log: log/phien-*.txt)")
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
