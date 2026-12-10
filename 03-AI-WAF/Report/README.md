# Báo cáo đồ án

# Tường lửa ứng dụng web dựa trên học máy và học sâu để phân loại payload HTTP

> Tên đề tài: **Machine Learning and Deep Learning-Based Web Application Firewall for HTTP Payload Classification**.
>
> Tài liệu này phân biệt rõ **nội dung đã có bằng chứng trong repository** và **kế hoạch thực nghiệm**. Không coi số liệu là thực tế khi chưa có dataset, mô hình, log, artifact hoặc kết quả chạy được.

# Chương 1 – Tổng quan

## 1.1. Đặt vấn đề

Các ứng dụng web tiếp nhận dữ liệu qua method, request target, header và body. Tường lửa ứng dụng web (WAF) là lớp kiểm soát lưu lượng ở tầng ứng dụng, có thể kết hợp quy tắc chữ ký, phân tích request và chính sách quyết định để hỗ trợ phát hiện yêu cầu bất thường.

Đồ án nghiên cứu khả năng dùng học máy và học sâu để phân loại HTTP payload thành các nhãn đã được dataset hoặc môi trường lab xác định. Kết quả phân loại được xem như tín hiệu hỗ trợ; quyết định Allow, Block hoặc Log phải được thực hiện bởi một decision policy riêng.

## 1.2. Mục tiêu đồ án

1. Trình bày cơ sở về WAF, HTTP payload và bài toán phân loại có giám sát.
2. Khảo sát các công trình liên quan từ 2020 trở lại gần đây.
3. Xác định dataset, nhãn, modality, license và quy trình chia train/validation/test.
4. Xây dựng baseline có thể tái lập trước khi thử mô hình phức tạp.
5. Xây dựng pipeline preprocessing thống nhất giữa huấn luyện và inference.
6. So sánh các mô hình theo cùng điều kiện dữ liệu, split và metric.
7. Xây dựng nguyên mẫu lab và phân tích false positive, false negative, latency và rủi ro vận hành.

## 1.3. Phạm vi nghiên cứu

Phạm vi đề tài bao gồm:

- phân tích path, query, header allowlist và body theo content type được hỗ trợ;
- baseline TF-IDF character n-grams kết hợp Logistic Regression hoặc Linear SVM;
- mô hình học sâu như Text CNN, LSTM/BiLSTM hoặc Transformer nếu có dữ liệu và tài nguyên phù hợp;
- API phân tích trong môi trường lab;
- log metadata tối thiểu với request ID, quyết định, confidence, model/rule version và payload hash;
- dữ liệu và kết quả chỉ được dùng trong phạm vi được phép.

Phạm vi không bao gồm triển khai chặn traffic production, khai thác target ngoài lab hoặc thay thế secure coding, authentication và authorization.

## 1.4. Câu hỏi nghiên cứu

1. Đặc trưng nào của HTTP request/payload phù hợp cho bài toán phân loại mà không sử dụng dữ liệu nhạy cảm?
2. Baseline TF-IDF ở mức ký tự hoạt động ra sao trên dataset đã xác minh?
3. Mô hình học sâu có cải thiện so với baseline khi dùng cùng dữ liệu và quy trình đánh giá hay không?
4. Rule và mô hình phối hợp thế nào để cân bằng false positive và false negative?
5. Quy trình chia tập, tiền xử lý và ngăn leakage ảnh hưởng ra sao đến độ tin cậy của kết quả?
6. Nguyên mẫu đáp ứng yêu cầu về độ trễ, tài nguyên và khả năng tái lập trong lab như thế nào?

## 1.5. Phương pháp nghiên cứu

Quy trình thực hiện:

1. xác minh bài toán, đơn vị dữ liệu, nhãn và modality;
2. khảo sát và xác minh nguồn dataset;
3. chạy exploratory data analysis và kiểm tra duplicate/leakage;
4. chia train/validation/test trước mọi bước fit dữ liệu;
5. huấn luyện baseline trên train;
6. chọn mô hình và ngưỡng bằng validation;
7. chạy đánh giá test một lần sau khi cấu hình đã cố định;
8. triển khai hoặc mô phỏng tích hợp trong lab;
9. kiểm thử chức năng, bảo mật, hồi quy và hiệu năng;
10. lưu manifest, cấu hình, log, mã nguồn và artifact để tái lập.

## 1.6. Bố cục báo cáo

