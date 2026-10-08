"""Đẩy dữ liệu từ đĩa (`du_lieu/`) lên Redis — một lần khi chuyển backend lên Vercel,
hoặc khi dựng lại kho ở chỗ mới.

    DULICH_KHO=redis KV_REST_API_URL=… KV_REST_API_TOKEN=… .venv/bin/python scripts/day_len_redis.py

Đi qua CHÍNH `luu_tru` mà backend dùng, nên khoá và chỉ mục giống hệt lúc chạy. Ghi đè khoá
trùng tên; khoá có trên Redis mà không có trên đĩa thì để nguyên (không xoá gì).
"""
import pathlib
import sys

GOC = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

import luu_tru  # noqa: E402

if luu_tru.che_do() != "redis":
    sys.exit("Đặt DULICH_KHO=redis (và KV_REST_API_URL / KV_REST_API_TOKEN) trước đã.")

DU_LIEU = GOC / "du_lieu"
n = 0
for p in sorted(DU_LIEU.rglob("*.json")):
    rel = p.relative_to(DU_LIEU)
    if rel.parts[0].startswith("_"):          # `_dem/`: bộ đếm chống dò mã của máy này, không mang theo
        continue
    luu_tru.ghi(p, DU_LIEU, p.read_text())
    n += 1
    print("dl:", rel)
print(f"→ {n} tệp dữ liệu")
