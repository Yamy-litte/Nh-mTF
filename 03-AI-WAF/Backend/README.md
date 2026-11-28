# Backend

Thư mục này dành cho API AI-WAF. Chưa triển khai code trong giai đoạn khởi tạo.

## Nhiệm vụ

- Nhận và validate HTTP request.
- Chuyển đổi payload thành feature.
- Tải model và model manifest.
- Thực thi guardrails/rules.
- Trả Allow/Block/Log.
- Ghi audit log không chứa secret.

## Công nghệ đề xuất

- Python.
- FastAPI hoặc framework tương đương.
- Pydantic cho schema.
- Uvicorn cho development.

Các công nghệ này là đề xuất của nhóm, chưa được chọn làm yêu cầu bắt buộc của giảng viên.
