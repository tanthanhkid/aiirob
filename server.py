"""Backend duy nhất của dulich-mvp: một ứng dụng ASGI (Starlette) chạy được ở mọi nơi.

    .venv/bin/python server.py            # uvicorn, chỉ 127.0.0.1:8877
    .venv/bin/python server.py --lan      # mở ra mạng LAN
    Vercel: api/index.py nhập `app` từ đây (xem vercel.json)

Trên cùng một cổng:
- `/` landing, `/admin` (+ `/ws-admin`, cần đăng nhập), `/giao-vien`, `/tokens.css`
- `/mcp`, `/mcp-soan` + OAuth (`/authorize`, `/token`, `/register`, `/.well-known/...`) cho plugin ChatGPT / Claude Code

MÁY CHỦ KHÔNG GỌI AI NÀO (#153, Thanh 08/10/2026): không LLM, không TTS, không STT. Học viên học
bằng AI của CHÍNH HỌ (ChatGPT, Claude…) qua MCP; web chỉ còn landing, chọn giáo trình, /admin,
/giao-vien. Trang học giọng nói `/hoc` + `/ws` đã gỡ — link cũ `/hoc`, `/v/<mã>` chuyển hướng.

Admin vẫn đi qua WebSocket như trước (giao thức ở README.md) — đổi sang REST là viết lại cả
`admin.html` mà không thêm được gì.

Chuyển đi đâu thì chỉ đổi biến môi trường: `DULICH_KHO=redis` + `KV_REST_API_*` cho dữ liệu,
`BASE_URL`/`BI_MAT` cho OAuth, `ADMIN_MAT_KHAU` cho /admin.
"""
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

# httpx ghi mỗi request ở mức INFO KÈM NGUYÊN URL (từng làm lộ khoá API vào log Vercel khi còn gọi
# AI). Nay httpx chỉ còn đọc CIMD của OAuth và Redis REST, nhưng vẫn chặn ở WARNING.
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

import kho  # noqa: E402
import admin_kt  # noqa: E402
import ca_tinh  # noqa: E402
import khoi  # noqa: E402
import kien_thuc  # noqa: E402
import luat  # noqa: E402
import luu_tru  # noqa: E402
import so_lieu  # noqa: E402
import soan  # noqa: E402

HERE = pathlib.Path(__file__).parent


class ConnectionClosed(Exception):
    """Trình duyệt đã đóng kết nối. Tên giữ như của thư viện `websockets` cũ để phần xử lý
    lượt bên dưới không phải đổi."""


