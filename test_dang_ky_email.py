"""Đăng ký phụ huynh bằng email + mã 6 số (#293, dang_ky_email.py). SMTP giả lập — không gửi thư thật."""
import re
import smtplib

import pytest

import dang_ky_email as dk
import kho
import luu_tru
import oauth
from test_api_m import _dk, _h, _tc
from test_chatgpt import MK, ung_dung  # noqa: F401  (fixture)

EMAIL = "lan@gmail.com"


class SmtpGia:
    thu: list = []
    hong = None                 # ngoại lệ ném khi gửi
    tra_loi = (250, b"Ok gia-lap")

    def __init__(self, host, port, timeout):
        self.buoc = [(host, port)]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self, context):
        assert context.check_hostname and context.verify_mode.name == "CERT_REQUIRED"
        self.buoc.append("tls")

    def login(self, u, p):
        assert self.buoc[-1] == "tls"                       # không gửi mật khẩu trước STARTTLS
        self.buoc.append((u, p))

    def send_message(self, m, to_addrs):
        assert self.buoc == [("smtp.vidu.test", 587), "tls", ("u", "bi-mat-smtp")]
        if SmtpGia.hong:
            raise SmtpGia.hong
        SmtpGia.thu.append((to_addrs, m))


@pytest.fixture
def thu(ung_dung, monkeypatch):  # noqa: F811
    SmtpGia.thu, SmtpGia.hong = [], None
    monkeypatch.setattr(dk, "_SMTP", SmtpGia)
    for k, v in (("SMTP_HOST", "smtp.vidu.test"), ("SMTP_PORT", "587"), ("SMTP_USER", "u"), ("SMTP_PASS", "bi-mat-smtp")):
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("MAIL_FROM", raising=False)
    with _tc(ung_dung) as c:
        yield c


def _gui(c, email=EMAIL, ip="1.1.1.1"):
    return c.post("/api/m/dang-ky/gui-ma", json={"email": email}, headers={"x-forwarded-for": ip})


def _xn(c, ma, email=EMAIL, mk=MK, **k):
    return c.post("/api/m/dang-ky/xac-nhan", json={"email": email, "ma": ma, "mk": mk, **k})


def _chu(m):
    return m.get_body(("plain",)).get_content()


def _ma():
    return re.search(r"\b\d{6}\b", _chu(SmtpGia.thu[-1][1]))[0]


def _khac(ma):
    return f"{(int(ma) + 1) % 10 ** 6:06d}"


def _qua_cho(email=EMAIL):
    luu_tru.bo_tam(f"dkma:cho:{oauth.bam(email)}")


def test_ma_dung_tao_tai_khoan_da_xac_minh_va_dung_mot_lan(thu):
    r = _gui(thu, "  Lan@Gmail.com ")
    assert r.status_code == 200 and r.json() == {"ok": True, "guiLai": 45, "hanPhut": 10}
    (den, m), = SmtpGia.thu
    assert den == [EMAIL] and m["From"] == "AiiRob <no-reply@aiilab.vn>" and m["To"] == EMAIL
    assert kho.doc_tk(EMAIL) is None                        # chưa nhập mã: chưa có tài khoản
    ma = _ma()
    assert ma in m.get_body(("html",)).get_content()
    assert ma not in luu_tru.doc_tam(dk._k(EMAIL))         # kho chỉ có bản băm
    r = _xn(thu, ma)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["moi"] is True and j["ph"]["tenDangNhap"] == EMAIL and j["ph"]["ten"] == "lan"
    assert kho.doc_tk(EMAIL)["email_xac_minh"] is True
    assert thu.get("/api/m/toi", headers=_h(j["token"])).status_code == 200
    assert thu.post("/api/m/dang-nhap", json={"dinhDanh": EMAIL, "mk": MK}).status_code == 200
    r = _xn(thu, ma)
    assert r.status_code == 400 and r.json()["error"] == "ma_het_han"


def test_ma_sai_qua_5_lan_thi_huy(thu):
    _gui(thu)
    ma = _ma()
    for con in (4, 3, 2, 1):
        r = _xn(thu, _khac(ma))
        assert r.status_code == 400 and r.json()["error"] == "ma_sai" and f"Còn {con} lần" in r.json()["message"]
    assert _xn(thu, _khac(ma)).json()["error"] == "ma_het_han"
    assert _xn(thu, ma).json()["error"] == "ma_het_han"      # mã đúng cũng không dùng được nữa
    assert kho.doc_tk(EMAIL) is None
    _qua_cho()
    _gui(thu)
    assert _xn(thu, _ma()).status_code == 200                # xin mã mới thì đếm lại từ đầu


def test_nhap_loi_khong_ton_luot_thu(thu):
    _gui(thu)
    ma = _ma()
    for _ in range(6):
        assert _xn(thu, ma, mk="12345").json()["error"] == "mk_ngan"
        assert _xn(thu, "12345").json()["error"] == "ma_sai"
        assert _xn(thu, "１２３４５６").json()["error"] == "ma_sai"      # chữ số toàn góc
    assert _xn(thu, ma).status_code == 200


@pytest.mark.parametrize("tre,http", [(dk.HAN_MA - 5, 200), (dk.HAN_MA + 1, 400)])
def test_het_han(thu, monkeypatch, tre, http):
    _gui(thu)
    ma, that = _ma(), dk.time.time
    monkeypatch.setattr(dk.time, "time", lambda: that() + tre)
    r = _xn(thu, ma)
    assert r.status_code == http and (http == 200 or r.json()["error"] == "ma_het_han")
    assert bool(kho.doc_tk(EMAIL)) is (http == 200)


