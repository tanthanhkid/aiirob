"""Backend duy nhất của dulich-mvp: một ứng dụng ASGI (Starlette) chạy được ở mọi nơi.

    .venv/bin/python server.py            # uvicorn, chỉ 127.0.0.1:8877
    .venv/bin/python server.py --lan      # mở ra mạng LAN
    Vercel: api/index.py nhập `app` từ đây (xem vercel.json)

Trên cùng một cổng:
- `/`, `/admin`, `/tokens.css` — hai trang tĩnh
- `/ws` học viên (hội thoại giọng nói), `/ws-admin` trang quản trị (cần đăng nhập)
- `/mcp` + OAuth (`/authorize`, `/token`, `/register`, `/.well-known/...`) cho plugin ChatGPT

Admin vẫn đi qua WebSocket như trước (giao thức ở README.md) — đổi sang REST là viết lại cả
`admin.html` mà không thêm được gì.

Chuyển đi đâu thì chỉ đổi biến môi trường: `DULICH_KHO=redis` + `KV_REST_API_*` cho dữ liệu,
khoá API qua `OPENAI_API_KEY`/`GOOGLE_API_KEY`/`OPENROUTER_API_KEY`, `BASE_URL`/`BI_MAT` cho
OAuth, `ADMIN_MAT_KHAU` cho /admin.
"""
import asyncio
import hmac
import json
import os
import pathlib
import re
import sys
import time

# Giờ Việt Nam cho mọi `time.localtime` (ngày ôn Leitner, `bay_gio`): Vercel chạy UTC, và
# lệch 7 tiếng là câu "đến hạn ôn hôm nay" đổi ngày lúc 7 giờ sáng.
os.environ.setdefault("TZ", "Asia/Ho_Chi_Minh")
if hasattr(time, "tzset"):
    time.tzset()

# httpx ghi mỗi request ở mức INFO KÈM NGUYÊN URL — mà Gemini nhận khoá qua `?key=…`, nên
# khoá API lọt vào log. Trên máy không thấy vì logging chưa bật INFO; Vercel thì bật, và
# khoá đã nằm trong log production như thế. Chặn ở WARNING cho cả httpx lẫn httpcore.
import logging  # noqa: E402
for _ten in ("httpx", "httpcore"):
    logging.getLogger(_ten).setLevel(logging.WARNING)

from mcp.server.streamable_http_manager import StreamableHTTPSessionManager  # noqa: E402
from mcp.server.transport_security import TransportSecuritySettings  # noqa: E402
from starlette.applications import Starlette  # noqa: E402
from starlette.requests import Request  # noqa: E402
from starlette.responses import (HTMLResponse, JSONResponse, PlainTextResponse,  # noqa: E402
                                 FileResponse, RedirectResponse, Response)
from starlette.routing import Route, WebSocketRoute  # noqa: E402
from starlette.websockets import WebSocket, WebSocketDisconnect  # noqa: E402

import engine  # noqa: E402
import kho  # noqa: E402
import admin_kt  # noqa: E402
import khoi  # noqa: E402
import khuon_buoi  # noqa: E402
import kien_thuc  # noqa: E402
import luat  # noqa: E402
import luu_tru  # noqa: E402
import models  # noqa: E402
import nghe  # noqa: E402
import so_lieu  # noqa: E402
import soan  # noqa: E402
import xep_loai  # noqa: E402

HERE = pathlib.Path(__file__).parent
SAI_MA_MOT_KET_NOI = 5        # nhập sai mã học viên bấy nhiêu lần trên một kết nối thì đóng


class ConnectionClosed(Exception):
    """Trình duyệt đã đóng kết nối. Tên giữ như của thư viện `websockets` cũ để phần xử lý
    lượt bên dưới không phải đổi."""


class WsBoc:
    """Bọc WebSocket của Starlette thành đúng giao diện mà KetNoi/Admin đã dùng với thư viện
    `websockets`: `await send(str|bytes)` và `async for msg in ws`."""

    def __init__(self, ws: WebSocket):
        self.ws = ws

    async def send(self, m):
        try:
            if isinstance(m, (bytes, bytearray)):
                await self.ws.send_bytes(bytes(m))
            else:
                await self.ws.send_text(m)
        except (WebSocketDisconnect, RuntimeError) as e:
            raise ConnectionClosed() from e

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            msg = await self.ws.receive()
        except (WebSocketDisconnect, RuntimeError):
            raise StopAsyncIteration
        if msg["type"] == "websocket.disconnect":
            raise StopAsyncIteration
        return msg["bytes"] if msg.get("bytes") is not None else msg.get("text")


def ip_cua(scope) -> str:
    h = dict(scope.get("headers") or [])
    xff = h.get(b"x-forwarded-for", b"").decode("latin-1")
    return (xff or (scope.get("client") or ("", 0))[0] or "").split(",")[0].strip()


