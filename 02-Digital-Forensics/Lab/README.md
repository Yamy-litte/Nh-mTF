# Lab Điều tra số Linux

## Mục đích

Thư mục này lưu hướng dẫn cấu hình, script và lệnh thực nghiệm điều tra quyền, ACL, SUID/SGID, capability và escalation trong VM cô lập.

## Môi trường

- VMware Workstation/Player hoặc giải pháp VMware được phép trong lab.
- Ubuntu/Debian trong snapshot dùng một lần.
- Host-only/NAT với không route đến mạng ngoài không được cấp phép.
- Snapshot trước và sau tình huống test.

## Quy trình

1. Tạo snapshot baseline.
2. Tạo hai tài khoản lab.
3. Tạo cây thư mục và file thử nghiệm.
4. Thu thập metadata/ACL/capability/log.
5. Tạo tình huống sai cấu hình có kiểm soát.
6. Thu thập evidence lần hai.
7. Tái dựng timeline.
8. Khắc phục và thu thập evidence lần ba.
9. Khôi phục snapshot/lab.

## Script mẫu

```bash
#!/bin/bash
set -euo pipefail

TARGET="/opt/tf_lab"
OUT="Evidence"
mkdir -p "$OUT"

stat "$TARGET" > "$OUT/stat-target.txt"
find "$TARGET" -xdev -printf '%p|%u|%g|%m|%i|%T+|%C+|%A+\n' > "$OUT/permissions.csv"
getfacl -R -p "$TARGET" > "$OUT/acl.txt"
getcap -r "$TARGET" 2>/dev/null > "$OUT/capabilities.txt" || true
sha256sum "$OUT"/* > "$OUT/SHA256SUMS.txt"
```

Script chỉ thu thập read-only; không đặt password hoặc số liệu giả. Nhóm phải kiểm tra quyền chạy trước khi lưu trong Git.
