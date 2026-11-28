# Kiểm tra chất lượng repository

Ngày kiểm tra: 2026-11-28

## Kết quả kiểm tra

- Cây thư mục được đối chiếu với nội dung yêu cầu; các README, Research, Lab, Evidence, Report, AI-WAF component folders và docs/template đã có mặt.
- Đã bổ sung README có mục đích cho `01-Network-Security/Lab/Configs/` và `02-Digital-Forensics/Lab/Scripts/` để Git theo dõi các thư mục này.
- Đã chuẩn hóa tên chương đánh giá exposure thành `Chapter-04-Network-Exposure-Assessment.md`; file tên cũ giữ lại dưới dạng ghi chú chuyển hướng, không mất nội dung chương.
- Các liên kết tương đối được kiểm tra bằng cách đối chiếu đích với cây file hiện có; không thấy đích Markdown nội bộ bị thiếu trong README chính và README môn.
- `.gitignore` đã được thu hẹp: bỏ pattern rộng `*.csv`/`*.log` có thể vô tình chặn bằng chứng đã được review; bổ sung ngoại lệ `.env.example`.
- Tìm kiếm literal các từ khóa `password`, `token`, `secret`, `api_key`, `private_key` không phát hiện giá trị credential rõ ràng; những lần xuất hiện là quy định và placeholder tài liệu.

## Giới hạn

- Không chạy được Markdown linter, link checker HTTP hoặc secret-scanning lịch sử Git trong môi trường này.
- Kiểm tra chuỗi từ khóa không chứng minh tuyệt đối rằng repository không chứa secret. Trước khi phát hành cần chạy secret scanner trên toàn lịch sử Git và rà soát thủ công các file evidence.
- Tính truy cập hiện tại của mọi URL tham khảo chưa được xác minh bằng HTTP request.
- Hướng dẫn command chưa được chạy trong VMware; cần xác minh theo bản phân phối, phiên bản phần mềm và cấu hình lab thực tế.

## Các mục cần nhóm xác minh

- Cấu hình HTTPS Apache (certificate đã có hướng dẫn tạo, nhưng việc gắn certificate vào VirtualHost cần hoàn thiện/test theo distro được chọn).
- Đề xuất công nghệ AI-WAF không phải yêu cầu giảng viên; nhóm cần thống nhất lựa chọn sau khi đánh giá dữ liệu, license, khả năng tái lập và chi phí.
- Kiểm tra lại các nguồn tham khảo và license dataset trước khi trích dẫn/tải.
