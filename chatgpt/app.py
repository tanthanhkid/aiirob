"""Ứng dụng ASGI. Trên Vercel đi qua `api/index.py` (xem đó vì sao). Chạy trên máy:

    cd chatgpt && ../.venv/bin/uvicorn app:app --port 8878

`/mcp` chạy STATELESS và dựng bộ quản lý phiên NGAY TRONG từng request, không nhờ lifespan
của Starlette: serverless không bảo đảm lifespan chạy, mà thiếu nó thì SDK báo "Task group
is not initialized" ở request đầu tiên. Stateless nên dựng mới mỗi lần cũng không mất gì.
"""
import json
import logging
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp.server.streamable_http_manager import StreamableHTTPSessionManager  # noqa: E402
from mcp.server.transport_security import TransportSecuritySettings  # noqa: E402
from starlette.applications import Starlette  # noqa: E402
from starlette.responses import JSONResponse, PlainTextResponse, RedirectResponse  # noqa: E402
from starlette.routing import Route  # noqa: E402

import cong_cu  # noqa: E402
import oauth  # noqa: E402

log = logging.getLogger("chatgpt")
logging.basicConfig(level=logging.INFO, format="%(message)s")


def _an_danh(hv: str) -> str:
    return oauth.bam("hv:" + hv)[:10]


class McpApp:
    """Lớp chứ không phải hàm: Starlette coi hàm là endpoint nhận `Request`, còn đối tượng
    gọi được thì coi là ứng dụng ASGI. Không dùng `Mount("/mcp")` vì Mount chuyển hướng
    `/mcp` → `/mcp/` bằng 307, mà client MCP POST vào đúng `/mcp`."""

    async def __call__(self, scope, receive, send):
        await mcp_asgi(scope, receive, send)


async def mcp_asgi(scope, receive, send):
    tieu_de = dict(scope.get("headers") or []).get(b"authorization", b"").decode("latin-1")
    nguoi = oauth.xac_thuc_bearer(tieu_de)
    if not nguoi:
        loi = ("invalid_token", "Token expired or invalid") if tieu_de else (None, None)
        r = JSONResponse({"error": loi[0] or "unauthorized"}, 401,
                         headers={"WWW-Authenticate": oauth.thach_thuc(*loi)})
        await r(scope, receive, send)
        return
    t0 = time.monotonic()
    tok = cong_cu.NGUOI.set({"hv": nguoi["hv"], "sp": nguoi["sp"]})
    try:
        # Chặn DNS rebinding của SDK kiểm Host theo danh sách; đứng sau Vercel với tên miền
        # riêng thì Host là tên miền đó, còn bảo vệ thật đã là Bearer token ở trên.
        mgr = StreamableHTTPSessionManager(
            app=cong_cu.mcp._lowlevel_server, json_response=True, stateless=True,
            security_settings=TransportSecuritySettings(enable_dns_rebinding_protection=False))
        async with mgr.run():
            await mgr.handle_request(scope, receive, send)
    finally:
        cong_cu.NGUOI.reset(tok)
        # Log có cấu trúc, KHÔNG có nội dung câu nói hay tên thật — chỉ băm
        log.info(json.dumps({"su_kien": "mcp", "hv": _an_danh(nguoi["hv"]), "sp": nguoi["sp"],
                             "ms": int((time.monotonic() - t0) * 1000)}))


def suc_khoe(_req):
    return PlainTextResponse("ok")


def trang_chu(_req):
    return RedirectResponse("/healthz")


app = Starlette(routes=[
    Route("/healthz", suc_khoe),
    Route("/", trang_chu),
    Route("/.well-known/oauth-protected-resource", oauth.metadata_resource),
    Route("/.well-known/oauth-protected-resource/mcp", oauth.metadata_resource),   # RFC 9728 kiểu nối đuôi
    Route("/.well-known/oauth-authorization-server", oauth.metadata_as),
    Route("/register", oauth.dang_ky, methods=["POST"]),
    Route("/authorize", oauth.uy_quyen, methods=["GET", "POST"]),
    Route("/token", oauth.doi_token, methods=["POST"]),
    Route("/mcp", McpApp(), methods=["GET", "POST", "DELETE"]),
])
