# Evidence điều tra

Thư mục này dành cho bằng chứng thu thập trên VM. Hiện chưa có artifact hoặc timeline thực tế.

## Artifact bắt buộc

- `stat/namei/find` output.
- `getfacl` và `getcap` output.
- Authentication/audit/journal logs đã đồng ý thu thập.
- Snapshot metadata hoặc checksum VM image bằng nền tảng lab.

## Chain-of-custody đề xuất

| Artifact | Thu thập lúc | Thu thập bởi | Công cụ | SHA-256 | Ghi chú |
|---|---|---|---|---|---|

Không commit VM image nặng hoặc log có credential. Lưu work-copy ở thư mục lab hoặc storage được nhóm thống nhất.
