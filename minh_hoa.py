"""Ảnh minh hoạ từng bước onboarding (Thanh 18/10: «vừa nhìn hướng dẫn vừa nhìn minh hoạ hình dung được bước cần làm»).

Ảnh vẽ bằng ChatGPT/Gemini, nén webp 1200×900 (4:3), nằm ở `lp/mh-<mã>.webp` (Vercel phục vụ tĩnh). Chữ hướng dẫn
nằm NGOÀI ảnh — ảnh AI hay viết sai chữ. `CO` liệt kê mã đã có ảnh: thêm ảnh thì thêm mã vào đây (hàm Vercel không
mang thư mục lp/ theo nên không dò được bằng exists()); mã chưa có ảnh thì bước đó không hiện khung, không vỡ."""
import html

CO: set[str] = set()

# công cụ → tiền tố mã ảnh từng bước (cg-1, cg-2, …)
TIEN_TO = {"chatgpt": "cg", "claude": "cl", "claude_code": "cc", "codex": "cx", "openclaw": "oc", "khac": "kh"}


def anh(ma: str, alt: str) -> str:
    if ma not in CO:
        return ""
    return (f'<figure class="minh-hoa"><img src="/lp/mh-{ma}.webp" alt="{html.escape(alt)}" width="1200" height="900" '
            'loading="lazy" decoding="async"></figure>')


def buoc(cc: str, so: int, alt: str) -> str:
    return anh(f"{TIEN_TO.get(cc, 'kh')}-{so}", alt)
