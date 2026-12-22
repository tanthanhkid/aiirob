"""Đăng ký phụ huynh bằng email + mật khẩu + mã xác nhận 6 số gửi qua email (#293). Hợp đồng API: docs/MOBILE.md.

Hai bước: `gui_ma(email, ip)` gửi thư → `xac_nhan(email, ma, mk, ten)` tạo tài khoản `email_xac_minh = True`.
- Mã sinh bằng `secrets`, kho chỉ giữ HMAC (khoá `BI_MAT`) — 6 số mà băm trần thì ai đọc được kho dò ra ngay. Hạn 10 phút, sai 5 lần thì
  huỷ, dùng một lần. Số lần thử đếm bằng INCR TRƯỚC khi so: nhiều lượt song song không vượt được trần.
- Email ĐÃ có tài khoản: API trả y hệt email mới (cùng câu trả lời, cùng giới hạn, cùng có một bản ghi mã để thử sai cũng ra lỗi giống nhau);
  chỉ khác nội dung thư — thư báo «đã có tài khoản», không có mã. Mã của bản ghi đó không gửi cho ai.
- Mật khẩu chỉ gửi ở bước xác nhận, không lưu ở bước gửi mã: người lạ xin mã cho email của người khác không cài được mật khẩu của mình vào.
- Thư gửi qua SMTP (SES). Thiếu cấu hình / gửi hỏng ⇒ `LoiDangKy` 503, không có mã nào được lưu. Log không có email, không có mã.
"""
import hashlib
import hmac
import html
import json
import logging
import os
import re
import secrets
import smtplib
import ssl
import time
from email.message import EmailMessage

import kho
import luu_tru
import oauth

HAN_MA = 10 * 60            # giây mã còn dùng được
SAI_TOI_DA = 5              # sai tới lần này thì huỷ mã
GUI_LAI = 45                # giây giữa hai lần gửi cho một email
GUI_IP_GIO = 20             # lượt xin mã mỗi IP mỗi giờ (cả nhà / cả trường sau một NAT)
GUI_EMAIL = ((5, 3600), (10, 86400))      # (trần, cửa sổ) mỗi email — trần ngày chặn dò mã bằng cách xin mã mới liên tục
NGUOI_GUI = "AiiRob <no-reply@aiilab.vn>"
# Hẹp hơn `kho.MAU_EMAIL`: địa chỉ này đi vào lệnh SMTP và header «To» nên chỉ nhận ký tự ASCII không cần trích dẫn (dot-atom, RFC 5322).
MAU_EMAIL = r"[a-z0-9!#$%&'*+/=?^_`{|}~-]+(\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*@[a-z0-9-]+(\.[a-z0-9-]+)+"
log = logging.getLogger("dang_ky_email")


class LoiDangKy(Exception):
    def __init__(self, ma: str, thong_diep: str, http: int = 400):
        super().__init__(thong_diep)
        self.ma, self.thong_diep, self.http = ma, thong_diep, http


# ---------------------------------------------------------------- gửi thư

class _SMTP(smtplib.SMTP):
    """`sendmail` bỏ mất câu trả lời của lệnh DATA (mã + ID thư của SES) — giữ lại để ghi log đối chiếu."""
    tra_loi: tuple = (0, b"")

    def data(self, msg):
        self.tra_loi = super().data(msg)
        return self.tra_loi


