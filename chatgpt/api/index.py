"""Hàm Python của Vercel. Mọi đường dẫn được `vercel.json` viết lại về đây.

Vì sao không để Vercel tự nhận `app.py`: project không phải FastAPI/Flask nên preset "Other"
không dò ra, deploy xong mọi đường đều 404 mà build vẫn báo READY."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app  # noqa: E402,F401
