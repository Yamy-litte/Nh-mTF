# Nhóm TF

Repository tài liệu và sản phẩm tập trung cho ba đồ án của Nhóm TF.

## Thành viên

- Lê Minh Dũng
- Phương Tiến Duy
- Nguyễn Hiếu Nghĩa
- Lê Thị Thanh Thanh

## Ba đồ án

| Môn học | Đề tài | Tài liệu |
|---|---|---|
| An toàn hệ thống mạng máy tính | Network Exposure Assessment with Nmap and NSE Scripts | [README](01-Network-Security/README.md) |
| Điều tra số | Linux File and Permission Forensics of Privilege Escalation | [README](02-Digital-Forensics/README.md) |
| InfoSec for Website | ML/DL-based Web Application Firewall (AI-WAF) for HTTP Payload Classification | [README](03-AI-WAF/README.md) |

## Cấu trúc

```text
01-Network-Security/   # đánh giá mức độ phơi nhiễm mạng
02-Digital-Forensics/  # điều tra quyền và hệ thống tệp Linux
docs/                  # kế hoạch, quản lý nhóm và mẫu tài liệu
03-AI-WAF/             # nghiên cứu và đề xuất AI-WAF
```

## Làm việc

```bash
git clone https://github.com/Yamy-litte/Nh-mTF.git
cd Nh-mTF
git switch -c docs/<ten-nhiem-vu>
```

Cập nhật và gửi thay đổi:

```bash
git add .
git commit -m "docs: mô tả thay đổi"
git push -u origin docs/<ten-nhiem-vu>
```

Quy tắc branch: `docs/`, `research/`, `lab/`, `feat/`, `fix/`, `test/` hoặc `refactor/` kết hợp tên ngắn, không dấu. Tất cả thay đổi quan trọng đi qua Pull Request và ít nhất một reviewer.

## Quy định chung

- Không commit mật khẩu, token, khóa SSH, thông tin tài khoản VM hoặc dữ liệu cá nhân.
- Không commit dataset quá lớn, VM nặng hoặc bằng chứng thô chứa thông tin nhạy cảm.
- Chỉ thực hiện quét, kiểm tra và thử nghiệm trong môi trường được cấp phép.
- Không tạo dữ liệu thực nghiệm giả; mọi kết quả chưa xác minh phải ghi rõ trạng thái.
- Phân biệt nội dung lý thuyết, đề xuất của nhóm và kết quả thực tế đã thu thập.

Xem chi tiết quy trình tại [CONTRIBUTING.md](CONTRIBUTING.md), kế hoạch tại [docs/Project-Planning/README.md](docs/Project-Planning/README.md) và quy định quản lý nhóm tại [docs/Team-Management/README.md](docs/Team-Management/README.md).
