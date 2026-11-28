# Điều tra số

## Linux File and Permission Forensics of Privilege Escalation

Phần này nghiên cứu và thực hành điều tra trên VM Linux được cô lập, tập trung vào metadata, quyền truy cập, ACL, SUID/SGID, capabilities và log xác thực để tái dựng tình huống privilege escalation.

## Mục tiêu điều tra

- Thu thập ownership, permission, inode và timestamp một cách có kiểm soát.
- Phân tích ACL, SUID, SGID và Linux capabilities.
- Thu thập authentication log và audit record khi khả dụng.
- Xây dựng timeline và xác định bằng chứng pháp chứng.
- Tái hiện tình huống escalation trong VM dùng một lần.
- Khắc phục root cause và kiểm tra lại.

## Kiến trúc lab đề xuất

```text
Máy điều tra
  └── VM Linux cô lập dùng VMware
       ├── Người dùng thường: labuser
       ├── Người dùng kiểm tra: testuser
       ├── Tài liệu/ thư mục thử nghiệm
       ├── Tệp có permission/SUID/SGID/ACL
       └── Log auth/audit và snapshot bảo toàn
```

Nên đặt VM ở mạng host-only hoặc NAT cô lập. Không chạy payload hoặc thực hiện escalation trên máy chủ thật, máy lab của tổ chức hoặc tài khoản có quyền ngoài phạm vi.

## Chuẩn bị VM

Cài Ubuntu Server hoặc Debian trong VMware Workdated/workstation/player theo license và phân quyền của môi trường lab. Tạo snapshot trước thực nghiệm:

```bash
sudo apt update
sudo apt install -y acl auditd inotify-tools
```

- `acl`: cung cấp `getfacl/setfacl`.
- `auditd`: thu thập audit record khi có quyền kernel và cấu hình.
- `inotify-tools`: công cụ hỗ trợ quan sát thay đổi nếu cần; không thay thế audit log.

## Tạo người dùng

```bash
sudo useradd -m -s /bin/bash labuser
sudo useradd -m -s /bin/bash testuser
sudo passwd labuser
sudo passwd testuser
```

- `-m`: tạo home directory.
- `-s /bin/bash`: đặt shell đăng nhập.
- `passwd`: đặt password trong lab; không commit password.

Tạo nhóm lab nếu cần:

```bash
sudo groupadd tf_lab
sudo usermod -aG tf_lab labuser
sudo usermod -aG tf_lab testuser
```

Không thêm người dùng vào `sudo/wheel` trừ khi tạo tình huống kiểm soát; ghi snapshot và hoàn tác sau thực nghiệm.

## Tạo cây thư mục và tệp thử nghiệm

```bash
sudo mkdir -p /opt/tf_lab/{incoming,restricted,shared}
sudo chown labuser:tf_lab /opt/tf_lab/shared
sudo chmod 2770 /opt/tf_lab/shared
sudo touch /opt/tf_lab/restricted/report.txt
sudo chown root:root /opt/tf_lab/restricted/report.txt
sudo chmod 0600 /opt/tf_lab/restricted/report.txt
```

- `2770`: setgid và quyền owner/group rwx; người khác không truy cập.
- `0600`: chỉ owner đọc/ghi.

Tạo dữ liệu mẫu:

```bash
su - labuser -c 'echo "lab evidence" > /opt/tf_lab/shared/shared.txt'
su - testuser -c 'ls -l /opt/tf_lab/shared/shared.txt'
```

Kết quả phụ thuộc membership nhóm và hash snapshot. Không ghi thông tin bí mật.

## Thu thập ownership và permission

```bash
stat /opt/tf_lab/shared/shared.txt
ls -ln /opt/tf_lab /opt/tf_lab/shared
namei -l /opt/tf_lab/shared/shared.txt
```

Cách đọc `stat`:

- `File`: tên tệp.
- `Size`: kích thước byte.
- `Access`: timestamp truy cập nếu được cập nhật theo mount policy.
- `Modify`: thay đổi nội dung.
- `Change`: thay đổi metadata inode.
- `Birth`: thời điểm tạo nếu file system hỗ trợ.
- `Uid/Gid`: số UID/GID thay vì tên nếu dùng `ls -n`.
- `Inode`: định danh inode trong device cụ thể.

