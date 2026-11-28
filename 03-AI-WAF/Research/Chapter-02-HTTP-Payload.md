# Chapter 2 - HTTP Payload

## 2.1 Thành phần HTTP request

HTTP request gồm method, request target, HTTP version, header và body. Payload có thể nằm ở path, query, header, form field, JSON/XML hoặc multipart field.

## 2.2 Payload encoding

Payload có thể dùng URL encoding, double encoding, Base64 hoặc content type khác. Hệ thống phân tích cần xác định encoding theo từng trường thay vì decode toàn request không kiểm soát.

## 2.3 Normalization

Normalization đề xuất:

- Hạn chế độ dài.
- Chuẩn hóa line ending.
- Decode URL theo policy.
- Loại bỏ control byte không hợp lệ.
- Lowercase header name; giữ semantics field quan trọng.
- Bỏ hoặc hash sensitive header.

Normalization sai có thể tạo sample khác training/inference, làm metric không phản ánh production.

## 2.4 Parsing rủi ro

- Ambiguous query separator.
- Content-Length và Transfer-Encoding mismatch.
- Duplicate parameters.
- Multipart boundary sai.
- Unicode và normalization.
- Null byte hoặc control character.

Backend nên reject request có header conflict và log reason an toàn.

## 2.5 Feature đề xuất

Các feature baseline có thể là:

- Character n-grams.
- Word n-grams.
- Độ dài và entropy.
- Tỉ lệ ký tự đặc biệt.
- Nhãn parameter/field sau parsing.

Không dùng secret hoặc raw cookie làm feature training.

## Tài liệu tham khảo chính

- RFC 9110, HTTP Semantics: https://www.rfc-editor.org/rfc/rfc9110
- RFC 9112, HTTP/1.1: https://www.rfc-editor.org/rfc/rfc9112
- OWASP HTTP Parameter Pollution: https://owasp.org/www-project-web-security-testing-guide/v41/4-Web_Application_Security_Testing/07-Input_Validation_Testing/04-Testing_for_HTTP_Parameter_Pollution
