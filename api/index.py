"""Hàm Python của Vercel: mọi đường dẫn (HTTP lẫn WebSocket) được `vercel.json` viết lại về đây.

Không để Vercel tự dò `server.py`: dự án không phải FastAPI/Flask nên preset "Other" không
nhận — build báo READY mà mọi đường đều 404 (đã cắn khi làm plugin ChatGPT)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server import app  # noqa: E402,F401
