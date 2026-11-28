# Chapter 1 - Tổng quan đánh giá exposure

## 1.1 Network exposure là gì

Network exposure mô tả khả năng một tài nguyên mạng có thể được phát hiện và truy cập từ một nguồn cụ thể. Mức độ exposure không chỉ phụ thuộc vào cổng mở mà còn phụ thuộc vào phạm vi mạng, firewall, dịch vụ, cấu hình xác thực, bề mặt ứng dụng và khả năng bị khai thác.

Đánh giá exposure cần xác định rõ:

- Tài nguyên thuộc phạm vi kiểm thử.
- Điểm xuất phát của scan.
- Quyền truy cập và trạng thái firewall.
- Dịch vụ lắng nghe và phương thức truy cập.
- Cấu hình được áp dụng trước và sau hardening.

## 1.2 Attack surface

Attack surface là tập hợp các entry point mà đối tượng bên ngoài có thể tương tác. Ví dụ: cổng TCP 22, 80 và 443; dịch vụ UDP 53; API, virtual host hoặc chứng chỉ TLS.

| Tiêu chí | Exposure thấp hơn | Exposure cao hơn |
|---|---|---|
| Source | giới hạn IP tin cậy | truy cập không phân biệt |
| Cổng | port cần thiết | nhiều cổng không cần thiết |
| Phiên bản | bản vá, cấu hình tối thiểu | phần mềm lỗi thời, mặc định |
| Xác thực | MFA/key với khóa mạnh | password mặc định/dùng chung |
| Quan sát | logging, alert | audit không đầy đủ |

## 1.3 Quy trình đánh giá

Một quy trình có kiểm soát gồm xác định mục tiêu, inventory, discovery, scan, phân loại kết quả, hardening và scan lại. Kết quả phải liên kết với cấu hình và bằng chứng raw để có thể tái lập.

## 1.4 Phân loại kết quả

Nmap phân loại trạng thái TCP như open, closed và filtered. UDP thường có open, closed, open|filtered hoặc filtered. Giá trị filtered có thể do firewall hoặc không nhận response. Kết luận root cause cần chứng minh bổ sung, không suy ra duy nhất từ trạng thái port.

## Tài liệu tham khảo chính

- Nmap Reference Guide: https://nmap.org/book/man.html
- NIST SP 800-115: Technical Guide to Information Security Testing and Assessment: https://csrc.nist.gov/pubs/sp/800/115/final