class KetNoi:
    """Một trình duyệt = một phiên học + một kênh nghe + một bộ canh im lặng."""

    def __init__(self, ws, ip=""):
        self.ws = ws
        self.ip = ip
        self.sai_ma = 0
        self.phien = self.tai = self.canh = None
        self.nut_cu = 0                 # nút đang học lúc tạm nghỉ, để mở lại đúng chỗ
        self.dang_luot = False          # lượt đang được xử lý → bỏ het_noi tới muộn
        self.ma_sp = self.hoc_vien = None
        self.xl = None                  # phiên kiểm tra xếp loại, nếu đang làm

    async def gui(self, *msgs):
        for m in msgs:
            await self.ws.send(m if isinstance(m, bytes) else json.dumps(m))

    async def xac_danh(self, m) -> str | None:
        """Học viên là ai → tên, hoặc None (đã báo lỗi cho trình duyệt).

        Danh tính đến từ MÃ HỌC VIÊN do admin cấp, không phải tên trình duyệt tự khai: tên tự
        khai thì ai cũng xem và ghi đè được tiến độ người khác, và trang đã lên Internet thì
        ai cũng đốt được tiền LLM/TTS. `CHO_TEN_TU_DO=1` giữ lối cũ, CHỈ cho chạy máy/bench.
        """
        if os.environ.get("CHO_TEN_TU_DO") == "1" and m.get("hoc_vien") and not m.get("ma_moi"):
            self.hoc_vien = m["hoc_vien"]
            return self.hoc_vien
        ma = m.get("ma_moi")
        if not ma:
            if self.hoc_vien:
                return self.hoc_vien
            await self.gui({"type": "can_ma", "text": "Nhập mã học viên để bắt đầu."})
            return None
        import oauth
        if oauth.bi_khoa(self.ip, oauth.SAI_MA_IP):
            await self.gui({"type": "can_ma", "text": "Nhập sai nhiều lần. Chờ 15 phút rồi thử lại."})
            return None
        hv, ly_do = kho.hv_tu_ma(ma)
        if not hv:
            oauth.ghi_sai(self.ip, kho.chuan_ma(ma))
            self.sai_ma += 1
            await self.gui({"type": "can_ma", "text": ly_do, "sai": True})
            if self.sai_ma >= SAI_MA_MOT_KET_NOI:
                await self.ws.ws.close(code=4429)
            return None
        self.hoc_vien = hv
        return hv

    @staticmethod
    def _so_buoi(hv, ma) -> dict:
        """`so_buoi` (số buổi của khoá) và `buoi_hien_tai` (buổi đang học, 1-based; 0 nếu chưa học)."""
        try:
            gt, _ban, _ = kho.giao_trinh_cho(hv, ma)
            if not gt:
                return {"so_buoi": 0, "buoi_hien_tai": 0}
            td = kho.doc_td(hv, ma)
            return {"so_buoi": len(khuon_buoi.chia_buoi(gt)), "buoi_hien_tai": khuon_buoi.buoi_hien_tai(gt, td, _ban)}
        except Exception:                                # thẻ phụ không được làm hỏng cả màn chọn bài
            return {"so_buoi": 0, "buoi_hien_tai": 0}

    @staticmethod
    def _xung_ho(ma) -> dict | None:
        """Xưng hô của SẢN PHẨM ({bot, hoc_vien}, cùng giá trị `engine.ca_tinh_tu_sp(sp)["xung_ho"]`) cho trang học:
        «cô»/«con» với bé, «mình»/«bạn» với người đi làm. Không đọc khối Master Prompt (chỉ ở màn chọn bài)."""
        try:
            return engine.chuan_xung_ho((kho.doc_sp(ma) or {}).get("xung_ho"))[0]
        except Exception:
            return None

    def _dung_buoi(self, gt, ban, ca, tiep):
        """Giáo trình gốc → (gt_buoi, nút bắt đầu trong buổi, da_qua | None, nút cũ bị kẹp | None).

        `tiep` mà kho có `buoi_dang` cùng bản và còn khớp tiến độ → dùng lại buổi đã lưu và tiếp ĐÚNG nút
        (không dựng lại từ S1). Ngược lại dựng buổi mới từ `nut_i` của tiến độ (0 nếu đã xong khoá / khác
        bản) rồi lưu. Toàn bộ làm lúc mở phiên, không đụng đường nóng."""
        hv, ma = self.hoc_vien, self.ma_sp
        td = kho.doc_td(hv, ma)
        nut_i = 0 if td.get("xong") or td.get("ban") not in (0, None, ban) else max(0, int(td.get("nut_i") or 0))
        if tiep:
            luu = kho.doc_buoi(hv, ma, ban)
            info = ((luu or {}).get("gt") or {}).get("buoi") or {}
            # Còn khớp tiến độ? ChatGPT (`save_progress`) cũng ghi `nut_i` mà không biết buổi này:
            # ngoài [tu, den] thì bản lưu đã cũ → dựng lại. Trong [tu, den] mà `nut_i` khác lần cuối web ghi
            # (`luu["nut_i"]`, ghi cùng lần với chỗ dở) thì chat đã đẩy tiến độ đi → cũng dựng lại, kẻo web
            # tiếp chỗ cũ rồi kéo `nut_i` lùi.
            nut_i_web = (luu or {}).get("nut_i")
            if luu and info.get("tu", 0) <= nut_i <= info.get("den", 0) \
                    and (nut_i_web is None or nut_i_web == int(td.get("nut_i") or 0)):
                gt_b, n = luu["gt"], len(luu["gt"]["nut"])
                i = int(luu.get("i") or 0)
                tu = max(0, min(i, n - 1))
                return gt_b, tu, luu.get("da_qua"), (i if i > tu else None)
        gt_b = khuon_buoi.dung_buoi(gt, nut_i, kho.den_han_on(hv, ma), ca["xung_ho"], ca["tre_em"])
        kho.ghi_buoi(hv, ma, {"gt": gt_b, "i": 0, "ban": ban, "da_qua": [], "nut_i": int(td.get("nut_i") or 0)})
        return gt_b, 0, [], None

    # ---- canh im lặng ------------------------------------------------------

    def canh_im_lang(self):
        self.thoi_canh()
        self.canh = asyncio.create_task(self._canh())

    def thoi_canh(self):
        if self.canh:
            self.canh.cancel()
            self.canh = None

    async def _canh(self):
        await asyncio.sleep(engine.NHAC_SAU)
        await self.gui(*await self.phien.nhac())
        await asyncio.sleep(engine.TAM_NGHI_SAU - engine.NHAC_SAU)
        self.nut_cu = self.phien.i          # ghi TRƯỚC mọi await: bat_dau tới giữa lúc TTS là huỷ task này
        phien, tai = self.phien, self.tai
        self.phien = self.tai = None
        await self.gui(*await phien.tam_nghi(), {"type": "tam_nghi"})
        await tai.dong()

    # ---- lượt --------------------------------------------------------------

    async def tra_loi(self, noi, stt_ms=0.0, stt_cach="gõ chữ"):
        duoc, vi_sao = self.phien.con_quyen()            # quyền có thể bị thu hồi GIỮA phiên
        if not duoc:
            self.phien.log("QUYEN", "chặn giữa phiên", vi_sao)
            await self.gui({"type": "trang_thai", "text": f"Buổi học dừng ở đây: {vi_sao}"})
            return
        noi, do, bot, mp3, het, them = await self.phien.luot(noi, stt_ms, stt_cach)
        await self.gui({"type": "nguoi", "text": noi}, do, bot, mp3)
        if them is not None:                             # đường đầy đủ: các câu trả lời nối sau câu đệm
            async for text, mp3 in them:
                await self.gui({"type": "bot_them", "text": text}, mp3)
            await self.gui({"type": "bot_het"})
        if het:
            # BR-12: buổi không đi qua S7 (Kiểm tra nắm bài) là KHÔNG HỢP LỆ, không tính
            # vào tiến độ. Chỉ áp khi giáo trình thật có khai giai đoạn.
            if self.phien.dp is not None:
                ok, vi_sao = self.phien.dp.hop_le()
                self.phien.log("GIAI_DOAN", "kết buổi",
                               " → ".join(self.phien.dp.da_qua),
                               "HỢP LỆ" if ok else f"KHÔNG HỢP LỆ: {vi_sao}")
                if not ok:
                    kho.them_canh_bao("al_b11", "Không tuân thủ cấu trúc buổi", vi_sao,
                                      self.hoc_vien, self.ma_sp)
                    self.phien.ghi_tien_do(xong=False)   # không đánh dấu đã xong
                    await self.gui({"type": "buoi_khong_hop_le", "vi_sao": vi_sao})
            b = self.phien.buoi
            await self.gui({"type": "ket_thuc", **({"buoi": {k: b.get(k) for k in ("so", "tong", "het_khoa")}} if b else {})})
            # Chấm sau khi đã gửi `ket_thuc`: người học nghe lời kết trong lúc LLM chấm,
            # nên việc chấm không nằm trên đường chờ của ai.
            diem = await self.phien.cham_buoi()
            if diem:
                await self.gui({"type": "diem", "diem": diem})

    async def ket_luot(self, cach_ket):
        """Kết lượt từ het_noi của trình duyệt HOẶC từ chữ tạm đã khớp (server tự kết)."""
        if self.dang_luot:
            return
        self.dang_luot = True
        try:
            noi, stt_ms, cach = await self.tai.ket_thuc(khop=self.phien.khop_chuoi)
            if not noi:
                self.phien.log("STT", "không nghe được gì", cach)
                await self.gui({"type": "trang_thai", "text": "Không nghe được, thử lại nhé"})
                return
            await self.tra_loi(noi, stt_ms, f"{cach}; {cach_ket}")
        finally:
            self.dang_luot = False

    async def _xl_hoi(self, nhan_truoc=None, buoc=None):
        """Câu hỏi kế của bài xếp loại, kèm audio (dùng lại cache TTS như buổi học thường)."""
        nut = self.xl.nhiem_vu_ke()
        sp = self.xl.bac_hien_tai()
        dan = {"len": "Tốt lắm, mình thử câu khó hơn nhé. ",
               "xuong": "Mình thử câu dễ hơn nhé. ",
               "xac_nhan": "Mình xác nhận thêm một lượt nữa nhé. "}.get(buoc, "")
        text = dan + nut["bot"]
        mp3 = await engine.tts_cache(text, self.xl.log, f"xl/{nut['id']}")
        return ({"type": "xep_loai_hoi", "text": text, "nut": nut["id"], "bac": sp["ten"],
                 "vong": self.xl.vong, "nhan_truoc": nhan_truoc}, mp3)

    async def chu_tam(self, t):
        """Chữ tạm về trong lúc bé còn nói. Khớp câu mục tiêu rồi thì kết lượt NGAY —
        đây là lớp kết thúc mà chỉ concept này có: không chờ lặng 800 ms, không chờ thả nút."""
        await self.gui({"type": "nguoi_tam", "text": t})
        if not self.dang_luot and self.phien.khop_chuoi(t) is not None:
            self.phien.log("KHOP_TAM", self.phien.nut()["id"], f"«{t}»", "kết lượt sớm")
            await self.gui({"type": "nghe_xong"})
            asyncio.create_task(self.ket_luot("chữ tạm khớp, server kết sớm"))

    async def xu_ly(self, msg):
        if isinstance(msg, bytes):                       # một khối PCM16 16 kHz đang nói
            # KHÔNG dừng đếm im lặng ở đây: VAD trình duyệt kích nhầm mỗi 20-40 s trong phòng im,
            # và mỗi lần như vậy từng xoá bộ đếm nên 10 s nhắc không bao giờ tới. Chỉ tin
            # ACTIVITY_START của Gemini (xem `on_tieng`).
            if self.tai is not None:
                await self.tai.day(msg)
            return
        m = json.loads(msg)
        loai = m.get("type")
        if loai == "ds_hoc":                             # màn chọn: chỉ sản phẩm ĐÃ XUẤT BẢN
            hv = await self.xac_danh(m)
            if not hv:
                return
            # Kịch bản kiến thức chỉ học qua ChatGPT: engine giọng nói cần câu mẫu `muc_tieu`
            ds = [d for d in kho.ds_san_pham(chi_xuat_ban=True)
                  if d.get("kieu") != "kien_thuc" and kho.co_quyen(hv, d["ma"])[0]]   # lớp 1/3: giao diện
            for d in ds:                                 # B2 (#33): nút đến hạn ôn hôm nay
                d["on_hom_nay"] = so_lieu.on_hom_nay(hv, d["ma"])
                d.update(self._so_buoi(hv, d["ma"]))     # khuôn buổi: «Buổi x/y» ở màn chọn bài
                d["xung_ho"] = self._xung_ho(d["ma"])    # chữ trên trang học theo xưng hô của sản phẩm
            try:                                         # thang của người này có ≥ 2 bậc không (#100)
                xl_duoc = xep_loai.moi_xep_loai(hv)
            except Exception:                            # đừng để thẻ phụ làm hỏng cả màn chọn bài
                xl_duoc = False
            await self.gui({"type": "ds_hoc", "ds": ds, "hoc_vien": kho.ten_hv(hv),
                            "siet": kho.doc_cau_hinh().get("siet_quyen", False), "xep_loai": xl_duoc})
            return
        if loai == "hanh_trinh":                         # B1 (#33): học viên nhìn lại mình
            hv = await self.xac_danh(m)
            if not hv:
                return
            return await self.gui({"type": "hanh_trinh", **so_lieu.hanh_trinh(hv)})
        # ---- kiểm tra xếp loại (FR-ADM-060…065) ---------------------------
        if loai == "xep_loai_mo":
            if not await self.xac_danh(m):
                return
            self.xl = xep_loai.PhienXepLoai(self.hoc_vien, engine.Log())
            if not self.xl.co_bai():
                return await self.gui({"type": "trang_thai",
                                       "text": "Chưa có bài nào xuất bản để xếp loại"})
            self.xl.mo_vong()
            return await self.gui(*await self._xl_hoi())

        if loai == "xep_loai_noi":
            if not getattr(self, "xl", None) or self.xl.xong:
                return await self.gui({"type": "trang_thai", "text": "Chưa mở bài xếp loại"})
            nut = self.xl.nhiem_vu_ke()
            # Chấm bằng CHÍNH bộ chấm của buổi học: khớp chuỗi trước, không khớp thì Jev.
            # Dùng bộ chấm khác là hai chỗ chấm theo hai luật, và lệch sẽ không ai thấy.
            # `de_cham` đi qua __init__ thật (#99: dựng bằng __new__ thì thiếu `xh` → treo khi sai).
            p = engine.Phien.de_cham(nut, self.xl.bac_hien_tai().get("ca"), self.xl.log, self.hoc_vien)
            nhan, cach, ms = await p.phan_loai(m.get("text") or "")
            self.xl.log("XEP_LOAI", nut["id"], f"«{m.get('text')}»", nhan, cach, f"{ms:.0f} ms")
            buoc = self.xl.cham(nhan == "dung")
            if buoc == "tiep":
                return await self.gui(*await self._xl_hoi(nhan))
            if buoc in ("len", "xuong", "xac_nhan"):
                self.xl.mo_vong()
                return await self.gui(*await self._xl_hoi(nhan, buoc))
            kl = self.xl.ket_luan()
            return await self.gui({"type": "xep_loai_xong", "ket_luan": kl})

        if loai == "bat_dau":
            self.thoi_canh()
            if self.tai is not None:
                await self.tai.dong()
            if self.phien is not None:
                self.nut_cu = self.phien.i
            self.ma_sp = m.get("san_pham") or self.ma_sp
            if not await self.xac_danh(m):
                return
            sp = kho.doc_sp(self.ma_sp) if self.ma_sp else None
            if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
                await self.gui({"type": "trang_thai", "text": "Sản phẩm không có giáo trình dùng được"})
                return
            if sp.get("trang_thai") != kho.XUAT_BAN:
                await self.gui({"type": "trang_thai", "text": "Sản phẩm chưa xuất bản"})
                return
            if kien_thuc.la_kien_thuc(sp):
                await self.gui({"type": "trang_thai", "text": "Khoá kiến thức này học qua trò chuyện với giáo viên AI, chưa học bằng giọng trên web"})
                return
            # Lớp 2/3: dịch vụ. BR-02 nói rõ «không chỉ ẩn ở giao diện» — gõ tay vào
            # WebSocket cũng phải bị chặn ở đây.
            duoc, vi_sao = kho.co_quyen(self.hoc_vien, self.ma_sp)
            if not duoc:
                await self.gui({"type": "trang_thai", "text": f"Chưa học được bài này: {vi_sao}"})
                return
            tiep = m.get("tiep")
            if tiep and not self.nut_cu:                 # mở lại sau khi đóng tab: lấy từ kho
                self.nut_cu = kho.doc_td(self.hoc_vien, self.ma_sp).get("nut_i", 0)
            # Kẹp: bài có thể đã được sinh lại NGẮN hơn tiến độ đã lưu → lùi về nút cuối
            # còn hơn nổ IndexError giữa phiên. Nhưng phải NÓI RA, cả trong log lẫn cho
            # người học — im lặng thì tiến độ trong kho lệch với thực tế mà không ai biết.
            # Ghim bản: đang học dở thì nhận đúng bản đã ghim, kể cả khi admin vừa xuất
            # bản bản mới. Không có nó thì nút thứ 3 hôm nay là bài khác hôm qua, im lặng.
            if m.get("on"):
                # B2 (#33): buổi ôn chỉ gồm nút đến hạn. Không ghim bản, không đụng nút đang
                # học của bài chính — xem `Phien.on_tap`.
                gt = so_lieu.gt_on(self.hoc_vien, self.ma_sp)
                if not gt:
                    await self.gui({"type": "trang_thai", "text": "Hôm nay bài này chưa có câu nào đến hạn ôn"})
                    return
                ban = kho.doc_td(self.hoc_vien, self.ma_sp).get("ban") or 0
                self.nut_cu = 0
                self.phien = engine.Phien(gt, hoc_vien=self.hoc_vien, ma_sp=self.ma_sp,
                                          ban=ban, on_tap=True)
                self.phien.log("ON_TAP", f"{len(gt['nut'])} nút đến hạn",
                               ", ".join(n["id"] for n in gt["nut"]))
                self.tai = nghe.NgheLive(self.phien.log, on_tam=self.chu_tam, on_tieng=self.thoi_canh)
                asyncio.create_task(self.tai.mo())
                bot, mp3 = await self.phien.bat_dau()
                bot["xung_ho"] = self.phien.xh
                await self.gui({"type": "on_tap", "so_nut": len(gt["nut"])}, bot, mp3)
                return
            gt, ban, co_moi = kho.giao_trinh_cho(self.hoc_vien, self.ma_sp)
            if not gt:
                await self.gui({"type": "trang_thai", "text": "Sản phẩm không có giáo trình dùng được"})
                return
            kho.ghim_ban(self.hoc_vien, self.ma_sp, ban)
            if not tiep:
                kho.mo_buoi(self.hoc_vien, self.ma_sp)     # buổi mới: mốc để tiep/noi_lai nạp lại lượt (#103)
                kho.xoa_con_tro(self.hoc_vien, self.ma_sp)   # #114: học lại từ đầu thì con trỏ ChatGPT (#85) cũng bỏ
            # Khuôn buổi 8 giai đoạn: dựng MỘT LẦN lúc mở phiên (ngoài đường nóng), lưu để `tiep`/`noi_lai`
            # tiếp đúng nút. `ca` đọc ở đây rồi truyền vào Phien để khỏi đọc sản phẩm hai lần.
            ca = engine.ca_tinh_tu_sp(sp)
            gt, tu, da_qua, kep = self._dung_buoi(gt, ban, ca, bool(tiep))
            so_nut = len(gt["nut"])
            bi_kep = kep is not None
            self.phien = engine.Phien(gt, bat_dau_tu=tu,
                                      hoc_vien=self.hoc_vien, ma_sp=self.ma_sp, ban=ban,
                                      nap_lai=bool(tiep), ca_tinh=ca, da_qua=da_qua)
            if co_moi:
                self.phien.log("BAN", f"giữ bản {ban}",
                               f"sản phẩm đã có bản {sp.get('ban')}",
                               "học viên đang học dở nên không đổi bài giữa chừng")
            if bi_kep:
                self.phien.log("KEP", f"buổi còn {so_nut} nút",
                               f"tiến độ cũ ở nút thứ {kep + 1} → lùi về nút thứ {tu + 1}",
                               "bài đã được sinh lại ngắn hơn")
                await self.gui({"type": "trang_thai",
                                "text": f"Bài học đã được cập nhật, nay còn {so_nut} phần — "
                                        f"mình học tiếp từ phần {tu + 1} nhé"})
            self.tai = nghe.NgheLive(self.phien.log, on_tam=self.chu_tam, on_tieng=self.thoi_canh)
            asyncio.create_task(self.tai.mo())           # mở kênh nghe trong lúc bot chào
            bot, mp3 = await self.phien.bat_dau()
            bot["xung_ho"] = ca["xung_ho"]               # tin mở buổi mang xưng hô của sản phẩm (trang học đổi chữ cố định)
            if m.get("noi_lai"):
                # Kết nối bị cắt giữa buổi (Vercel đóng WebSocket sau thời lượng tối đa của
                # function) rồi trình duyệt tự nối lại: dựng lại phiên và các nhánh sinh sẵn,
                # nhưng KHÔNG đọc lại câu yêu cầu — người học vừa nghe nó xong, đọc lại là
                # bot tự nhiên lặp lời mỗi 5 phút.
                self.phien.log("NOI_LAI", bot["nut"], "kết nối bị cắt, nối lại im lặng")
                await self.gui({"type": "noi_lai", "nut": bot["nut"], "muc_tieu": bot["muc_tieu"]})
            else:
                await self.gui(bot, mp3)
        elif self.phien is None:
            return
        elif loai == "het_noi":
            await self.ket_luot("trình duyệt báo lặng")
        elif loai == "huy_noi":
            await self.tai.huy()
        elif loai == "chu":
            self.thoi_canh()
            await self.tra_loi(m["text"])
        elif loai == "bot_xong":                         # bot nói xong → bắt đầu đếm im lặng
            if self.canh is not None and not self.canh.done():
                return                                   # bot_xong của chính câu NHẮC: đừng đếm lại từ đầu
            self.phien.log("BOT_XONG", self.phien.nut()["id"], f"đếm im lặng: nhắc sau {engine.NHAC_SAU} s, nghỉ sau {engine.TAM_NGHI_SAU} s")
            self.canh_im_lang()
        elif loai == "ngat":
            self.phien.log("NGAT", self.phien.nut()["id"], f"bé bấm ngắt lúc bot đọc tới {m.get('giay', '?')} s", "mở mic ngay")
            self.canh_im_lang()

    async def chay(self):
        try:
            async for msg in self.ws:
                try:
                    await self.xu_ly(msg)
                except ConnectionClosed:
                    raise            # trình duyệt đóng tab giữa lượt: chuyện thường, đừng ghi LOI
                except Exception as e:
                    if self.phien:
                        self.phien.log("LOI", repr(e))
                    await self.gui({"type": "trang_thai", "text": f"Lỗi: {e}"})
        except ConnectionClosed:
            pass
        finally:
            self.thoi_canh()
            if self.tai is not None:
                await self.tai.dong()