def test_gui_lai_phai_cho_45_giay_va_ma_cu_het_dung(thu, monkeypatch):
    # hai mã khác nhau chắc chắn
    ds = iter([111111, 222222])
    monkeypatch.setattr(dk.secrets, "randbelow", lambda n: next(ds))
    _gui(thu)
    cu = _ma()
    r = _gui(thu, ip="2.2.2.2")
    assert r.status_code == 429 and r.json()["error"] == "vua_gui" and len(SmtpGia.thu) == 1
    _qua_cho()
    assert _gui(thu).status_code == 200
    assert _xn(thu, cu).json()["error"] == "ma_sai"
    assert _xn(thu, _ma()).status_code == 200


def test_gioi_han_theo_email_va_ip(thu):
    for i in range(5):
        assert _gui(thu, f"lan+{i}@gmail.com", ip=f"3.3.3.{i}").status_code == 200       # nhãn «+» tính chung một hộp thư
        _qua_cho()
    r = _gui(thu, ip="3.3.3.9")
    assert r.status_code == 429 and r.json()["error"] == "qua_nhieu_lan" and len(SmtpGia.thu) == 5
    for i in range(dk.GUI_IP_GIO):
        assert _gui(thu, f"nguoi{i}@gmail.com", ip="4.4.4.4").status_code == 200
    assert _gui(thu, "nua@gmail.com", ip="4.4.4.4").json()["error"] == "qua_nhieu_lan"
    assert _gui(thu, "nua@gmail.com", ip="5.5.5.5").status_code == 200   # IP bị chặn không đặt được khoá chờ cho email này


def test_email_da_co_tai_khoan_api_tra_y_het(thu):
    cu = _dk(thu)                                            # đường đăng ký cũ (app bản cũ) vẫn chạy
    truoc = kho.doc_tk("an@gmail.com")
    a, b = _gui(thu, "an@gmail.com"), _gui(thu, "moi@gmail.com")
    assert (a.status_code, a.json()) == (b.status_code, b.json()) and a.status_code == 200
    m = next(m for d, m in SmtpGia.thu if d == ["an@gmail.com"])
    assert "đã có tài khoản" in _chu(m) and not re.search(r"\b\d{6}\b", _chu(m))
    ma_moi = _ma()
    for _ in range(6):                                       # thử sai: hai bên cũng giống hệt
        x, y = _xn(thu, _khac(ma_moi), "an@gmail.com"), _xn(thu, _khac(ma_moi), "moi@gmail.com")
        assert (x.status_code, x.json()) == (y.status_code, y.json())
    assert _gui(thu, "an@gmail.com").json() == _gui(thu, "moi@gmail.com").json()          # cùng 429
    assert kho.doc_tk("an@gmail.com") == truoc
    assert thu.get("/api/m/toi", headers=_h(cu["token"])).status_code == 200


def test_tai_khoan_xuat_hien_giua_hai_buoc_thi_khong_ghi_de(thu):
    _gui(thu)
    ma = _ma()
    _dk(thu, "Người khác", EMAIL)
    truoc = kho.doc_tk(EMAIL)
    r = _xn(thu, ma, mk="matkhau-khac")
    assert r.status_code == 400 and r.json()["error"] == "dang_ky_loi" and kho.doc_tk(EMAIL) == truoc


@pytest.mark.parametrize("loi", [smtplib.SMTPDataError(454, b"Throttling lan@gmail.com"), smtplib.SMTPAuthenticationError(535, b"x"),
                                 smtplib.SMTPRecipientsRefused({EMAIL: (554, b"x")}), TimeoutError("cham")])
def test_ses_loi_thi_bao_ro_khong_tao_gi(thu, caplog, loi):
    SmtpGia.hong = loi
    for _ in range(6):                                       # gửi hỏng không ăn hạn mức 5 thư/giờ
        r = _gui(thu)
        assert r.status_code == 503 and r.json()["error"] == "chua_gui_duoc"
    assert luu_tru.doc_tam(dk._k(EMAIL)) is None and kho.doc_tk(EMAIL) is None
    assert EMAIL not in caplog.text and "bi-mat-smtp" not in caplog.text
    SmtpGia.hong = None
    assert _gui(thu).status_code == 200                      # thử lại ngay được, không phải chờ 45 giây


def test_thieu_cau_hinh_smtp(thu, monkeypatch):
    monkeypatch.delenv("SMTP_PASS")
    r = _gui(thu)
    assert r.status_code == 503 and r.json()["error"] == "chua_gui_duoc" and not SmtpGia.thu


@pytest.mark.parametrize("e", ["", "0912345678", "a@b", "a,b@gmail.com", "a<b>@gmail.com", "a@b.vn\r\nBcc: x@y.vn", "a b@gmail.com", "lân@gmail.com",
                               ".a@gmail.com", "x" * 65 + "@gmail.com"])
def test_email_sai_dang(thu, e):
    r = _gui(thu, e)
    assert r.status_code == 400 and r.json()["error"] == "email_sai" and not SmtpGia.thu


def test_log_khong_co_email_va_ma(thu, caplog):
    _gui(thu)
    assert "250" in caplog.text and EMAIL not in caplog.text and _ma() not in caplog.text
