# Chapter 4 - AI-WAF Architecture

## 4.1 Kiến trúc đề xuất của Nhóm TF

Kiến trúc gồm reverse proxy/API gateway, parser, normalizer, rule engine, classifier và decision engine. Mô hình không thay thế policy; nhận yêu cầu và tạo confidence cho quyết định.

## 4.2 Request pipeline

```text
Receive -> Authenticate/Rate-limit -> Parse -> Normalize
-> Cache-safe validation -> Rules -> Model -> Decision
-> Target/Response -> Audit log
```

## 4.3 Model service

Có thể chạy model trong backend hoặc tách inference service. Tách service tăng khả năng mở rộng nhưng thêm latency, network failure và version management.

## 4.4 Decision policy

Policy cần nhập:

- Model confidence.
- Rule severity.
- Content type.
- Endpoint risk.
- Request ID và user context khi có.

`Log` giúp tránh block sai trong giai đoạn rollout. Policy production phải được nhóm/phụ trách lab phê duyệt.

## 4.5 Logging

Log chỉ lưu metadata cần thiết: request ID, timestamp, decision, model/rule version, payload hash và latency. Không lưu Authorization, cookie hoặc secret.

## 4.6 Availability và safety

Khi model service offline, nên default controlled mode: block critical rule match, allow benign sau allowlist hoặc fail closed/fail open theo policy đã ghi. Không mặc định chọn nếu chưa đánh giá availability.

## Tài liệu tham khảo chính

- OWASP API Security Top 10: https://owasp.org/API-Security/
- OWASP Logging Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