class Admin:
    """Kênh quản trị: soạn master prompt, sinh bài, sửa tay từng nút, xuất bản, xem tiến độ.

    Ghi nhật ký vào `log/admin-<ngày>.txt`. Đường sinh bài là đường tốn tiền nhất của cả hệ
    mà trước đây chỉ `print` ra stdout — server chạy nền là mất dấu hoàn toàn.
    """

    def __init__(self, ws):
        self.ws = ws
        self.log = engine.Log(time.strftime("admin-%Y%m%d.txt"))
        self.thu = None                 # phiên chạy thử, không ghi tiến độ thật

    async def gui(self, d):
        await self.ws.send(json.dumps(d))

    async def gui_hv(self, text=None, **them):
        """Bảng Học viên đầy đủ: người + mã + quyền + tiến độ, cộng cấu hình siết quyền."""
        d = {"type": "hv_ds", "ds": kho.bang_hv(), "cau_hinh": kho.doc_cau_hinh(),
             "san_pham": [{"ma": x["ma"], "ten": x.get("ten") or x["ma"], "so_nut": x.get("so_nut", 0)}
                          for x in kho.ds_san_pham()], **them}
        if text:
            d["text"] = text
        await self.gui(d)

    async def xu_ly(self, m):
        loai = m.get("type")
        if admin_kt.la_lenh(loai):                    # khoá kiến thức, lớp, giáo viên, phương pháp, duyệt trang
            return await admin_kt.xu_ly(self, m)
        if loai == "ds":
            # dung_llm: /admin có còn nút soạn/dịch bằng LLM không (#40 — mặc định không)
            await self.gui({"type": "ds", "ds": kho.ds_san_pham(), "dung_llm": admin_kt.dung_llm()})

        elif loai == "doc":
            await self.gui({"type": "doc", "sp": kho.doc_sp(m["ma"])})

        elif loai == "luu":
            sp = m["sp"]
            if not (sp.get("ma") or "").strip():
                return await self.gui({"type": "loi", "text": "Thiếu mã sản phẩm"})
            # Ô mã từng nhận "tài chính" (dấu cách, chữ có dấu, tên để trống): mã là thứ học viên
            # và ChatGPT truyền qua lại, phải gõ lại được
            if m.get("moi") and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{1,19}", sp["ma"].strip()):
                return await self.gui({"type": "loi", "text": "Mã sản phẩm: 2–20 ký tự, chỉ chữ không dấu, số, - và _ (vd. TC-CB)"})
            cu = kho.doc_sp(sp["ma"])
            # Tên rỗng: kiểm trên MỌI lần lưu, không chỉ lúc tạo — sửa sản phẩm đã có rồi xoá ô tên
            # từng lưu được, danh sách hiện mã trần.
            if not (sp["ten"] if "ten" in sp else (cu or {}).get("ten") or "").strip():
                return await self.gui({"type": "loi", "text": "Thiếu tên sản phẩm"})
            if m.get("moi") and cu:
                # Tạo mới trùng mã từng ĐÈ MẤT tên và master prompt của bản đang xuất bản,
                # trong khi giáo trình vẫn còn nên nhìn bên ngoài không thấy gì bất thường.
                return await self.gui({"type": "loi", "text":
                    f"Đã có sản phẩm mã «{sp['ma']}» ({cu.get('ten') or 'chưa đặt tên'}). "
                    "Chọn mã khác, hoặc mở sản phẩm đó ra sửa."})
            cu = cu or {}
            if "so_nut" in sp:
                nut_that = len(((cu.get("giaotrinh") or {}).get("nut")) or [])
                if nut_that:
                    sp["so_nut"] = nut_that          # có giáo trình thật thì số nút là số đếm được, không nhập tay
                else:
                    n = sp["so_nut"]
                    if isinstance(n, bool) or not isinstance(n, int) or not 2 <= n <= 20:
                        return await self.gui({"type": "loi", "text": "Số nút dự kiến: số nguyên từ 2 đến 20"})
            if "khoi" in sp:
                loi = khoi.kiem(sp["khoi"] or [], cap="L2")
                if loi:
                    return await self.gui({"type": "loi", "text": "Khối L2 không hợp lệ:\n"
                                                                 + "\n".join("• " + e for e in loi)})
            if "xung_ho" in sp:                # tuỳ chọn: thiếu thì engine dùng mình/bạn; `soan.kiem` không đòi
                sp["xung_ho"], loi = engine.chuan_xung_ho(sp["xung_ho"])
                if loi:
                    return await self.gui({"type": "loi", "text": "\n".join(loi)})
            cu.update({k: sp[k] for k in ("ma", "ten", "master_prompt", "so_nut", "bac",
                                          "nhom", "khoi", "kieu", "linh_vuc", "ngon_ngu_nguon",
                                          "phuong_phap_mac_dinh", "diem_kiem_chua_dich", "an_toan",
                                          "doi_tuong", "tai_lieu", "xung_ho") if k in sp})
            if cu.get("kieu") == "kien_thuc":
                if cu.get("linh_vuc") and cu["linh_vuc"] not in kien_thuc.LINH_VUC:
                    return await self.gui({"type": "loi", "text": f"Lĩnh vực: {', '.join(kien_thuc.LINH_VUC)}"})
                if cu.get("diem_kiem_chua_dich") and cu["diem_kiem_chua_dich"] not in kien_thuc.CHINH_SACH_CHUA_DICH:
                    return await self.gui({"type": "loi", "text": "Chính sách chưa dịch: chan hoặc hien_nguon"})
                cu.setdefault("ngon_ngu_ho_tro", [kien_thuc.nguon_cua(cu)])
            await self.gui({"type": "da_luu", "sp": kho.ghi_sp(cu)})

        elif loai == "sinh" and not admin_kt.dung_llm():
            await self.gui({"type": "loi", "text": admin_kt.TAT_LLM})

        elif loai == "sinh":
            sp = kho.doc_sp(m["ma"])
            if not sp:
                return await self.gui({"type": "loi", "text": "Không có sản phẩm này"})
            if sp.get("kieu") == "kien_thuc":
                return await admin_kt.xu_ly(self, {**m, "type": "kt_sinh"})
            hn, chu = kho.khoi_cho(sp)
            if not hn:
                return await self.gui({"type": "loi", "text": "Master prompt còn trống"})
            await self.gui({"type": "dang", "text": f"Đang sinh bài bằng {models.SOAN_MODEL} qua OpenRouter…"})
            t0 = time.monotonic()
            self.log("SINH", sp["ma"], f"{sp.get('so_nut')} nút",
                     f"{len(hn)} khối (nhóm {sp.get('nhom') or '—'})", models.SOAN_MODEL)
            for c in chu:
                self.log("KHOI", c)
            try:
                gt = await soan.sinh(hn, int(sp.get("so_nut") or 8), log=self.log,
                                     xung_ho=engine.chuan_xung_ho(sp.get("xung_ho"))[0],
                                     bao=lambda t: self.gui({"type": "dang", "text": t}))
            except Exception as e:
                self.log("SINH", sp["ma"], f"HỎNG sau {(time.monotonic() - t0) * 1000:.0f} ms",
                         str(e).replace("\n", " ")[:300])
                return await self.gui({"type": "loi", "text": str(e)})
            self.log("SINH", sp["ma"], f"xong {(time.monotonic() - t0) * 1000:.0f} ms",
                     f"{len(gt.get('nut', []))} nút", f"«{gt.get('ten', '')}»")
            # Bộ luật rẽ nhánh là thứ admin chỉnh tay, không phải thứ LLM sinh ra — sinh
            # lại bài mà nuốt mất nó là mất công chỉnh mà không báo một dòng nào.
            cu_luat = (sp.get("giaotrinh") or {}).get("luat")
            if cu_luat is not None:
                gt["luat"] = cu_luat
                self.log("SINH", sp["ma"], f"giữ lại bộ luật rẽ nhánh ({len(cu_luat)} luật)")
            sp["giaotrinh"] = gt
            sp["trang_thai"] = kho.NHAP          # sinh lại thì về nháp, phải xuất bản lại
            await self.gui({"type": "da_sinh", "sp": kho.ghi_sp(sp)})

        elif loai == "sua_nut":
            sp = kho.doc_sp(m["ma"])
            if not sp or not sp.get("giaotrinh"):
                return await self.gui({"type": "loi", "text": "Sản phẩm chưa có giáo trình"})
            gt = sp["giaotrinh"]
            if "nut" in m:                        # sửa một nút
                i = m["i"]
                if not 0 <= i < len(gt["nut"]):
                    return await self.gui({"type": "loi", "text": "Không có nút này"})
                gt["nut"][i].update(m["nut"])
            for k in ("ten", "ket"):              # sửa tên bài / lời kết
                if k in m:
                    gt[k] = m[k]
            loi = (kien_thuc.kiem(gt, kien_thuc.nguon_cua(sp)) if kien_thuc.la_kien_thuc(sp)
                   else soan.kiem(gt))
            if loi:                               # cùng cổng chặn với lúc sinh: sửa tay cũng không được phá
                return await self.gui({"type": "loi", "text": "Sửa xong nhưng giáo trình không hợp lệ:\n"
                                                             + "\n".join("• " + e for e in loi)})
            await self.gui({"type": "da_luu", "sp": kho.ghi_sp(sp)})

        elif loai == "xuat_ban":
            sp = kho.doc_sp(m["ma"])
            if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
                return await self.gui({"type": "loi", "text": "Chưa có giáo trình để xuất bản"})
            loi = (kien_thuc.kiem(sp["giaotrinh"], kien_thuc.nguon_cua(sp)) if kien_thuc.la_kien_thuc(sp)
                   else soan.kiem(sp["giaotrinh"]))
            if loi:
                return await self.gui({"type": "loi", "text": "Giáo trình không hợp lệ:\n"
                                                             + "\n".join("• " + e for e in loi)})
            if m.get("bat", True):
                sp = kho.xuat_ban(sp["ma"])       # tăng số bản + chụp ảnh bất biến
                text = f"Đã xuất bản «{sp['ma']}» (bản {sp.get('ban')}) — học viên học được ngay."
            else:
                sp["trang_thai"] = kho.NHAP
                sp = kho.ghi_sp(sp)
                text = f"Đã gỡ xuất bản «{sp['ma']}» — học viên không còn học được cho tới khi xuất bản lại."
            await self.gui({"type": "da_luu", "sp": sp, "text": text})

        elif loai == "xoa":
            co, n = kho.xoa_sp(m["ma"])
            await self.gui({"type": "ds", "ds": kho.ds_san_pham(),
                            "text": f"Đã xoá «{m['ma']}»" + (f" và {n} bản ghi tiến độ" if n else "")
                                    if co else f"Không có sản phẩm «{m['ma']}»"})

        elif loai == "ham_nong":
            sp = kho.doc_sp(m["ma"])
            if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
                return await self.gui({"type": "loi", "text": "Chưa có giáo trình để hâm nóng"})
            await self.gui({"type": "dang", "text": "Đang tổng hợp trước lời mở của từng nút…"})
            try:
                kq = await engine.ham_nong(sp["giaotrinh"], self.log, engine.ca_tinh_tu_sp(sp))
            except Exception as e:
                return await self.gui({"type": "loi", "text": f"Hâm nóng hỏng: {e}"})
            await self.gui({"type": "da_luu", "sp": sp,
                            "text": f"Hâm nóng xong: {kq['tong']} câu, {kq['da_co']} đã có sẵn, "
                                    f"{kq['moi']} vừa tổng hợp ({kq['ms']} ms)."})

        # ---- luật rẽ nhánh (theo sản phẩm) --------------------------------
        elif loai == "luat_doc":
            sp = kho.doc_sp(m["ma"])
            if not sp:
                return await self.gui({"type": "loi", "text": "Không có sản phẩm này"})
            ds = (sp.get("giaotrinh") or {}).get("luat")
            await self.gui({"type": "luat", "ma": sp["ma"], "ds": ds or luat.LUAT_MAC_DINH,
                            "mac_dinh": ds is None})

        elif loai == "luat_ghi":
            sp = kho.doc_sp(m["ma"])
            if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
                return await self.gui({"type": "loi", "text": "Chưa có giáo trình để gắn luật"})
            ds = m.get("ds")
            loi = luat.kiem(ds or [])
            if loi:
                return await self.gui({"type": "loi", "text": "Bộ luật không hợp lệ:\n"
                                                             + "\n".join("• " + e for e in loi)})
            sp["giaotrinh"]["luat"] = ds
            kho.ghi_sp(sp)
            await self.gui({"type": "luat", "ma": sp["ma"], "ds": ds, "mac_dinh": False,
                            "text": "Đã lưu bộ luật"})

        # ---- Master Prompt tầng nhóm (L1) ---------------------------------
        elif loai == "nhom_ds":
            await self.gui({"type": "nhom_ds", "ds": kho.ds_nhom()})

        elif loai == "nhom_doc":
            nh = kho.doc_nhom(m["ma"])
            if not nh:
                return await self.gui({"type": "loi", "text": f"Không có nhóm «{m['ma']}»"})
            await self.gui({"type": "nhom", "nhom": nh})

        elif loai == "nhom_luu":
            nh = m["nhom"]
            loi = khoi.kiem(nh.get("khoi") or [], cap="L1")
            if loi:
                return await self.gui({"type": "loi", "text": "Bộ khối không hợp lệ:\n"
                                                             + "\n".join("• " + e for e in loi)})
            await self.gui({"type": "nhom", "nhom": kho.ghi_nhom(nh), "text": "Đã lưu nhóm"})

        elif loai == "khoi_xem":
            sp = kho.doc_sp(m["ma"])
            if not sp:
                return await self.gui({"type": "loi", "text": "Không có sản phẩm này"})
            hn, chu = kho.khoi_cho(sp)
            await self.gui({"type": "khoi_xem", "ma": sp["ma"], "khoi": hn, "chu": chu,
                            "van": khoi.thanh_van(hn)})

        elif loai == "tien_do":
            await self.gui({"type": "tien_do", "ds": kho.ds_td(m.get("ma"))})

        # ---- học viên: danh tính + mã + quyền (#35) ------------------------
        # Mọi lệnh ở đây nhận ID học viên, KHÔNG nhận tên: tên gõ tay là thứ làm một người
        # thành hai. Tên chỉ vào đúng hai chỗ — `hv_tao` và `hv_sua`.
        elif loai == "hv_ds":
            await self.gui_hv()

        elif loai == "hv_tao":
            ten = " ".join((m.get("ten") or "").split())
            trung = [] if m.get("ep") else kho.tim_trung(ten)
            if trung:              # gần trùng người đã có: hỏi lại, đừng lặng lẽ tạo người thứ hai
                return await self.gui({"type": "hv_trung", "ten": ten, "ghi_chu": m.get("ghi_chu") or "",
                                       "trung": [{"id": d["id"], "ten": d["ten"]} for d in trung]})
            try:
                d = kho.tao_hv(ten, m.get("ghi_chu") or "")
            except ValueError as e:
                return await self.gui({"type": "loi", "text": str(e)})
            self.log("HOC_VIEN", "tạo", d["id"])            # không ghi chính mã vào log
            await self.gui_hv(f"Đã thêm «{d['ten']}»", moi=d)

        elif loai == "hv_sua":
            try:
                d = kho.sua_hv(m.get("hv") or "", ten=m.get("ten"), ghi_chu=m.get("ghi_chu"))
            except ValueError as e:
                return await self.gui({"type": "loi", "text": str(e)})
            if not d:
                return await self.gui({"type": "loi", "text": "Không có học viên này"})
            self.log("HOC_VIEN", "sửa", d["id"])
            await self.gui_hv(f"Đã lưu «{d['ten']}»")

        elif loai == "hv_doi_ma":
            d = kho.doi_ma(m.get("hv") or "")
            if not d:
                return await self.gui({"type": "loi", "text": "Không có học viên này"})
            self.log("HOC_VIEN", "đổi mã", d["id"])
            await self.gui_hv(f"Đã đổi mã cho «{d['ten']}». Mã cũ không dùng được nữa.", moi=d)

        elif loai == "hv_trang_thai":
            d = kho.dat_trang_thai_hv(m.get("hv") or "", m.get("trang_thai") or "")
            if not d:
                return await self.gui({"type": "loi", "text": "Không có học viên này"})
            self.log("HOC_VIEN", d["trang_thai"], d["id"])
            await self.gui_hv(("Đã khoá mã của «" if d["trang_thai"] == "thu_hoi" else "Đã mở lại mã của «")
                              + d["ten"] + "»")

        elif loai == "quyen_ghi":
            d = kho.doc_hv(m.get("hv") or "")
            if not d:
                return await self.gui({"type": "loi", "text": "Không có học viên này"})
            kho.ghi_quyen(d["id"], m.get("quyen") or [])
            self.log("QUYEN", d["id"], f"{len(m.get('quyen') or [])} quyền")
            await self.gui_hv(f"Đã lưu quyền cho «{d['ten']}»")

        # ---- cảnh báo (FRD mục 3.10) --------------------------------------
        elif loai == "canh_bao_ds":
            await self.gui({"type": "canh_bao_ds", "ds": kho.ds_canh_bao(),
                            "nguong": kho.nguong()})

        elif loai == "canh_bao_dong":
            kho.dong_canh_bao(int(m["i"]), m.get("trang_thai") or "da_xu_ly")
            await self.gui({"type": "canh_bao_ds", "ds": kho.ds_canh_bao(),
                            "nguong": kho.nguong(), "text": "Đã cập nhật cảnh báo"})

        elif loai == "nguong_ghi":
            dat, loi = kho.kiem_nguong(m.get("nguong"))
            if loi:
                return await self.gui({"type": "loi", "text": "Ngưỡng chưa hợp lệ:\n" + "\n".join("• " + e for e in loi)})
            hien = {k: v for k, v in (kho.doc_cau_hinh().get("nguong") or {}).items() if v is not None}
            for k, v in dat.items():
                if v is None:
                    hien.pop(k, None)           # trống = giữ mặc định, không lưu null
                else:
                    hien[k] = v
            kho.ghi_cau_hinh({"nguong": hien})
            self.log("NGUONG", json.dumps(dat, ensure_ascii=False))
            await self.gui({"type": "canh_bao_ds", "ds": kho.ds_canh_bao(),
                            "nguong": kho.nguong(), "text": "Đã lưu ngưỡng"})

        elif loai == "siet_quyen":
            c = kho.ghi_cau_hinh({"siet_quyen": bool(m.get("bat"))})
            self.log("QUYEN", "siết quyền", "BẬT" if c["siet_quyen"] else "tắt")
            await self.gui_hv("Đã BẬT siết quyền — học viên chỉ vào được bài đã cấp"
                              if c["siet_quyen"] else "Đã tắt siết quyền — ai cũng học được")

        # ---- chạy thử (FR-ADM-025) ----------------------------------------
        # Trước đây muốn thử bài phải XUẤT BẢN rồi mở tab học viên — tức học viên thật có
        # thể trúng bản chưa ai soát. Phiên thử chạy trên bản `nhap` và KHÔNG ghi tiến độ
        # (`hoc_vien=None`), nên không bẩn số liệu thật.
        elif loai == "thu_mo":
            sp = kho.doc_sp(m["ma"])
            if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
                return await self.gui({"type": "loi", "text": "Chưa có giáo trình để chạy thử"})
            self.thu = engine.Phien(sp["giaotrinh"], hoc_vien=None, ma_sp=None,
                                    ca_tinh=engine.ca_tinh_tu_sp(sp))      # chạy thử cũng nói đúng giọng của sản phẩm
            self.log("THU", m["ma"], "mở phiên chạy thử", f"{len(sp['giaotrinh']['nut'])} nút")
            bot, _mp3 = await self.thu.bat_dau()
            await self.gui({"type": "thu_bot", "text": bot["text"], "nut": bot["nut"],
                            "nhanh": "mo_bai"})

        # ---- số đo sau buổi học (#33) --------------------------------------
        elif loai == "suc_khoe":                    # A1: sức khoẻ từng nút, theo từng bản
            await self.gui({"type": "suc_khoe", **so_lieu.suc_khoe(m["ma"])})

        elif loai == "cham_oan":                    # A2: hàng chờ câu có thể bị chấm oan
            await self.gui({"type": "cham_oan", **so_lieu.cham_oan(m["ma"])})

        elif loai == "chap_nhan_them":              # A2: nới đúng một câu ở đúng một nút
            sp = so_lieu.chap_nhan_them(m["ma"], m["nut"], m["cau"], soan.kiem)
            self.log("CHAP_NHAN", m["ma"], m["nut"], f"«{m['cau']}»", "thêm từ hàng chờ chấm oan")
            await self.gui({"type": "da_luu", "sp": sp})
            await self.gui({"type": "cham_oan", **so_lieu.cham_oan(m["ma"])})

        elif loai == "bo_qua_oan":                  # A2: admin xác nhận là sai thật
            so_lieu.bo_qua_oan(m["ma"], m["khoa"])
            self.log("CHAP_NHAN", m["ma"], "bỏ qua", m["khoa"])
            await self.gui({"type": "cham_oan", **so_lieu.cham_oan(m["ma"])})

        elif loai == "thu_noi":
            if not self.thu:
                return await self.gui({"type": "loi", "text": "Chưa mở phiên chạy thử"})
            _noi, do, bot, _mp3, het, them = await self.thu.luot(m["text"])
            if them is not None:                      # đường đầy đủ: gom các câu lại
                async for text, _ in them:
                    bot = {**bot, "text": bot["text"] + " " + text}
            await self.gui({"type": "thu_bot", "text": bot["text"], "nut": bot["nut"],
                            "nhanh": do["nhanh"], "do": do, "het": het})

    async def chay(self):
        try:
            await self._chay()
        except ConnectionClosed:
            pass

    async def _chay(self):
        async for msg in self.ws:
            try:
                await self.xu_ly(json.loads(msg))
            except ConnectionClosed:
                raise
            except Exception as e:
                self.log("LOI", repr(e))
                await self.gui({"type": "loi", "text": f"Lỗi: {e}"})


