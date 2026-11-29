# Threat Model

> Tài liệu này mô tả phạm vi nghiên cứu lab do Nhóm TF đề xuất. Không mô tả như yêu cầu chính thức của giảng viên.

## Mục tiêu mô hình hóa

Xác định tài sản cần bảo vệ, tác nhân tấn công tiềm năng, vector đầu vào, rủi ro sai quyết định và boundary của prototype AI-WAF.

## Tài sản cần bảo vệ

- dịch vụ web trong môi trường lab;
- dữ liệu giả lập không nhạy cảm;
- availability của API/backend;
- tính toàn vẹn của log và model artifact;
- bí mật trong biến môi trường, cấu hình và deployment;
- độ tin cậy của kết quả nghiên cứu.

## Tác nhân và mục tiêu

Các tác nhân giả định trong lab:

- kẻ tấn công gửi payload injection, traversal, XSS hoặc biến thể obfuscated;
- người dùng gửi payload benign nhưng không thuộc mẫu dataset;
- người vận hành thay đổi cấu hình, model hoặc threshold;
- quy trình benchmark tạo metric không đại diện.

Không mô tả việc khai thác target ngoài phạm vi lab.

## Vector đầu vào

- method và request target;
- query parameters;
- path parameters;
- headers;
- cookies nếu được lab phục vụ, nhưng không dùng làm feature mặc định;
- form fields;
- JSON/XML/multipart body;
- encoding: URL, Unicode, double encoding, content type hoặc line ending;
- malformed request hoặc parser mismatch.

## Những rủi ro cần chống

| Rủi ro | Tác động | Kiểm soát đề xuất |
|---|---|---|
| False negative | Payload nguy hiểm được ALLOW | rule/high-confidence policy, LOG khi uncertain, đánh giá recall |
| False positive | Benign request bị BLOCK | shadow/observe mode, threshold tune, regression benign |
| Data leakage | Metric tự tin giả | split độc lập; fit preprocessing trên train; chặn trùng lặp giữa split |
| Payload biến thể | Mô hình bỏ sót encoding/obfuscation | robustness test và normalization được tài liệu hóa |
| Payload quá lớn | DoS, latency spike | giới hạn kích thước theo từng trường/body |
| Inference timeout/offline | Ảnh hưởng availability | timeout, controlled fallback policy |
| Inference error | Không có kết quả hợp lệ | phản hồi lỗi, không tự suy ra ALLOW |
| Log nhạy cảm | Lộ secret/payload | log metadata, hash payload, redact header |
| Model/dataset shift | Kết quả không còn đại diện | dataset/model version và drift review |
| Parser mismatch | Training và inference xử lý khác nhau | cùng thư viện/preprocessing manifest |

## Trust boundaries

1. **Client tới API**: không tin request, phải validate kích thước/schema/encoding.
2. **API tới preprocessing**: parser phải có error handling và giới hạn.
3. **Preprocessing tới model**: model chỉ nhận feature đã chuẩn hóa theo manifest.
4. **Model tới decision engine**: score không được tự động trở thành quyết định block nếu chưa có policy.
5. **Decision engine tới log/target**: không log secret; không chặn traffic thật ngoài lab.

## Hành vi inference failure đề xuất

Trong giai đoạn prototype lab:

- payload quá lớn: từ chối hoặc trả `LOG/INVALID`, không chạy mô hình;
- malformed encoding: `LOG/INVALID` hoặc theo policy lab đã ghi;
- inference timeout: không coi là benign; áp dụng fallback đã phê duyệt;
- model không tải được: API báo trạng thái degraded và không chạy block tự động ngoài policy guardrail;
- rule nguy cơ cao: có thể block riêng khi policy/rule đã xác nhận;
- fallback cụ thể có thể là fail closed hoặc fail open tùy lab, nhưng không được chọn im lặng.

## Rollout an toàn

Trình tự đề xuất:

1. offline evaluation;
2. lab unit/integration tests;
3. shadow/observe mode ghi kết quả không chặn;
4. human review các payload uncertain;
5. chỉ bật block sau khi threshold và false positive được phê duyệt;
6. production traffic ngoài lab cần yêu cầu, kiểm soát và thay đổi riêng.

## Ngoài phạm vi đe dọa

- malware tự lan truyền;
- khai thác 0-day ngoài lab;
- chính sách bảo vệ infrastructure không thuộc repo;
- credential stuffing hoặc account security nếu dataset/API không đề cập;
- giả định ML có thể phát hiện mọi attack.

## Tài liệu tham chiếu

- OWASP Top 10
- OWASP Web Security Testing Guide
- OWASP Logging Cheat Sheet
- RFC 9110 và RFC 9112
