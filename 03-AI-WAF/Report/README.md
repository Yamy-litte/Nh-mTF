# Báo cáo đồ án: AI-WAF

## Chương 1. Tổng quan

### 1.1. Đặt vấn đề

Trong môi trường Internet, các ứng dụng web phải chịu nhiều loại tấn công thông qua giao thức HTTP. Các hình thức khai thác phổ biến bao gồm SQL Injection (SQLi), Cross-Site Scripting (XSS), command injection, path traversal, insecure deserialization và tấn công dựa trên dữ liệu đầu vào độc hại. Do các yêu cầu HTTP có cấu trúc đa dạng và payload có thể được mã hóa, thay đổi cú pháp hoặc ẩn trong nhiều trường khác nhau, việc chỉ dựa trên các quy tắc cố định có thể gặp khó khăn trong việc phát hiện những mẫu tấn công mới.

Web Application Firewall (WAF) là một lớp bảo vệ ứng dụng web, có khả năng kiểm tra traffic HTTP và đưa ra hành động cho phép, chặn hoặc ghi log. WAF truyền thống chủ yếu sử dụng signature và tập quy tắc; phương pháp này dễ diễn giải nhưng có thể tạo false positive với dữ liệu hợp lệ và false negative với biến thể tấn công chưa có trong quy tắc.

Dự án **AI-WAF** nghiên cứu và đề xuất một kiến trúc kết hợp machine learning/deep learning với guardrails dựa trên quy tắc nhằm hỗ trợ phân loại payload HTTP. Hệ thống không xem đầu ra của mô hình là quyết định duy nhất mà kết hợp mô hình, luật và policy để đưa ra ba kết quả: `Allow`, `Block` hoặc `Log`. Kết quả `Log` được sử dụng cho các trường hợp chưa đủ tự tin hoặc cần kiểm tra thủ công, qua đó hạn chế rủi ro chặn nhầm lưu lượng hợp lệ.

Công nghệ, mô hình và implementation trong báo cáo được trình bày theo vai trò là phương án đề xuất của Nhóm TF. Chúng chưa được coi là yêu cầu bắt buộc do giảng viên đặt ra. Các giá trị metric chỉ được ghi sau khi nhóm thực sự huấn luyện và đánh giá mô hình; repo hiện tại chưa công bố metric hay mô hình đã huấn luyện.

### 1.2. Mục tiêu đồ án

Mục tiêu của đồ án là xây dựng một hệ thống AI-WAF trong môi trường lab với các nội dung sau:

1. Nghiên cứu cơ sở lý thuyết WAF và phương pháp phân tích payload HTTP.
2. Khảo sát dataset công khai phù hợp cho bài toán phân loại lưu lượng HTTP.
3. Xây dựng baseline machine learning có quy trình huấn luyện, đánh giá và tái lập rõ ràng.
4. Nghiên cứu khả năng ứng dụng mô hình deep learning sau khi baseline đã được kiểm chứng.
5. Đề xuất pipeline tiền xử lý payload, trích xuất đặc trưng và chuẩn hóa dữ liệu đầu vào.
6. Xây dựng backend API nhận yêu cầu phân tích và trả về quyết định Allow/Block/Log.
7. Thiết kế policy tách biệt với model để kiểm soát false positive và false negative.
8. Kiểm thử tính năng, bảo mật, hiệu năng cơ bản và khả năng tái lập của hệ thống.
9. Ghi nhận hạn chế, rủi ro và hướng phát triển của giải pháp.

Trong giai đoạn tài liệu hóa, mục tiêu không phải là khẳng định mô hình đạt độ chính xác cao hay triển khai production. Mục tiêu trọng tâm là chứng minh quy trình nghiên cứu, xây dựng, đánh giá và quản lý rủi ro một cách có căn cứ.

### 1.3. Phạm vi và đối tượng nghiên cứu

Phạm vi nghiên cứu của đồ án bao gồm:

- Phân tích các thành phần HTTP liên quan đến bài toán: request line, HTTP method, URL, path, query parameters, headers và request body.
- Chuẩn hóa và tiền xử lý payload để giảm ambiguities do encoding và định dạng dữ liệu.
- Phân loại payload thành các nhãn do nhóm thống nhất sau khi lựa chọn dataset, ví dụ: bình thường, nghi ngờ hoặc độc hại.
- Xây dựng baseline ML bằng TF-IDF kết hợp Logistic Regression hoặc Linear SVM.
- Nghiên cứu thêm deep learning khi có đủ dữ liệu và căn cứ hiệu quả so với baseline.
- Thiết kế API backend bằng Python/FastAPI như một phương án đề xuất.
- Thiết kế frontend demo tùy chọn để gửi payload test và hiển thị kết quả.
- Đánh giá bằng precision, recall, F1-score, confusion matrix và false positive/false negative trên tập test độc lập.
- Kiểm thử trong lab cô lập, không sử dụng hệ thống hoặc dữ liệu công cộng ngoài phạm vi cho phép.

Đối tượng nghiên cứu không bao gồm:

- Phân tích toàn diện transport-layer security hoặc cấu hình máy chủ mạng.
- Thay thế hoàn toàn các giải pháp WAF thương mại.
- Triển khai production trên Internet nếu chưa đánh giá bảo mật, scalability và legal/privacy requirements.
- Công bố metric hoặc độ chính xác giả lập khi chưa có kết quả huấn luyện thực tế.

### 1.4. Câu hỏi nghiên cứu

Nhóm đặt ra các câu hỏi nghiên cứu sau:

1. Đặc trưng nào trong payload HTTP phù hợp để mô hình phân loại các yêu cầu độc hại?
2. Baseline TF-IDF kết hợp thuật toán tuyến tính có đạt kết quả ổn định và tái lập được hay không?
3. Deep learning có mang lại cải thiện thực tế so với baseline hay chỉ làm tăng độ phức tạp và chi phí?
4. Việc kết hợp rule-based guardrails và mô hình ảnh hưởng thế nào đến false positive và false negative?
5. Chính sách Allow/Block/Log nên được thiết kế ra sao để ưu tiên an toàn mà không chặn quá nhiều lưu lượng hợp lệ?
6. Hệ thống có đáp ứng được yêu cầu latency, throughput và bảo mật cơ bản trong môi trường lab hay không?

Các câu trả lời trong chương thực nghiệm phải dựa trên dữ liệu, số liệu và minh chứng thu thập được. Không sử dụng kết luận chung chung thay cho phân tích kết quả.

### 1.5. Phương pháp nghiên cứu

Đồ án sử dụng quy trình kết hợp nghiên cứu tài liệu, xây dựng mô hình, kiểm thử phần mềm và đánh giá thực nghiệm:

1. Khảo sát tài liệu về WAF, HTTP payload, machine learning và deep learning.
2. Phân tích công trình liên quan và lựa chọn các phương pháp có thể tái lập.
3. Tìm dataset công khai có license phù hợp, ghi rõ nguồn, thời gian tải, hash và schema.
4. Phân tích phân bố nhãn, phát hiện leakage và chia dữ liệu thành train/validation/test độc lập.
5. Xây dựng baseline và thực hiện tiền xử lý theo quy trình cố định.
6. Tuning mô hình trên validation nhưng không sử dụng test lặp lại để chọn mô hình.
7. Đánh giá cuối cùng trên test và lưu confusion matrix cùng các metric thực tế.
8. Tích hợp mô hình vào backend thông qua API, kèm guardrails và decision policy.
9. Kiểm thử chức năng, bảo mật và hiệu năng trong lab.
10. Phân tích trade-off false positive/false negative, hạn chế và hướng phát triển.

Với baseline đề xuất, nhóm có thể dùng TF-IDF character n-grams kết hợp Logistic Regression hoặc Linear SVM. Với deep learning, phương án có thể là Text CNN, BiLSTM hoặc Transformer. Tuy nhiên, lựa chọn mô hình chính thức chỉ được xác nhận sau khi baseline chạy và phân tích lợi ích - chi phí.

### 1.6. Đóng góp của đồ án

Dự kiến đồ án mang lại các đóng góp sau:

- Tổng hợp và trình bày nền tảng lý thuyết về WAF và phân tích payload HTTP.
- Đề xuất quy trình tiền xử lý dữ liệu HTTP nhằm giảm ambiguity và tránh rò rỉ dữ liệu.
- Xây dựng quy trình baseline ML/DL có thể tái lập.
- Thiết kế kiến trúc AI-WAF tách mô hình dự đoán khỏi policy ra quyết định.
- Đề xuất cơ chế Allow/Block/Log thay vì chỉ trả nhãn nhị phân.
- Xây dựng bộ kiểm thử cho parser, guardrails, API, regression và adversarial payload.
- Ghi nhận và phân tích false positive/false negative theo bối cảnh bảo mật ứng dụng.
- Cung cấp tài liệu bằng chứng, manifest model/dataset và hướng dẫn tái lập.

