# Tests

Thư mục này dành cho test AI-WAF.

## Nhóm test cần tạo khi triển khai

- Unit test parser/preprocessor.
- Unit test rules.
- API integration test.
- Model loading test.
- Oversized/invalid payload test.
- False positive/false negative testset.
- Reproducibility test.
- Latency/resource test.

## Quy tắc

Không ghi expected metric khi chưa chạy test. Test fixture không chứa credential, token hoặc dữ liệu cá nhân.
