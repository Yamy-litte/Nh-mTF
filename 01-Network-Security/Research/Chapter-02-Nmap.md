# Chapter 2 - Nmap

## 2.1 Vai trò của Nmap

Nmap là công cụ discovery host, port scan và nhận diện dịch vụ. Nmap không tự chứng minh mọi kết luận bảo mật. Trạng thái cổng cần được phân tích cùng firewall, service socket và bằng chứng host nội bộ.

## 2.2 Host discovery

`-sn` thực hiện discovery host, có thể dùng ping, ICMP hoặc TCP/UDP probe tùy platform và option. Kết quả up/down phụ thuộc policy mạng.

## 2.3 TCP SYN scan

`-sS` gửi SYN và thường không hoàn tất TCP handshake. Thuật ngữ SYN scan không đồng nghĩa không để lại log hoặc không được phát hiện bởi IDS.

```text
Scanner -> SYN -> Target
Scanner <- SYN/ACK <- Target: open
Scanner -> RST -> Target
```

Ưu điểm: tốc độ và khả năng phân biệt cổng trong mạng có kiểm soát. Hạn chế: cần quyền thấp mức packet và có thể bị firewall chặn.

## 2.4 TCP Connect scan

`-sT` hoàn tất handshake bằng socket gọi hệ điều hành. Không cần quyền raw socket như SYN scan, nhưng tạo kết nối tương đối hoàn chỉnh và có thể xuất hiện rõ trong application log.

| Tiêu chí | SYN scan | Connect scan |
|---|---|---|
| Quyền | raw socket thường cần root/administrator | thường không yêu cầu đặc quyền |
| Handshake | không hoàn tất | hoàn tất |
| Ảnh hưởng log | ít hơn nhiều trường hợp | ứng dụng dễ ghi nhận kết nối |
| Reliability | phụ thuộc packet return và firewall | phụ thuộc OS socket stack |

## 2.5 UDP scan

`-sU` gửi probe đến UDP port. Vì UDP không có handshake, response không bắt buộc và kết quả ICMP port unreachable là bằng chứng quan trọng. Trạng thái `open|filtered` thể hiện Nmap không phân biệt được open hoặc filter.

## 2.6 Service và version detection

`-sV` dùng probe và khai thác response để suy đoán service/banner. Suy đoán không thay thế kiểm tra bản vá hoặc test xác thực độc lập.

## Tài liệu tham khảo chính

- Nmap Reference Guide: https://nmap.org/book/man.html
- Nmap Network Scanning: https://nmap.org/book/
