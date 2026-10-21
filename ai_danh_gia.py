"""AI đánh giá / tóm tắt tuần cho phụ huynh — NGOẠI LỆ DUY NHẤT máy chủ gọi AI (Thanh 20/10/2026 17:2x, xem CLAUDE.md).

Chỉ gia đình Premium (`la_premium`), model rẻ (mặc định Gemini Flash-Lite), giới hạn lượt/tháng mỗi phụ huynh.
Env (đặt trên Vercel, không ghi vào repo):
  AI_API_KEY      khoá của provider. THIẾU ⇒ tính năng ẩn hẳn (`bat()` False, API trả 404 `chua_bat`).
  AI_PROVIDER     gemini (mặc định) | anthropic
  AI_MODEL        mặc định gemini-2.5-flash-lite / claude-haiku-4-5
  AI_LUOT_THANG   mặc định 30 lượt/phụ huynh/tháng

Đầu vào chỉ là số liệu học đã lưu (khoá, ngày x/y, số câu đúng/sai, năng lực, lỗi hay mắc, điểm cuối bài). KHÔNG gửi tên con
(thay bằng «Con»). Kết quả lưu theo con + tuần ISO: bấm lại trong tuần trả bản đã lưu, không tốn lượt. Không log header khoá
(bài học `x-goog-api-key` lộ log Vercel).

Lưu (qua `kho`, chạy cả tệp JSON lẫn Redis):
  ai_dg/<hv>__<YYYY-Www>.json   {tuan, van_ban, model, luc}
  ai_luot/<chu>__<YYYY-MM>.json {n}
"""
import datetime as dt
import json
import logging
import os

import httpx

import kho
import luu_tru

MODEL_MAC_DINH = {"gemini": "gemini-2.5-flash-lite", "anthropic": "claude-haiku-4-5"}
VN = dt.timezone(dt.timedelta(hours=7))
TOI_DA_CHU = 900                    # cắt câu trả lời quá dài


class LoiAi(Exception):
    def __init__(self, ma: str, msg: str, status: int = 400):
        super().__init__(msg)
        self.ma, self.status = ma, status


def cau_hinh() -> dict:
    nha = (os.environ.get("AI_PROVIDER") or "gemini").strip().lower()
    if nha not in MODEL_MAC_DINH:
        nha = "gemini"
    try:
        luot = max(0, int(os.environ.get("AI_LUOT_THANG") or 30))
    except ValueError:
        luot = 30
    return {"provider": nha, "model": (os.environ.get("AI_MODEL") or "").strip() or MODEL_MAC_DINH[nha], "luot_thang": luot}


def bat() -> bool:
    return bool((os.environ.get("AI_API_KEY") or "").strip())


def la_premium(hv: str) -> bool:
    """Premium = chưa bật thu tiền (mọi gia đình dùng thử, vẫn giới hạn lượt), đang dùng thử, gói còn hạn hoặc được miễn."""
    import thu_tien as tt
    return tt.trang_thai(hv)["trang_thai"] in ("tat", "dung_thu", "hieu_luc", "mien")


def _bay_gio() -> dt.datetime:
    return dt.datetime.now(VN)


def _tuan(t: dt.datetime) -> str:
    y, w, _ = t.isocalendar()
    return f"{y}-W{w:02d}"


def _p_dg(hv: str, tuan: str):
    return kho.DU_LIEU / "ai_dg" / f"{kho.an_toan(hv)}__{tuan}.json"


def _p_luot(chu: str, thang: str):
    return kho.DU_LIEU / "ai_luot" / f"{kho.an_toan(chu)}__{thang}.json"


def _doc(p) -> dict | None:
    try:
        return json.loads(kho._doc(p)) if kho._co(p) else None
    except Exception:
        return None


def ngay_lam_moi(luc: dt.datetime | None = None) -> str:
    """Ngày làm mới lượt theo tháng: ngày 1 tháng sau theo giờ VN, "YYYY-MM-DD" (app hiện «làm mới 01/11»)."""
    t = (luc or _bay_gio()).astimezone(VN)
    return f"{t.year + 1}-01-01" if t.month == 12 else f"{t.year}-{t.month + 1:02d}-01"