class WsBoc:
    """Bọc WebSocket của Starlette thành đúng giao diện mà Admin đã dùng với thư viện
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


class Log:
    """Nhật ký /admin: in ra stdout (Vercel: `vercel logs`), và ghi thêm `log/<tên>` khi kho là tệp."""

    def __init__(self, ten=None):
        self.p = HERE / "log" / ten if ten and luu_tru.che_do() == "tep" else None

    def __call__(self, buoc: str, *chi_tiet):
        dong = " | ".join([time.strftime("%H:%M:%S"), buoc, *map(str, chi_tiet)])
        print(dong, flush=True)
        if self.p:
            try:
                self.p.parent.mkdir(exist_ok=True)
                with self.p.open("a") as f:
                    f.write(dong + "\n")
            except OSError:
                pass


class Admin:
    """Kênh quản trị: soạn master prompt, sửa tay từng nút, duyệt, xuất bản, xem tiến độ.
    Không có nút nào gọi AI (#153): sinh bài / hâm nóng / chạy thử / dịch đã gỡ.

    Ghi nhật ký vào `log/admin-<ngày>.txt` (chạy máy) và stdout.
    """

    def __init__(self, ws):
        self.ws = ws
        self.log = Log(time.strftime("admin-%Y%m%d.txt"))

    async def gui(self, d):
        await self.ws.send(json.dumps(d))

    async def gui_hv(self, text=None, **them):
        """Bảng Học viên đầy đủ: người + mã + quyền + tiến độ, cộng cấu hình siết quyền."""
        d = {"type": "hv_ds", "ds": kho.bang_hv(), "cau_hinh": kho.doc_cau_hinh(),
             "san_pham": [{"ma": x["ma"], "ten": x.get("ten") or x["ma"], "so_nut": x.get("so_nut", 0)}
                          for x in kho.ds_san_pham()],
             "lop": [{"ma": l["ma"], "ten": l.get("ten") or l["ma"]} for l in kho.ds_lop()], **them}
        if text:
            d["text"] = text
        await self.gui(d)

    async def xu_ly(self, m):
        loai = m.get("type")
        if (loai or "").startswith("tt_"):              # thu tiền SePay (thu_tien.py)
            import thu_tien
            return await thu_tien.xu_ly_admin(self, m)
        if admin_kt.la_lenh(loai):                    # khoá kiến thức, lớp, giáo viên, phương pháp, duyệt trang
            return await admin_kt.xu_ly(self, m)
        if loai == "ds":
            await self.gui({"type": "ds", "ds": kho.ds_san_pham()})

        elif loai == "doc":
            await self.gui({"type": "doc", "sp": kho.doc_sp(m["ma"])})

        elif loai in ("nap_noi_xem", "nap_noi_luu"):
            import admin_nap
            try:
                kq = admin_nap.nap(m.get("json"), luu=loai == "nap_noi_luu")
            except (OSError, luu_tru.LoiLuu, ValueError):
                kq = {"loi": "Không truy cập được kho. Kiểm tra danh sách sản phẩm trước khi thử lại."}
            await self.gui({"type": "nap_noi", "lan": m.get("lan"), **kq})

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
            if "xung_ho" in sp:                # tuỳ chọn: thiếu thì mình/bạn; `soan.kiem` không đòi
                sp["xung_ho"], loi = ca_tinh.chuan_xung_ho(sp["xung_ho"])
                if loi:
                    return await self.gui({"type": "loi", "text": "\n".join(loi)})
            so, loi = kho.chuan_so_khoa(sp, cu)       # #331: tuổi từ / đến, phút mỗi buổi — tuỳ chọn
            if loi:
                return await self.gui({"type": "loi", "text": loi})
            sp.update(so)
            if cu.get("kieu") == "goi_prompt":        # form /admin chỉ biết hai loại kia: lưu thông tin không được đổi loại của gói
                sp.pop("kieu", None)
            cu.update({k: sp[k] for k in ("ma", "ten", "master_prompt", "so_nut", "bac",
                                          "nhom", "khoi", "kieu", "linh_vuc", "ngon_ngu_nguon",
                                          "phuong_phap_mac_dinh", "diem_kiem_chua_dich", "an_toan",
                                          "doi_tuong", "tai_lieu", "xung_ho", *kho.SO_KHOA) if k in sp})
            if cu.get("kieu") == "kien_thuc":
                if cu.get("linh_vuc") and cu["linh_vuc"] not in kien_thuc.LINH_VUC:
                    return await self.gui({"type": "loi", "text": f"Lĩnh vực: {', '.join(kien_thuc.LINH_VUC)}"})
                if cu.get("diem_kiem_chua_dich") and cu["diem_kiem_chua_dich"] not in kien_thuc.CHINH_SACH_CHUA_DICH:
                    return await self.gui({"type": "loi", "text": "Chính sách chưa dịch: chan hoặc hien_nguon"})
                cu.setdefault("ngon_ngu_ho_tro", [kien_thuc.nguon_cua(cu)])
            await self.gui({"type": "da_luu", "sp": kho.ghi_sp(cu)})

        elif loai in ("sinh", "ham_nong", "thu_mo", "thu_noi"):   # nút gọi AI cũ — gỡ #153
            await self.gui({"type": "loi", "text": admin_kt.TAT_LLM})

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

        elif loai == "hv_gan_lop":
            # Thanh 18/10 câu 4: quản trị gắn học viên / hồ sơ con vào lớp ⇒ giáo viên lớp đó thấy tiến độ
            try:
                d = kho.gan_lop(m.get("hv") or "", list(m.get("lop") or []))
            except ValueError as e:
                return await self.gui({"type": "loi", "text": str(e)})
            self.log("HOC_VIEN", "gắn lớp", d["id"], ",".join(d["lop"]))
            await self.gui_hv(f"Đã cập nhật lớp của «{d['ten']}»: {', '.join(d['lop']) or 'không lớp nào'}.")

        elif loai == "hv_trang_thai":
            d = kho.dat_trang_thai_hv(m.get("hv") or "", m.get("trang_thai") or "")
            if not d:
                return await self.gui({"type": "loi", "text": "Không có học viên này"})
            self.log("HOC_VIEN", d["trang_thai"], d["id"])
            await self.gui_hv(("Đã khoá «" if d["trang_thai"] == "thu_hoi" else "Đã mở lại «")
                              + d["ten"] + "»")

        elif loai == "quyen_ghi":
            d = kho.doc_hv(m.get("hv") or "")
            if not d:
                return await self.gui({"type": "loi", "text": "Không có học viên này"})
            if d.get("chu"):                               # Codex P1 #158: con dùng quyền của tài khoản phụ huynh (+ lớp)
                return await self.gui({"type": "loi", "text": "Hồ sơ con dùng quyền của tài khoản phụ huynh — cấp quyền ở phụ huynh"})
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
    """Cookie quản trị hợp lệ? Đúng thì phần còn lại của request chạy với danh tính QUẢN TRỊ ở tầng kho (thấy mọi gia
    đình — cách ly gia đình, `kho.con_cua`)."""
    mk = os.environ.get("ADMIN_MAT_KHAU")
    if not mk:
        mo = luu_tru.che_do() == "tep"
    else:
        import oauth
        mo = bool(cookie) and oauth.doc(cookie, "admin") is not None
    if mo:
        kho.dat_ai(kho.quan_tri())
    return mo


async def trang_ho_tro(req: Request):
    if not admin_mo(req.cookies.get(COOKIE_ADMIN)):
        return RedirectResponse("/admin", 302)
    return _html("admin_ho_tro.html")


async def api_ho_tro(req: Request):
    if not admin_mo(req.cookies.get(COOKIE_ADMIN)):
        return JSONResponse({"error": "chua_dang_nhap", "message": "Đăng nhập admin trước"}, 401)
    return await __import__("ho_tro").api_admin(req)


def _html(ten, kieu="text/html"):
    return Response((HERE / ten).read_bytes(),
                    headers={"Cache-Control": "no-store", "Content-Type": f"{kieu}; charset=utf-8"})


def _trang_chu():
    """Landing: thay <!--ROBOT:kieu:co--> bằng robot vẽ tay của giao_dien (một nguồn hình)."""
    import giao_dien as gd
    h = (HERE / "gioi_thieu.html").read_text(encoding="utf-8")
    h = re.sub(r"<!--ROBOT:(\w+):(\d+)-->", lambda m: gd.robot(m.group(1), int(m.group(2))), h)
    return HTMLResponse(h, headers={"Cache-Control": "no-store"})


async def _logo_hang_js(req: Request):
    """Logo hãng cho chữ admin dựng bằng JS (icon_hang.js_logo) — trang server dựng thì middleware GanLogo lo."""
    import icon_hang
    return Response(icon_hang.js_logo(), headers={"Cache-Control": "public, max-age=300",
                                                    "Content-Type": "text/javascript; charset=utf-8"})


async def _giao_dien_css(req: Request):
    import giao_dien as gd
    return Response(gd.CSS, headers={"Cache-Control": "public, max-age=300", "Content-Type": "text/css; charset=utf-8"})


LP_KIEU = {".webp": "image/webp", ".jpg": "image/jpeg", ".png": "image/png", ".mp4": "video/mp4", ".svg": "image/svg+xml"}


async def anh_landing(req: Request):
    """Ảnh/video của landing page (thư mục lp/). Trên Vercel các tệp này được phục vụ tĩnh trước rewrite,
    route này để chạy local và cho test."""
    ten = req.path_params["ten"]
    duoi = pathlib.Path(ten).suffix.lower()
    if not re.fullmatch(r"[a-z0-9-]+\.[a-z0-9]+", ten) or duoi not in LP_KIEU or not (HERE / "lp" / ten).is_file():
        return PlainTextResponse("không có", status_code=404)
    return FileResponse(HERE / "lp" / ten, media_type=LP_KIEU[duoi], headers={"Cache-Control": "public, max-age=86400"})


# Favicon = biểu tượng AiiRob (hạt cà phê AiiCafe, #2369B7) trên ô trắng bo góc — cùng lp/aiirob-icon.svg.
FAVICON_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">'
               '<rect width="1024" height="1024" rx="224" fill="#fff"/>'
               '<g fill="#2369B7"><g transform="translate(103.8840579710145,192.0) scale(0.5797101449275363)"><g transform="translate(0,1104) scale(0.1,-0.1)"><path d="M6893 10956 c-125 -41 -414 -202 -678 -379 -161 -108 -299 -209 -345 -252 -25 -23 -106 -91 -180 -151 -794 -635 -1500 -1393 -2024 -2173 -64 -95 -128 -196 -143 -225 -14 -28 -34 -63 -44 -78 -28 -38 -150 -251 -212 -368 -89 -168 -131 -251 -183 -365 -30 -66 -65 -140 -76 -165 -51 -111 -178 -447 -219 -580 -78 -256 -135 -475 -164 -640 -15 -80 -33 -179 -40 -221 -50 -272 -65 -879 -31 -1234 17 -176 90 -581 122 -678 9 -26 28 -93 44 -150 35 -128 73 -241 110 -332 16 -38 37 -90 45 -115 20 -57 58 -139 163 -349 122 -243 221 -401 432 -693 375 -520 941 -998 1548 -1310 236 -121 404 -190 692 -287 223 -76 334 -105 490 -130 155 -26 196 -37 221 -62 18 -18 36 -19 343 -19 l323 0 6 67 c4 38 7 2490 7 5451 0 4782 -2 5386 -15 5412 -29 57 -77 63 -192 26z"/><path d="M7621 10516 c-53 -30 -50 124 -51 -2507 l0 -2446 23 -21 c12 -11 35 -25 50 -31 36 -14 4254 -15 4290 -2 65 25 70 60 28 200 -17 53 -39 125 -49 161 -80 264 -201 559 -357 875 -98 197 -125 248 -245 450 -183 310 -395 615 -639 920 -53 66 -116 147 -141 179 -205 271 -809 870 -1225 1217 -298 247 -674 520 -930 674 -44 27 -108 67 -142 90 -126 86 -504 256 -567 255 -11 -1 -32 -7 -45 -14z"/><path d="M7650 5030 c-19 -5 -45 -20 -57 -35 l-23 -26 0 -2447 c0 -1346 3 -2464 6 -2485 l7 -37 332 0 c310 0 333 1 349 18 21 24 63 36 214 62 714 121 1561 526 2093 1000 218 196 290 265 407 393 228 250 411 497 574 772 100 169 241 460 289 595 11 30 33 89 49 130 113 295 195 673 240 1115 26 253 5 795 -34 889 -29 69 -9 67 -669 64 -481 -2 -597 -6 -619 -17 -61 -31 -58 43 -58 -1356 l0 -1277 -29 -29 c-36 -35 -55 -36 -112 -5 -180 99 -715 359 -749 363 -34 5 -56 -2 -147 -47 -60 -29 -231 -113 -382 -188 -151 -74 -291 -137 -311 -139 -29 -4 -42 0 -66 20 l-29 25 -5 1295 c-6 1424 0 1315 -67 1344 -26 10 -145 13 -600 12 -312 -1 -584 -5 -603 -9z"/></g></g></g>'
               '</svg>')


async def _khong_co(req: Request, exc=None):
    """404 cho người: nói chuyện gì xảy ra + đường đi tiếp (tiêu chí: lỗi có câu tiếng Việt chỉ việc tiếp theo).
    API/MCP vẫn nhận 404 chữ thường như cũ."""
    if req.url.path.startswith(("/mcp", "/api", "/token", "/register", "/ws")) or "text/html" not in req.headers.get("accept", ""):
        return PlainTextResponse(getattr(exc, "detail", None) or "không có", status_code=404)
    import giao_dien as gd
    import trang_oauth as t
    return HTMLResponse(t._khung(
        f'<div class="trong" style="margin-top:8px">{gd.robot("nghi", 96)}<b>Không có trang này</b>'
        '<p>Đường dẫn có thể gõ nhầm hoặc trang đã đổi chỗ. Chọn nơi bạn muốn đến:</p></div>'
        '<a class="nut" href="/phu-huynh">Trang phụ huynh</a>'
        '<a class="nut nut-phu" href="/giao-vien">Trang giáo viên</a>'
        '<p class="ghi">Cần giúp? <a href="/huong-dan">Hướng dẫn &amp; hỏi đáp</a> · Hotline 0707 678 469</p>', tab="Không có trang"),
        404)


async def _thach_thuc_openai(req: Request):
    t = (os.environ.get("OPENAI_APPS_CHALLENGE") or "").strip()
    return PlainTextResponse(t, headers={"Cache-Control": "no-store"}) if t else PlainTextResponse("không có", status_code=404)


async def favicon(req: Request):
    return Response(FAVICON_SVG, headers={"Content-Type": "image/svg+xml", "Cache-Control": "public, max-age=86400"})


def trang_dang_nhap_admin(loi="") -> str:
    import trang_oauth as t
    return t._khung(
        "<h1>Quản trị AiiRob</h1><p class=\"phu\">Dành cho người vận hành AiiLab. Nhập mật khẩu quản trị.</p>" + t._bao(loi)
        # ô username ẩn, không có name: chỉ để trình quản lý mật khẩu lưu được tên đi kèm mật khẩu
        + '<form method="post" action="/admin/dang-nhap"><input type="text" autocomplete="username" value="admin" '
          'hidden aria-hidden="true" tabindex="-1"><label for="mk">Mật khẩu</label>'
          # autofocus + aria-invalid CHỈ khi đang báo lỗi, như các form đăng nhập khác (#150)
          + t.o_mat_khau("mk", "mk", t._o("mk", "loi" if loi else "", "mk"))
          + '<button type="submit" data-cho="Đang vào…">Vào trang quản trị</button></form>', chan=False, tab="Quản trị")


async def trang_admin(req: Request):
    if admin_mo(req.cookies.get(COOKIE_ADMIN)):
        import trang_onboard
        if trang_onboard.can_onboard("admin"):          # lần đầu: đi hết các bước onboard đã (Thanh 17/10)
            return RedirectResponse(trang_onboard.D_AD, 303)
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


# ---------------------------------------------------------------- WebSocket

def _cung_nguon(ws: WebSocket) -> bool:
    """Origin phải trùng host: chặn trang lạ mở WebSocket tới đây bằng trình duyệt nạn nhân."""
    o = ws.headers.get("origin")
    if not o:
        return True                      # client không phải trình duyệt (bench, test)
    from urllib.parse import urlsplit
    return urlsplit(o).netloc == ws.headers.get("host")


async def ws_admin(ws: WebSocket):
    if not _cung_nguon(ws) or not admin_mo(ws.cookies.get(COOKIE_ADMIN)):
        await ws.close(code=4401)        # admin.html thấy 4401 thì chuyển sang trang đăng nhập
        return
    await ws.accept()
    await Admin(WsBoc(ws)).chay()


def trang_cu(req):
    """Link cũ `/hoc`, `/v/<mã>` (trang học giọng nói, gỡ #153) → trang chọn giáo trình khi có OAuth, không
    thì landing. Không 500, không lộ mã: phần mã của `/v/<mã>` bị bỏ."""
    return RedirectResponse("/phu-huynh" if os.environ.get("BASE_URL") and os.environ.get("BI_MAT") else "/", 302)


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
    if not gv or gv.get("trang_thai") != "hoat_dong":
        return None
    kho.dat_ai(kho.giao_vien(gv["id"]))         # cách ly gia đình: chỉ đọc con thuộc lớp mình + học thử của mình
    return gv


def dat_cookie_gv(r, gv: dict):
    """Cookie phiên trang giáo viên (path /giao-vien). Dùng chung: form /giao-vien và cửa học viên/phụ huynh khi người
    đăng nhập nhầm cửa bằng tài khoản giáo viên (tự chuyển, Thanh 18/10)."""
    import oauth
    r.set_cookie(COOKIE_GV, oauth.ky({"gv": kho.chuan_ma(gv["ma"])}, "gv", SONG_GV), max_age=SONG_GV,
                 httponly=True, samesite="strict", secure=oauth.goc().startswith("https://"), path="/giao-vien")
    return r


async def trang_giao_vien(req: Request):
    import oauth
    import trang_phu
    if req.method == "GET":
        gv = _gv_tu_cookie(req)
        import trang_onboard
        if gv and trang_onboard.can_onboard(f"gv:{gv['id']}"):
            return RedirectResponse(trang_onboard.D_GV, 303)
        bao = "Đây là tài khoản giáo viên — đã chuyển bạn sang trang giáo viên." if req.query_params.get("nham") else None
        return HTMLResponse(trang_phu.gv_trang(gv, bao=bao) if gv else trang_phu.gv_dang_nhap(),
                            headers={"Cache-Control": "no-store"})
    ip = "gv:" + oauth.ip_cua(req)
    if oauth.bi_khoa(ip):
        return HTMLResponse(trang_phu.gv_dang_nhap("Sai nhiều lần. Chờ 15 phút rồi thử lại."), 429)
    f = await req.form()
    if f.get("ten_dn"):                              # #42: tài khoản + mật khẩu
        tk = kho.dang_nhap_tk(str(f.get("ten_dn")), str(f.get("mat_khau", "")))
        if tk and tk.get("vai") != "giao_vien":
            # Vào nhầm cửa (Thanh 18/10): mật khẩu ĐÚNG của phụ huynh → đăng nhập và chuyển sang trang đúng vai.
            # Mật khẩu đã đúng nên chuyển không lộ gì; sai thì vẫn một lời chung như trước.
            import trang_chon_khoa
            ai = {"hv": tk.get("hv"), "mm": oauth.dau_tk(tk), "tk": tk["ten_dang_nhap"]}
            if oauth.con_hieu_luc(ai):
                return oauth.dat_nho(RedirectResponse(trang_chon_khoa.cua_cua(ai["hv"]) + "?nham=1", 303), ai)
        gv = kho.doc_gv_id(tk.get("gv", "")) if tk and tk.get("vai") == "giao_vien" else None
    else:
        gv = kho.doc_gv(str(f.get("ma", "")))
    if not gv or gv.get("trang_thai") != "hoat_dong":
        oauth.ghi_sai(ip)
        if f.get("ten_dn"):
            # Một lời cho cả "sai mật khẩu" lẫn "tài khoản phụ huynh": tách ra là lộ mật khẩu phụ huynh đúng
            return HTMLResponse(trang_phu.gv_dang_nhap("Sai tên đăng nhập hoặc mật khẩu giáo viên.",
                                                       ten_dn=str(f.get("ten_dn")), cho="tk"), 401)
        return HTMLResponse(trang_phu.gv_dang_nhap("Mã giáo viên không đúng.", cho="ma", ma=str(f.get("ma", ""))), 401)
    return dat_cookie_gv(RedirectResponse("/giao-vien", 303), gv)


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


async def nap_goi_gv(req: Request):
    """POST /giao-vien/nap-goi — giáo viên nạp gói giáo trình soạn sẵn (.docx/.txt, `goi_prompt`). Không gọi AI nào."""
    import goi_prompt
    import trang_phu
    gv = _gv_tu_cookie(req)
    if not gv:
        return RedirectResponse("/giao-vien", 303)
    if not any(kho.gv_co_quyen(gv, q) for q in ("soan", "sua_tat_ca")):
        return HTMLResponse(trang_phu.gv_trang(gv, loi="Bạn chưa có quyền soạn bài."), 403)
    f = await req.form()
    tep, ma, ten = f.get("tep"), kho.chuan_ma(str(f.get("ma") or ""))[:30], str(f.get("ten") or "").strip()[:80]
    if not tep or not hasattr(tep, "read") or not ma or not ten:
        return HTMLResponse(trang_phu.gv_trang(gv, loi="Cần file, mã khoá và tên khoá."), 400)
    du_lieu = await tep.read()
    if len(du_lieu) > 8 * 1024 * 1024:
        return HTMLResponse(trang_phu.gv_trang(gv, loi="File quá 8 MB."), 413)
    cu = kho.doc_sp(ma)
    if cu and not kho.gv_sua_duoc(gv, cu):
        return HTMLResponse(trang_phu.gv_trang(gv, loi=f"Mã «{ma}» đã là khoá của người khác. Chọn mã khác."), 409)
    if cu and not goi_prompt.la_goi(cu):
        return HTMLResponse(trang_phu.gv_trang(gv, loi=f"Mã «{ma}» đang là khoá loại khác, không ghi đè được."), 409)
    try:
        goi = goi_prompt.tach(goi_prompt.chu_tu_file(getattr(tep, "filename", "") or "", du_lieu))
        xb = kho.gv_co_quyen(gv, "xuat_ban") or kho.gv_co_quyen(gv, "sua_tat_ca")
        sp = goi_prompt.luu(ma, ten, goi, tu_khoa=str(f.get("tu_khoa") or "").split(","),
                            nguon=getattr(tep, "filename", "") or "", cau_dut_ket=str(f.get("cau_dut_ket") or ""),
                            tac_gia={"tac_gia": gv.get("id"), "tac_gia_ten": gv.get("ten")} if not cu else None,
                            xuat_ban=xb)
        if not xb:
            sp["trang_thai"] = kho.CHO_DUYET
            kho.ghi_sp(sp)
    except Exception as e:                             # file hỏng / không tách được: nói rõ, không 500
        return HTMLResponse(trang_phu.gv_trang(gv, loi=f"Không nạp được: {e}"), 400)
    bao = (f"Đã nạp «{ten}» ({ma}): {len(goi['ngay'])} ngày, Master Prompt {len(goi['master']):,} ký tự, "
           f"{len(goi['phu'])} prompt ôn tập phụ. "
           + ("Đã xuất bản — học viên học được ngay." if xb else "Đang chờ quản trị viên duyệt xuất bản.")
           + (" Lưu ý: " + " ".join(goi["canh_bao"]) if goi["canh_bao"] else ""))
    return HTMLResponse(trang_phu.gv_trang(kho.doc_gv(gv["ma"]), bao_goi=bao), headers={"Cache-Control": "no-store"})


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
        try:                                       # onboard: máy chủ xác nhận «đã kết nối» (không để người dùng tự tích)
            kho.ghi_ket_noi(oauth.khoa_ob(nguoi), oauth.ten_client(nguoi))
        except Exception as e:                     # ghi hỏng không được chặn lượt học
            print(json.dumps({"su_kien": "loi_ghi_ket_noi", "loi": str(e)[:200]}), flush=True)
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
        oauth.dat_danh_tinh(oauth.ai_cua(nguoi))     # cách ly gia đình ở tầng kho: mọi tool chạy dưới danh tính này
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
        Route("/", lambda r: _trang_chu()),                           # trang chủ = landing page
        Route("/hoc", trang_cu),                                      # trang học giọng nói cũ — gỡ #153
        Route("/gioi-thieu", lambda r: _trang_chu()),
        Route("/admin", trang_admin),
        Route("/v/{ma}", trang_cu),
        Route("/admin/dang-nhap", dang_nhap_admin, methods=["POST"]),
        Route("/tokens.css", lambda r: _html("tokens.css", "text/css")),
        Route("/giao-dien.css", _giao_dien_css),
        Route("/logo-hang.js", _logo_hang_js),
        Route("/lp/{ten}", anh_landing),
        Route("/favicon.ico", favicon), Route("/favicon.svg", favicon),
        Route("/healthz", lambda r: PlainTextResponse("ok", headers={
            "X-AiiRob-Build": os.getenv("VERCEL_GIT_COMMIT_SHA") or "noi-chuyen-349-350",
            "Cache-Control": "no-store",
        })),
        # Vercel có gói đủ tệp ngoài thư mục gốc không (includeFiles): chỉ báo có/không, không lộ nội dung
        Route("/healthz/tep", lambda r: JSONResponse({
            "widget": (HERE / "widget" / "hoc.html").exists(),
            "mau_kien_thuc": len(list((HERE / "mau_kien_thuc").glob("*.json"))),
            "giaotrinh": (HERE / "giaotrinh.json").exists()})),
        Route("/huong-dan", lambda r: HTMLResponse(__import__("trang_huong_dan").trang())),   # onboard 4 vai (Khang 17/10)
        Route("/bat-dau", lambda r: RedirectResponse("/huong-dan", 302)),
        Route("/quyen-rieng-tu", lambda r: HTMLResponse(__import__("trang_phu").QUYEN_RIENG_TU)),
        Route("/dieu-khoan", lambda r: HTMLResponse(__import__("trang_phu").DIEU_KHOAN)),
        Route("/goi", lambda r: HTMLResponse(__import__("trang_phu").GOI)),          # trang THÔNG TIN gói (luật kho ChatGPT)
        Route("/admin/widget", trang_widget_admin),
        Route("/admin/ho-tro", trang_ho_tro),                      # hộp thư chat hỗ trợ chung AiiRob + AiiControl
        Route("/admin/ho-tro/api/{app:str}/{duong:path}", api_ho_tro, methods=["GET", "POST"]),
        WebSocketRoute("/ws-admin", ws_admin),
        # SePay gọi vào — không phụ thuộc OAuth; thiếu SEPAY_WEBHOOK_KEY thì mọi lượt 401
        Route("/api/sepay/webhook", __import__("trang_thanh_toan").webhook, methods=["POST"]),
        Route("/api/apple/thong-bao", __import__("api_m").apple_thong_bao, methods=["POST"]),
        # Xác minh miền khi nộp kho ChatGPT: cổng nộp đưa một token, máy chủ trả NGUYÊN token dạng chữ thường.
        # Đặt env OPENAI_APPS_CHALLENGE rồi deploy lại; chưa đặt thì 404.
        Route("/.well-known/openai-apps-challenge", _thach_thuc_openai),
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
            Route("/token", oauth.doi_token, methods=["POST"]),
            Route("/mcp", McpApp(), methods=["GET", "POST", "DELETE"]),
            # #40: soạn bài từ ChatGPT / Claude Code của giáo viên
            Route("/.well-known/oauth-protected-resource/mcp-soan", oauth.metadata_resource_soan),
            Route("/mcp-soan", McpApp(soan=True), methods=["GET", "POST", "DELETE"]),
            Route("/giao-vien/khoa-api", tao_khoa_api_gv, methods=["POST"]),
            Route("/giao-vien/nap-goi", nap_goi_gv, methods=["POST"]),
            # giáo viên dùng cùng khoá ký BI_MAT nên chỉ bật khi đã cấu hình OAuth
            Route("/giao-vien", trang_giao_vien, methods=["GET", "POST"]),
            # onboard bắt buộc mọi vai (Thanh 17/10): trang_onboard.py
            Route("/giao-vien/bat-dau", __import__("trang_onboard").giao_vien, methods=["GET", "POST"]),
            Route("/giao-vien/bat-dau/kiem", __import__("trang_onboard").giao_vien_kiem),
            Route("/chon-khoa/bat-dau", __import__("trang_onboard").hoc_vien, methods=["GET", "POST"]),
            Route("/chon-khoa/bat-dau/kiem", __import__("trang_onboard").hoc_vien_kiem),
            Route("/admin/bat-dau", __import__("trang_onboard").quan_tri, methods=["GET", "POST"]),
            Route("/giao-vien/thoat", thoat_giao_vien),
            # #153: trang web duy nhất của học viên — chọn giáo trình (cùng hàm với MCP select_course)
            Route("/chon-khoa", __import__("trang_chon_khoa").trang, methods=["GET", "POST"]),
            # vai phụ huynh (Thanh 18/10): cửa riêng, xem mọi con một màn, onboard riêng; màn chọn vai «Bạn là…»
            Route("/phu-huynh", __import__("trang_phu_huynh").trang, methods=["GET", "POST"]),
            Route("/phu-huynh/bat-dau", __import__("trang_onboard").phu_huynh, methods=["GET", "POST"]),
            Route("/phu-huynh/bat-dau/kiem", __import__("trang_onboard").phu_huynh_kiem),
            # API JSON cho app di động phụ huynh (Expo) — hợp đồng ở docs/MOBILE.md
            Route("/api/m/{duong:path}", __import__("api_m").api, methods=["GET", "POST"]),
            Route("/dang-nhap", __import__("trang_phu_huynh").chon_vai),
            # Google / Facebook (Thanh 18/10 tối) — bật theo env, thiếu env thì 404 và nút ẩn
            Route("/dang-nhap/{nha:str}", __import__("dang_nhap_mxh").bat_dau),
            Route("/dang-nhap/{nha:str}/ve", __import__("dang_nhap_mxh").ve),
            # thu tiền theo tháng qua SePay (thu_tien.py) — mặc định TẮT, thiếu env thì trang ghi «sắp mở»
            Route("/thanh-toan", __import__("trang_thanh_toan").trang, methods=["GET", "POST"]),
            Route("/thanh-toan/don/{ma}", __import__("trang_thanh_toan").trang_don_get),
            Route("/thanh-toan/don/{ma}/kiem", __import__("trang_thanh_toan").kiem_don),
        ]
    return t


class CachLy:
    """Middleware ASGI cách ly gia đình: MỌI request (http, websocket) bắt đầu với danh tính VÔ DANH ở tầng kho — không đọc
    được tệp của người học nào. Route nâng danh tính sau khi kiểm cookie/token (`oauth.nguoi_nho`, `_gv_tu_cookie`,
    `admin_mo`, `McpApp`, webhook SePay). Quên nâng ⇒ bị chặn (lỗi), không bao giờ lộ. Phải là lớp NGOÀI CÙNG để
    contextvar bao trùm cả request."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            return await self.app(scope, receive, send)
        tok = kho.dat_ai(kho.an_danh())
        try:
            await self.app(scope, receive, send)
        finally:
            kho._AI.reset(tok)


def tao_app() -> Starlette:
    kho.seed()
    from starlette.middleware import Middleware
    import icon_hang
    return Starlette(routes=_tuyen(), exception_handlers={404: _khong_co},
                     middleware=[Middleware(CachLy), Middleware(icon_hang.GanLogo)])


app = tao_app()


def main():
    import uvicorn
    # Đọc dòng lệnh Ở ĐÂY, không phải lúc import: Vercel và pytest cũng nhập module này
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    PORT = int(args[0]) if args else 8877
    MO_LAN = "--lan" in sys.argv                 # mặc định CHỈ máy này; mở LAN phải nêu rõ
    HOST = "0.0.0.0" if MO_LAN else "127.0.0.1"
    print(f"trang chủ: http://127.0.0.1:{PORT}/      admin: http://127.0.0.1:{PORT}/admin")
    print("⚠ ĐANG MỞ RA CẢ MẠNG LAN (--lan)" + ("" if os.environ.get("ADMIN_MAT_KHAU") else
          ": /admin KHÔNG có mật khẩu, ai cùng mạng cũng xoá được sản phẩm") if MO_LAN
          else "chỉ máy này nghe được (thêm --lan để mở ra mạng LAN)")
    print(f"(kho: {luu_tru.che_do()} · log: log/admin-*.txt)")
    uvicorn.run(app, host=HOST, port=PORT, ws_max_size=20 * 1024 * 1024, log_level="warning")


if __name__ == "__main__":
    main()
