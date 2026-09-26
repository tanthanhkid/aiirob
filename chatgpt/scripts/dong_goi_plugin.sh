#!/bin/sh
# Zip thư mục plugin/ để upload vào ChatGPT (Admin → Plugins → Upload plugin).
# plugin.json phải nằm ở GỐC file zip, không nằm trong thư mục con.
# Cách dùng: sh chatgpt/scripts/dong_goi_plugin.sh [asdk_app_xxxxxxxx]
# Bỏ trống ID thì dùng ID đã ghi trong plugin/.app.json (server aiirob.aiilab.vn đã đăng ký 26/09/2026).
set -eu
DAY=$(cd "$(dirname "$0")/.." && pwd)
ID="${1:-}"
case "$ID" in
  asdk_app_*) ;;
  plugin_asdk_app_*) ID="${ID#plugin_}" ;;   # URL ChatGPT có tiền tố plugin_, .app.json thì không
  "") ;;
  *) echo "Cần ID app, dạng asdk_app_… (lấy từ URL trang MCP server trong chatgpt.com/plugins)" >&2; exit 1 ;;
esac
TAM=$(mktemp -d)
cp -R "$DAY/plugin/." "$TAM/"
[ -n "$ID" ] && sed -i '' -E "s/\"(\{\{ASDK_APP_ID\}\}|asdk_app_[a-z0-9]+)\"/\"$ID\"/" "$TAM/.app.json"
if grep -q '{{' "$TAM/.app.json"; then echo "Còn placeholder trong .app.json" >&2; exit 1; fi
if [ -e "$TAM/mcp.json" ] || [ -e "$TAM/.mcp.json" ]; then
  echo "Có mcp.json: plugin sẽ bị gắn nhãn Desktop only. Xoá đi." >&2; exit 1
fi
RA="$DAY/dist/luyen-noi-dulich.zip"
mkdir -p "$DAY/dist"; rm -f "$RA"
(cd "$TAM" && zip -qr "$RA" . -x '.DS_Store')
rm -rf "$TAM"
unzip -l "$RA"
echo "→ $RA"