# ---------------------------------------------------------------- đăng nhập admin
#
# `/ws-admin` có lệnh `xoa` không hoàn tác được, nên lên Internet là phải có cửa. Một mật khẩu
# (`ADMIN_MAT_KHAU`) → cookie ký HMAC, HttpOnly, SameSite=Strict: trang khác không kích được
# WebSocket admin bằng cookie của mình (Strict thì trình duyệt không gửi cookie khi bị trang
# lạ dẫn tới). Chạy máy mà không đặt mật khẩu thì /admin mở như trước; trên Redis (Vercel)
# mà không đặt thì /admin đóng hẳn, không có chuyện "quên đặt nên mở toang".

COOKIE_ADMIN = "dulich_admin"
SONG_ADMIN = 12 * 3600


def _ky_admin() -> str:
    import oauth
    return oauth.ky({"vai": "admin"}, "admin", SONG_ADMIN)


def admin_mo(cookie: str | None) -> bool:
    mk = os.environ.get("ADMIN_MAT_KHAU")
    if not mk:
        return luu_tru.che_do() == "tep"
    import oauth
    return bool(cookie) and oauth.doc(cookie, "admin") is not None


def _html(ten, kieu="text/html"):
    return Response((HERE / ten).read_bytes(),
                    headers={"Cache-Control": "no-store", "Content-Type": f"{kieu}; charset=utf-8"})


