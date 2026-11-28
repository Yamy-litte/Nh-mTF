# Chapter 4 - Network Exposure Assessment

## 4.1 Xác định mục tiêu

Assessment phải xác định CIDR, loại cổng, dịch vụ, thời gian, nguồn scan và điều kiện mạng. Thay đổi firewall trong quá trình scan có thể làm chênh lệch kết quả.

## 4.2 Thu thập baseline

Baseline nên có:

- Danh sách IP máy mục tiêu.
- Cổng listening trên hệ điều hành.
- Cấu hình firewall.
- Phiên bản service.
- NSE observation.
- Chứng chỉ TLS và phương thức SSH.

## 4.3 Phân tích exposure

Mỗi dịch vụ được đánh giá theo: khả năng truy cập, xác thực, bản vá, mức hạn chế IP, protocol và mức dữ liệu được công khai. Một cổng open không đồng nhất là vulnerability.

## 4.4 Hardening

Hardening có thể gồm:

- Chỉ mở cổng cần thiết.
- Giới hạn source network.
- Vô hiệu hóa dịch vụ không cần thiết.
- Cập nhật phần mềm.
- Giảm cipher/algorithm không còn an toàn theo chính sách tổ chức.
- Bật logging và giám sát.

## 4.5 So sánh trước/sau

So sánh thống nhất theo cổng, protocol, host và option. Ghi rõ:

- Cổng trước và sau.
- Thay đổi firewall/service.
- Kết quả scan.
- Sai khác do điều kiện thử nghiệm.

## 4.6 Mức độ tin cậy

Mức tin cậy cao nhất khi kết quả Nmap được đối chiếu với socket listening, firewall state và log. Với UDP, cần packet capture hoặc response xác thực từ service khi có thể.

## Tài liệu tham khảo chính

- NIST SP 800-115: https://csrc.nist.gov/pubs/sp/800/115/final
- CIS Controls: https://www.cisecurity.org/controls
