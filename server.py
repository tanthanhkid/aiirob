"""WebSocket + trang tĩnh trên cùng một cổng. Giao thức: README.md.

Hai kênh ws: `/ws` cho học viên (hội thoại), `/ws-admin` cho trang quản trị.
Admin đi qua WebSocket chứ không phải REST vì `websockets.http11.Request` KHÔNG có trường
`body` — thư viện chỉ đọc request line và headers, nên POST không lấy được thân request.
Master prompt dài vài nghìn chữ nên nhét vào query string cũng không xong.
"""
import asyncio
import json
import pathlib
import sys
import time
from http import HTTPStatus

from websockets.asyncio.server import serve
from websockets.datastructures import Headers
from websockets.exceptions import ConnectionClosed
from websockets.http11 import Response

import engine
import kho
import khoi
import luat
import models
import nghe
import so_lieu
import soan
import xep_loai

HERE = pathlib.Path(__file__).parent
_args = [a for a in sys.argv[1:] if not a.startswith("--")]
PORT = int(_args[0]) if _args else 8877

# Mặc định CHỈ máy này. `/ws-admin` có lệnh `xoa` không hoàn tác được và không có xác thực,
# nên bind 0.0.0.0 phải là việc người chạy nêu rõ, không phải mặc định lặng lẽ.
MO_LAN = "--lan" in sys.argv
HOST = "0.0.0.0" if MO_LAN else "127.0.0.1"


def _html(ten, kieu="text/html"):
    body = (HERE / ten).read_bytes()
    return Response(HTTPStatus.OK, "OK", Headers({"Content-Type": f"{kieu}; charset=utf-8",
                                                  "Content-Length": str(len(body)),
                                                  "Cache-Control": "no-store"}), body)


def trang(conn, request):
    duong = request.path.split("?")[0].rstrip("/") or "/"
    if duong.startswith("/ws"):
        return None                                   # nâng cấp lên WebSocket
    if duong == "/":
        return _html("index.html")
    if duong == "/admin":
        return _html("admin.html")
    if duong == "/tokens.css":
        return _html("tokens.css", "text/css")
    body = b"khong co trang nay"
    return Response(HTTPStatus.NOT_FOUND, "Not Found",
                    Headers({"Content-Type": "text/plain; charset=utf-8",
                             "Content-Length": str(len(body))}), body)