LP_KIEU = {".webp": "image/webp", ".jpg": "image/jpeg", ".png": "image/png", ".mp4": "video/mp4"}


async def anh_landing(req: Request):
    """Ảnh/video của landing page (thư mục lp/). Trên Vercel các tệp này được phục vụ tĩnh trước rewrite,
    route này để chạy local và cho test."""
    ten = req.path_params["ten"]
    duoi = pathlib.Path(ten).suffix.lower()
    if not re.fullmatch(r"[a-z0-9-]+\.[a-z0-9]+", ten) or duoi not in LP_KIEU or not (HERE / "lp" / ten).is_file():
        return PlainTextResponse("không có", status_code=404)
    return FileResponse(HERE / "lp" / ten, media_type=LP_KIEU[duoi], headers={"Cache-Control": "public, max-age=86400"})


# Chưa có logo: một ô vuông tím với chữ A. SVG gọn, trình duyệt nhận cả ở /favicon.ico.
FAVICON_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#5b4bd6"/>'
               '<path d="M9 23 16 8l7 15M11.6 18h8.8" fill="none" stroke="#fff" stroke-width="2.6" '
               'stroke-linecap="round" stroke-linejoin="round"/></svg>')


async def favicon(req: Request):
    return Response(FAVICON_SVG, headers={"Content-Type": "image/svg+xml", "Cache-Control": "public, max-age=86400"})


