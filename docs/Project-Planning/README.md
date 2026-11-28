# Kế hoạch dự án

## Mục tiêu

Quản lý ba đồ án độc lập của Nhóm TF trong một repository chung, thống nhất quy trình nhưng giữ riêng phạm vi, bằng chứng và báo cáo từng môn.

## Nguyên tắc

- Mọi thành viên có thể tham gia vào cả ba đồ án; không gán cố định môn học cho cá nhân.
- Chia nhiệm vụ theo deliverable và cập nhật người thực hiện trong issue/PR hoặc bảng theo dõi của nhóm.
- Phân biệt nội dung nghiên cứu, thiết kế đề xuất và kết quả đã thực nghiệm.
- Chỉ thực hiện kiểm thử trong môi trường được phép.
- Ghi nhận thay đổi quan trọng bằng commit và review.

## Giai đoạn đề xuất

| Giai đoạn | Công việc | Sản phẩm bàn giao | Trạng thái |
|---|---|---|---|
| 1. Khởi tạo | Cấu trúc repository, nguyên tắc, tài liệu nền | README, CONTRIBUTING, docs | Đang xây dựng |
| 2. Nghiên cứu | Đọc tài liệu chính thức, tổng hợp lý thuyết, xác định câu hỏi | Research và references | Chưa xác nhận hoàn tất |
| 3. Thiết kế | Lab mạng, lab forensics, phương án AI-WAF | Sơ đồ, cấu hình, protocol | Chưa bắt đầu thực nghiệm |
| 4. Thực nghiệm | Chạy thử có kiểm soát, lưu evidence | Logs, metadata, model/test output | Chưa thực hiện |
| 5. Đánh giá | Phân tích kết quả, giới hạn và khuyến nghị | Bảng so sánh, metrics thực | Chưa thực hiện |
| 6. Báo cáo | Hoàn thiện, peer review, kiểm tra nguồn | Báo cáo cuối | Chưa thực hiện |

## Theo dõi công việc

Mỗi nhiệm vụ nên có:

- Mục tiêu và môn học.
- Người nhận nhiệm vụ và người review (có thể luân phiên).
- Tiêu chí hoàn thành.
- Dependencies/rủi ro.
- Evidence hoặc link PR.
- Trạng thái: Backlog, In Progress, Review, Done.

Không tuyên bố hoàn thành thực nghiệm chỉ vì đã viết hướng dẫn.

## Milestone đề xuất

1. Chốt phạm vi và kế hoạch từng đồ án.
2. Review nguồn lý thuyết và thiết kế lab.
3. Hoàn tất baseline thực nghiệm.
4. Hoàn tất hardening / đánh giá mô hình.
5. Hoàn thiện báo cáo và kiểm tra chéo.

Ngày hạn, phân công và tiêu chí chấm chưa được cung cấp; để nhóm cập nhật theo lịch môn học, không tự đặt thời hạn.

## Rủi ro

- Scan ngoài phạm vi: xác định CIDR và kiểm tra môi trường trước khi chạy.
- Mất bằng chứng: hash, backup và chain-of-custody.
- Kết quả không lặp lại: lưu phiên bản tool, command, seed, cấu hình.
- Dataset license không rõ: không tải/commit trước khi kiểm tra terms.
- Leakage hoặc metric gây hiểu lầm: split theo source và review preprocessing.
- Secrets trong Git: kiểm tra staged files và log trước push.