- **Chương 1 – Tổng quan:** bối cảnh, mục tiêu, phạm vi, câu hỏi và phương pháp.
- **Chương 2 – Cơ sở lý thuyết và phương pháp:** ML/DL, công trình liên quan và kiến trúc mô hình.
- **Chương 3 – Thực nghiệm:** dataset, code, kết quả và phân tích.
- **Chương 4 – Kết luận:** kết quả, hạn chế và hướng phát triển.

# Chương 2 – Cơ sở lý thuyết và phương pháp

## 2.1. Machine Learning và Deep Learning

### 2.1.1. Học máy cho dữ liệu chuỗi HTTP

Character n-gram kết hợp TF-IDF phù hợp với payload ngắn vì có thể biểu diễn tổ hợp ký tự mà không phụ thuộc hoàn toàn vào tokenization theo từ. Logistic Regression hoặc Linear SVM là baseline dễ tái lập, huấn luyện nhanh và có thể so sánh rõ ràng.

Cấu hình cụ thể chỉ được xác nhận sau khi triển khai. Các tham số cần ghi gồm n-gram range, giới hạn đặc trưng, chuẩn hóa, class weight và seed.

### 2.1.2. Học sâu

Text CNN có thể học mẫu cục bộ trong chuỗi. BiLSTM hoặc mạng hồi tiếp có thể xử lý quan hệ theo trình tự. Transformer có thể học quan hệ ngữ cảnh xa hơn nhưng đòi hỏi dữ liệu, tài nguyên và quy trình huấn luyện phức tạp hơn.

Các mô hình học sâu chỉ được thử nếu baseline đã hoạt động và có đủ dữ liệu/động cơ so sánh. Không kết luận mô hình phức tạp tốt hơn nếu không cùng split, preprocessing, seed và metric.

### 2.1.3. Mô hình đặc trưng dạng bảng

XGBoost phù hợp khi đầu vào là vector đặc trưng tabular hoặc flow features. Không coi model này tương thích trực tiếp với chuỗi HTTP thô nếu chưa xây dựng pipeline trích xuất đặc trưng rõ ràng.

### 2.1.4. Quy tắc và mô hình

WAF dựa trên quy tắc có thể xử lý điều kiện cấu trúc rõ ràng và guardrail. Mô hình phân loại cung cấp một tín hiệu xác suất hoặc nhãn bổ sung. Hai thành phần cần tách biệt để rule/model có thể được quản lý và kiểm thử độc lập.

## 2.2. Công trình liên quan

### 2.2.1. WAF và phát hiện tấn công HTTP

Hướng rule-based sử dụng signature và chính sách để phát hiện request đáng ngờ. Ưu điểm là quyết định có thể truy vết đến rule cụ thể; hạn chế là khó bao phủ biến thể mới và phụ thuộc chất lượng cấu hình.

Hướng machine learning có thể học mẫu tấn công từ dữ liệu, nhưng yêu cầu dataset được gán nhãn đáng tin cậy, split chống leakage và đánh giá theo false positive/false negative.

### 2.2.2. Mô hình ensemble và flow features

Các nghiên cứu dùng ensemble hoặc XGBoost thường phù hợp với dữ liệu flow/tabular. Khi trích dẫn nghiên cứu này, báo cáo phải phân biệt rõ flow-level dataset và HTTP payload-level dataset để tránh so sánh sai modality.

### 2.2.3. Mô hình chuỗi cho HTTP request/payload

CNN, LSTM/BiLSTM và kiến trúc kết hợp attention có thể học biểu diễn chuỗi ở mức ký tự hoặc token. Các công trình này cần được so sánh theo nguồn dữ liệu, đơn vị dữ liệu, preprocessing, split, nhãn và metric.

### 2.2.4. Khoảng trống nghiên cứu

Khoảng trống cần tiếp tục khảo sát gồm:

- dữ liệu đa nguồn được gán nhãn và chuẩn hóa như thế nào;
- cách ngăn duplicate, gần trùng hoặc family campaign lộ vào test;
- mức độ hiệu quả của baseline so với mô hình phức tạp;
- khả năng diễn giải và calibration;
- độ trễ, tài nguyên và an toàn khi tích hợp;
- khả năng kết hợp rule và mô hình thay vì thay thế hoàn toàn rule-based security.

Các công trình tham khảo cần được mở và xác minh nguồn gốc trước khi đưa vào danh mục tài liệu tham khảo.

## 2.3. Mô hình đề xuất

### 2.3.1. Pipeline

