"""Đọc ảnh chụp sản phẩm (`du_lieu/san_pham.json`, do `xuat.py` sinh) — chỉ đọc."""
import json
import os
import pathlib

_CACHE: dict = {}


def _duong() -> pathlib.Path:
    return pathlib.Path(os.environ.get("CHATGPT_DU_LIEU")
                        or pathlib.Path(__file__).resolve().parent / "du_lieu" / "san_pham.json")


def _tai() -> dict:
    p = _duong()
    if _CACHE.get("p") != p:
        # Thiếu file là lỗi deploy (quên chạy xuat.py), phải nổ to ở đây: trả danh sách rỗng
        # thì trang đăng nhập hiện "chưa có bài nào" và trông như admin chưa xuất bản gì.
        _CACHE.update(p=p, d=json.loads(p.read_text()))
    return _CACHE["d"]


def ds_san_pham() -> list[dict]:
    return [{"ma": s["ma"], "ten": s["ten"], "so_nut": len(s["ban"][str(s["ban_moi"])]["nut"])}
            for s in _tai()["san_pham"]]


def doc(ma: str) -> dict | None:
    return next((s for s in _tai()["san_pham"] if s["ma"] == ma), None)


def chon_ban(sp: dict, td: dict | None) -> int:
    """Luật ghim của `kho.giao_trinh_cho`: học dở bản nào thì học tiếp bản đó; học xong
    (hoặc bản ghim không còn trong ảnh chụp) thì lên bản mới nhất."""
    ghim = (td or {}).get("ban") or 0
    if ghim and not (td or {}).get("xong") and str(ghim) in sp["ban"]:
        return ghim
    return sp["ban_moi"]


def giao_trinh(sp: dict, ban: int) -> dict:
    return sp["ban"][str(ban)]


def nut(gt: dict, nut_id: str) -> tuple[int, dict | None]:
    for i, n in enumerate(gt["nut"]):
        if n["id"] == nut_id:
            return i, n
    return -1, None
