# Chapter 4 - Đánh giá mức độ phơi nhiễm mạng

## 4.1 Xác định mục tiêu

Assessment phải xác định CIDR, loại cổng, dịch vụ, thời gian, nguồn scan và điều kiện mạng. Thay đổi firewall trong quá trình scan có thể làm chênh lệch kết quả. Chỉ đưa hệ thống đã được cho phép vào scope.

## 4.2 Thu thập baseline

Baseline nên có:

- Danh sách IP máy mục tiêu.
- Cổng listening trên hệ điều hành.
- Cấu hình firewall.
- Phiên bản service.
- NSE observation.
- Chứng chỉ TLS và phương thức SSH.

## 4.3 Phân tích exposure

Mỗi dịch vụ được đánh giá theo khả năng truy cập, xác thực, bản vá, mức hạn chế IP, protocol và mức dữ liệu được công khai. Một cổng `open` không đồng nghĩa với vulnerability; kết luận cần đối chiếu cấu hình, phiên bản và mục đích dịch vụ.

## 4.4 Hardening

Hardening có thể gồm:

- Chỉ mở cổng cần thiết.
- Giới hạn source network.
- Vô hiệu hóa dịch vụ không cần thiết.
- Cập nhật phần mềm.
- Giảm cipher/algorithm không còn an toàn theo chính sách tổ chức.
- Bật logging và giám sát.

Mỗi thay đổi cần được ghi trước/sau và có phương án khôi phục để tránh khóa quyền truy cập lab.

## 4.5 So sánh trước/sau

So sánh thống nhất theo cổng, protocol, host và option. Ghi rõ cổng trước/sau, thay đổi firewall/service, kết quả scan và sai khác do điều kiện thử nghiệm. Không gán nguyên nhân cho một cấu hình nếu chưa đối chiếu bằng chứng.

## 4.6 Mức độ tin cậy

Mức tin cậy cao hơn khi kết quả Nmap được đối chiếu với socket listening, firewall state và log. Với UDP, có thể cần xác minh từ service hoặc packet capture trong lab. Trạng thái `open|filtered` không tự chứng minh service đang hoạt động.

## Tài liệu tham khảo chính

- NIST SP 800-115: https://csrc.nist.gov/pubs/sp/800/115/final
- CIS Controls: https://www.cisecurity.org/controls