`ls -ln`: hiển thị UID/GID số và permission. `namei -l`: xem permission từng thành phần đường dẫn vì quyền ở thư mục cha có thể ngăn truy cập.

## ACL

```bash
sudo setfacl -m u:testuser:r-- /opt/tf_lab/restricted/report.txt
getfacl -p /opt/tf_lab/restricted/report.txt
```

- `setfacl -m`: thêm hoặc chỉnh ACL named entry.
- `getfacl -p`: hiển thị ACL; `-p` tránh bỏ absolute path.

Đọc output:

- `user::`: ACL owner.
- `group::`: ACL owning group.
- `user:testuser:r--`: quyền rõ cho testuser.
- `mask::`: giới hạn quyền effective của named user/group.
- `other::`: quyền người ngoài danh sách.

Nếu effective khác requested, ghi chú vì ACL mask có thể làm quyền thực tế giảm.

Xóa ACL sau thực nghiệm:

```bash
sudo setfacl -x u:testuser /opt/tf_lab/restricted/report.txt
```

## SUID/SGID

Tìm binary có SUID hoặc SGID trong phạm vi VM:

```bash
sudo find / -xdev -perm /6000 -type f -exec stat --printf='%n|%U|%G|%a|%i|%y\n' {} + 2>/dev/null
```

- `-xdev`: không chạy qua mount khác.
- `-perm /6000`: tìm SUID hoặc SGID.
- `-exec stat`: ghi owner, group, mode octal, inode và timestamp.
- Không dùng kết quả này để kết luận binary là lỗi nếu phiên bản và cấu hình chưa được xác minh.

Tình huống SGID có kiểm soát:

```bash
sudo mkdir -p /opt/tf_lab/sgid
sudo chown root:tf_lab /opt/tf_lab/sgid
sudo chmod 2770 /opt/tf_lab/sgid
```

## Linux capabilities

```bash
getcap -r / 2>/dev/null
getcap /usr/bin/<binary> 2>/dev/null
```

- `getcap -r /`: duyệt capability; có thể cần thời gian.
- `getcap <path>`: xem capability của binary cụ thể.

Cách đọc ví dụ: `cap_dac_read_search=eip` có thể cho phép đọc file vượt permission dưới điều kiện thực thi. Không kết luận abuse nếu chưa xác minh binary, environment và effective/permitted set.

## Thu thập permission ownership

Thu thập trước, trong và sau sự kiện:

```bash
sudo find /opt/tf_lab -xdev -printf '%p|%u|%g|%m|%i|%T+|%C+|%A+\n' \
  > Evidence/permission-before.csv
```

Các cột: path, owner, group, mode, inode, modify, change và access. `access` có thể thay đổi do mount hoặc tìm kiếm; ghi mount option để giải thích.

## Log xác thực và audit

Ubuntu/Debian:

```bash
sudo journalctl --since "2026-01-01 00:00:00" -u ssh.service \
  > Evidence/auth-journal.txt
sudo journalctl --boot -o short-iso \
  | grep -E 'sudo|su\[|ssh' > Evidence/auth-events.txt
```

- `journalctl --since`: lọc theo thời gian.
- `-u ssh.service`: lọc unit SSH.
- `grep`: chỉ lọc dòng phục vụ điều tra; không làm thay thế nguồn gốc.

Syslog truyền thống:

```bash
sudo cp /var/log/auth.log Evidence/auth.log
sudo chmod 0400 Evidence/auth.log
sha256sum Evidence/auth.log
```

Chỉ chạy `auditd` nếu lab đã cấu hình kernel audit. Ví dụ điều kiện đọc:

```bash
sudo auditctl -l
sudo ausearch -ts recent
```

- `auditctl -l`: liệt kê rule đang active.
- `ausearch -ts recent`: truy vấn record mới gần đây.