def trang_dang_nhap_admin(loi="") -> str:
    import trang_oauth as t
    return t._khung(
        "<h1>Quản trị AiiRob</h1><p class=\"phu\">Nhập mật khẩu quản trị để tiếp tục.</p>" + t._bao(loi)
        # ô username ẩn, không có name: chỉ để trình quản lý mật khẩu lưu được tên đi kèm mật khẩu
        + '<form method="post" action="/admin/dang-nhap"><input type="text" autocomplete="username" value="admin" '
          'hidden aria-hidden="true" tabindex="-1"><label for="mk">Mật khẩu</label>'
          # autofocus + aria-invalid CHỈ khi đang báo lỗi, như các form đăng nhập khác (#150)
          + t.o_mat_khau("mk", "mk", t._o("mk", "loi" if loi else "", "mk"))
          + '<button type="submit" data-cho="Đang vào…">Vào trang quản trị</button></form>', chan=False, tab="Quản trị")


async def trang_admin(req: Request):
    if admin_mo(req.cookies.get(COOKIE_ADMIN)):
        return _html("admin.html")
    if not os.environ.get("ADMIN_MAT_KHAU"):
        return PlainTextResponse("Trang quản trị chưa bật: đặt ADMIN_MAT_KHAU.", 403)
    return HTMLResponse(trang_dang_nhap_admin())


