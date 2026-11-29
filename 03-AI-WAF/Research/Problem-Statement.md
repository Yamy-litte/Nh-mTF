# Problem Statement

> **Phân loại:** đây là đề xuất nghiên cứu do Nhóm TF xây dựng dựa trên tên đề tài do giảng viên cung cấp. Nội dung không được coi là yêu cầu chính thức của giảng viên nếu chưa có đặc tả xác nhận.

## Đề tài

**ML/DL-based Web Application Firewall (AI-WAF) for HTTP Payload Classification**

## Bài toán nghiên cứu

Xây dựng một prototype AI-WAF trong môi trường lab để phân tích HTTP payload, phân loại payload theo nhãn dataset/lab đã xác định và hỗ trợ quyết định:

- `ALLOW`: cho phép request;
- `BLOCK`: chặn request;
- `LOG`: ghi nhận để human review hoặc observe.

Mô hình được xem là thành phần hỗ trợ của hệ thống WAF, kết hợp guardrail/rule và decision policy. Không tuyên bố ML/DL có thể thay thế hoàn toàn signature-based WAF hoặc giải quyết mọi rủi ro web.

## Đầu vào

Đầu vào đề xuất gồm:

- HTTP method;
- request target: path và query;
- headers đã allowlist;
- body theo content type được hỗ trợ;
- parsed form/JSON/XML/multipart field;
- thông tin tối thiểu cần cho audit và enforcement.

Không sử dụng Authorization header, cookie, secret, dữ liệu cá nhân hoặc payload nhạy cảm làm feature mặc định.

## Đầu ra

Đầu ra lab đề xuất:

```text
request_id
classification_label
score hoặc confidence nếu mô hình cung cấp
decision: ALLOW | BLOCK | LOG
rule_hits
model_version
latency_ms
reason_code
```

Score raw chỉ là đầu vào của decision policy, không tự động được coi là xác suất đã calibration. Threshold và mapping decision sẽ được xác định sau đánh giá thực nghiệm.

## Phạm vi phân loại

Nhóm có thể xét các lớp sau nếu dataset thực tế có nhãn tương ứng:

- benign;
- SQL injection;
- cross-site scripting;
- path traversal;
- command injection;
- malformed/unknown.

Danh sách lớp cuối cùng không được tự suy ra từ tên đề tài hoặc bài báo. Dataset đã xác minh và định nghĩa nhãn của nó quyết định label set.

## Thách thức cần giải quyết

- mất cân bằng lớp;
- false positive và false negative;
- payload biến thể, encoding và obfuscation;
- trùng lặp dữ liệu giữa train/test;
- lỗi nhãn và dữ liệu lỗi thời;
- sai khác đại diện giữa dataset và traffic lab;
- data leakage từ preprocessing hoặc family/campaign lặp lại;
- parser mismatch giữa training và inference;
- calibration và threshold;
- độ trễ, tài nguyên và availability;
- không lưu dữ liệu nhạy cảm trong log.

## Tiêu chí đánh giá

Mỗi thiết kế mô hình cần được đánh giá trên cùng split và quy trình đã tài liệu hóa:

- confusion matrix;
- precision, recall và F1 theo từng lớp;
- macro-F1 và weighted-F1 khi phù hợp;
- false positive rate;
- false negative rate;
- PR-AUC/ROC-AUC khi phù hợp;
- inference latency;
- throughput và tài nguyên sử dụng nếu có điều kiện đo.

Accuracy không được dùng độc lập để kết luận mô hình tốt, đặc biệt với dữ liệu mất cân bằng.

## Giả định

- Dataset công khai phù hợp hoặc corpus lab có license/terms rõ ràng sẽ được dùng.
- Character-level TF-IDF kết hợp Logistic Regression hoặc Linear SVM được xem là baseline đề xuất trước khi thử DL.
- Text CNN, LSTM/GRU hoặc kiến trúc tương đương chỉ được xem xét sau khi baseline hoạt động.
- Prototype chạy local/lab, không triển khai reverse proxy chặn traffic thật trong giai đoạn ban đầu.
- Shadow/observe mode được ưu tiên trước khi bật block.

## Giới hạn

- Không khai thác target ngoài lab.
- Không tải dataset chưa xác minh license hoặc chứa dữ liệu nhạy cảm tùy tiện.
- Không commit secret, credential, payload nhạy cảm hoặc dataset quá lớn.
- Không tạo metric, benchmark hoặc kết quả huấn luyện giả.
- Không chặn production traffic nếu chưa có yêu cầu và kiểm soát an toàn rõ ràng.
- Không coi mô hình phát hiện payload là thay thế cho secure coding, authentication, authorization hoặc rule-based validation.

## Trạng thái Giai đoạn 1

Problem statement được xem là tài liệu định hướng cho Giai đoạn 1. Dataset, mô hình, thuật toán cuối, threshold và kết quả thực nghiệm vẫn là pending cho đến khi qua kiểm chứng ở các giai đoạn sau.

## Tài liệu liên quan

- [Threat Model](Threat-Model.md)
- [Scope and Limitations](Scope-and-Limitations.md)
- [Chapter 1 - Web Application Firewall](Chapter-01-Web-Application-Firewall.md)
- [Chapter 2 - HTTP Payload](Chapter-02-HTTP-Payload.md)
- [Chapter 5 - Model Evaluation](Chapter-05-Model-Evaluation.md)
