# Báo cáo đồ án: AI-WAF

## Cấu trúc báo cáo

### Chương 1. Tổng quan

#### 1.1. Giới thiệu

- Bối cảnh an ninh ứng dụng web.
- Vai trò của Web Application Firewall (WAF).
- Bài toán phát hiện và phân loại các yêu cầu HTTP độc hại bằng AI.
- Mục tiêu, phạm vi và đối tượng nghiên cứu của đồ án.
- Đóng góp dự kiến của nhóm.

#### 1.2. Phạm vi nghiên cứu

- Phân tích payload trong yêu cầu HTTP.
- Phát hiện các dạng tấn công như SQL Injection, Cross-Site Scripting, command injection và các nội dung bất thường.
- Xây dựng hệ thống backend, frontend và chính sách đưa ra quyết định.
- Đánh giá mô hình trên dataset thực nghiệm; chưa đặt ra yêu cầu triển khai production.

### Chương 2. Cơ sở lý thuyết

#### 2.1. Giới thiệu

- Tổng quan về kiến trúc ứng dụng web và giao thức HTTP.
- Khái niệm WAF, nguyên tắc hoạt động và vị trí triển khai.
- Phân biệt WAF dựa trên signature và WAF dựa trên machine learning.
- Quy trình xử lý payload, đặc trưng đầu vào và nhãn phân loại.
- Nhóm nêu ý tưởng xây dựng AI-WAF dựa trên nhu cầu và yêu cầu đề xuất của nhóm; đây không phải yêu cầu bắt buộc từ giảng viên.

#### 2.2. Công trình liên quan

- Tổng quan các nghiên cứu về phát hiện tấn công web bằng machine learning và deep learning.
- Phân tích các dataset công khai và phương pháp tiền xử lý dữ liệu HTTP.
- So sánh các mô hình baseline và mô hình đề xuất.
- Tổng hợp các đặc trưng thường dùng:
  - URL và query parameters.
  - HTTP method, headers và request body.
  - N-gram, TF-IDF, embedding hoặc vector biểu diễn payload.
- Rút ra ưu điểm, hạn chế và đề xuất cải tiến phù hợp cho AI-WAF.

#### 2.3. Mô hình đề xuất

- Kiến trúc tổng thể của AI-WAF.
- Pipeline tiền xử lý dữ liệu và trích xuất đặc trưng.
- Mô hình baseline và mô hình chính được đề xuất.
- Quy trình huấn luyện, xác thực và dự đoán.
- Chính sách quyết định:
  - Cho phép (allow).
  - Cảnh báo hoặc yêu cầu xác thực thêm (challenge).
  - Chặn yêu cầu (block).
- Kiến trúc backend/frontend.
- Cách ghi log, lưu kết quả và giải thích kết quả dự đoán.

### Chương 3. Thực nghiệm

#### 3.1. Dataset

- Mô tả nguồn dữ liệu và phương pháp thu thập dữ liệu.
- Nguồn dataset CIS.
- Dữ liệu HTTP:
  - Request line.
  - HTTP headers.
  - Query parameters.
  - Request body.
  - Payload độc hại và payload bình thường.
- Phân chia tập train, validation và test theo nguyên tắc không rò rỉ dữ liệu.
- Tiền xử lý dữ liệu:
  - Chuẩn hóa URL và payload.
  - Giải mã an toàn các dạng encode.
  - Loại bỏ dữ liệu trùng lặp và nhiễu.
  - Mã hóa đặc trưng.
- Phân tích phân bố nhãn và sự cân bằng giữa lớp độc hại, bình thường.
- Cách xác định ground truth và xử lý dữ liệu thiếu hoặc dữ liệu không nhất quán.

#### 3.2. Mô hình và phương pháp huấn luyện

- Mô hình baseline: rule-based hoặc các thuật toán machine learning cơ bản.
- Mô hình đề xuất: mô hình machine learning/deep learning được nhóm lựa chọn.
- Thiết lập tham số huấn luyện và chiến lược kiểm định chéo.
- Tiêu chí đánh giá:
  - Accuracy.
  - Precision.
  - Recall.
  - F1-score.
  - False positive rate.
  - False negative rate.
- Chỉ ghi số metric sau khi đã huấn luyện và đánh giá thực sự.

#### 3.3. Code

- Cấu trúc mã nguồn.
- Mô tả các module:
  - Thu thập và tiền xử lý dữ liệu.
  - Huấn luyện mô hình.
  - API inference.
  - WAF engine và decision policy.
  - Giao diện quản lý/log.
- Quy trình chạy thử nghiệm.
- Kết quả dự đoán và ví dụ minh họa.

#### 3.4. Kết quả thực nghiệm

- Bảng kết quả các baseline và mô hình đề xuất.
- Ma trận nhầm lẫn (confusion matrix).
- Phân tích false positive và false negative.
- Phân tích thời gian xử lý và khả năng đáp ứng.
- So sánh các mô hình trên cùng tập dữ liệu và cùng tiêu chí đánh giá.
- Kết luận rút ra từ kết quả thí nghiệm.

### Chương 4. Kết luận

#### 4.1. Kết luận

- Tóm tắt mục tiêu đã đạt được.
- Tổng hợp kiến trúc và mô hình AI-WAF đã triển khai.
- Đánh giá ưu điểm của giải pháp.
- Trả lời các câu hỏi nghiên cứu dựa trên kết quả thực nghiệm.

#### 4.2. Hạn chế

- Hạn chế về dataset, nhãn dữ liệu và khả năng bao quát payload mới.
- Nguy cơ false positive ảnh hưởng đến người dùng hợp pháp.
- Nguy cơ false negative cho phép lưu lượng độc hại đi qua.
- Hạn chế tính diễn giải của mô hình.
- Rủi ro data drift, evasion, replay và các hình thức tấn công đối kháng.
- Hạn chế về tài nguyên tính toán và khả năng triển khai production.

#### 4.3. Hướng phát triển

- Mở rộng dataset và dữ liệu thu thập thực tế.
- Cập nhật mô hình thường xuyên và phát hiện data drift.
- Kết hợp AI-WAF với rule-based WAF và threat intelligence.
- Cải thiện độ giải thích và dashboard giám sát.
- Thử nghiệm tối ưu độ trễ, throughput và khả năng mở rộng.
- Hoàn thiện cơ chế bảo mật, kiểm soát truy cập và audit log.
