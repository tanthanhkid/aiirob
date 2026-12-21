#!/usr/bin/env python3
"""In số build iOS LỚN NHẤT đã có trên App Store Connect (mọi phiên bản, mọi trạng thái) của một bundle id.

Dùng ở workflow phat-app.yml: số build mới = số này + 1 ⇒ không còn lỗi DUPLICATE khi quên tăng ios.buildNumber.
  python3 scripts/ci/so-build-tf.py <bundle id>
Khoá: biến môi trường ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH (.p8). Chỉ thư viện chuẩn + openssl (JWT ES256).
In 0 nếu app chưa có build nào. Thoát ≠ 0 khi không gọi được API (workflow phải dừng, không đoán số).
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://api.appstoreconnect.apple.com"


def b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def der_to_raw(der: bytes) -> bytes:
    # openssl trả chữ ký DER SEQUENCE{INTEGER r, INTEGER s}; JWT ES256 cần r||s mỗi số 32 byte
    i = 2 + ((der[1] & 0x7F) if der[1] & 0x80 else 0)
    out = b""
    for _ in range(2):
        assert der[i] == 0x02, "DER: mong INTEGER"
        n = der[i + 1]
        out += der[i + 2:i + 2 + n].lstrip(b"\x00").rjust(32, b"\x00")
        i += 2 + n
    return out


def token() -> str:
    kid, iss, path = os.environ["ASC_KEY_ID"], os.environ["ASC_ISSUER_ID"], os.environ["ASC_KEY_PATH"]
    now = int(time.time())
    vao = b64url(json.dumps({"alg": "ES256", "kid": kid, "typ": "JWT"}).encode()) + "." + \
        b64url(json.dumps({"iss": iss, "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"}).encode())
    sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", path], input=vao.encode(), capture_output=True, check=True).stdout
    return vao + "." + b64url(der_to_raw(sig))


def get(url: str, tk: str) -> dict:
    req = urllib.request.Request(url if url.startswith("http") else BASE + url)
    req.add_header("Authorization", "Bearer " + tk)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def main() -> None:
    bundle = sys.argv[1]
    tk = token()
    apps = get("/v1/apps?" + urllib.parse.urlencode({"filter[bundleId]": bundle}), tk)["data"]
    app = next((a for a in apps if a["attributes"]["bundleId"] == bundle), None)
    if not app:
        sys.exit(f"không thấy app {bundle} trên App Store Connect")
    url = "/v1/builds?" + urllib.parse.urlencode({"filter[app]": app["id"], "fields[builds]": "version", "limit": 200})
    lon = 0
    while url:
        d = get(url, tk)
        for b in d["data"]:
            v = b["attributes"]["version"]
            if v.isdigit():
                lon = max(lon, int(v))
        url = d.get("links", {}).get("next")
    print(lon)


if __name__ == "__main__":
    main()
