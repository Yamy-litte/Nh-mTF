# Chapter 4 - Forensic Analysis

## 4.1 Bảo toàn evidence

Trước phân tích, copy evidence sang work-copy. Ghi SHA-256 và metadata thu thập. Snapshot VM có thể hỗ trợ so sánh pre/post state.

## 4.2 Thu thập metadata

Dùng `stat`, `ls`, `getfacl`, `getcap`, `find` và `namei` để thu thập ownership/permission/inode. Lưu command và tool version.

## 4.3 Thu thập log

Authentication log và audit record cung cấp event source khác nhau. Correlation theo timestamp, UID, session, hostname, tty và PID cần xử lý clock drift.

## 4.4 Tái dựng timeline

Timeline nên lưu fact và inference riêng:

- Fact: dữ liệu log/metadata quan sát.
- Inference: giả thuyết root cause.
- Unknown: phần không thể xác minh.

## 4.5 Xác định nguyên nhân gốc rễ

Root cause có thể gồm:

- Permission policy sai.
- Service xử lý dữ liệu không kiểm soát.
- Configuration drift.
- Quyền admin quá rộng.
- Thiếu logging/retention.

## 4.6 Khắc phục

Khắc phục cần làm nguyên nhân, không chỉ xóa artifact. Sau đó thu thập lại `stat`, ACL, capability và log để xác nhận trạng thái an toàn.

## Tài liệu tham khảo chính

- NIST SP 800-86: https://csrc.nist.gov/pubs/sp/800/86/final
- Linux Audit Wiki: https://github.com/linux-audit/audit-documentation