def _luot(chu: str) -> dict:
    return {"luotCon": luot_con(chu), "luotThang": cau_hinh()["luot_thang"], "lamMoi": ngay_lam_moi()}


def luot_con(chu: str) -> int:
    d = _doc(_p_luot(chu, _bay_gio().strftime("%Y-%m"))) or {}
    return max(0, cau_hinh()["luot_thang"] - int(d.get("n") or 0))


def _tru_luot(chu: str, so: int = 1):
    p = _p_luot(chu, _bay_gio().strftime("%Y-%m"))
    d = _doc(p) or {}
    kho._ghi_json(p, {"n": max(0, int(d.get("n") or 0) + so)})


def _giu_luot(chu: str) -> bool:
    """Giữ MỘT lượt trước khi gọi AI (kiểm + trừ trong khoá) — Codex P1 #177: kiểm rồi mới gọi, gọi xong mới trừ thì N request song song
    đều qua kiểm và đều gọi nhà cung cấp (tốn tiền AI vượt giới hạn tháng). → False nếu hết lượt."""
    with luu_tru.khoa(f"ai_luot:{chu}"):
        if luot_con(chu) <= 0:
            return False
        _tru_luot(chu)
        return True


def _tra_luot(chu: str):
    """Gọi AI hỏng ⇒ trả lại lượt đã giữ. Khoá bận thì thử lại (tới 3 lần); vẫn hỏng thì ghi log — KHÔNG ném lỗi, để lỗi gốc của lần gọi
    AI tới tay người dùng (master #213 điểm 5: RuntimeError của khoá từng đè lỗi gốc)."""
    for _ in range(3):
        try:
            with luu_tru.khoa(f"ai_luot:{chu}"):
                _tru_luot(chu, -1)
            return
        except RuntimeError:
            continue
        except Exception:
            break
    logging.getLogger(__name__).warning("ai_danh_gia: chưa trả lại được lượt cho %s", chu)


def _diem_an_toan(s: dict) -> dict:
    """Một lần chấm cuối buổi → CHỈ số liệu (danh sách trắng): tổng, đạt, điểm từng tiêu chí, ngày. Bỏ mọi chữ tự do — `dut_ket` (lời con
    tự đúc kết, có thể có tên/chuyện riêng), `dan_chung`, `nhan_xet`, `can_luyen_them` — Codex P1 #177: không gửi chữ của con cho AI."""
    tc = s.get("tieu_chi")
    tc = {str(m): v.get("diem") for m, v in tc.items() if isinstance(v, dict) and isinstance(v.get("diem"), (int, float))} \
        if isinstance(tc, dict) else {}
    out = {"tong": s.get("tong") if isinstance(s.get("tong"), (int, float)) else None, "dat": s.get("dat") is True,
           "ngay": str(s.get("luc") or "")[:10], "tieu_chi": tc}
    return {k: v for k, v in out.items() if v not in (None, "", {})}


# ---------------------------------------------------------------- dữ liệu → prompt

def du_lieu(con: dict) -> list[dict]:
    """Số liệu các khoá con đã học — không tên con, không nội dung câu trả lời, không chữ tự do (`_diem_an_toan`)."""
    import trang_phu_huynh as tph
    x = tph.tien_do_con(con)
    out = []
    for d in x["ds"]:
        if not d.get("da_hoc"):
            continue
        td = kho.doc_td(con["id"], d["ma"])
        luot = td.get("luot") or []
        nl = list((td.get("nang_luc") or {}).values())
        loi = sorted((td.get("loi_hay_mac") or {}).items(), key=lambda kv: -kv[1])[:3]
        out.append({
            "khoa": d["ten"], "dang_hoc": d["ma"] == x["chon"], "xong": bool(d.get("xong")),
            "ngay": d.get("ngay") or 0, "so_ngay": d.get("so_ngay") or 0, "lan_cuoi": d.get("lan_cuoi") or "",
            "cau_dung": sum(1 for l in luot if l.get("nhan") == "dung"),
            "cau_sai": sum(1 for l in luot if l.get("nhan") == "sai"),
            "nang_luc": {k: nl.count(k) for k in ("da_dat", "dang_luyen", "can_on") if nl.count(k)},
            "loi_hay_mac": [k for k, _ in loi],
            "diem_gan_day": [_diem_an_toan(s) for s in (td.get("diem") or [])[-3:] if isinstance(s, dict)],
        })
    return out


