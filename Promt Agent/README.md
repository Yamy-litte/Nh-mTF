# Promt Agent

Thư mục lưu các prompt độc lập với nền tảng, có thể sử dụng với nhiều AI Agent khác nhau để nghiên cứu, triển khai và điều phối ba đồ án của Nhóm TF.

Các prompt không được viết riêng cho GitHub Copilot. Có thể dùng với bất kỳ agent nào hỗ trợ đọc/ghi file, làm việc với repository hoặc hỗ trợ nghiên cứu qua hội thoại, ví dụ agent trong IDE, agent trên nền tảng web hay agent chạy trong terminal. Khả năng thực thi thực tế tùy thuộc công cụ và quyền được cấp.

## Danh sách prompt

1. [Network Security](./01-Network-Security-Agent.md)
2. [Digital Forensics](./02-Digital-Forensics-Agent.md)
3. [AI-WAF](./03-AI-WAF-Agent.md)
4. [Project Coordinator](./04-Project-Coordinator-Agent.md)

## Cách sử dụng

- Mở prompt tương ứng với nhiệm vụ cần thực hiện.
- Sao chép toàn bộ nội dung prompt vào AI Agent đang sử dụng, hoặc cung cấp file prompt cho agent nếu công cụ hỗ trợ đọc file.
- Nếu agent có quyền truy cập repository, yêu cầu agent kiểm tra đúng thư mục được nêu trong prompt trước khi sửa.
- Nếu agent không có quyền truy cập file/repository, cung cấp các file liên quan hoặc sử dụng prompt làm chỉ dẫn để agent hướng dẫn từng bước.
- Yêu cầu agent làm theo từng giai đoạn, báo cáo kết quả và chờ xác nhận trước các thay đổi lớn.
- Kiểm tra diff, nội dung và kết quả thực thi trước khi chấp nhận thay đổi.

## Quy tắc chung

- Chỉ làm việc trong thư mục môn học được chỉ định.
- Không tự ý sửa nội dung của hai môn còn lại.
- Phân biệt rõ yêu cầu chính thức của giảng viên với đề xuất nghiên cứu/triển khai của nhóm.
- Không bịa kết quả quét, log, bằng chứng, số liệu, metric hoặc kết quả thực nghiệm.
- Không đưa mật khẩu, token, private key hay thông tin đăng nhập vào repository.
- Không tự commit, push, merge hoặc tạo Pull Request nếu chưa được yêu cầu.
- Ghi rõ file đã tạo/sửa, lý do, cách kiểm chứng và phần còn thiếu.
- Nếu agent không thể thực hiện một thao tác do thiếu quyền hoặc thiếu công cụ, phải nói rõ và đưa ra hướng dẫn thay thế; không được giả vờ đã thực hiện.

Tên thư mục được giữ theo yêu cầu hiện tại là `Promt Agent`.
