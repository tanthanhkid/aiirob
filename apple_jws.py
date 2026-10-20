"""Xác minh JWS của StoreKit 2 (signedTransaction từ app, signedPayload của App Store Server Notifications V2) NGAY TẠI MÁY CHỦ,
không gọi App Store Server API ⇒ không cần khoá API App Store Connect (master 20/10, cùng cách với aiicontrol server/lib/apple-jws.ts).

Header có `x5c` = [lá, trung gian, gốc]; chuỗi phải nối tới Apple Root CA G3 GHIM CỨNG dưới đây (kiểm vân tay SHA-256 lúc nạp),
KHÔNG tin chứng chỉ gốc nằm trong x5c (ai cũng tự ký được). Trung gian là CA + có OID Apple 1.2.840.113635.100.6.2.1, lá có OID
1.2.840.113635.100.6.11.1, cả chuỗi còn hạn, chữ ký ES256 (r‖s) đúng bằng khoá của lá. Không có biến môi trường nào đổi được gốc —
test truyền gốc giả qua tham số `goc`.
"""
import base64
import datetime as dt
import hashlib
import json

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.serialization import Encoding
from cryptography.x509.oid import ExtensionOID

# Apple Root CA - G3 (https://www.apple.com/certificateauthority/AppleRootCA-G3.cer), hạn 2039-04-30.
APPLE_ROOT_CA_G3 = b"""-----BEGIN CERTIFICATE-----
MIICQzCCAcmgAwIBAgIILcX8iNLFS5UwCgYIKoZIzj0EAwMwZzEbMBkGA1UEAwwS
QXBwbGUgUm9vdCBDQSAtIEczMSYwJAYDVQQLDB1BcHBsZSBDZXJ0aWZpY2F0aW9u
IEF1dGhvcml0eTETMBEGA1UECgwKQXBwbGUgSW5jLjELMAkGA1UEBhMCVVMwHhcN
MTQwNDMwMTgxOTA2WhcNMzkwNDMwMTgxOTA2WjBnMRswGQYDVQQDDBJBcHBsZSBS
b290IENBIC0gRzMxJjAkBgNVBAsMHUFwcGxlIENlcnRpZmljYXRpb24gQXV0aG9y
aXR5MRMwEQYDVQQKDApBcHBsZSBJbmMuMQswCQYDVQQGEwJVUzB2MBAGByqGSM49
AgEGBSuBBAAiA2IABJjpLz1AcqTtkyJygRMc3RCV8cWjTnHcFBbZDuWmBSp3ZHtf
TjjTuxxEtX/1H7YyYl3J6YRbTzBPEVoA/VhYDKX1DyxNB0cTddqXl5dvMVztK517
IDvYuVTZXpmkOlEKMaNCMEAwHQYDVR0OBBYEFLuw3qFYM4iapIqZ3r6966/ayySr
MA8GA1UdEwEB/wQFMAMBAf8wDgYDVR0PAQH/BAQDAgEGMAoGCCqGSM49BAMDA2gA
MGUCMQCD6cHEFl4aXTQY2e3v9GwOAEZLuN+yRhHFD/3meoyhpmvOwgPUnPWTxnS4
at+qIxUCMG1mihDK1A3UT82NQz60imOlM27jbdoXt2QfyFMm+YhidDkLF1vLUagM
6BgD56KyKA==
-----END CERTIFICATE-----
"""
VAN_TAY_G3 = "63343abfb89a6a03ebb57e9b3f5fa7be7c4f5c756f3017b3a8c488c3653e9179"
_GOC_APPLE = [x509.load_pem_x509_certificate(APPLE_ROOT_CA_G3)]
if hashlib.sha256(_GOC_APPLE[0].public_bytes(Encoding.DER)).hexdigest() != VAN_TAY_G3:
    raise RuntimeError("Chứng chỉ Apple Root CA G3 ghim trong code bị sửa")

OID_TRUNG_GIAN = x509.ObjectIdentifier("1.2.840.113635.100.6.2.1")
OID_LA = x509.ObjectIdentifier("1.2.840.113635.100.6.11.1")


