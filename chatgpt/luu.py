"""Nơi lưu có trạng thái: tiến độ học viên, mã OAuth đã dùng, bộ đếm chống dò mã.

Hai bản, cùng giao diện:
- **Redis REST (Upstash)** khi có `KV_REST_API_URL` + `KV_REST_API_TOKEN` (tên biến mà
  Vercel Marketplace bơm vào) hoặc `UPSTASH_REDIS_REST_URL` + `UPSTASH_REDIS_REST_TOKEN`.
- **Thư mục JSON** cho chạy trên máy (`CHATGPT_LUU`, mặc định `chatgpt/.luu/`).

Trên Vercel mà thiếu Redis thì NỔ, không lùi về thư mục: filesystem ở đó chỉ ghi được
`/tmp`, mất theo từng instance — tiến độ "lưu thành công" rồi biến mất ở lượt sau, và bộ
chống dò mã đếm riêng mỗi instance nên thực chất không chặn gì.
"""
import json
import os
import pathlib
import time

import httpx


class LoiLuu(RuntimeError):
    pass


class RedisLuu:
    def __init__(self, url: str, token: str):
        self.url, self.token = url.rstrip("/"), token

    async def _lenh(self, *args):
        async with httpx.AsyncClient(timeout=4) as c:
            r = await c.post(self.url, json=list(args), headers={"Authorization": f"Bearer {self.token}"})
        if r.status_code != 200:
            raise LoiLuu(f"Redis trả {r.status_code}")
        return r.json().get("result")

    async def doc(self, khoa: str) -> dict | None:
        v = await self._lenh("GET", khoa)
        return json.loads(v) if v else None

    async def ghi(self, khoa: str, d: dict, ttl: int | None = None):
        if ttl:
            await self._lenh("SET", khoa, json.dumps(d, ensure_ascii=False), "EX", ttl)
        else:
            await self._lenh("SET", khoa, json.dumps(d, ensure_ascii=False))

    async def dat_neu_chua(self, khoa: str, ttl: int) -> bool:
        """SET NX: True nếu khoá chưa từng có — dùng cho mã OAuth chỉ đổi được một lần."""
        return await self._lenh("SET", khoa, "1", "NX", "EX", ttl) == "OK"

    async def dem(self, khoa: str, ttl: int) -> int:
        n = await self._lenh("INCR", khoa)
        if n == 1:
            await self._lenh("EXPIRE", khoa, ttl)
        return int(n)

    async def doc_so(self, khoa: str) -> int:
        return int(await self._lenh("GET", khoa) or 0)


class TepLuu:
    """Một file JSON mỗi khoá. Chỉ để chạy trên máy và chạy test."""

    def __init__(self, thu_muc: pathlib.Path):
        self.d = thu_muc
        self.d.mkdir(parents=True, exist_ok=True)

    def _p(self, khoa: str) -> pathlib.Path:
        return self.d / (khoa.replace(":", "__").replace("/", "_") + ".json")

    def _doc_tho(self, khoa: str):
        p = self._p(khoa)
        if not p.exists():
            return None
        v = json.loads(p.read_text())
        if v.get("het") and v["het"] < time.time():
            p.unlink(missing_ok=True)
            return None
        return v

    def _ghi_tho(self, khoa: str, gia_tri, ttl: int | None):
        p = self._p(khoa)
        tam = p.with_suffix(".tam")
        tam.write_text(json.dumps({"v": gia_tri, "het": time.time() + ttl if ttl else None}, ensure_ascii=False))
        os.replace(tam, p)

    async def doc(self, khoa: str) -> dict | None:
        v = self._doc_tho(khoa)
        return v["v"] if v else None

    async def ghi(self, khoa: str, d: dict, ttl: int | None = None):
        self._ghi_tho(khoa, d, ttl)

    async def dat_neu_chua(self, khoa: str, ttl: int) -> bool:
        if self._doc_tho(khoa):
            return False
        self._ghi_tho(khoa, 1, ttl)
        return True

    async def dem(self, khoa: str, ttl: int) -> int:
        v = self._doc_tho(khoa)
        n = (v["v"] if v else 0) + 1
        self._ghi_tho(khoa, n, int(v["het"] - time.time()) if v and v.get("het") else ttl)
        return n

    async def doc_so(self, khoa: str) -> int:
        v = self._doc_tho(khoa)
        return int(v["v"]) if v else 0


_LUU = {}


def luu():
    if "x" not in _LUU:
        url = os.environ.get("KV_REST_API_URL") or os.environ.get("UPSTASH_REDIS_REST_URL")
        tok = os.environ.get("KV_REST_API_TOKEN") or os.environ.get("UPSTASH_REDIS_REST_TOKEN")
        if url and tok:
            _LUU["x"] = RedisLuu(url, tok)
        elif os.environ.get("VERCEL"):
            raise LoiLuu("Chưa nối Redis: trên Vercel phải có KV_REST_API_URL + KV_REST_API_TOKEN")
        else:
            _LUU["x"] = TepLuu(pathlib.Path(os.environ.get("CHATGPT_LUU")
                                            or pathlib.Path(__file__).resolve().parent / ".luu"))
    return _LUU["x"]