async def dang_nhap_admin(req: Request):
    import oauth
    mk = os.environ.get("ADMIN_MAT_KHAU")
    if not mk:
        return RedirectResponse("/admin", 303)
    ip = ip_cua(req.scope)
    if oauth.bi_khoa("admin:" + ip):
        return HTMLResponse(trang_dang_nhap_admin("Sai nhiều lần. Chờ 15 phút rồi thử lại."), 429)
    f = await req.form()
    if not hmac.compare_digest(str(f.get("mk", "")).encode(), mk.encode()):
        oauth.ghi_sai("admin:" + ip)
        return HTMLResponse(trang_dang_nhap_admin("Sai mật khẩu."), 401)
    r = RedirectResponse("/admin", 303)
    r.set_cookie(COOKIE_ADMIN, _ky_admin(), max_age=SONG_ADMIN, httponly=True,
                 secure=req.url.scheme == "https", samesite="strict", path="/")
    return r


async def do_duong(req: Request):
    """GET /admin/do — đo từng chặng từ CHÍNH chỗ backend đang chạy (Redis nhỏ/lớn, TTS, LLM).
    Số đo trên máy dev không nói gì về Vercel: khác region, khác mạng, khác CPU."""
    if not admin_mo(req.cookies.get(COOKIE_ADMIN)):
        return PlainTextResponse("Cần đăng nhập /admin", 401)
    import random
    kq = {"kho": luu_tru.che_do()}

    def do(ten, f):
        t = time.monotonic()
        try:
            f()
            kq[ten] = round((time.monotonic() - t) * 1000)
        except Exception as e:
            kq[ten] = f"lỗi: {type(e).__name__}"

    if luu_tru.che_do() == "redis":
        r = luu_tru.redis()
        do("redis_ping_ms", lambda: r.lenh("PING"))
        do("redis_ping2_ms", lambda: r.lenh("PING"))
        khoi = "x" * 150_000
        do("redis_set_150kb_ms", lambda: r.lenh("SET", "do:thu", khoi, "EX", 60))
        do("redis_get_150kb_ms", lambda: r.lenh("GET", "do:thu"))
        do("ds_san_pham_ms", kho.ds_san_pham)
    t = time.monotonic()
    try:
        await models.tts(f"Thử đo tốc độ lần {random.randint(1, 10**6)}.")
        kq["tts_openai_ms"] = round((time.monotonic() - t) * 1000)
    except Exception as e:
        kq["tts_openai_ms"] = f"lỗi: {type(e).__name__}"
    t = time.monotonic()
    try:
        await models.llm(models.GEN_MODEL, "Trả lời một từ: chào", max_tokens=600)
        kq["llm_gen_ms"] = round((time.monotonic() - t) * 1000)
    except Exception as e:
        kq["llm_gen_ms"] = f"lỗi: {type(e).__name__}"
    kq["vung"] = os.environ.get("VERCEL_REGION", "")
    return JSONResponse(kq)


# ---------------------------------------------------------------- WebSocket

def _cung_nguon(ws: WebSocket) -> bool:
    """Origin phải trùng host: chặn trang lạ mở WebSocket tới đây bằng trình duyệt nạn nhân."""
    o = ws.headers.get("origin")
    if not o:
        return True                      # client không phải trình duyệt (bench, test)
    from urllib.parse import urlsplit
    return urlsplit(o).netloc == ws.headers.get("host")


async def ws_hoc(ws: WebSocket):
    await ws.accept()
    kn = KetNoi(WsBoc(ws), ip_cua(ws.scope))
    await kn.chay()


async def ws_admin(ws: WebSocket):
    if not _cung_nguon(ws) or not admin_mo(ws.cookies.get(COOKIE_ADMIN)):
        await ws.close(code=4401)        # admin.html thấy 4401 thì chuyển sang trang đăng nhập
        return
    await ws.accept()
    await Admin(WsBoc(ws)).chay()


def link_rieng(req):
    """`/v/<mã>` — link riêng admin gửi học viên. Mã đi sang phần `#` để trang học tự điền:
    phần sau `#` không tới máy chủ nên không nằm lại trong log truy cập lần thứ hai."""
    return RedirectResponse("/hoc#ma=" + kho.chuan_ma(req.path_params["ma"])[:8], 302)


# ---------------------------------------------------------------- trang phụ: pháp lý, giáo viên, xem thử widget

COOKIE_GV = "dulich_gv"
SONG_GV = 12 * 3600


async def trang_widget_admin(req: Request):
    """Widget học cho khung "Xem thử" ở /admin — cùng tệp ChatGPT nhận, admin đóng vai host."""
    if not admin_mo(req.cookies.get(COOKIE_ADMIN)):
        return PlainTextResponse("Cần đăng nhập /admin", 401)
    return _html("widget/hoc.html")


def _gv_tu_cookie(req: Request) -> dict | None:
    import oauth
    d = oauth.doc(req.cookies.get(COOKIE_GV, ""), "gv")
    gv = kho.doc_gv(d["gv"]) if d else None
    return gv if gv and gv.get("trang_thai") == "hoat_dong" else None


async def trang_giao_vien(req: Request):
    import oauth
    import trang_phu
    if req.method == "GET":
        gv = _gv_tu_cookie(req)
        return HTMLResponse(trang_phu.gv_trang(gv) if gv else trang_phu.gv_dang_nhap(),
                            headers={"Cache-Control": "no-store"})
    ip = "gv:" + oauth.ip_cua(req)
    if oauth.bi_khoa(ip):
        return HTMLResponse(trang_phu.gv_dang_nhap("Sai nhiều lần. Chờ 15 phút rồi thử lại."), 429)
    f = await req.form()
    if f.get("ten_dn"):                              # #42: tài khoản + mật khẩu
        tk = kho.dang_nhap_tk(str(f.get("ten_dn")), str(f.get("mat_khau", "")))
        gv = kho.doc_gv_id(tk.get("gv", "")) if tk and tk.get("vai") == "giao_vien" else None
    else:
        gv = kho.doc_gv(str(f.get("ma", "")))
    if not gv or gv.get("trang_thai") != "hoat_dong":
        oauth.ghi_sai(ip)
        if f.get("ten_dn"):
            # Một lời cho cả "sai mật khẩu" lẫn "tài khoản học viên": tách ra là lộ mật khẩu học viên đúng
            return HTMLResponse(trang_phu.gv_dang_nhap("Sai tên đăng nhập hoặc mật khẩu giáo viên.",
                                                       ten_dn=str(f.get("ten_dn")), cho="tk"), 401)
        return HTMLResponse(trang_phu.gv_dang_nhap("Mã giáo viên không đúng.", cho="ma", ma=str(f.get("ma", ""))), 401)
    r = RedirectResponse("/giao-vien", 303)
    r.set_cookie(COOKIE_GV, oauth.ky({"gv": kho.chuan_ma(gv["ma"])}, "gv", SONG_GV), max_age=SONG_GV,
                 httponly=True, samesite="strict", secure=oauth.goc().startswith("https://"), path="/giao-vien")
    return r


async def tao_khoa_api_gv(req: Request):
    """POST /giao-vien/khoa-api — giáo viên tự tạo khoá cho Claude Code. Hiện MỘT lần."""
    import oauth
    import trang_phu
    gv = _gv_tu_cookie(req)
    if not gv:
        return RedirectResponse("/giao-vien", 303)
    f = await req.form()
    if f.get("thu_hoi"):
        kho.thu_hoi_khoa_api(gv["ma"], str(f.get("thu_hoi")))
        return RedirectResponse("/giao-vien", 303)
    if not any(kho.gv_co_quyen(gv, q) for q in ("soan", "sua_tat_ca")):
        return HTMLResponse(trang_phu.gv_trang(gv, loi="Bạn chưa có quyền soạn bài."), 403)
    khoa = oauth.cap_khoa_api(gv, str(f.get("nhan") or "Claude Code"))
    return HTMLResponse(trang_phu.gv_trang(kho.doc_gv(gv["ma"]), khoa_moi=khoa),
                        headers={"Cache-Control": "no-store"})