class KetNoi:
    """Một trình duyệt = một phiên học + một kênh nghe + một bộ canh im lặng."""

    def __init__(self, ws):
        self.ws = ws
        self.phien = self.tai = self.canh = None
        self.nut_cu = 0                 # nút đang học lúc tạm nghỉ, để mở lại đúng chỗ
        self.dang_luot = False          # lượt đang được xử lý → bỏ het_noi tới muộn
        self.ma_sp = self.hoc_vien = None
        self.xl = None                  # phiên kiểm tra xếp loại, nếu đang làm

    async def gui(self, *msgs):
        for m in msgs:
            await self.ws.send(m if isinstance(m, bytes) else json.dumps(m))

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
            await self.gui({"type": "ket_thuc"})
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
            hv = m.get("hoc_vien") or self.hoc_vien
            ds = [d for d in kho.ds_san_pham(chi_xuat_ban=True)
                  if kho.co_quyen(hv, d["ma"])[0]]       # lớp 1/3: giao diện
            for d in ds:                                 # B2 (#33): nút đến hạn ôn hôm nay
                d["on_hom_nay"] = so_lieu.on_hom_nay(hv, d["ma"])
            await self.gui({"type": "ds_hoc", "ds": ds,
                            "siet": kho.doc_cau_hinh().get("siet_quyen", False)})
            return
        if loai == "hanh_trinh":                         # B1 (#33): học viên nhìn lại mình
            hv = m.get("hoc_vien") or self.hoc_vien
            return await self.gui({"type": "hanh_trinh", **so_lieu.hanh_trinh(hv)})
        # ---- kiểm tra xếp loại (FR-ADM-060…065) ---------------------------
        if loai == "xep_loai_mo":
            self.hoc_vien = m.get("hoc_vien") or self.hoc_vien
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
            p = engine.Phien.__new__(engine.Phien)
            p.log, p.nut_ds, p.i = self.xl.log, [nut], 0
            p.hoc_vien = p.ma_sp = None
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
            self.hoc_vien = m.get("hoc_vien") or self.hoc_vien
            sp = kho.doc_sp(self.ma_sp) if self.ma_sp else None
            if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
                await self.gui({"type": "trang_thai", "text": "Sản phẩm không có giáo trình dùng được"})
                return
            if sp.get("trang_thai") != kho.XUAT_BAN:
                await self.gui({"type": "trang_thai", "text": "Sản phẩm chưa xuất bản"})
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
                await self.gui({"type": "on_tap", "so_nut": len(gt["nut"])}, *await self.phien.bat_dau())
                return
            gt, ban, co_moi = kho.giao_trinh_cho(self.hoc_vien, self.ma_sp)
            if not gt:
                await self.gui({"type": "trang_thai", "text": "Sản phẩm không có giáo trình dùng được"})
                return
            kho.ghim_ban(self.hoc_vien, self.ma_sp, ban)
            so_nut = len(gt["nut"])
            tu = max(0, min(self.nut_cu, so_nut - 1)) if tiep else 0
            bi_kep = tiep and self.nut_cu > tu
            self.phien = engine.Phien(gt, bat_dau_tu=tu,
                                      hoc_vien=self.hoc_vien, ma_sp=self.ma_sp, ban=ban)
            if co_moi:
                self.phien.log("BAN", f"giữ bản {ban}",
                               f"sản phẩm đã có bản {sp.get('ban')}",
                               "học viên đang học dở nên không đổi bài giữa chừng")
            if bi_kep:
                self.phien.log("KEP", f"bài còn {so_nut} nút",
                               f"tiến độ cũ ở nút thứ {self.nut_cu + 1} → lùi về nút thứ {tu + 1}",
                               "bài đã được sinh lại ngắn hơn")
                await self.gui({"type": "trang_thai",
                                "text": f"Bài học đã được cập nhật, nay còn {so_nut} phần — "
                                        f"mình học tiếp từ phần {tu + 1} nhé"})
            self.tai = nghe.NgheLive(self.phien.log, on_tam=self.chu_tam, on_tieng=self.thoi_canh)
            asyncio.create_task(self.tai.mo())           # mở kênh nghe trong lúc bot chào
            await self.gui(*await self.phien.bat_dau())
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

    async def xu_ly(self, m):
        loai = m.get("type")
        if loai == "ds":
            await self.gui({"type": "ds", "ds": kho.ds_san_pham()})

        elif loai == "doc":
            await self.gui({"type": "doc", "sp": kho.doc_sp(m["ma"])})

        elif loai == "luu":
            sp = m["sp"]
            if not (sp.get("ma") or "").strip():
                return await self.gui({"type": "loi", "text": "Thiếu mã sản phẩm"})
            cu = kho.doc_sp(sp["ma"])
            if m.get("moi") and cu:
                # Tạo mới trùng mã từng ĐÈ MẤT tên và master prompt của bản đang xuất bản,
                # trong khi giáo trình vẫn còn nên nhìn bên ngoài không thấy gì bất thường.
                return await self.gui({"type": "loi", "text":
                    f"Đã có sản phẩm mã «{sp['ma']}» ({cu.get('ten') or 'chưa đặt tên'}). "
                    "Chọn mã khác, hoặc mở sản phẩm đó ra sửa."})
            cu = cu or {}
            if "khoi" in sp:
                loi = khoi.kiem(sp["khoi"] or [], cap="L2")
                if loi:
                    return await self.gui({"type": "loi", "text": "Khối L2 không hợp lệ:\n"
                                                                 + "\n".join("• " + e for e in loi)})
            cu.update({k: sp[k] for k in ("ma", "ten", "master_prompt", "so_nut", "bac",
                                          "nhom", "khoi") if k in sp})
            await self.gui({"type": "da_luu", "sp": kho.ghi_sp(cu)})

        elif loai == "sinh":
            sp = kho.doc_sp(m["ma"])
            if not sp:
                return await self.gui({"type": "loi", "text": "Không có sản phẩm này"})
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
            loi = soan.kiem(gt)
            if loi:                               # cùng cổng chặn với lúc sinh: sửa tay cũng không được phá
                return await self.gui({"type": "loi", "text": "Sửa xong nhưng giáo trình không hợp lệ:\n"
                                                             + "\n".join("• " + e for e in loi)})
            await self.gui({"type": "da_luu", "sp": kho.ghi_sp(sp)})

        elif loai == "xuat_ban":
            sp = kho.doc_sp(m["ma"])
            if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
                return await self.gui({"type": "loi", "text": "Chưa có giáo trình để xuất bản"})
            loi = soan.kiem(sp["giaotrinh"])
            if loi:
                return await self.gui({"type": "loi", "text": "Giáo trình không hợp lệ:\n"
                                                             + "\n".join("• " + e for e in loi)})
            if m.get("bat", True):
                sp = kho.xuat_ban(sp["ma"])       # tăng số bản + chụp ảnh bất biến
            else:
                sp["trang_thai"] = kho.NHAP
                sp = kho.ghi_sp(sp)
            await self.gui({"type": "da_luu", "sp": sp})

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
                kq = await engine.ham_nong(sp["giaotrinh"], self.log)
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

        # ---- quyền sử dụng (FR-ADM-080…083) -------------------------------
        elif loai == "quyen_ds":
            await self.gui({"type": "quyen_ds", "ds": kho.ds_quyen(),
                            "cau_hinh": kho.doc_cau_hinh(),
                            "san_pham": [d["ma"] for d in kho.ds_san_pham()]})

        elif loai == "quyen_ghi":
            if not (m.get("hoc_vien") or "").strip():
                return await self.gui({"type": "loi", "text": "Thiếu tên học viên"})
            kho.ghi_quyen(m["hoc_vien"], m.get("quyen") or [])
            self.log("QUYEN", m["hoc_vien"], f"{len(m.get('quyen') or [])} quyền")
            await self.gui({"type": "quyen_ds", "ds": kho.ds_quyen(),
                            "cau_hinh": kho.doc_cau_hinh(),
                            "san_pham": [d["ma"] for d in kho.ds_san_pham()],
                            "text": f"Đã lưu quyền cho «{m['hoc_vien']}»"})

        # ---- cảnh báo (FRD mục 3.10) --------------------------------------
        elif loai == "canh_bao_ds":
            await self.gui({"type": "canh_bao_ds", "ds": kho.ds_canh_bao(),
                            "nguong": kho.nguong()})

        elif loai == "canh_bao_dong":
            kho.dong_canh_bao(int(m["i"]), m.get("trang_thai") or "da_xu_ly")
            await self.gui({"type": "canh_bao_ds", "ds": kho.ds_canh_bao(),
                            "nguong": kho.nguong(), "text": "Đã cập nhật cảnh báo"})

        elif loai == "nguong_ghi":
            c = kho.ghi_cau_hinh({"nguong": {**(kho.doc_cau_hinh().get("nguong") or {}), **m["nguong"]}})
            self.log("NGUONG", json.dumps(m["nguong"], ensure_ascii=False))
            await self.gui({"type": "canh_bao_ds", "ds": kho.ds_canh_bao(),
                            "nguong": kho.nguong(), "text": "Đã lưu ngưỡng"})

        elif loai == "siet_quyen":
            c = kho.ghi_cau_hinh({"siet_quyen": bool(m.get("bat"))})
            self.log("QUYEN", "siết quyền", "BẬT" if c["siet_quyen"] else "tắt")
            await self.gui({"type": "quyen_ds", "ds": kho.ds_quyen(), "cau_hinh": c,
                            "san_pham": [d["ma"] for d in kho.ds_san_pham()],
                            "text": ("Đã BẬT siết quyền — học viên chỉ vào được bài đã cấp"
                                     if c["siet_quyen"] else "Đã tắt siết quyền — ai cũng học được")})

        # ---- chạy thử (FR-ADM-025) ----------------------------------------
        # Trước đây muốn thử bài phải XUẤT BẢN rồi mở tab học viên — tức học viên thật có
        # thể trúng bản chưa ai soát. Phiên thử chạy trên bản `nhap` và KHÔNG ghi tiến độ
        # (`hoc_vien=None`), nên không bẩn số liệu thật.
        elif loai == "thu_mo":
            sp = kho.doc_sp(m["ma"])
            if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
                return await self.gui({"type": "loi", "text": "Chưa có giáo trình để chạy thử"})
            self.thu = engine.Phien(sp["giaotrinh"], hoc_vien=None, ma_sp=None)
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


async def vao(ws):
    if ws.request.path.split("?")[0].rstrip("/") == "/ws-admin":
        await Admin(ws).chay()
    else:
        await KetNoi(ws).chay()


async def main():
    kho.seed()
    async with serve(vao, HOST, PORT, process_request=trang,
                     max_size=20 * 1024 * 1024):
        print(f"học viên: http://127.0.0.1:{PORT}/      admin: http://127.0.0.1:{PORT}/admin")
        print("⚠ ĐANG MỞ RA CẢ MẠNG LAN (--lan): /admin không có xác thực, ai cùng mạng cũng xoá được sản phẩm"
              if MO_LAN else f"chỉ máy này nghe được (thêm --lan để mở ra mạng LAN)")
        print("(log: log/phien-*.txt · dữ liệu: du_lieu/)")
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