```text
HTTP request / record của dataset
        |
        v
Kiểm tra schema, modality và giới hạn đầu vào
        |
        v
Preprocessing có phiên bản
        |
        v
Char n-grams / flow features / sequence encoding
        |
        v
Baseline, XGBoost hoặc Deep Learning đã triển khai
        |
        v
Nhãn + score nếu mô hình hỗ trợ
        |
        v
Decision policy: Allow / Block / Log
```

### 2.3.2. Quy trình xử lý

1. Xác thực method, request target, header allowlist, content type và kích thước body.
2. Trích xuất trường được phép theo schema.
3. Chuẩn hóa encoding theo quy tắc đã ghi và kiểm thử.
4. Trích xuất đặc trưng bằng vectorizer/pipeline đã fit trên train.
5. Tạo nhãn và score.
6. Áp dụng quy tắc guardrail và decision policy.
7. Ghi log metadata tối thiểu.

### 2.3.3. Chính sách quyết định

- **Allow:** request vượt schema/rule và không kích hoạt điều kiện block đã xác nhận.
- **Block:** chỉ dùng khi rule chắc chắn hoặc ngưỡng mô hình đã được xác nhận trên validation.
- **Log:** dùng khi không đủ confidence, đầu vào ngoài phạm vi hỗ trợ hoặc cần human review.

Ngưỡng hiện là **TBD**. Không coi confidence thô là xác suất đã calibration. Khi chưa xác định fallback an toàn, demo phải ở chế độ shadow/observe hoặc từ chối payload không hỗ trợ, không mặc định allow.

# Chương 3 – Thực nghiệm

## 3.1. Dataset

### 3.1.1. Yêu cầu metadata

Mỗi dataset sử dụng cần ghi:

| Trường | Nội dung cần xác minh |
|---|---|
| Tên và phiên bản | TBD |
| URL và ngày truy cập | TBD |
| License/điều khoản | TBD |
| Hash SHA-256 | TBD |
| Modality | Payload / HTTP request / flow; TBD |
| Schema và encoding | TBD |
| Định nghĩa nhãn | TBD |
| Số record từng lớp | TBD |
| Quy tắc chia tập | TBD |
| Seed và số lần chạy | TBD |

### 3.1.2. Candidate dataset

Các ứng viên cần được xác minh trước khi dùng gồm CSIC 2010 HTTP Dataset, ECML/PKDD 2007, HTTPParams, CIC-IDS2017/CSE-CIC-IDS2018 và các bộ payload công khai có license phù hợp.

CIC-IDS2017/CSE-CIC-IDS2018 chủ yếu là dữ liệu network flow; không mô tả là HTTP payload dataset nếu không có payload thô tương ứng và quy trình trích xuất được xác minh.

### 3.1.3. Split và chống leakage

- chia train/validation/test trước preprocessing fit;
- fit vectorizer, scaler và feature selection chỉ trên train;
- tuning chỉ dùng validation;
- test chỉ chạy một lần sau khi cấu hình đã cố định;
- kiểm tra duplicate, near-duplicate, campaign/source family và shared request;
- lưu ID/hash thuộc mỗi split để tái lập.

### 3.1.4. Tiền xử lý

Cần ghi rõ:

- trường đầu vào;
- cách xử lý missing/malformed;
- quy tắc URL/percent encoding;
- cách loại hoặc hash dữ liệu nhạy cảm;
- giới hạn độ dài;
- script và phiên bản preprocessing;
- số record trước/sau mỗi bước lọc.

## 3.2. Code và kết quả

### 3.2.1. Trạng thái code hiện tại

Repository hiện đã tạo các thư mục và README cho backend, dataset, model, frontend, tests, evidence, report và research. Đây là trạng thái **scaffold/tài liệu**, chưa phải bằng chứng đã huấn luyện mô hình hoặc đã chạy benchmark.

Các trạng thái chưa xác minh gồm:

- dataset đã tải và xác minh license;
- mô hình đã huấn luyện;
- artifact đã lưu;
- metric đã tạo;
- confusion matrix và test report đã chạy;
- API đã triển khai và benchmark latency.

### 3.2.2. Cấu trúc implementation đề xuất

```text
03-AI-WAF/
├── Dataset/
├── Research/
├── Model/
├── Backend/
├── Frontend/
├── Tests/
├── Evidence/
└── Report/
```

Khi implementation bắt đầu, các module tối thiểu cần có:

