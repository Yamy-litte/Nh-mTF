# An toàn hệ thống mạng máy tính

## Network Exposure Assessment with Nmap and NSE Scripts

Đồ án nghiên cứu cơ chế đánh giá mức độ phơi nhiễm dịch vụ mạng bằng Nmap trong môi trường lab được cấp phép. Repository phân biệt: **hướng dẫn thực hiện**, **dữ liệu lý thuyết**, **bằng chứng thu thập** và **báo cáo kết luận**.

## Mục tiêu

- So sánh TCP SYN, TCP Connect và UDP scan.
- Đánh giá trạng thái cổng, dịch vụ, phiên bản và exposure bề mặt mạng.
- Sử dụng NSE cho HTTP, TLS và SSH bằng các check chỉ đọc.
- Thực hiện quét trước/sau hardening và trình bày kết quả có thể tái lập.

## Kiến trúc lab đề xuất

```text
Máy quét (Kali/Ubuntu)
        |
        +-- HTTP/HTTPS server
        +-- SSH server
        +-- UDP service server
```

Ba máy mục tiêu nên chạy trên mạng nội bộ cô lập hoặc VM NAT host-only. Không quét mạng ngoài phạm vi lab đã được xác nhận.

## Chuẩn bị môi trường

Trên máy Debian/Ubuntu:

```bash
sudo apt update
sudo apt install -y nmap openssh-server apache2
```

Trình bày:

- `apt update`: làm mới danh sách gói.
- `apt install nmap`: cài công cụ quét và NSE scripts.
- `openssh-server`: cung cấp dịch vụ SSH thử nghiệm.
- `apache2`: cung cấp dịch vụ HTTP thử nghiệm.

Cài TLS:

```bash
sudo apt install -y openssl
sudo openssl req -x509 -nodes -days 30 -newkey rsa:2048 \
  -keyout /tmp/lab-key.pem -out /tmp/lab-cert.pem \
  -subj "/CN=lab.local"
```

Chỉ dùng certificate/key thử nghiệm trong lab. Không dùng private key của hệ thống sản xuất.

Cấu hình các server:

```bash
sudo systemctl enable --now apache2
sudo systemctl enable --now ssh
sudo ss -lntup
```

- `apache2`: HTTP trên cổng 80; cấu hình 443 khi cần HTTPS.
- `ssh`: SSH trên cổng 22.
- `ss -lntup`: xác nhận socket listening theo TCP/UDP.

UDP cần sử dụng dịch vụ thân thiện trong lab, ví dụ DNS đóng trên máy mục tiêu. Không gửi payload phá hoại:

```bash
sudo apt install -y bind9
sudo systemctl enable --now named
sudo ss -lunp
```

Chỉ chạy DNS trên VM lab, không dùng máy quản trị hoặc máy công cộng.

## Quy trình đánh giá

1. Ghi phạm vi mạng và địa chỉ IP ba máy mục tiêu.
2. Thu thập baseline cấu hình dịch vụ.
3. Host discovery.
4. TCP SYN và TCP Connect scan.
5. UDP scan ở cổng chọn lọc.
6. Service/version detection.
7. NSE checks chỉ đọc trên HTTP, TLS và SSH.
8. Hardening.
9. Quét lại theo cùng phương pháp.
10. So sánh, kiểm chứng và lưu bằng chứng.

## Host discovery

```bash
nmap -sn -v 192.168.56.0/24 -oA Evidence/host-discovery-before
```

- `-sn`: discovery host, không quét cổng.
- `-v`: hiển thị chi tiết.
- `192.168.56.0/24`: phạm vi lab/Host-only.
- `-oA`: ghi normal, XML và grepable output.

Chỉ quét subnet lab đã được cấp quyền.

## TCP SYN scan

```bash
sudo nmap -sS -sV -p 22,80,443 192.168.56.101 -oA Evidence/syn-before
```

- `-sS`: TCP SYN scan; yêu cầu quyền điều khiển packet trên Linux.
- `-sV`: yêu cầu Nmap probe để nhận diện dịch vụ/phiên bản.
- `-p`: giới hạn cổng thành danh sách đã khai báo.
- `-oA`: lưu ba định dạng output.

Không thay `-sS` bằng scan toàn mạng nếu chưa có phạm vi rõ ràng.

## TCP Connect scan

```bash
nmap -sT -sV -p 22,80,443 192.168.56.101 -oA Evidence/connect-before
```

- `-sT`: hoàn tất TCP handshake bằng socket của hệ điều hành.
- `-sV`: nhận diện service/version.
- Kết quả có thể khác SYN do hệ điều hành, firewall hoặc IDS.

## UDP scan

```bash
sudo nmap -sU -sV -p 53,123,161 192.168.56.102 -oA Evidence/udp-before
```

