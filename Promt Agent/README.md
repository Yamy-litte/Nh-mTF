# Promt Agent

Thư mục lưu các prompt dùng với GitHub Copilot Agent để nghiên cứu, triển khai và điều phối ba đồ án của Nhóm TF.

## Danh sách prompt

1. [Network Security](./01-Network-Security-Agent.md)
2. [Digital Forensics](./02-Digital-Forensics-Agent.md)
3. [AI-WAF](./03-AI-WAF-Agent.md)
4. [Project Coordinator](./04-Project-Coordinator-Agent.md)

## Cách sử dụng

- Mở repository trong VS Code hoặc môi trường có GitHub Copilot Agent.
- Chọn đúng prompt theo môn học và gửi cho Agent.
- Yêu cầu Agent làm theo từng giai đoạn, kiểm tra kết quả trước khi chuyển bước.
- Đọc diff và xác minh mọi thay đổi trước khi chấp nhận.

## Quy tắc chung

- Chỉ làm việc trong thư mục môn học được chỉ định.
- Không tự ý sửa nội dung của hai môn còn lại.
- Phân biệt rõ yêu cầu chính thức của giảng viên với đề xuất nghiên cứu/triển khai của nhóm.
- Không bịa kết quả quét, log, bằng chứng, số liệu, metric hoặc kết quả thực nghiệm.
- Không đưa mật khẩu, token, private key hay thông tin đăng nhập vào repository.
- Không tự commit, push, merge hoặc tạo Pull Request nếu chưa được yêu cầu.
- Ghi rõ file đã tạo/sửa, lý do, cách kiểm chứng và phần còn thiếu.

Tên thư mục được giữ theo yêu cầu hiện tại là `Promt Agent`.