Các đóng góp sẽ được xác nhận đầy đủ thông qua code, kết quả thực nghiệm và minh chứng trong thư mục Evidence của repository. Nếu một nội dung chưa được triển khai, báo cáo cần ghi rõ trạng thái `Chưa thực nghiệm` thay vì trình bày như đã hoàn thành.

### 1.7. Cấu trúc báo cáo

Báo cáo được tổ chức theo bốn chương:

- **Chương 1 – Tổng quan:** trình bày bối cảnh, mục tiêu, phạm vi, câu hỏi nghiên cứu, phương pháp và đóng góp.
- **Chương 2 – Cơ sở lý thuyết và công trình liên quan:** trình bày kiến thức nền tảng về WAF, HTTP payload, dataset, baseline, mô hình ML/DL và kiến trúc đề xuất.
- **Chương 3 – Thực nghiệm:** mô tả dataset, preprocessing, huấn luyện, code triển khai, kết quả đánh giá, false positive/false negative và bảo mật.
- **Chương 4 – Kết luận:** tổng hợp kết quả, nêu hạn chế, rủi ro và hướng phát triển.

### 1.8. Tình trạng hiện tại của repository

Tại thời điểm bắt đầu viết báo cáo, repository đã có cấu trúc thư mục cho backend, dataset, evidence, frontend, model, report, research và tests. Tuy nhiên:

- Dataset thực tế và manifest nguồn chưa được cung cấp đầy đủ.
- Model chưa được huấn luyện và chưa lưu artifact.
- Backend, frontend và test automation chưa có implementation chi tiết.
- Chưa có bảng metric, confusion matrix hoặc benchmark latency chính thức.
- Các công nghệ FastAPI, scikit-learn, React và deep learning là đề xuất của nhóm, chưa phải là kết luận về công nghệ cuối cùng.

Do đó, Chương 1 có thể ghi tài liệu về mục tiêu và phương pháp. Kết quả cụ thể cần được bổ sung sau khi code, dataset và thí nghiệm thực tế hoàn tất.

## Chương 2. Cơ sở lý thuyết

### 2.1. Giới thiệu

Nội dung chuẩn bị: kiến trúc ứng dụng web, giao thức HTTP, khái niệm WAF, signature-based WAF, ML/DL-based WAF, quy trình xử lý payload và ý nghĩa các quyết định Allow/Block/Log.

### 2.2. Công trình liên quan

Nội dung chuẩn bị: khảo sát nghiên cứu phát hiện tấn công web bằng machine learning/deep learning, so sánh dataset, đặc trưng và kết quả công trình đã công bố.

### 2.3. Mô hình đề xuất

Nội dung chuẩn bị: pipeline preprocessing, baseline, mô hình chính, backend/frontend, decision policy, logging và model registry.

## Chương 3. Thực nghiệm

### 3.1. Dataset

Nội dung chuẩn bị: metadata nguồn, license, schema, số record, phân bố nhãn, split train/validation/test, preprocessing và kiểm soát leakage.

### 3.2. Mô hình và phương pháp huấn luyện

Nội dung chuẩn bị: baseline, mô hình đề xuất, hyperparameters, validation, test, metric và reproducibility.

### 3.3. Code

Nội dung chuẩn bị: cấu trúc source, module backend, dữ liệu, inference, API, frontend, logging và test.

### 3.4. Kết quả thực nghiệm

Nội dung chuẩn bị: chỉ bổ sung sau khi thí nghiệm; bảng metric, confusion matrix, false positive/false negative, latency và phân tích trade-off.

## Chương 4. Kết luận

### 4.1. Kết luận

Nội dung chuẩn bị: tổng hợp mục tiêu đã đạt, kiến trúc đã triển khai và kết quả thực nghiệm.

### 4.2. Hạn chế

Nội dung chuẩn bị: dataset, khả năng tổng quát hóa, false positive/false negative, độ diễn giải, adversarial attack và chi phí vận hành.

### 4.3. Hướng phát triển

Nội dung chuẩn bị: mở rộng dữ liệu, drift detection, rule-AI hybrid, threat intelligence, dashboard, tối ưu latency và bảo mật vận hành.
