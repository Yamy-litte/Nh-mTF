# Chapter 2 - File System và Permissions

## 2.1 Inode

Inode lưu metadata: mode, owner UID/GID, timestamps, size và block pointers. Tên file là một directory entry liên kết tới inode.

## 2.2 UID và GID

UID phân biệt người dùng; GID phân biệt nhóm. Quyền effective phụ thuộc UID/GID của process, nhóm bổ sung, ACL và capability theo từng hoạt động.

## 2.3 Permission mode

Ví dụ `0750`:

- Owner: `7` = đọc, ghi, thực thi.
- Group: `5` = đọc, thực thi.
- Other: `0` = không quyền.

Special bits: setuid, setgid và sticky bit.

## 2.4 SUID và SGID

SUID cho phép binary thực thi với effective UID của owner trong điều kiện kernel cho phép. SGID có thể làm process dùng effective GID của file và thay inheritance đối với thư mục.

## 2.5 ACL

ACL POSIX cung cấp named user/group entry ngoài owner/group/other. Effective permission có thể bị giới hạn bởi ACL mask.

## 2.6 Linux capabilities

Capability chia quyền root thành đơn vị riêng lẻ. Một process có thể giữ capability mà không cần UID 0 hoàn toàn. Hành vi cần xem effective, permitted và bounding set.

## 2.7 Timestamp

- atime: truy cập.
- mtime: thay đổi dữ liệu.
- ctime: thay đổi inode metadata.
- btime/crtime: tạo nếu file system hỗ trợ.

Timestamp không thay thế log hoặc ordering evidence, đặc biệt khi clock drift hoặc virtualization snapshot.

## Tài liệu tham khảo chính

- Linux man-pages: inode, stat, acl, getfacl, capabilities: https://man7.org/linux/man-pages/
- POSIX ACL: https://man7.org/linux/man-pages/man5/acl.5.html
- Linux Capabilities: https://man7.org/linux/man-pages/man7/capabilities.7.html
