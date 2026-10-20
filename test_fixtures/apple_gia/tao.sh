#!/bin/sh
# Dựng chuỗi chứng chỉ GIẢ cho test xác minh JWS StoreKit (test_iap_apple.py; cùng bộ với aiicontrol server/lib/test-fixtures/apple-gia). CHỈ dùng trong test — code thật ghim Apple Root CA G3.
# goc (P-384, tự ký) → trung-gian (P-256, OID Apple 1.2.840.113635.100.6.2.1) → la (P-256, OID 1.2.840.113635.100.6.11.1)
# goc-la → trung-gian-la → la-la: chuỗi hợp lệ nhưng KHÔNG tới gốc được tin (ca xấu). Hạn 20 năm.
set -e
cd "$(dirname "$0")"
MSYS_NO_PATHCONV=1; export MSYS_NO_PATHCONV
cat > ext.cnf <<'X'
[ca]
basicConstraints=critical,CA:TRUE
keyUsage=critical,keyCertSign,cRLSign
[tg]
basicConstraints=critical,CA:TRUE,pathlen:0
keyUsage=critical,keyCertSign,cRLSign
1.2.840.113635.100.6.2.1=ASN1:NULL
[la]
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
1.2.840.113635.100.6.11.1=ASN1:NULL
X
for p in "" "-la"; do
  openssl ecparam -name secp384r1 -genkey -noout -out goc$p.key
  openssl req -x509 -new -key goc$p.key -subj "/CN=Goc gia$p/O=Test" -days 7300 -out goc$p.pem -config /dev/null -extensions ca -extfile ext.cnf 2>/dev/null || \
  openssl req -x509 -new -key goc$p.key -subj "/CN=Goc gia$p/O=Test" -days 7300 -out goc$p.pem -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign"
  openssl ecparam -name prime256v1 -genkey -noout -out trung-gian$p.key
  openssl req -new -key trung-gian$p.key -subj "/CN=Trung gian gia$p/O=Test" -out tg.csr
  openssl x509 -req -in tg.csr -CA goc$p.pem -CAkey goc$p.key -CAcreateserial -days 7300 -extfile ext.cnf -extensions tg -out trung-gian$p.pem
  openssl ecparam -name prime256v1 -genkey -noout -out la$p.key
  openssl req -new -key la$p.key -subj "/CN=La gia$p/O=Test" -out la.csr
  openssl x509 -req -in la.csr -CA trung-gian$p.pem -CAkey trung-gian$p.key -CAcreateserial -days 7300 -extfile ext.cnf -extensions la -out la$p.pem
done
openssl pkcs8 -topk8 -nocrypt -in la.key -out la.p8.key
openssl pkcs8 -topk8 -nocrypt -in la-la.key -out la-la.p8.key
rm -f tg.csr la.csr *.srl ext.cnf goc*.key trung-gian*.key la.key la-la.key
