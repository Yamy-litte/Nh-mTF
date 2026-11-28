# Chapter 3 - Nmap Scripting Engine

## 3.1 Kiến trúc NSE

NSE cho phép thực thi script Lua trong quá trình scan. Script thuộc categories như `auth`, `broadcast`, `default`, `discovery`, `intrusive`, `safe`, `vuln` và `version`. Nhóm nên ưu tiên script an toàn và chỉ đọc trong lab ban đầu.

## 3.2 Cách lựa chọn script

```bash
nmap --script-help http-headers
nmap --script http-headers -p 80,443 <target>
nmap --script "http-headers,http-title" -p 80,443 <target>
```

- `--script-help`: hiển thị mô tả và category.
- Tên đơn: chạy một script.
- Ngoặc kép: expression chọn nhiều script.

## 3.3 HTTP và TLS

Script HTTP có thể đọc header, title hoặc HTTP method. Script TLS có thể bắt handshake và đọc certificate/cipher. Kết quả phụ thuộc virtual host, SNI, TLS policy và cấu hình reverse proxy.

## 3.4 SSH

`ssh-hostkey`, `ssh-auth-methods` và `ssh2-enum-algos` hỗ trợ quan sát host key, xác thực công khai và thuật toán. Không dùng NSE script brute-force khi chưa được cấp phép và không áp dụng script intrusive.

## 3.5 Kiểm soát ảnh hưởng

Trước khi chạy script, xem source hoặc help để xác nhận hành vi; ghi thời điểm, target và command. Không giả định script category `safe` hoàn toàn không thay đổi server nếu script triển khai request độc lạ.

## Tài liệu tham khảo chính

- NSE Documentation: https://nmap.org/book/nse.html
- NSE Script Categories: https://nmap.org/book/nse-categories.html
