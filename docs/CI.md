# CI

`.github/workflows/ci.yml` chạy ở mọi PR, mỗi lần đẩy lên `main`, và chạy tay được. Không cần secret, không gọi dịch vụ ngoài.

| Job | Kiểm gì |
|---|---|
| Máy chủ (pytest) | mọi `test_*.py`, và `widget/test_bieu_thuc.mjs` |
| App (tsc, lint, test) | kiểu, eslint, mọi `mobile/src/**/*.test.mjs` |
| CI đạt | gộp kết quả hai job trên; luôn có kết quả |

Thêm test thì chỉ cần đặt đúng tên tệp, không phải khai báo ở đâu. `phat-app.yml` (phát app) độc lập với CI này.

## Chạy trên máy

```bash
.venv/bin/python -m pytest -q
node widget/test_bieu_thuc.mjs
cd mobile && npm run typecheck && npm run lint && node --test 'src/**/*.test.mjs'     # Node 22 trở lên
```

## Sửa lỗi

1. Viết test tái hiện lỗi, đặt trong tệp test cùng chủ đề (không tệp nào hợp thì `test_loi_cu.py`), ghi số issue.
2. Xem test đó đỏ khi chưa sửa, xanh khi đã sửa. Test không đỏ được thì không canh được gì, bỏ.
3. Kiểm hành vi qua API hoặc hàm công khai. Đừng chốt nguyên câu chữ, tổng số khoá, thứ tự hay số bản nếu chúng không phải là điều cần giữ.

## Tính năng mới đổi hành vi cũ

Test cũ đỏ vì hành vi đổi **có chủ ý** thì sửa hoặc xoá test đó ngay trong PR, và ghi một dòng lý do trong mô tả PR. Không cần giữ hành vi cũ
chỉ để test xanh. Đỏ mà không chủ ý thì là lỗi: sửa mã, đừng nới test.

## Test chập chờn (lúc xanh lúc đỏ)

- Chạy lại một lần để xác nhận, rồi mở issue kèm đường dẫn lượt đỏ.
- Nguyên nhân thường gặp: đồng hồ thật, mạng thật, thứ tự luồng. Truyền thời điểm vào hoặc thay bằng `monkeypatch`.
- Chưa sửa ngay được thì `@pytest.mark.skip(reason="#<issue>")`. Lý do hiện ở cuối log CI. Đừng thêm vòng tự chạy lại để che.

## Lint

Lỗi eslint chặn PR. Ba luật `react-hooks/set-state-in-effect`, `refs`, `purity` là lời khuyên cho React Compiler nên chỉ cảnh báo.
