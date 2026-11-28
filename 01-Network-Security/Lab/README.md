# Lab thực hành Network Exposure

Thư mục này chứa hướng dẫn và cấu hình lab. Chỉ sử dụng trong môi trường được cấp phép.

## Mục đích

- Chuẩn bị ba VM mục tiêu.
- Lưu cấu hình không chứa secret.
- Ghi command và kết quả scan có thể tái hiện.
- Đối chiếu trạng thái listener và firewall.

## Quy trình

1. Tạo ba VM trong host-only/NAT-isolated network.
2. Gán địa chỉ IP cố định trong phạm vi lab.
3. Cài HTTP/HTTPS, SSH và một UDP service.
4. Ghi baseline listener bằng `ss` và firewall bằng `sudo ufw status verbose`.
5. Chạy scan trên máy scanner.
6. Hardening và scan lại theo cùng options.

## Script/config

Không đặt private key, password, địa chỉ công cộng hoặc scan output nhạy cảm trong Git. Config placeholder:

```text
LAB_CIDR=192.168.56.0/24
TARGET_HTTP=192.168.56.101
TARGET_SSH=192.168.56.102
TARGET_UDP=192.168.56.103
```

Mỗi thay đổi cần ghi: ngày, người thực hiện, cấu hình trước/sau và lý do.