class LoiJws(ValueError):
    pass


def _b64url(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _co_oid(c: x509.Certificate, oid) -> bool:
    try:
        c.extensions.get_extension_for_oid(oid)
        return True
    except x509.ExtensionNotFound:
        return False


def _la_ca(c: x509.Certificate) -> bool:
    try:
        return bool(c.extensions.get_extension_for_oid(ExtensionOID.BASIC_CONSTRAINTS).value.ca)
    except x509.ExtensionNotFound:
        return False


def _ky_boi(con: x509.Certificate, cha: x509.Certificate) -> bool:
    try:
        con.verify_directly_issued_by(cha)
        return True
    except (ValueError, TypeError, InvalidSignature):
        return False


def _con_han(c: x509.Certificate, luc: dt.datetime) -> bool:
    return c.not_valid_before_utc <= luc <= c.not_valid_after_utc


def xac_minh_jws(jws: str, goc: list | None = None, luc: dt.datetime | None = None) -> dict:
    """JWS của Apple → payload (dict). Ném `LoiJws` khi: sai định dạng, không ES256, chuỗi x5c không nối tới gốc được tin, chứng chỉ
    hết hạn hoặc thiếu OID Apple, chữ ký sai. `goc`: CHỈ test truyền (gốc giả); code chạy thật luôn là Apple Root CA G3."""
    goc = goc or _GOC_APPLE
    luc = luc or dt.datetime.now(dt.timezone.utc)
    phan = jws.split(".") if isinstance(jws, str) else []
    if len(phan) != 3:
        raise LoiJws("JWS sai định dạng")
    try:
        dau = json.loads(_b64url(phan[0]))
    except Exception:
        raise LoiJws("Header JWS không đọc được") from None
    if not isinstance(dau, dict) or dau.get("alg") != "ES256":
        raise LoiJws("JWS không ký ES256")
    x5c = dau.get("x5c")
    if not isinstance(x5c, list) or len(x5c) < 2:
        raise LoiJws("Thiếu chuỗi chứng chỉ x5c")
    try:
        la = x509.load_der_x509_certificate(base64.b64decode(x5c[0]))
        tg = x509.load_der_x509_certificate(base64.b64decode(x5c[1]))
    except Exception:
        raise LoiJws("Chứng chỉ trong x5c không đọc được") from None
    g = next((r for r in goc if _ky_boi(tg, r)), None)
    if g is None:
        raise LoiJws("Chuỗi chứng chỉ không nối tới gốc của Apple")
    if not _la_ca(tg) or not _co_oid(tg, OID_TRUNG_GIAN):
        raise LoiJws("Chứng chỉ trung gian không phải của Apple")
    if not _ky_boi(la, tg):
        raise LoiJws("Chứng chỉ lá không do trung gian ký")
    if _la_ca(la) or not _co_oid(la, OID_LA):
        raise LoiJws("Chứng chỉ lá không phải chứng chỉ ký của App Store")
    if not all(_con_han(c, luc) for c in (g, tg, la)):
        raise LoiJws("Chứng chỉ trong chuỗi đã hết hạn")
    try:
        ky = _b64url(phan[2])
    except Exception:
        raise LoiJws("Chữ ký JWS không đọc được") from None
    if len(ky) != 64:
        raise LoiJws("Chữ ký JWS sai")
    khoa = la.public_key()
    if not isinstance(khoa, ec.EllipticCurvePublicKey):
        raise LoiJws("Khoá của chứng chỉ lá không phải EC")
    try:
        khoa.verify(encode_dss_signature(int.from_bytes(ky[:32], "big"), int.from_bytes(ky[32:], "big")),
                    f"{phan[0]}.{phan[1]}".encode(), ec.ECDSA(hashes.SHA256()))
    except InvalidSignature:
        raise LoiJws("Chữ ký JWS sai") from None
    try:
        return json.loads(_b64url(phan[1]))
    except Exception:
        raise LoiJws("Payload JWS không đọc được") from None
