# Chapter 1 - Linux Forensics

## 1.1 Mục đích điều tra số

Điều tra số Linux tìm kiếm, bảo toàn và phân tích evidence để tái dựng sự kiện. Mục tiêu không chỉ xác định ai đã làm mà còn chứng minh hành vi nào là khả dĩ, ở thời điểm nào và theo bằng chứng nào.

## 1.2 Artifact và nguồn evidence

Artifact là dữ liệu quan sát được có thể hỗ trợ hypothesis: file metadata, ACL, log xác thực, process, shell history, audit record và snapshot VM.

## 1.3 Nguyên tắc thu thập

- Ghi rõ nguồn, thời gian và công cụ thu thập.
- Giữ nguồn gốc read-only khi có thể.
- Tính hash để phát hiện thay đổi.
- Phân biệt quan sát trực tiếp và suy luận.
- Ghi lại lệnh điều tra vì một số lệnh đọc có thể cập nhật atime.

## 1.4 Tính toàn vẹn

Hash SHA-256 hỗ trợ xác minh file chưa thay đổi sau khi thu thập. Hash không chứng minh nguồn gốc là đúng; vẫn cần chain-of-custody và metadata thu thập.

## 1.5 Live và offline analysis

Live analysis quan sát hệ thống đang chạy nhưng có thể bị thay đổi bởi công cụ hoặc trạng thái volatile. Offline analysis trên snapshot/copy giảm nhiễu nhưng có thể thiếu process state hoặc log volatile.

## Tài liệu tham khảo chính

- NIST SP 800-86, Guide to Integrating Forensic Techniques into Incident Response: https://csrc.nist.gov/pubs/sp/800/86/final
- NIST SP 800-61, Computer Security Incident Handling Guide: https://csrc.nist.gov/pubs/sp/800/61r2