- đọc và xác thực dataset;
- preprocessing có phiên bản;
- script split và huấn luyện;
- inference/model manifest;
- FastAPI endpoint;
- decision policy;
- structured logging;
- unit, integration, regression và performance tests.

### 3.2.3. Bảng kết quả

| Mô hình/cấu hình | ACC | Precision | Recall | F1-score | PR-AUC | FPR | Latency p50/p95 | Artifact |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Baseline TF-IDF + Logistic/SVM | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | TBD |
| XGBoost/tabular nếu có | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | TBD |
| Mô hình học sâu nếu có | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | [CHƯA CÓ SỐ LIỆU] | TBD |

Chỉ điền bảng bằng số liệu truy được về log/artifact. Không so sánh trực tiếp các kết quả trên dataset, modality hoặc split khác nhau.

### 3.2.4. Phân tích lỗi

Khi có kết quả, báo cáo tối thiểu phải nêu:

- confusion matrix;
- precision, recall và F1 theo từng lớp;
- macro-F1 và weighted-F1 nếu phù hợp;
- false positive và false negative theo ngữ cảnh;
- ví dụ đã khử dữ liệu nhạy cảm;
- khả năng duplicate, artifact, lệch miền hoặc mất cân bằng;
- latency, throughput và tài nguyên;
- giới hạn kết luận.

# Chương 4 – Kết luận

## 4.1. Kết quả đạt được

Kết quả thực tế chỉ được ghi sau khi repository có đủ mã nguồn, dataset metadata, log huấn luyện, test report và artifact có thể truy vết. Hiện tại repository mới có tài liệu, scaffold thư mục và hướng dẫn thực nghiệm; chưa xác nhận có dataset, model hoặc kết quả benchmark.

## 4.2. Hạn chế

- chưa xác minh dataset cuối cùng và license;
- chưa có split và preprocessing được chạy;
- chưa huấn luyện baseline;
- chưa có metric test độc lập;
- chưa triển khai API hoặc demo trong lab;
- chưa đo latency và tài nguyên;
- chưa có bằng chứng về khả năng chống dataset shift hoặc payload biến thể.

## 4.3. Hướng phát triển

1. Chọn và xác minh một dataset HTTP/payload phù hợp.
2. Xây dựng manifest dataset, script EDA và quy tắc chống leakage.
3. Chạy baseline TF-IDF n-gram + Logistic Regression/Linear SVM.
4. Tinh chỉnh và đánh giá trên validation, sau đó chạy test độc lập.
5. Chỉ thử mô hình học sâu khi baseline và dữ liệu đáp ứng tiêu chí so sánh.
6. Cài API lab, decision policy và structured log.
7. Chạy unit/integration/regression/performance test.
8. Lưu bằng chứng có thể tái lập và cập nhật kết luận dựa trên số liệu thực.

# Tài liệu tham khảo ứng viên

Các mục sau chỉ là đầu mối cần xác minh. Chỉ đưa vào danh mục cuối khi đã mở nguồn gốc, xác nhận metadata và sử dụng trong báo cáo.

- OWASP Foundation, *Web Application Firewall*. https://owasp.org/www-community/Web_Application_Firewall
- OWASP Foundation, *OWASP Top 10*. https://owasp.org/Top10/
- OWASP Foundation, *Web Security Testing Guide*. https://owasp.org/www-project-web-security-testing-guide/
- R. Fielding, M. Nottingham, J. Reschke, *HTTP Semantics*, RFC 9110. https://www.rfc-editor.org/rfc/rfc9110
- scikit-learn Developers, *Model evaluation: quantifying the quality of predictions*. https://scikit-learn.org/stable/modules/model_evaluation.html
- Durmuşkaya & Bayraklı (2025), *Web application firewall based on machine learning models*, PeerJ Computer Science 11:e2975. https://peerj.com/articles/cs-2975
- *Enhancing web traffic attacks identification through ensemble methods and feature selection* (2024), arXiv:2412.16791. https://arxiv.org/abs/2412.16791
- *Malicious Requests Detection with Improved BiLSTM Neural Networks* (2020), arXiv:2010.13285. https://arxiv.org/abs/2010.13285
- *Securing web applications against XSS and SQLi attacks using a novel deep learning approach* (2024), Scientific Reports 14:1803. https://doi.org/10.1038/s41598-023-48845-4
- CIC-IDS2017 — trang dataset chính thức. https://www.unb.ca/cic/datasets/ids-2017.html
- CSIC 2010 HTTP Dataset — xác minh nguồn, license và phiên bản trước khi dùng.