PROMPT = """Bạn là trợ lý học tập của AiiLab, viết nhận xét tuần cho PHỤ HUYNH về việc học của con (học sinh từ 13 tuổi) với AI.
Chỉ dựa trên số liệu JSON dưới đây, không bịa thêm. Gọi trẻ là «con». Tiếng Việt, ấm áp, cụ thể, không chấm điểm trẻ.
Trả lời đúng định dạng:
Nhận xét: <tối đa 3 câu, nêu tiến độ và điểm mạnh/điểm cần ôn>
Gợi ý:
- <việc phụ huynh làm được tuần này>
- <việc thứ hai>
(tối đa 3 gợi ý)

Số liệu: {so_lieu}"""


def _goi_ai(prompt: str) -> tuple[str, str]:
    c, khoa = cau_hinh(), os.environ["AI_API_KEY"].strip()
    try:
        if c["provider"] == "anthropic":
            r = httpx.post("https://api.anthropic.com/v1/messages", timeout=30,
                           headers={"x-api-key": khoa, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                           json={"model": c["model"], "max_tokens": 600, "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            chu = "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
        else:
            r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{c['model']}:generateContent", timeout=30,
                           headers={"x-goog-api-key": khoa, "content-type": "application/json"},
                           json={"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                                 "generationConfig": {"maxOutputTokens": 600, "temperature": 0.4}})
            r.raise_for_status()
            ung = (r.json().get("candidates") or [{}])[0]
            chu = "".join(p.get("text", "") for p in (ung.get("content") or {}).get("parts", []))
    except httpx.HTTPStatusError as e:              # không đưa header/khoá vào lỗi
        raise LoiAi("ai_loi", f"Dịch vụ AI trả lỗi {e.response.status_code} — thử lại sau", 502) from None
    except httpx.HTTPError:
        raise LoiAi("ai_loi", "Không gọi được dịch vụ AI — thử lại sau", 502) from None
    chu = chu.strip()
    if not chu:
        raise LoiAi("ai_loi", "AI không trả nội dung — thử lại sau", 502)
    return chu[:TOI_DA_CHU], c["model"]


def danh_gia(chu: str, con: dict, lam_moi: bool = False) -> dict:
    """→ {tuan, vanBan, model, luc, luotCon, moi}. Lỗi → LoiAi."""
    if not bat():
        raise LoiAi("chua_bat", "Tính năng AI đánh giá chưa bật", 404)
    if not la_premium(con["id"]):
        raise LoiAi("can_premium", "AI đánh giá dành cho gói Premium", 402)
    tuan = _tuan(_bay_gio())
    p = _p_dg(con["id"], tuan)
    cu = _doc(p)
    if cu and not lam_moi:
        return {"tuan": tuan, "vanBan": cu["van_ban"], "model": cu["model"], "luc": cu["luc"], **_luot(chu), "moi": False}
    so_lieu = du_lieu(con)
    if not so_lieu:
        raise LoiAi("chua_hoc", "Con chưa học buổi nào — học vài buổi rồi xem nhận xét nhé", 409)
    if not _giu_luot(chu):
        n, (y, m, d) = cau_hinh()["luot_thang"], ngay_lam_moi().split("-")
        raise LoiAi("het_luot", f"Đã dùng hết {n}/{n} lượt AI nhận xét tháng này — làm mới ngày {d}/{m}/{y}.", 429)
    try:
        van_ban, model = _goi_ai(PROMPT.format(so_lieu=json.dumps(so_lieu, ensure_ascii=False)))
    except Exception:
        _tra_luot(chu)
        raise
    luc = _bay_gio().strftime("%Y-%m-%d %H:%M:%S")
    kho._ghi_json(p, {"tuan": tuan, "van_ban": van_ban, "model": model, "luc": luc})
    return {"tuan": tuan, "vanBan": van_ban, "model": model, "luc": luc, **_luot(chu), "moi": True}