async def thoat_giao_vien(req: Request):
    r = RedirectResponse("/giao-vien", 303)
    r.delete_cookie(COOKIE_GV, path="/giao-vien")
    return r


# ---------------------------------------------------------------- MCP (plugin ChatGPT)

class McpApp:
    """`soan=False`: `/mcp` của học viên. `soan=True`: `/mcp-soan` của giáo viên (#40) — token phạm vi
    `soan` hoặc khoá API, và cùng bộ tool học viên chạy ở chế độ HỌC THỬ trên học viên thử của
    giáo viên đó.

    Lớp chứ không phải hàm: Starlette coi hàm là endpoint nhận `Request`, còn đối tượng gọi
    được thì coi là ứng dụng ASGI. Không dùng `Mount("/mcp")` vì Mount chuyển hướng `/mcp` →
    `/mcp/` bằng 307, mà client MCP POST vào đúng `/mcp`.

    Chạy STATELESS và dựng bộ quản lý phiên NGAY TRONG từng request, không nhờ lifespan:
    serverless không bảo đảm lifespan chạy, thiếu nó SDK báo "Task group is not initialized"."""

    def __init__(self, soan: bool = False):
        self.soan = soan

    async def __call__(self, scope, receive, send):
        import mcp_hoc
        import oauth
        tieu_de = dict(scope.get("headers") or []).get(b"authorization", b"").decode("latin-1")
        nguoi = oauth.xac_thuc(tieu_de)            # #42: cả hai vai ở cả hai đường
        if not nguoi:
            loi = ("invalid_token", "Token expired or invalid") if tieu_de else (None, None)
            await JSONResponse({"error": loi[0] or "unauthorized"}, 401,
                               headers={"WWW-Authenticate": oauth.thach_thuc(*loi, soan=self.soan)})(scope, receive, send)
            return
        t0 = time.monotonic()
        tok_gv = None
        import mcp_soan
        server = mcp_soan.mcp                      # một bộ tool hợp nhất; vai quyết tool nào chạy được
        if nguoi.get("gv"):
            tok_gv = mcp_soan.GV.set({"gv": nguoi["gv"], "mm": nguoi["mm"], "tk": nguoi.get("tk"),
                                      "kenh": "khoa_api" if nguoi.get("typ") == "gv_api" else "oauth"})
            tok = mcp_hoc.NGUOI.set({"hv": "thu-" + nguoi["gv"], "mm": "", "thu": nguoi["gv"], "gv_mm": nguoi["mm"],
                                     "tk": nguoi.get("tk")})
        else:
            tok = mcp_hoc.NGUOI.set(oauth.ai_cua(nguoi))
        try:
            # Chặn DNS rebinding của SDK kiểm Host theo danh sách; đứng sau tên miền riêng thì
            # Host là tên miền đó, còn bảo vệ thật đã là Bearer token ở trên.
            mgr = StreamableHTTPSessionManager(
                app=server._lowlevel_server, json_response=True, stateless=True,
                security_settings=TransportSecuritySettings(enable_dns_rebinding_protection=False))
            async with mgr.run():
                await mgr.handle_request(scope, receive, send)
        finally:
            mcp_hoc.NGUOI.reset(tok)
            if tok_gv is not None:
                mcp_soan.GV.reset(tok_gv)
            # Log có cấu trúc, KHÔNG có nội dung câu nói hay tên thật — chỉ băm
            ai = ("gv:" + nguoi["gv"]) if nguoi.get("gv") else ("hv:" + nguoi["hv"])
            print(json.dumps({"su_kien": "mcp", "vai": "gv" if nguoi.get("gv") else "hv", "ai": oauth.bam(ai)[:10],
                              "ms": int((time.monotonic() - t0) * 1000)}), flush=True)


# ---------------------------------------------------------------- ứng dụng

def _tuyen():
    t = [
        Route("/", lambda r: _html("gioi_thieu.html")),               # trang chủ = landing page
        Route("/hoc", lambda r: _html("hoc.html")),                   # trang học viên (trước ở / tên index.html — Vercel tự phục vụ index.html tĩnh ở /, nên đổi tên)
        Route("/gioi-thieu", lambda r: _html("gioi_thieu.html")),
        Route("/admin", trang_admin),
        Route("/v/{ma}", link_rieng),
        Route("/admin/dang-nhap", dang_nhap_admin, methods=["POST"]),
        Route("/admin/do", do_duong),
        Route("/tokens.css", lambda r: _html("tokens.css", "text/css")),
        Route("/lp/{ten}", anh_landing),
        Route("/favicon.ico", favicon), Route("/favicon.svg", favicon),
        Route("/healthz", lambda r: PlainTextResponse("ok")),
        # Vercel có gói đủ tệp ngoài thư mục gốc không (includeFiles): chỉ báo có/không, không lộ nội dung
        Route("/healthz/tep", lambda r: JSONResponse({
            "widget": (HERE / "widget" / "hoc.html").exists(),
            "mau_kien_thuc": len(list((HERE / "mau_kien_thuc").glob("*.json"))),
            "giaotrinh": (HERE / "giaotrinh.json").exists()})),
        Route("/quyen-rieng-tu", lambda r: HTMLResponse(__import__("trang_phu").QUYEN_RIENG_TU)),
        Route("/dieu-khoan", lambda r: HTMLResponse(__import__("trang_phu").DIEU_KHOAN)),
        Route("/admin/widget", trang_widget_admin),
        WebSocketRoute("/ws", ws_hoc),
        WebSocketRoute("/ws-admin", ws_admin),
    ]
    # Plugin ChatGPT chỉ bật khi có cấu hình OAuth — chạy máy để dạy thử thì không cần
    if os.environ.get("BASE_URL") and os.environ.get("BI_MAT"):
        import oauth
        t += [
            Route("/.well-known/oauth-protected-resource", oauth.metadata_resource),
            Route("/.well-known/oauth-protected-resource/mcp", oauth.metadata_resource),  # RFC 9728 kiểu nối đuôi
            Route("/.well-known/oauth-authorization-server", oauth.metadata_as),
            Route("/register", oauth.dang_ky, methods=["POST"]),
            Route("/authorize", oauth.uy_quyen, methods=["GET", "POST"]),
            Route("/ma/kiem", oauth.kiem_ma, methods=["POST"]),
            Route("/nho-ma", oauth.nho_ma, methods=["POST"]),
            Route("/token", oauth.doi_token, methods=["POST"]),
            Route("/mcp", McpApp(), methods=["GET", "POST", "DELETE"]),
            # #40: soạn bài từ ChatGPT / Claude Code của giáo viên
            Route("/.well-known/oauth-protected-resource/mcp-soan", oauth.metadata_resource_soan),
            Route("/mcp-soan", McpApp(soan=True), methods=["GET", "POST", "DELETE"]),
            Route("/giao-vien/khoa-api", tao_khoa_api_gv, methods=["POST"]),
            # giáo viên dùng cùng khoá ký BI_MAT nên chỉ bật khi đã cấu hình OAuth
            Route("/giao-vien", trang_giao_vien, methods=["GET", "POST"]),
            Route("/giao-vien/thoat", thoat_giao_vien),
        ]
    return t


def tao_app() -> Starlette:
    kho.seed()
    return Starlette(routes=_tuyen())


app = tao_app()


def main():
    import uvicorn
    # Đọc dòng lệnh Ở ĐÂY, không phải lúc import: Vercel và pytest cũng nhập module này
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    PORT = int(args[0]) if args else 8877
    MO_LAN = "--lan" in sys.argv                 # mặc định CHỈ máy này; mở LAN phải nêu rõ
    HOST = "0.0.0.0" if MO_LAN else "127.0.0.1"
    print(f"học viên: http://127.0.0.1:{PORT}/      admin: http://127.0.0.1:{PORT}/admin")
    print("⚠ ĐANG MỞ RA CẢ MẠNG LAN (--lan)" + ("" if os.environ.get("ADMIN_MAT_KHAU") else
          ": /admin KHÔNG có mật khẩu, ai cùng mạng cũng xoá được sản phẩm") if MO_LAN
          else "chỉ máy này nghe được (thêm --lan để mở ra mạng LAN)")
    print(f"(kho: {luu_tru.che_do()} · log: log/phien-*.txt)")
    uvicorn.run(app, host=HOST, port=PORT, ws_max_size=20 * 1024 * 1024, log_level="warning")


if __name__ == "__main__":
    main()
