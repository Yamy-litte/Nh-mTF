# Scope and Limitations

> **Phân loại:** tài liệu này là đề xuất phạm vi của Nhóm TF và không đại diện cho yêu cầu chính thức của giảng viên.

## Phạm vi trong Giai đoạn 1

Giai đoạn 1 nhằm thống nhất problem statement, threat model, luồng đầu vào/đầu ra và giới hạn hệ thống trước khi chọn dataset hoặc viết code.

Các quyết định đã chốt ở mức đề xuất:

- Python là ngôn ngữ phù hợp để baseline và lab API;
- FastAPI là framework backend dự kiến, chưa là yêu cầu bắt buộc;
- baseline ưu tiên character TF-IDF n-grams kết hợp Logistic Regression hoặc Linear SVM;
- DL chỉ xem xét sau khi baseline chạy và phân tích trade-off;
- hệ thống lab chỉ trả Allow/Block/Log hoặc equivalent policy;
- không triển khai reverse proxy chặn traffic thật trong giai đoạn này.

## Phạm vi đầu vào

Tập trung vào payload text hoặc parsed field trong HTTP request. Có thể hỗ trợ:

- method;
- path/query;
- header allowlist;
- body text và các content type phổ biến trong lab;
- encoding và normalization đã được kiểm tra.

## Phạm vi đầu ra

Kết quả lab gồm nhãn, score nếu model cung cấp, decision, rule hit, model version và latency. Các trường score/metric pending cho đến khi có dữ liệu thực nghiệm.

## Phạm vi dữ liệu

Các dataset chỉ được xem xét sau khi xác minh:

- official source;
- license/terms;
- schema và nhãn;
- kích thước/phân bố đã xác minh;
- duplicate và leakage risk;
- độ tuổi và đại diện;
- khả năng lưu trữ an toàn.

Nhóm chưa xác nhận hoặc tải một dataset cụ thể trong giai đoạn này.

## Phạm vi đánh giá

Đánh giá tối thiểu theo dữ liệu sau khi có thực nghiệm:

- confusion matrix;
- precision, recall, macro/weighted F1;
- false positive rate;
- false negative rate;
- ROC-AUC hoặc PR-AUC khi phù hợp;
- inference latency;
- throughput/resource use nếu có điều kiện.

Không dùng accuracy đơn lẻ để kết luận mô hình tốt.

## Quy tắc không leak data

- split train/validation/test trước mọi bước preprocessing được fit;
- fit vectorizer/scaler chỉ trên train;
- calibration/chọn threshold chỉ trên validation;
- test chỉ đánh giá mô hình sau khi thiết kế đã cố định;
- loại trùng lặp theo rule đã ghi, ưu tiên chia theo family/source nếu dataset cho phép.

## Hạn chế hệ thống

- mô hình học correlation trong dataset, không hiểu ngữ nghĩa HTTP toàn phần;
- lớp tấn công phụ thuộc nhãn dataset;
- obfuscation, encoding và endpoint mới có thể làm drift;
- data imbalance và label noise làm metric khó diễn giải;
- guardrail/rule và ML có thể xung đột khi không có policy rõ;
- confidence không đồng nghĩa với xác suất đúng;
- latency và throughput phụ thuộc phần cứng, deployment và kích thước payload;
- prototype không cung cấp bảo vệ cho mọi OWASP category hoặc mọi loại HTTP abuse.

## Hạn chế an toàn

- không deploy trên production;
- không bind API ra mạng ngoài khi chưa có auth và kiểm soát;
- không commit API key, private key, cookie hoặc credential;
- không lưu raw payload/secret trong log mặc định;
- không commit dataset nhị phân quá lớn hoặc license chưa rõ;
- không chạy adversarial traffic vào hệ thống ngoài lab.

## Rủi ro chưa có bằng chứng

| Nội dung | Trạng thái |
|---|---|
| Chọn dataset | Chưa xác định |
| Dataset license | Pending verification |
| Preprocessing chính thức | Pending implementation |
| Split strategy | Pending data audit |
| Baseline performance | Chưa chạy |
| DL performance | Chưa chạy |
| Block threshold | TBD |
| Latency/throughput | Pending benchmark |
| Backend implementation | Pending |
| Frontend | Tùy thời gian/phạm vi nhóm |

## Tài liệu liên quan

- [Problem Statement](Problem-Statement.md)
- [Threat Model](Threat-Model.md)
- [Chapter 1 - WAF](Chapter-01-Web-Application-Firewall.md)
- [Chapter 2 - HTTP Payload](Chapter-02-HTTP-Payload.md)
- [References](References.md)
