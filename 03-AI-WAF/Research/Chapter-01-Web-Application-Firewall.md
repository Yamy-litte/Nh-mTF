# Chapter 1 - Web Application Firewall

## 1.1 Vai trò của WAF

Web Application Firewall (WAF) là lớp kiểm soát HTTP/HTTPS nhận biết và xử lý request dựa trên policy. WAF có thể triển khai tại reverse proxy, gateway API, CDN hoặc ứng dụng. WAF không thay thế secure coding, patching, authentication và authorization.

## 1.2 Vị trí triển khai

WAF reverse proxy có thể kiểm soát traffic trước backend; nhưng cũng tạo rủi ro về latency, availability và TLS termination. WAF tại ứng dụng dễ truy cập context nghiệp vụ nhưng có thể bỏ qua traffic ngoài ứng dụng.

| Vị trí | Ưu điểm | Hạn chế |
|---|---|---|
| Reverse proxy | kiểm soát tập trung | point-of-failure, cần TLS handling |
| API gateway | tích hợp auth/routing | phụ thuộc platform |
| Thư viện ứng dụng | context sâu | hardening và versioning phức tạp |

## 1.3 Rule-based và ML-based

Rule-based sử dụng pattern, schema và policy rõ ràng. ML-based học correlation từ dữ liệu nhưng có thể false positive và dữ liệu thay đổi. Kiến trúc AI-WAF đề xuất kết hợp hai loại thay thế rule làm guardrail chính.

## 1.4 Allow, Block, Log

- Allow: request được chuyển tiếp.
- Block: request bị ngăn trước backend.
- Log: request được ghi để review do chưa đủ certainty.

Ngưỡng và hành vi Log cần được đánh giá thực nghiệm; không coi model confidence là xác suất calibration tự động.

## 1.5 OWASP context

OWASP định nghĩa rủi ro Web và khung kiểm thử. AI-WAF không tự động bảo vệ mọi rủi ro hoặc thay thế secure SDLC.

## Tài liệu tham khảo chính

- OWASP WAF: https://owasp.org/www-community/Web_Application_Firewall
- OWASP Top 10: https://owasp.org/Top10/
- OWASP Testing Guide: https://owasp.org/www-project-web-security-testing-guide/