Không giả định auditd đã chạy hoặc log đầy đủ; xác minh service và timestamp.

## Tình huống privilege escalation có kiểm soát

Chỉ thực hiện tình huống đã thỏa thuận trong VM snapshot, ví dụ SGID script được chủ sở hữu root và có file dữ liệu mà nhóm test. Không dùng exploit code ngoài lab. Đề xuất hai biến thể:

### Biến thể 1: lỗi ownership/permission

Tạo thư mục/writeable sai cấu hình:

```bash
sudo mkdir -p /opt/tf_lab/escalation
sudo chown root:tf_lab /opt/tf_lab/escalation
sudo chmod 0777 /opt/tf_lab/escalation
```

Bước này cố ý tạo lỗi để kiểm chứng. Thu thập trạng thái trước và sau, sau đó xóa quyền mở toàn bộ.

### Biến thể 2: misconfigured Sudo

Chỉ chạy trong VM nếu nhóm đã có chấp thuận lab:

```bash
sudo visudo -f /etc/sudoers.d/tf_lab_test
```

Nội dung mô phỏng sai cấu hình có thể là một lệnh đọc/tác vụ có giới hạn; không cấp NOPASSWD cho shell, editor hoặc công cụ lập shell. Ghi snapshot trước và phục hồi sau.

Sau bài test:

```bash
sudo rm -f /etc/sudoers.d/tf_lab_test
sudo chmod 0755 /opt/tf_lab/escalation
sudo chown root:root /opt/tf_lab/escalation
```

## Thu thập ít nhất ba loại artifact

Tối thiểu thu thập:

1. Metadata: `stat`, `namei`, inode, ownership, mode, timestamps.
2. Phân quyền: ACL, SUID/SGID, capabilities và output `getfacl/getcap`.
3. Log: auth log, journal, sudo log, audit record nếu cấu hình.
4. Bổ sung: process/network/data file hash và snapshot VM.

Lưu bằng chứng gốc, không chỉnh sửa nội dung; tạo work-copy để phân tích.

## Tái dựng timeline

Lưu timestamp ở UTC hoặc ghi timezone rõ ràng:

```bash
sudo date --iso-8601=seconds
stat --printf='%n|birth=%w|modify=%y|change=%z|access=%x\n' <file>
```

Ghép evidence theo:

| Thời gian | UID/định danh | Sự kiện | Artifact | Căn cứ |
|---|---|---|---|---|

Không kết luận thứ tự tuyệt đối nếu log source có clock drift hoặc timestamp không có msec.

## Root cause

Kết luận phải bám bằng chứng:

- Misconfiguration cụ thể.
- Access path dẫn đến escalation.
- Artifact chứng minh permission/principle of least privilege bị vi phạm.
- Tác nhân và hệ quả.
- Chứng minh đã khắc phục bằng scan lại.

## Khắc phục và kiểm tra lại

Ví dụ:

```bash
sudo chmod 0750 /opt/tf_lab/escalation
sudo chown root:root /opt/tf_lab/escalation
sudo setfacl -b /opt/tf_lab/escalation
sudo find /opt/tf_lab/escalation -maxdepth 1 -printf '%p|%m|%u|%g\n'
```

- `chmod 0750`: owner full, group đọc/thực thi, người khác bị chặn.
- `setfacl -b`: xóa extended ACL.
- `find`: xác nhận trạng thái sau sửa.

## Bảo toàn bằng chứng

```bash
mkdir -p Evidence
sudo sha256sum Evidence/* > Evidence/SHA256SUMS.txt
```

Không copy VM ra repository. Snapshot và dump log chỉ dùng trong lab; loại bỏ token/password trước khi chia sẻ.

## Cấu trúc báo cáo điều tra

1. Sự kiện/giả thuyết điều tra.
2. Scope và phạm vi lab.
3. Evidence acquisition.
4. Chain-of-custody.
5. File/permission analysis.
6. ACL/capability/SUID-SGID analysis.
7. Timeline.
8. Root-cause analysis.
9. Remediation và verification.
10. Hạn chế và tác động clock/log retention.
