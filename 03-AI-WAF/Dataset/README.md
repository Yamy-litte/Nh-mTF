# Dataset

Thư mục này quản lý dataset cho AI-WAF. Hiện chưa có dataset thực tế được tải và không tạo số liệu mẫu.

## Metadata bắt buộc

| Trường | Giá trị |
|---|---|
| Tên dataset | TBD |
| URL | TBD |
| License | TBD |
| Ngày tải | TBD |
| SHA-256 | TBD |
| Số record | TBD |
| Phân bố label | TBD |
| Cách split | TBD |

## Quy tắc lưu trữ

- Không commit dữ liệu nhạy cảm hoặc dataset không rõ license.
- Không commit file nhị phân lớn khi chưa thống nhất Git LFS.
- Lưu small, sanitized sample có license chỉ để kiểm thử schema.
- Ghi script tải/chuẩn bị dữ liệu mà không embed credential.

## Quy trình đề xuất

1. Kiểm tra license/terms.
2. Tải vào workspace ngoài Git.
3. Tính SHA-256.
4. Kiểm tra schema và phân bố.
5. Tạo split reproducible.
6. Ghi nguồn và hash trong manifest.
