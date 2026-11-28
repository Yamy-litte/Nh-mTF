# Chapter 3 - Privilege Escalation

## 3.1 Phân loại lỗi cấu hình

Privilege escalation xảy ra khi principal có thể đạt quyền vượt mức dự kiến. Trong lab Linux, nguyên nhân phổ biến:

- Permission hoặc ownership sai.
- SUID/SGID binary không an toàn.
- Capability mở rộng.
- Sudo rule quá rộng.
- Service run-as-root với writable content.
- Cron/script cấu hình sai.

## 3.2 Permission misconfiguration

Đường dẫn traversal và write permission tạo điều kiện thay đổi file/binary/service. Điều tra cần kiểm tra tất cả thành phần path, không chỉ permission file cuối cùng.

## 3.3 SUID/SGID

SUID/SGID chỉ trở thành nguy cơ khi binary, wrapper hoặc môi trường có hành vi cho phép escape vào shell/file ngoài scope. Chỉ tồn tại setuid không đủ để kết luận exploit.

## 3.4 ACL và capability

ACL quá rộng hoặc named entry quên mask có thể cho phép truy cập không mong muốn. Capability như `CAP_DAC_READ_SEARCH`, `CAP_DAC_OVERRIDE`, `CAP_SETUID` cần phân tích bối cảnh binary và quyền effective.

## 3.5 Sudo misconfiguration

Sudo rule nên giới hạn command tuyệt đối, không cho phép shell escape, wildcard không kiểm soát và environment khả dụng tùy chính sách. Việc một command có thể chạy với root không đồng nghĩa mọi binary cần bị block; cần phân tích chức năng thực tế.

## 3.6 Xác minh root cause

Bằng chứng tốt phải liên kết configuration, execution path, process identity, output và khắc phục. Không kết luận dựa chỉ trên một file setuid.

## Tài liệu tham khảo chính

- Sudoers Manual: https://www.sudo.ws/docs/man/sudoers.man/
- Linux audit documentation: https://man7.org/linux/man-pages/man8/auditd.8.html
