# Quy định cộng tác

## 1. Tạo branch

Tạo branch mới từ `main` sau khi cập nhật:

```bash
git switch main
git pull --ff-only
git switch -c <loai>/<ten-ngan>
```

Tên branch được khuyến nghị: `docs/`, `research/`, `lab/`, `feat/`, `fix/`, `test/` và `refactor/`.

Ví dụ:

```text
lab/network-nmap
research/linux-permissions
feat/waf-api-baseline
```

## 2. Commit

Sử dụng Conventional Commits:

- `docs:` cập nhật tài liệu.
- `feat:` thêm chức năng.
- `refactor:` tái cấu trúc.
- `fix:` sửa lỗi.
- `test:` bổ sung kiểm thử.
- `research:` bổ sung nghiên cứu.
- `lab:` cập nhật thực nghiệm.

Một commit nên giải quyết một nhiệm vụ rõ ràng. Không commit log giả, kết quả chưa chạy hoặc thông tin nhạy cảm.

## 3. Pull Request

- Tạo PR từ branch tính năng sang `main`.
- Tóm tắt mục đích, nội dung thay đổi và cách kiểm tra.
- Gắn task hoặc issue liên quan nếu có.
- Không merge PR khi chưa có ít nhất một lượt review hoặc khi có conflict chưa xử lý.
- Reviewer kiểm tra đúng cấu trúc, tính chính xác, Markdown và dữ liệu nhạy cảm.

## 4. Quy tắc file

- Tên thư mục/file ưu tiên tiếng Anh, không dấu, dùng PascalCase hoặc kebab-case nhất quán theo mẫu hiện có.
- Tên file Markdown nên mô tả nội dung; không dùng tên chung như `bai1.md`.
- Nội dung tiếng Việt cần có chương/mục rõ ràng, nguồn tham khảo và phân biệt đề xuất/kết quả thực tế.

## 5. Cập nhật tài liệu

- Không chèn số liệu thực nghiệm nếu chưa thu thập từ lab.
- Ghi rõ ngày thực hiện, môi trường, công cụ, phạm vi và điều kiện kiểm thử.
- Không ghi credential, địa chỉ quản trị nội bộ hoặc dữ liệu cá nhân.
- Nguồn tham khảo phải là tài liệu thật, công khai và có thể truy cập.

## 6. Bằng chứng

- Bằng chứng phục vụ báo cáo đặt trong thư mục `Evidence/` tương ứng.
- Bao gồm README mô tả mục đích, ngày thu thập, công cụ và checksum khi phù hợp.
- Không commit ảnh chụp màn hình giả, log giả hoặc kết quả bị dựng.
- Nên lưu hash để hỗ trợ kiểm tra tính toàn vẹn; không lưu secret trong ảnh/log.
- Với file VM, dataset hoặc artifact lớn, thống nhất dùng Git LFS hoặc lưu trữ ngoài repository trước khi liên kết.

## 7. Git LFS

Chỉ sử dụng Git LFS khi nhóm thống nhất bằng phần mềm hoặc quy định. Trước khi commit, ghi loại file, dung lượng ước tính và đích lưu trữ trong issue/PR. Dự án chưa bắt buộc kích hoạt Git LFS; không commit file nhị phân nặng mà không thỏa thuận.
