# Evidence thực nghiệm

Thư mục này lưu bằng chứng thu thập thực tế. Hiện chưa có dữ liệu thực nghiệm hoặc kết quả scan nên thư mục này không chứa số liệu tự tạo.

## Cấu trúc đề xuất

```text
Evidence/
├── README.md
├── baseline/
├── after-hardening/
└── SHA256SUMS.txt
```

## Metadata bắt buộc

Mỗi evidence cần ghi:

- Ngày giờ và timezone.
- IP/hostname đã được đồng thuận trong lab.
- Công cụ và phiên bản.
- Command options.
- Người thực hiện.
- Mục đích thu thập.
- Hash/checksum nếu lưu file.

## Lưu trữ

```bash
nmap --version
sha256sum Evidence/<file> > Evidence/SHA256SUMS.txt
```

Không commit ảnh màn hình giả, log giả hoặc output chỉnh sửa để che dấu sai khác. Nếu dùng packet capture, chỉ lưu trong phạm vi lab và loại bỏ credential.
