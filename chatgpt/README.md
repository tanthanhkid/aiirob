# Plugin ChatGPT — luyện nói theo bài đã chọn

Học viên mở ChatGPT (web, iOS, Android, cả Voice), kết nối plugin. Ở bước đăng nhập OAuth
họ gõ **tên + mã truy cập** và **chọn một sản phẩm** (bài đã xuất bản trong `/admin`). Từ đó
ChatGPT dạy đúng bài đó: master prompt của sản phẩm, từng câu mẫu, chấm nghiêm như bản
giọng nói, nhớ học tới đâu.

```
ChatGPT ── skill luyen-noi (plugin/skills) ── gọi tool qua MCP, Bearer token của học viên
   │
   ▼
Vercel: app.py ─ /authorize (trang chọn bài) /token /register ─ OAuth tự làm, không trạng thái
              └ /mcp ─ start_lesson · check_answer · save_progress · get_profile
                         │                              │
                  du_lieu/san_pham.json          Redis (Upstash): tiến độ,
                  (ảnh chụp do xuat.py sinh)     mã đã dùng, đếm dò mã
```

**Concept suy đoán trước của dulich-mvp KHÔNG đi theo sang đây.** ChatGPT tự nghe, tự nghĩ,
tự nói; không có chỗ nào để sinh sẵn nhánh hay audio. Thứ đi theo là nội dung (master prompt,
`muc_tieu`, `chap_nhan`, `loi_thuong_gap`), luật chấm nghiêm, và luật ghim bản.

## Chạy trên máy

```sh
.venv/bin/pip install -r chatgpt/requirements.txt
.venv/bin/python chatgpt/xuat.py                     # chụp bài đã xuất bản → chatgpt/du_lieu/
cd chatgpt && BASE_URL=http://localhost:8878 BI_MAT=$(openssl rand -hex 32) \
  MA_TRUY_CAP=THU-123 CHO_LOCALHOST=1 ../.venv/bin/uvicorn app:app --port 8878
```

Test: `.venv/bin/python -m pytest -q chatgpt/` (đi trọn luồng OAuth như ChatGPT rồi gọi MCP).

MCP Inspector (cần `CHO_LOCALHOST=1` để redirect về localhost được chấp nhận):
`npx @modelcontextprotocol/inspector` → Streamable HTTP → `http://localhost:8878/mcp` → tab Auth.

## Biến môi trường

| biến | bắt buộc | ý nghĩa |
|---|---|---|
| `BASE_URL` | ✔ | gốc HTTPS công khai, không có `/` cuối. Issuer = nó, resource = nó + `/mcp` |
| `BI_MAT` | ✔ | khoá ký HMAC, ≥ 32 ký tự. **Đổi là mọi kết nối ChatGPT phải kết nối lại** (client_id DCR cũng là JWT ký bằng nó) |
| `MA_TRUY_CAP` | ✔ | mã truy cập, nhiều mã cách nhau dấu phẩy. Để trống = không ai vào được |
| `KV_REST_API_URL` + `KV_REST_API_TOKEN` | ✔ trên Vercel | Redis Upstash từ Vercel Marketplace. Thiếu trên Vercel thì tool lưu **nổ**, không lùi về file |
| `TEN_TRO_LY` | | tên hiện trên trang đăng nhập |
| `CHO_LOCALHOST` | | `1` = chấp nhận redirect về localhost (MCP Inspector). **Không bật trên production** |

## Khi admin xuất bản bài mới

Vercel chỉ đọc được file, và chỉ nhận thư mục `chatgpt/`. Nên:

```sh
.venv/bin/python chatgpt/xuat.py && (cd chatgpt && vercel deploy --prod)
```

Không làm bước này thì học viên ChatGPT vẫn thấy bài cũ. Người đang học dở bản cũ vẫn học
tiếp bản cũ (ảnh chụp gói mọi bản), học xong mới lên bản mới.

## Những gì cố ý chưa có

- **Danh tính thật.** Tên + mã dùng chung: người có mã gõ tên người khác là thấy tiến độ người
  đó — y như trang web hiện nay. Workspace Enterprise muốn chặn theo tên miền email thì phải
  có IdP (OIDC + UserInfo `email_verified`), xem `docs/checklist.md`.
- **Tiến độ ChatGPT chưa về `/admin`.** Nằm ở Redis, khoá `td:<hv>:<ma>`, cùng định dạng lượt
  (`nut`, `nhan`, `nguoi`, `cach: "chatgpt"`, `ban`) với `du_lieu/tien_do/` để sau này kéo về
  gộp được. Chưa viết script kéo.
- **Siết quyền theo sản phẩm** (`kho.co_quyen`) chưa áp dụng: ai có mã truy cập cũng chọn được
  mọi bài đã xuất bản.