def _gui_thu(den: str, tieu_de: str, chu: str, trang: str):
    host, user, mk = (os.environ.get(k, "").strip() for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS"))
    if not (host and user and mk):
        log.error("thiếu cấu hình SMTP_HOST / SMTP_USER / SMTP_PASS")
        raise LoiDangKy("chua_gui_duoc", "Máy chủ chưa gửi được email xác nhận. Thử lại sau ít phút, hoặc đăng ký bằng Google.", 503)
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = os.environ.get("MAIL_FROM", "").strip() or NGUOI_GUI, den, tieu_de
    m["Auto-Submitted"] = "auto-generated"
    m.set_content(chu)
    m.add_alternative(trang, subtype="html")
    tls = ssl.create_default_context()
    tls.check_hostname = True                              # ghi rõ (vốn là mặc định): phải đúng chứng chỉ của máy chủ thư mới gửi mật khẩu
    tls.verify_mode = ssl.CERT_REQUIRED
    try:
        with _SMTP(host, int(os.environ.get("SMTP_PORT") or 587), timeout=10) as s:
            s.starttls(context=tls)
            s.login(user, mk)
            s.send_message(m, to_addrs=[den])
            ma, loi = s.tra_loi
            log.warning("SES nhận thư: %s %s", ma, loi.decode("ascii", "replace")[:120])
    except (smtplib.SMTPException, OSError, ValueError) as e:
        # Không in `e`: lỗi SMTP kèm địa chỉ người nhận.
        log.error("gửi thư hỏng: %s %s", type(e).__name__, getattr(e, "smtp_code", ""))
        raise LoiDangKy("chua_gui_duoc", "Chưa gửi được email xác nhận. Kiểm tra lại địa chỉ email rồi thử lại sau ít phút.", 503) from None


def _khung(than: str) -> str:
    return ('<div style="font-family:Arial,sans-serif;font-size:16px;line-height:1.5;color:#0B1F3B;max-width:480px;margin:0 auto;padding:24px">'
            f'<p style="font-size:20px;font-weight:bold;color:#5443D6;margin:0 0 16px">AiiRob</p>{than}'
            '<p style="font-size:13px;color:#667085;margin-top:24px">Thư tự động từ AiiRob, vui lòng không trả lời thư này.</p></div>')


def _thu_ma(den: str, ma: str):
    phut = HAN_MA // 60
    bo_qua = "Nếu bạn không đăng ký AiiRob, hãy bỏ qua thư này. Không đưa mã này cho bất kỳ ai."
    _gui_thu(den, "Mã xác nhận đăng ký AiiRob",
             f"Mã xác nhận đăng ký AiiRob của bạn: {ma}\n\nMã dùng được trong {phut} phút.\n{bo_qua}\n",
             _khung(f'<p>Mã xác nhận đăng ký của bạn:</p><p style="font-size:32px;font-weight:bold;letter-spacing:8px;margin:8px 0">{ma}</p>'
                    f'<p>Mã dùng được trong {phut} phút.</p><p>{bo_qua}</p>'))


def _thu_da_co(den: str):
    d1 = f"Có yêu cầu đăng ký AiiRob bằng email {den}, nhưng email này đã có tài khoản."
    d2 = "Hãy mở ứng dụng AiiRob, chọn «Tôi đã có tài khoản» rồi đăng nhập. Nếu bạn không gửi yêu cầu này, hãy bỏ qua thư; tài khoản không thay đổi."
    _gui_thu(den, "Email này đã có tài khoản AiiRob", f"{d1}\n\n{d2}\n", _khung(f"<p>{html.escape(d1)}</p><p>{d2}</p>"))


# ---------------------------------------------------------------- mã

def _email(s: str) -> str:
    e = (s or "").strip().lower()
    if len(e) > 120 or len(e.split("@")[0]) > 64 or not re.fullmatch(MAU_EMAIL, e):
        raise LoiDangKy("email_sai", "Email chưa đúng. Ví dụ: ten@gmail.com")
    return e


def _k(email: str) -> str:
    return "dkma:" + oauth.bam(email)


def _bam_ma(email: str, id_: str, ma: str) -> str:
    return hmac.new(oauth.bi_mat().encode(), f"dang-ky-email|{email}|{id_}|{ma}".encode(), hashlib.sha256).hexdigest()


def gui_ma(email: str, ip: str) -> dict:
    email = _email(email)
    # IP kiểm TRƯỚC: IP đã quá trần thì không được đặt khoá chờ 45 giây hay ăn hạn mức của email người khác.
    if luu_tru.dem(f"dkma:ip:{oauth.bam(ip)}", 3600) > GUI_IP_GIO:
        raise LoiDangKy("qua_nhieu_lan", "Mạng này xin mã quá nhiều lần. Chờ một giờ rồi thử lại.", 429)
    # «ten+nhan@…» cùng một hộp thư với «ten@…» ở đa số nhà cung cấp: tính chung hạn mức để không dội thư vào một người.
    ten, mien = email.split("@")
    hop = oauth.bam(f"{ten.split('+')[0] or ten}@{mien}")
    if not luu_tru.dat_neu_chua(f"dkma:cho:{hop}", GUI_LAI):
        raise LoiDangKy("vua_gui", f"Vừa gửi mã tới email này. Chờ {GUI_LAI} giây rồi gửi lại.", 429)
    for tran, cua_so in GUI_EMAIL:
        if luu_tru.dem(f"dkma:email:{cua_so}:{hop}", cua_so) > tran:
            raise LoiDangKy("qua_nhieu_lan", "Email này đã xin mã quá nhiều lần. Thử lại sau, hoặc đăng ký bằng Google.", 429)
    ma, id_ = f"{secrets.randbelow(10 ** 6):06d}", secrets.token_hex(12)
    try:
        if kho.doc_tk(email):
            _thu_da_co(email)
        else:
            _thu_ma(email, ma)
    except LoiDangKy:
        # Chưa gửi được gì: không bắt chờ 45 giây, không tính vào hạn mức của email (hạn mức IP vẫn tính).
        luu_tru.bo_tam(f"dkma:cho:{hop}")
        for _tran, cua_so in GUI_EMAIL:
            luu_tru.giam(f"dkma:email:{cua_so}:{hop}")
        raise
    # Lưu SAU khi SES nhận thư; ghi đè bản ghi cũ ⇒ mã cũ hết dùng.
    luu_tru.ghi_tam(_k(email), json.dumps({"id": id_, "bam": _bam_ma(email, id_, ma), "het": time.time() + HAN_MA}), HAN_MA)
    return {"ok": True, "guiLai": GUI_LAI, "hanPhut": HAN_MA // 60}


def _het_ma() -> LoiDangKy:
    return LoiDangKy("ma_het_han", "Mã đã hết hạn hoặc không còn dùng được. Bấm «Gửi lại mã» để nhận mã mới.")


def xac_nhan(email: str, ma: str, mk: str, ten: str = "") -> dict:
    """Mã đúng → tạo tài khoản, trả tài khoản (kèm băm, cho `_phien`)."""
    email = _email(email)
    if len(mk or "") < 6:                                  # kiểm trước khi đụng tới mã: lỗi nhập không tốn lượt thử
        raise LoiDangKy("mk_ngan", "Mật khẩu ít nhất 6 ký tự")
    if not re.fullmatch(r"[0-9]{6}", ma or ""):
        raise LoiDangKy("ma_sai", "Mã xác nhận gồm 6 chữ số.")
    try:
        d = json.loads(luu_tru.doc_tam(_k(email)) or "null")
    except ValueError:
        d = None
    if not d or d["het"] < time.time():
        raise _het_ma()
    lan = luu_tru.dem(f"dkma:thu:{d['id']}", HAN_MA + 60)
    if lan > SAI_TOI_DA:
        raise _het_ma()
    if not hmac.compare_digest(_bam_ma(email, d["id"], ma), d["bam"]):
        if lan >= SAI_TOI_DA:
            raise LoiDangKy("ma_het_han", f"Nhập sai {SAI_TOI_DA} lần nên mã đã bị huỷ. Bấm «Gửi lại mã» để nhận mã mới.")
        raise LoiDangKy("ma_sai", f"Mã chưa đúng. Còn {SAI_TOI_DA - lan} lần thử.")
    if not luu_tru.dat_neu_chua(f"dkma:dung:{d['id']}", HAN_MA + 60):      # bấm hai lần liền: đúng một lượt qua
        raise _het_ma()
    luu_tru.bo_tam(_k(email))
    try:
        # Màn đăng ký không hỏi tên: lấy phần trước @ như tài khoản Google không có tên (`kho.dang_nhap_mxh`).
        tk = kho.dang_ky_ph(ten.strip() or email.split("@")[0], email, mk, da_xac_minh=True)
    except ValueError as e:                                # email vừa có tài khoản giữa hai bước — người này đã chứng minh là chủ hộp thư
        raise LoiDangKy("dang_ky_loi", str(e)) from None
    return kho.doc_tk(tk["ten_dang_nhap"])