- `-sU`: UDP scan.
- `-p`: cổng UDP được xác định trong lab.
- UDP có thể trả về `open|filtered`; kết quả cần xác minh bằng `ss`, process và packet capture.

## NSE checks chỉ đọc

Kích hoạt script bằng danh sách rõ ràng thay vì `-sC` hoặc `-A` nếu cần kiểm soát phạm vi:

```bash
nmap --script "http-headers,http-title,http-methods" -p 80,443 \
  192.168.56.101 -oA Evidence/nse-http-before

nmap --script "ssl-cert,ssl-enum-ciphers,ssl-date" -p 443 \
  192.168.56.101 -oA Evidence/nse-tls-before

nmap --script "ssh-hostkey,ssh-auth-methods,ssh2-enum-algos" -p 22 \
  192.168.56.101 -oA Evidence/nse-ssh-before
```

Các NSE check tối thiểu cho HTTP/TLS/SSH:

| Nhóm | Script | Loại check chỉ đọc | Mục đích |
|---|---|---|---|
| HTTP | `http-headers` | đọc response headers | xác minh header và exposure |
| HTTP | `http-title` | đọc HTML title | xác nhận ứng dụng HTTP |
| HTTP | `http-methods` | HTTP OPTIONS/đọc phương thức | liệt kê phương thức được công bố |
| TLS | `ssl-cert` | đọc chứng chỉ | kiểm tra CN, issuer, validity |
| TLS | `ssl-enum-ciphers` | bắt handshake TLS | liệt kê cipher được hỗ trợ |
| TLS | `ssl-date` | đọc metadata giao thức | xác minh thời gian server TLS |
| SSH | `ssh-hostkey` | đọc host key | xác định host key được công bố |
| SSH | `ssh-auth-methods` | giao thức SSH | liệt kê phương thức xác thực |
| SSH | `ssh2-enum-algos` | bắt handshake SSH | liệt kê algorithm được hỗ trợ |

Kiểm tra script có an toàn và phân loại trust trước khi chạy:

```bash
nmap --script-help http-headers,ssl-cert,ssh-auth-methods
```

## Lưu bằng chứng

Trong thư mục `Evidence/` lưu:

- `-oA` three formats.
- Ghi chú command, thời gian, IP, user role và mục tiêu.
- Hash file bằng:

```bash
sha256sum Evidence/* > Evidence/SHA256SUMS.txt
```

Không lưu mật khẩu, private key hoặc thông tin ngoài phạm vi.

## Hardening đề xuất để nhóm tự thực nghiệm

Ví dụ trên Ubuntu lab:

```bash
sudo ufw allow from 192.168.56.0/24 to any port 22 proto tcp
sudo ufw allow from 192.168.56.0/24 to any port 80 proto tcp
sudo ufw allow from 192.168.56.0/24 to any port 443 proto tcp
sudo ufw enable
```

- `allow from`: giới hạn source subnet.
- `port/proto`: chỉ cho phép dịch vụ khai báo.
- `ufw enable`: kích hoạt firewall.

Thay đổi SSH/password policy/cipher, HTTPS/TLS và service banner chỉ sau khi backup cấu hình. Dự án này chưa khẳng định cấu hình nào là bắt buộc của giảng viên.

## Quét ba lần

Quét cùng target và cổng ở ba giai đoạn:

1. Baseline.
2. Sau khi chỉnh cấu hình ban đầu.
3. Sau hardening hoàn chỉnh.

Giữ nguyên command options nhất quán. Ghi kết quả dưới dạng bảng:

| Dịch vụ | Trạng thái trước | Sau lần 1 | Sau lần 2 | Căn cứ |
|---|---|---|---|---|

Không so sánh kết quả mà chưa xác nhận môi trường và option giống nhau.

## Tiêu chí đánh giá

- Phạm vi quét và chứng thực quyền rõ ràng.
- Reproducibility: cùng option cho cùng kết quả tương đối.
- Khả năng phân biệt `open`, `closed`, `filtered`, `open|filtered`.
- Tính chính xác service/version detection.
- Hiệu quả hardening theo số cổng/dịch vụ exposure giảm.
- Chất lượng bằng chứng và log thu thập.

## Cấu trúc báo cáo

1. Mục tiêu và phạm vi lab.
2. Kiến trúc môi trường.
3. Phương pháp và command.
4. Kết quả baseline.
5. Hardening.
6. So sánh trước/sau.
7. Giới hạn kết quả.
8. Phần không xác minh.

Các thư mục liên quan:

- [Lý thuyết](Research/)
- [Lab](Lab/README.md)
- [Bằng chứng](Evidence/README.md)
- [Báo cáo](Report/README.md)
