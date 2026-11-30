# Báo cáo đồ án: Tường lửa ứng dụng web dựa trên học máy và học sâu để phân loại payload HTTP

> **Tên đề tài sử dụng trong báo cáo:** *Tường lửa ứng dụng web dựa trên học máy và học sâu để phân loại payload HTTP* (*Machine Learning and Deep Learning-Based Web Application Firewall for HTTP Payload Classification*).
>
> Báo cáo phân biệt rõ nội dung đã có căn cứ trong repository với nội dung mới là đề xuất hoặc kế hoạch thực hiện. Hiện tại repository chưa có dataset thực tế, mô hình đã huấn luyện hay kết quả đánh giá; vì vậy không đưa số liệu minh họa như kết quả thật.

# Chương 1. Tổng quan

## 1.1. Đặt vấn đề

Ứng dụng web tiếp nhận dữ liệu từ nhiều nguồn thông qua giao thức HTTP (Hypertext Transfer Protocol), chẳng hạn đường dẫn, tham số truy vấn, tiêu đề và nội dung phần thân của yêu cầu. Dữ liệu đầu vào có thể chứa nội dung hợp lệ, dữ liệu sai định dạng hoặc nội dung được tạo ra nhằm khai thác điểm yếu của ứng dụng. Một số nhóm rủi ro thường được nhắc đến trong an toàn ứng dụng web gồm SQL Injection, Cross-Site Scripting, path traversal và command injection. Việc phát hiện phụ thuộc vào ngữ cảnh xử lý của ứng dụng; một chuỗi ký tự đơn lẻ không đủ để kết luận một yêu cầu chắc chắn là độc hại.

Tường lửa ứng dụng web (Web Application Firewall, WAF) là lớp kiểm soát lưu lượng ở cấp ứng dụng, có thể kiểm tra yêu cầu web và áp dụng chính sách cho phép, chặn hoặc ghi nhận. Những phương pháp dựa trên chữ ký và quy tắc có ưu điểm là hành vi tương đối rõ ràng, dễ kiểm tra và có thể chặn các mẫu đã biết. Tuy nhiên, chúng cần được cập nhật, có thể bỏ sót biến thể chưa được mô tả và có thể chặn nhầm yêu cầu hợp lệ nếu quy tắc quá rộng.

Học máy và học sâu có thể được nghiên cứu như những phương pháp hỗ trợ phân loại payload dựa trên dữ liệu. Mô hình có thể nhận ra tương quan trong các đặc trưng đã học, nhưng chất lượng phụ thuộc vào độ đại diện, độ chính xác của nhãn và cách chia tập dữ liệu. Mô hình cũng có thể đưa ra dự đoán sai, bị ảnh hưởng bởi thay đổi dữ liệu hoặc không khái quát tốt sang ứng dụng khác. Vì vậy, đầu ra mô hình không nên được xem là cơ chế bảo vệ duy nhất.

Đề tài này nghiên cứu một nguyên mẫu tường lửa ứng dụng web dựa trên học máy và học sâu để phân loại payload HTTP. Phương án đề xuất kết hợp bộ kiểm tra đầu vào, các quy tắc bảo vệ, mô hình phân loại và một chính sách quyết định. Hệ thống hướng tới ba hành động: cho phép (Allow), chặn (Block) hoặc ghi nhận để xem xét (Log). Các hành động cụ thể và ngưỡng quyết định phải được xác định sau khi thử nghiệm; không suy ra ngưỡng từ những con số chưa được đo.

## 1.2. Mục tiêu đồ án

Mục tiêu tổng quát là nghiên cứu, xây dựng và đánh giá một nguyên mẫu trong môi trường thử nghiệm cô lập, tập trung vào phân loại payload HTTP và cách sử dụng kết quả phân loại trong một quy trình bảo vệ ứng dụng web.

Các mục tiêu cụ thể:

1. Trình bày cơ sở về tường lửa ứng dụng web, giao thức HTTP và phân tích dữ liệu đầu vào.
2. Khảo sát các nghiên cứu và bộ dữ liệu công khai có liên quan; xác minh nguồn, điều khoản sử dụng và nhãn trước khi dùng.
3. Xây dựng một mô hình học máy cơ sở có thể tái lập, chẳng hạn TF-IDF ở mức ký tự kết hợp Logistic Regression hoặc Linear Support Vector Machine.
4. Chỉ xem xét mô hình học sâu khi đã có baseline, dữ liệu và lý do thực nghiệm rõ ràng để so sánh.
5. Xác định quy trình tiền xử lý nhất quán giữa huấn luyện và dự đoán.
6. Đề xuất cách tách phần dự đoán của mô hình khỏi chính sách Allow/Block/Log.
7. Đánh giá bằng các chỉ số phù hợp, bao gồm precision, recall, F1-score, false positive, false negative và ma trận nhầm lẫn.
8. Kiểm tra các khía cạnh chức năng, bảo mật dữ liệu, khả năng tái lập và thời gian xử lý trong phạm vi môi trường lab.
9. Phân tích giới hạn của giải pháp và đề xuất hướng phát triển dựa trên kết quả quan sát được.

Các framework, thư viện và mô hình cụ thể nêu trong báo cáo là phương án nghiên cứu của nhóm, không mặc nhiên là yêu cầu của giảng viên. Trạng thái triển khai cần được cập nhật theo bằng chứng thực tế.

## 1.3. Đối tượng và phạm vi nghiên cứu

### 1.3.1. Đối tượng nghiên cứu

Đối tượng nghiên cứu là các phương pháp phân loại dữ liệu HTTP ở mức ứng dụng và cách tích hợp kết quả phân loại vào một nguyên mẫu tường lửa ứng dụng web. Đầu vào có thể gồm phương thức HTTP, đường dẫn, tham số truy vấn, một tập tiêu đề được cho phép và nội dung phần thân thuộc các kiểu dữ liệu được hỗ trợ.

### 1.3.2. Phạm vi thực hiện

Đồ án tập trung vào:

- Khảo sát cấu trúc yêu cầu HTTP và vị trí có thể chứa dữ liệu cần phân loại.
- Khảo sát bộ dữ liệu công khai hoặc dữ liệu lab có nguồn gốc, điều khoản sử dụng và nhãn được mô tả.
- Xây dựng một baseline học máy trước khi cân nhắc mô hình phức tạp hơn.
- Chuẩn hóa dữ liệu theo một quy trình được ghi lại và dùng thống nhất trong huấn luyện, kiểm thử.
- Chia dữ liệu thành tập huấn luyện, xác thực và kiểm thử; hạn chế trùng lặp hoặc rò rỉ giữa các tập.
- Đánh giá chất lư��ng phân loại theo từng lớp và phân tích tác động của false positive, false negative.
- Đề xuất API và chính sách quyết định trong môi trường thử nghiệm cô lập.
- Ghi log ở mức tối thiểu cần thiết, tránh lưu bí mật và nội dung nhạy cảm không cần thiết.

Đồ án không nhằm thay thế hoàn toàn một sản phẩm WAF thương mại, đánh giá toàn diện mọi loại tấn công, hay triển khai chặn lưu lượng production. Việc kiểm thử chỉ được thực hiện trên dữ liệu và hệ thống mà nhóm có quyền sử dụng. Không dùng kết quả trên một dataset để khẳng định mô hình bảo vệ được mọi ứng dụng web.

## 1.4. Câu hỏi nghiên cứu

1. Những thành phần nào của yêu cầu HTTP có thể dùng làm đầu vào cho bài toán phân loại mà vẫn hạn chế dữ liệu nhạy cảm?
2. Baseline dựa trên đặc trưng TF-IDF ở mức ký tự hoạt động như thế nào trên bộ dữ liệu được lựa chọn?
3. Hiệu quả và chi phí của mô hình học sâu có khác biệt đáng kể so với baseline khi được đánh giá trên cùng một quy trình hay không?
4. Kết quả phân loại và quy tắc bảo vệ có thể phối hợp ra sao để h��n chế cả yêu cầu độc hại bị bỏ lọt lẫn yêu cầu hợp lệ bị chặn nhầm?
5. Dữ liệu, cách chia tập và các bước tiền xử lý ảnh hưởng thế nào đến độ tin cậy của kết quả?
6. Nguyên mẫu đáp ứng ra sao về khả năng tái lập, thời gian xử lý và các kiểm tra an toàn trong môi trường lab?

Các câu hỏi trên sẽ được trả lời sau khi thực nghiệm. Nếu thí nghiệm chưa được tiến hành hoặc dữ liệu không đủ để kết luận, báo cáo cần ghi rõ điều đó.

## 1.5. Phương pháp nghiên cứu

Đồ án thực hiện theo các bước:

1. **Nghiên cứu tài liệu:** tìm hiểu tiêu chuẩn HTTP, tài liệu về WAF, hướng dẫn an toàn ứng dụng web và tài liệu chính thức của các thư viện dùng trong thí nghiệm.
2. **Xác định bài toán:** ghi rõ đầu vào, nhãn, đơn vị phân loại (payload hay request), hành động đầu ra và giới hạn của nguyên mẫu.
3. **Khảo sát dữ liệu:** xác minh nguồn, license/điều khoản, định dạng, schema, cách gán nhãn, thời điểm thu thập và khả năng sử dụng cho nghiên cứu.
4. **Kiểm tra dữ liệu:** đo số lượng bản ghi, phân bố nhãn, bản ghi thiếu, trùng lặp và những nhóm mẫu có thể gây leakage.
5. **Thiết kế thực nghiệm:** cố định cách tiền xử lý, seed, cách chia tập, baseline, mô hình so sánh và tiêu chí đánh giá trước khi xem kết quả test.
6. **Huấn luyện:** chỉ fit các bước học từ dữ liệu trên tập train; dùng validation để lựa chọn cấu hình.
7. **Đánh giá:** chạy đánh giá cuối trên test độc lập và lưu các kết quả cần thiết, gồm ma trận nhầm lẫn, metric theo lớp và thông tin phiên bản.
8. **Tích hợp nguyên mẫu:** nếu triển khai, đưa bộ phân tích và mô hình vào API thử nghiệm, giới hạn kích thước đầu vào, kiểm tra schema và tách policy khỏi mô hình.
9. **Kiểm thử và phân tích:** thực hiện kiểm thử chức năng, kiểm tra an toàn trong lab và phân tích false positive/false negative, latency cùng giới hạn.
10. **Tái lập:** ghi phiên bản phần mềm, cấu hình, hash dữ liệu và lệnh chạy để người khác có thể lặp lại thí nghiệm.

## 1.6. Ý nghĩa và đóng góp dự kiến

Đề tài có ý nghĩa học thuật và thực hành ở phạm vi nguyên mẫu: giúp nhóm khảo sát cách áp dụng học máy vào một bài toán an toàn ứng dụng web, đồng thời làm rõ những yếu tố ảnh hưởng đến kết quả như chất lượng nhãn, leakage, mất cân bằng dữ liệu và sai khác giữa huấn luyện với dự đoán.

Các đóng góp dự kiến gồm:

- Tài liệu hóa một quy trình xây dựng baseline và đánh giá có thể tái lập.
- Đề xuất cách xử lý dữ liệu HTTP và quản lý thông tin nhạy cảm trong phạm vi bài toán.
- So sánh baseline với mô hình được lựa chọn trên cùng dữ liệu và cùng split, nếu đủ điều kiện thực hiện.
- Đề xuất kiến trúc trong đó model chỉ cung cấp dự đoán, còn chính sách quyết định chịu trách nhiệm chuyển dự đoán thành hành động.
- Phân tích false positive và false negative theo bối cảnh thay vì chỉ dựa vào accuracy.
- Nêu giới hạn và điều kiện cần có trước khi xem xét áp dụng ngoài môi trường thử nghiệm.

Đây là các đóng góp dự kiến. Chỉ ghi nhận là kết quả đã hoàn thành khi có mã nguồn, log chạy, artifact hoặc bằng chứng phù hợp.

## 1.7. Bố cục báo cáo

- **Chương 1 – Tổng quan:** bối cảnh, vấn đề, mục tiêu, phạm vi, câu hỏi và phương pháp nghiên cứu.
- **Chương 2 – Cơ sở lý thuyết và công trình liên quan:** khái niệm WAF, cấu trúc HTTP, các phương pháp phân loại, công trình liên quan và kiến trúc đề xuất.
- **Chương 3 – Thực nghiệm:** dữ liệu, tiền xử lý, thiết kế thực nghiệm, triển khai, kết quả và phân tích.
- **Chương 4 – Kết luận:** kết quả chính, hạn chế, rủi ro và hướng phát triển.

## 1.8. Trạng thái hiện tại

Theo tài liệu hiện có trong repository, các thư mục dành cho backend, dataset, model, frontend, research, tests, evidence và report đã được tạo. README của các phần dataset, model, backend và frontend cho biết các thành phần tương ứng chưa có dữ liệu thực tế, artifact huấn luyện hoặc implementation hoàn chỉnh. Vì vậy, tại thời điểm soạn bản này:

- Chưa xác nhận dataset nào đã được tải và chấp thuận sử dụng.
- Chưa có mô hình được huấn luyện hoặc lưu artifact.
- Chưa có kết quả metric, ma trận nhầm lẫn hay benchmark hiệu năng.
- Các lựa chọn công nghệ trong tài liệu vẫn là đề xuất.

Trạng thái này phải được cập nhật khi nhóm thực hiện các bước tiếp theo. Không chuyển nội dung kế hoạch thành tuyên bố kết quả.

# Chương 2. Cơ sở lý thuyết và công trình liên quan

## 2.1. Giới thiệu

Chương này trình bày những kiến thức cần thiết để xây dựng và đánh giá nguyên mẫu: vai trò của tường lửa ứng dụng web; cấu trúc của yêu cầu HTTP; đặc điểm của dữ liệu đầu vào; nguyên tắc phân loại bằng học máy và học sâu; các chỉ số đánh giá; và kiến trúc tích hợp dự kiến. Các mô tả về công nghệ ở đây là nền tảng lý thuyết hoặc phương án nghiên cứu, không phải khẳng định rằng hệ thống đã được triển khai.

## 2.1.1. Tường lửa ứng dụng web

Tường lửa ứng dụng web là một lớp kiểm soát lưu lượng ở tầng ứng dụng, tập trung vào yêu cầu và phản hồi web. Tùy vị trí triển khai, nó có thể hoạt động ở reverse proxy, API gateway, dịch vụ biên hoặc bên trong ứng dụng. Tường lửa có thể kiểm tra phương thức, đường dẫn, tiêu đề, tham số và nội dung yêu cầu rồi áp dụng quy tắc đã cấu hình.

Hai nhóm cơ chế thường gặp là:

- **Dựa trên quy tắc/chữ ký:** so khớp mẫu, cấu trúc hoặc điều kiện được định nghĩa trước. Ưu điểm là quyết định có thể giải thích theo rule cụ thể; nhược điểm là cần bảo trì, phụ thuộc chất lượng rule và có thể không bao quát biến thể mới.
- **Dựa trên mô hình dữ liệu:** học mối liên hệ giữa đặc trưng đầu vào và nhãn từ dữ liệu huấn luyện. Ưu điểm tiềm năng là nhận biết tổ hợp đặc trưng; nhược điểm là phụ thuộc dữ liệu, khó giải thích hơn và có thể suy giảm khi dữ liệu thay đổi.

Hai cơ chế không loại trừ nhau. Trong phạm vi đề tài, quy tắc có thể xử lý điều kiện đầu vào rõ ràng và giới hạn an toàn; mô hình cung cấp thêm tín hiệu phân loại. Mọi hành động chặn vẫn cần được quy định, kiểm thử và phê duyệt rõ ràng.

### Vị trí triển khai

| Vị trí | Lợi ích có thể có | Hạn chế cần xem xét |
|---|---|---|
| Reverse proxy | Kiểm tra tập trung trước ứng dụng đích | Có thể trở thành điểm lỗi; cần xử lý TLS, độ trễ và tính sẵn sàng |
| API gateway | Có thể dùng chung với routing và quản lý API | Phụ thuộc nền tảng và cấu hình gateway |
| Thành phần trong ứng dụng | Có thêm ngữ cảnh nghiệp vụ | Tăng yêu cầu bảo trì, kiểm soát phiên bản và cô lập thành phần |

Báo cáo này đề xuất thử nghiệm local/lab trước, không đặt giả định sẽ triển khai ở vị trí production.

## 2.1.2. Cấu trúc yêu cầu HTTP và payload

Theo các tài liệu HTTP, một yêu cầu gồm phương thức, request target, phiên bản giao thức, các trường header và có thể có phần thân. Dữ liệu cần phân tích có thể xuất hiện ở:

- Đường dẫn và các đoạn path.
- Tham số truy vấn.
- Một số header được cho phép đưa vào pipeline.
- Trường form, JSON, XML hoặc multipart trong body nếu bộ phân tích hỗ trợ.

Payload không phải lúc nào cũng là một chuỗi độc lập. Cùng một ý nghĩa dữ liệu có thể được biểu diễn khác nhau do percent encoding, Unicode, kiểu nội dung hoặc cách phân tách trường. Vì vậy cần phân biệt parser (phân tích cấu trúc), normalizer (chuẩn hóa) và vectorizer (biến đổi văn bản thành đặc trưng số). Các bước này phải giống nhau giữa huấn luyện và dự đoán; nếu khác nhau, mô hình có thể nhận đầu vào khác với dữ liệu đã học.

Quá trình chuẩn hóa cần được quy định theo từng trường và có giới hạn rõ ràng. Ví dụ, nhóm cần quyết định cách xử lý URL encoding, chữ hoa/thường, byte điều khiển, dữ liệu lặp và nội dung không hợp lệ. Không nên áp dụng một thao tác biến đổi tùy tiện lên toàn bộ request vì có thể làm thay đổi ý nghĩa hoặc tạo sai khác giữa các thành phần xử lý.

Các header chứa thông tin xác thực, cookie, khóa hoặc dữ liệu cá nhân không nên được dùng làm đặc trưng mặc định. Log nên ưu tiên metadata tối thiểu, chẳng hạn mã yêu cầu, quyết định, phiên bản mô hình/quy tắc và hash payload, thay vì lưu bí mật hoặc nội dung thô nhạy cảm.

## 2.1.3. Phân loại bằng học máy

Phân loại có giám sát sử dụng tập ví dụ đã gán nhãn để học hàm ánh xạ từ đặc trưng đầu vào sang lớp. Trong bài toán này, lớp cuối cùng phải căn cứ vào định nghĩa nhãn của dataset đã xác minh. Có thể bắt đầu với phân loại nhị phân (bình thường/độc hại) nếu dữ liệu thực sự hỗ trợ cách gán nhãn đó. Chỉ dùng phân lớp nhiều loại tấn công khi nhãn trong dữ liệu đủ nhất quán và có ý nghĩa.

Một baseline khả thi là TF-IDF (Term Frequency–Inverse Document Frequency) trên n-gram ký tự kết hợp Logistic Regression hoặc Linear Support Vector Machine. TF-IDF biểu diễn mức độ quan trọng tương đối của các đoạn ký tự; mô hình tuyến tính học trọng số cho các đặc trưng. Đây là phương án dễ tái lập và tương đối nhẹ, nhưng không hiểu ngữ nghĩa như con người, có thể nhạy với thay đổi biểu diễn và phụ thuộc vào cách chia mẫu.

Tiền xử lý và vectorizer phải được fit chỉ trên tập huấn luyện. Nếu fit trên toàn bộ dữ liệu trước khi chia tập, thông tin từ validation/test có thể lọt vào quá trình học và làm kết quả đánh giá lạc quan hơn thực tế.

## 2.1.4. Học sâu

Các mô hình học sâu có thể xử lý chuỗi đầu vào bằng biểu diễn embedding và các lớp học đặc trưng. Text CNN có thể tổng hợp mẫu cục bộ; mạng hồi tiếp như LSTM/BiLSTM mô hình hóa thứ tự chuỗi; Transformer sử dụng cơ chế attention để biểu diễn ngữ cảnh. Các lựa chọn này có thể cần nhiều dữ liệu, tài nguyên tính toán và công sức điều chỉnh hơn baseline tuyến tính.

Không thể kết luận mô hình học sâu tốt hơn chỉ dựa trên mức độ phức tạp hoặc tên kiến trúc. Cần so sánh trên cùng dữ liệu, cùng quy tắc chia tập, cùng tiêu chí đánh giá và ghi lại thời gian/tài nguyên nếu có. Nếu baseline chưa chạy hoặc dữ liệu chưa đủ, phần học sâu nên được trình bày như hướng thử nghiệm, không phải kết quả đã đạt.

## 2.1.5. Chỉ số đánh giá

Với bài toán nhị phân, có thể dùng các thành phần của ma trận nhầm lẫn:

- **True Positive (TP):** mẫu thuộc lớp cần phát hiện và được dự đoán đúng.
- **False Positive (FP):** mẫu bình thường bị dự đoán nhầm là thuộc lớp cần phát hiện.
- **False Negative (FN):** mẫu thuộc lớp cần phát hiện nhưng bị bỏ sót.
- **True Negative (TN):** mẫu bình thường được dự đoán đúng.

Các chỉ số thường dùng:

- **Precision** = TP / (TP + FP): trong số mẫu được dự đoán dương tính, tỷ lệ dự đoán đúng.
- **Recall** = TP / (TP + FN): trong số mẫu dương tính thực tế, tỷ lệ được phát hiện.
- **F1-score** = 2 × Precision × Recall / (Precision + Recall): trung bình điều hòa precision và recall.
- **False Positive Rate** = FP / (FP + TN): tỷ lệ mẫu bình thường bị gắn nhầm là dương tính.
- **False Negative Rate** = FN / (FN + TP): tỷ lệ mẫu dương tính bị bỏ sót.
- **Accuracy** = (TP + TN) / (TP + FP + FN + TN): tỷ lệ dự đoán đúng trên toàn bộ mẫu.

Với nhiều lớp, cần báo cáo precision, recall và F1 theo từng lớp; macro-F1 và weighted-F1 có thể bổ sung nhưng phải giải thích cách tính. Khi dữ liệu mất cân bằng, accuracy đơn lẻ có thể che giấu việc mô hình hoạt động kém trên lớp ít mẫu. Ngưỡng chặn cũng không nên được chọn bằng cách xem đi xem lại tập test.

Trong ngữ cảnh bảo vệ, false positive có thể làm gián đoạn yêu cầu hợp lệ; false negative có thể để lọt yêu cầu nguy hiểm. Chi phí hai loại lỗi khác nhau theo hệ thống và chính sách, vì vậy lựa chọn ngưỡng phải được đánh giá theo yêu cầu cụ thể. Điểm số của mô hình không mặc nhiên là xác suất đã hiệu chỉnh.

## 2.1.6. Tổng quan công trình và hướng tiếp cận liên quan

Các hướng tiếp cận có liên quan đến đề tài gồm:

1. **WAF dựa trên chữ ký và quy tắc:** sử dụng mẫu tấn công, quy tắc cú pháp và điều kiện cấu hình. Hướng này tạo cơ sở để so sánh với mô hình học từ dữ liệu, nhưng hiệu quả phụ thuộc vào tập rule và cập nhật.
2. **Phân loại văn bản bằng đặc trưng n-gram:** chuyển chuỗi thành các đặc trưng TF-IDF rồi dùng bộ phân loại tuyến tính. Đây là baseline phù hợp để kiểm tra trước vì dễ triển khai và tái lập.
3. **Phân loại chuỗi bằng học sâu:** dùng CNN, mạng hồi tiếp hoặc Transformer để học biểu diễn chuỗi. Hướng này cần được đánh giá thực nghiệm, không mặc định có ưu thế trên dữ liệu nhỏ hoặc khác miền.
4. **Phân tích yêu cầu HTTP bằng dataset có sẵn:** bộ dữ liệu như CSIC 2010 HTTP Dataset thường được nhắc đến trong nghiên cứu HTTP; trước khi sử dụng, nhóm phải xác nhận đúng tên/phiên bản, nguồn tải, license hoặc điều khoản, cấu trúc và cách tạo nhãn. Không đồng nhất “CIS” với “CSIC” nếu chưa kiểm tra nguồn gốc.
5. **Hệ thống kết hợp quy tắc và mô hình:** dùng quy tắc cho kiểm tra cấu trúc/giới hạn và dùng mô hình như một tín hiệu bổ sung. Đây là hướng thiết kế của đề tài, cần được kiểm tra bằng thí nghiệm ablation hoặc các kịch bản so sánh phù hợp trước khi kết luận có lợi.

Các điểm so sánh quan trọng giữa công trình và giải pháp của đề tài là: nguồn dữ liệu, định nghĩa nhãn, kiểu đặc trưng, cách chia train/test, chỉ số báo cáo, nguy cơ leakage và giới hạn tổng quát hóa. Không nên chép lại metric từ công trình khác như kết quả của nhóm. Bản báo cáo hiện chưa xác định một danh sách bài báo thực nghiệm cụ thể đã được nhóm đọc và xác minh; nhóm cần bổ sung trích dẫn học thuật có tác giả, tên công trình, năm, nơi công bố và đường dẫn/DOI trước khi nộp bản cuối.

## 2.2. Công trình liên quan

### 2.2.1. Hướng nghiên cứu WAF và quy tắc

Tài liệu OWASP mô tả WAF như một lớp có thể áp dụng quy tắc để phát hiện và ngăn chặn các yêu cầu đáng ngờ. Các hướng dựa trên quy tắc có tính minh bạch vận hành: người quản trị có thể xem điều kiện nào khớp. Tuy nhiên, một quy tắc không được kiểm thử trên ứng dụng cụ thể có thể chặn nhầm; một tập quy tắc không được cập nhật có thể không bao phủ biến thể mới. Tài liệu OWASP cũng nhấn mạnh WAF không thay thế quy trình phát triển phần mềm an toàn hoặc việc sửa lỗi tại ứng dụng [1][2].

Đối với đề tài, hướng này cung cấp nền tảng cho phần guardrails và là điểm tham chiếu khi thiết kế policy. Nếu thực nghiệm có triển khai rule baseline, cần mô tả chính xác tập quy tắc và dữ liệu dùng để đánh giá; không so sánh một tập rule chưa định nghĩa với mô hình đã được tuning.

### 2.2.2. Hướng phân loại bằng học máy truyền thống

Các phương pháp học máy truyền thống thường yêu cầu biến đổi payload thành vector đặc trưng trước khi huấn luyện. N-gram ký tự có thể biểu diễn các đoạn chuỗi ngắn mà không cần tách từ theo ngôn ngữ tự nhiên. TF-IDF làm giảm ảnh hưởng của đặc trưng xuất hiện phổ biến và tăng trọng số tương đối cho đặc trưng có tính phân biệt. Logistic Regression và Linear SVM là các lựa chọn baseline thường dùng cho dữ liệu vector thưa.

Ưu điểm của hướng này là quy trình đơn giản, huấn luyện tương đối nhanh và thuận tiện kiểm tra những đặc trưng có ảnh hưởng. Giới hạn gồm khả năng hiểu ngữ cảnh hạn chế, nhạy với preprocessing và nguy cơ học thuộc các mẫu đặc trưng riêng của dataset. Vì vậy, đánh giá trên split độc lập và kiểm tra trùng lặp là phần bắt buộc của thiết kế thực nghiệm.

### 2.2.3. Hướng phân loại bằng học sâu

Nghiên cứu dùng học sâu có thể biểu diễn payload thành chuỗi token hoặc embedding rồi sử dụng các kiến trúc như CNN, LSTM/BiLSTM hay Transformer. Các mô hình này có khả năng học biểu diễn phức tạp hơn, nhưng cũng tăng chi phí huấn luyện, yêu cầu dữ liệu và độ khó giải thích. Việc đạt kết quả tốt trên một tập dữ liệu không chứng minh khả năng tổng quát hóa sang nguồn traffic khác.

Trong đề tài này, học sâu được xem là nhóm mô hình so sánh tùy theo thời gian, dữ liệu và tài nguyên của nhóm. Nếu không triển khai được mô hình học sâu, cần nêu rõ lý do và giữ phạm vi kết luận ở baseline đã chạy.

### 2.2.4. Dataset HTTP và khả năng so sánh

Dataset HTTP công khai có thể giúp tạo thực nghiệm tái lập, nhưng cần xem xét cách thu thập, môi trường tạo mẫu, tuổi dữ liệu, định nghĩa nhãn, license và sự đại diện cho ứng dụng mục tiêu. CSIC 2010 là một dataset có tên thường gặp trong nghiên cứu HTTP; nhóm cần xác minh bản dữ liệu cụ thể trước khi ghi số lượng mẫu hoặc phân bố nhãn. Nếu người dùng/nguồn tài liệu đề cập “CIS”, cần kiểm tra xem đó có phải là lỗi viết tắt của CSIC hay là một nguồn khác.

Các nghiên cứu chỉ có thể so sánh trực tiếp khi có thông tin tương thích về dataset, split, nhãn, preprocessing và metric. Khi không có điều kiện đó, nên trình bày kết quả của công trình như bối cảnh tham khảo, không xếp hạng mô hình dựa trên các con số khác quy trình.

### 2.2.5. Khoảng trống và lựa chọn của đề tài

Từ các hướng trên, đề tài tập trung vào một nguyên mẫu có quy trình đánh giá minh bạch thay vì tuyên bố một mô hình mới hoặc một WAF hoàn chỉnh. Điểm cần giải quyết là bảo đảm sự nhất quán của preprocessing, kiểm soát rò rỉ dữ liệu, đánh giá cả hai loại lỗi và tách điểm số mô hình khỏi quyết định cuối cùng.

Nhóm lựa chọn baseline đơn giản trước để có mốc so sánh. Mô hình học sâu, nếu được thử, phải dùng cùng split và báo cáo thêm chi phí. Việc phối hợp rule và model chỉ được khẳng định là cải thiện sau khi có đối chứng thực nghiệm phù hợp.

## 2.3. Mô hình và kiến trúc đề xuất

### 2.3.1. Định nghĩa bài toán

Đầu vào dự kiến là một yêu cầu HTTP hoặc các trường đã được trích xuất từ yêu cầu. Đơn vị phân loại phải được cố định trong thực nghiệm: nếu mỗi record là một payload, không được diễn giải metric thành hiệu quả trên toàn request hay toàn hệ thống mà không kiểm chứng.

Nhãn đầu ra phụ thuộc hoàn toàn vào dataset được xác minh. Có thể bắt đầu với hai lớp nếu dữ liệu chỉ hỗ trợ phân biệt bình thường và độc hại. Nếu dataset có nhiều nhãn tấn công, chỉ giữ các lớp có định nghĩa và số lượng đủ để đánh giá. Nhãn `unknown` hoặc `malformed` chỉ được dùng nếu nhóm định nghĩa và gán nhãn nhất quán.

Mô hình trả về nhãn dự đoán và, nếu thuật toán hỗ trợ, điểm số. Decision engine là thành phần riêng chuyển nhãn/điểm số cùng rule hits thành Allow, Block hoặc Log. Đây là thiết kế đề xuất, chưa phải trạng thái triển khai.

### 2.3.2. Pipeline xử lý

```text
Yêu cầu thử nghiệm
      ↓
Kiểm tra schema, kích thước và kiểu nội dung
      ↓
Phân tích cấu trúc HTTP theo các loại được hỗ trợ
      ↓
Ẩn/bỏ trường nhạy cảm và chuẩn hóa theo phiên bản đã ghi
      ↓
Trích xuất đặc trưng bằng quy trình đã fit trên tập train
      ↓
Mô hình phân loại + các quy tắc guardrail
      ↓
Decision policy: Allow / Block / Log
      ↓
Phản hồi thử nghiệm và log metadata tối thiểu
```

Parser, preprocessing và vectorizer phải được quản lý phiên bản. Dữ liệu đầu vào quá lớn, sai schema hoặc encoding không hỗ trợ cần được xử lý theo chính sách rõ ràng; không để parser, backend và mô hình diễn giải cùng một request theo các cách không thống nhất.

### 2.3.3. Mô hình baseline và mô hình so sánh

Baseline đề xuất:

- Vectorizer: TF-IDF character n-grams; cấu hình dải n-gram và giới hạn đặc trưng phải ghi trong log cấu hình.
- Bộ phân loại: Logistic Regression hoặc Linear SVM; có thể so sánh cả hai nếu thời gian cho phép.
- Cân bằng lớp: chỉ dùng trọng số lớp hoặc kỹ thuật khác sau khi phân tích phân bố và ghi rõ lý do.

Mô hình so sánh tùy điều kiện:

- Baseline quy tắc đơn giản, nếu tập quy tắc và cách áp dụng được định nghĩa rõ.
- Mô hình học sâu như Text CNN hoặc BiLSTM khi có dữ liệu/tài nguyên phù hợp.

Mọi so sánh cần giữ nguyên test set và chỉ dùng validation để lựa chọn cấu hình. Kết quả test chỉ chạy sau khi đã cố định pipeline và cấu hình cuối.

### 2.3.4. Chính sách quyết định

Chính sách sơ bộ được mô tả như sau, nhưng chưa gán ngưỡng số:

- **Allow:** yêu cầu vượt qua kiểm tra cấu trúc, không khớp quy tắc chặn và kết quả mô hình đáp ứng điều kiện cho phép đã được nhóm xác định.
- **Block:** chỉ áp dụng khi có rule đã được phê duyệt hoặc ngưỡng mô hình đã được đánh giá trên validation và xác nhận trong phạm vi thử nghiệm.
- **Log:** dùng cho trường hợp không đủ độ tin cậy, dữ liệu ngoài phạm vi hỗ trợ hoặc cần con người xem xét.

Ngưỡng đang là TBD cho đến khi thực nghiệm. Điểm confidence không mặc nhiên tương ứng xác suất đúng. Trong giai đoạn tích hợp, nên bắt đầu ở chế độ chỉ ghi nhận (observe/shadow) trên dữ liệu lab, không gắn vào traffic production.

### 2.3.5. B��o mật dữ liệu và vận hành

Nguyên mẫu cần áp dụng giới hạn kích thước, timeout, schema validation và danh sách header được phép. Không lưu Authorization, cookie, secret, khóa riêng hoặc payload thô nhạy cảm trong log mặc định. Nếu cần lưu mẫu phục vụ điều tra trong lab, phải có lý do, thời hạn lưu, quyền truy cập và biện pháp ẩn danh phù hợp.

Cần ghi lại phiên bản rule, mô hình, preprocessing và mã yêu cầu để đối chiếu kết quả. Khi thành phần mô hình không sẵn sàng, hành vi dự phòng phải được xác định trước; không mặc định rằng luôn cho phép hoặc luôn chặn. Chính sách này cần được kiểm tra ở môi trường thử nghiệm và không được xem là cấu hình production.

# Chương 3. Hướng dẫn thực hiện phần thực nghiệm

> Phần dưới đây là kế hoạch và mẫu ghi chép để nhóm tiến hành. Các ô TBD cần được điền từ dữ liệu và lần chạy thật. Không điền số liệu giả để hoàn thiện hình thức báo cáo.

## 3.1. Dataset

### Bước 1: Chọn và xác minh nguồn

1. Lập danh sách dataset ứng viên; xác minh tên đầy đủ, URL tải, tổ chức/tác giả, phiên bản và ngày truy cập.
2. Kiểm tra license/điều khoản sử dụng, quyền tái phân phối và điều kiện nghiên cứu.
3. Nếu dự định dùng CSIC 2010, kiểm tra đúng trang nguồn và cấu trúc bản tải. Không ghi “CIS” nếu chưa xác minh đó là dataset riêng hay viết nhầm CSIC.
4. Không đưa dữ liệu nhạy cảm hoặc dataset chưa rõ quyền sử dụng vào repository.
5. Lưu dữ liệu lớn ngoài Git hoặc dùng phương án lưu trữ đã được nhóm thống nhất; chỉ commit script và metadata phù hợp.

### Bước 2: Khám phá và mô tả dữ liệu

Tạo bảng metadata sau khi kiểm tra dữ liệu:

| Trường | Giá trị cần ghi |
|---|---|
| Tên và phiên bản dataset | TBD |
| Nguồn/URL và ngày truy cập | TBD |
| License/điều khoản | TBD |
| SHA-256 của file gốc | TBD |
| Định dạng, encoding và schema | TBD |
| Tổng số record sau khi đọc | TBD |
| Số record thiếu/hỏng/trùng | TBD |
| Tên nhãn và định nghĩa nhãn | TBD |
| Phân bố từng nhãn | TBD |
| Cách chia train/validation/test | TBD |

Kiểm tra xem một record đại diện cho request, payload hay một trường đơn lẻ. Đếm bản ghi trùng và xem xét các nhóm mẫu gần giống nhau. Không xóa mẫu chỉ để làm kết quả đẹp; mọi bộ lọc phải có lý do và được ghi lại.

### Bước 3: Chia tập và phòng tránh leakage

- Xác định split trước khi fit vectorizer, scaler hoặc bất kỳ bước nào học thống kê từ dữ liệu.
- Dùng train để fit mô hình; validation để lựa chọn cấu hình/ngưỡng; test để đánh giá cuối.
- Nếu có thể nhận diện nguồn, phiên, nhóm request hoặc họ mẫu, cân nhắc chia theo nhóm để mẫu gần trùng không xuất hiện ở cả train và test.
- Chỉ dùng stratified split khi phù hợp với cấu trúc dữ liệu; ghi seed và tỷ lệ thực tế.
- Lưu danh sách ID hoặc hash record thuộc từng split để tái lập, không cần công khai payload nhạy cảm.

Mẫu ghi nhận:

| Split | Số record | Quy tắc chia | Seed/nhóm |
|---|---:|---|---|
| Train | TBD | TBD | TBD |
| Validation | TBD | TBD | TBD |
| Test | TBD | TBD | TBD |

### Bước 4: Tiền xử lý

Mô tả chính xác các trường được dùng, cách phân tích request, xử lý encoding, chuẩn hóa và giới hạn độ dài. Không đưa header bí mật vào đặc trưng. Đóng gói bước tiền xử lý cùng mô hình hoặc dùng chung một module để tránh khác biệt giữa huấn luyện và inference.

Ghi lại:

- Trường đầu vào và lý do lựa chọn.
- Quy tắc xử lý giá trị thiếu, malformed hoặc không hỗ trợ.
- Quy tắc chuẩn hóa và phiên bản preprocessing.
- Cách loại/ẩn dữ liệu nhạy cảm.
- Số record trước và sau mỗi bước lọc.
- Hash dữ liệu và phiên bản script.

## 3.2. Thiết kế và thực hiện huấn luyện

### Bước 1: Cố định baseline

Bắt đầu bằng TF-IDF character n-grams kết hợp Logistic Regression hoặc Linear SVM. Ghi cấu hình thư viện, tham số vectorizer, tham số bộ phân loại, cách xử lý mất cân bằng và seed. Dùng pipeline để bảo đảm vectorizer chỉ được fit trên train.

### Bước 2: Huấn luyện và lựa chọn cấu hình

1. Fit pipeline trên train.
2. Tính metric trên validation cho từng cấu hình cần so sánh.
3. Chọn metric chính trước khi tuning, ví dụ macro-F1 hoặc recall của lớp độc hại kết hợp giới hạn false positive; giải thích lý do theo mục tiêu.
4. Không điều chỉnh mô hình dựa trên test.
5. Lưu cấu hình và log cho mỗi lần chạy.

Nếu nhóm triển khai mô hình học sâu, dùng cùng split, nhãn và preprocessing có thể so sánh; ghi thêm thư viện, cấu hình huấn luyện, tài nguyên và thời gian. Nếu không thực hiện, ghi “Chưa thực nghiệm mô hình học sâu” và không tạo bảng kết quả giả.

### Bước 3: Đánh giá cuối

Sau khi cố định mô hình, chạy đánh giá test một lần theo thiết kế. Lưu dự đoán, nhãn thật, ma trận nhầm lẫn, metric theo lớp và phiên bản mã. Không đưa mẫu test vào huấn luyện sau khi đã xem kết quả. Nếu cần điều chỉnh sau đánh giá, phải tạo quy trình đánh giá mới và giải thích rõ.

Mẫu bảng kết quả — điền bằng log thực tế:

| Mô hình | Precision theo lớp | Recall theo lớp | Macro-F1 | Weighted-F1 | FPR | FNR | Ghi chú |
|---|---:|---:|---:|---:|---:|---:|---|
| Baseline 1 | TBD | TBD | TBD | TBD | TBD | TBD | Chưa chạy |
| Baseline 2 | TBD | TBD | TBD | TBD | TBD | TBD | Chưa chạy |
| Mô hình học sâu (nếu có) | TBD | TBD | TBD | TBD | TBD | TBD | Chưa chạy |

Không chỉ báo cáo accuracy. Với phân loại nhiều lớp, đưa ma trận nhầm lẫn và metric từng lớp; mô tả rõ lớp nào được xem là dương tính khi tính FPR/FNR.

## 3.3. Code và tích hợp nguyên mẫu

Repository hiện mô tả các thư mục nhưng chưa có implementation hoàn chỉnh. Khi bắt đầu code, nên triển khai tuần tự:

1. **Module dữ liệu:** đọc schema đã xác minh, kiểm tra nhãn và báo lỗi dữ liệu không hợp lệ.
2. **Module preprocessing:** chuẩn hóa đầu vào và xuất đúng biểu diễn dùng trong huấn luyện.
3. **Script huấn luyện:** nhận đường dẫn dữ liệu, cấu hình và seed; lưu pipeline, manifest và log.
4. **Module inference:** nạp đúng phiên bản pipeline; từ chối schema ngoài phạm vi hỗ trợ.
5. **API thử nghiệm:** nếu nhóm chọn FastAPI, tạo endpoint phân tích và endpoint health; giới hạn body, timeout và chỉ bind local/lab.
6. **Decision policy:** tách riêng mapping từ rule/model output sang Allow/Block/Log; ngưỡng để TBD cho đến khi được đánh giá.
7. **Logging:** ghi request ID, thời gian, quyết định, phiên bản rule/model và hash khi phù hợp; không ghi secret hoặc payload nhạy cảm.
8. **Tests:** unit test parser/preprocessing, integration test API, regression test trên mẫu đã xác minh và kiểm tra đầu vào sai định dạng trong lab.

Trong báo cáo cần dẫn đến đường dẫn code thực tế và ghi lệnh chạy đã kiểm thử. Không ghi “đã triển khai” nếu ch�� mới có README hoặc sơ đồ kiến trúc.

## 3.4. Kết quả thực nghiệm và cách phân tích

Khi đã có kết quả, trình bày tối thiểu:

- Môi trường thực nghiệm, hệ điều hành, phiên bản Python/thư viện và phần cứng liên quan.
- Dataset, license, hash, schema, nhãn và cách chia tập.
- Quy trình preprocessing và cấu hình mô hình.
- Bảng metric và ma trận nhầm lẫn từ test.
- Phân tích ví dụ false positive/false negative đã được làm sạch dữ liệu nhạy cảm.
- Latency và tài nguyên nếu đã đo theo quy trình có thể tái lập; ghi kích thước batch, số lần chạy và cách tổng hợp.
- So sánh mô hình trên cùng split, đồng thời nêu các giới hạn làm giảm khả năng so sánh.
- Kết luận gắn trực tiếp với số liệu, không khái quát vượt quá phạm vi dataset.

Mẫu cấu trúc phân tích:

1. Nêu kết quả quan sát được và chỉ số tương ứng.
2. Chỉ ra lớp hoặc loại lỗi chiếm ưu thế trong ma trận nhầm lẫn.
3. Thảo luận tác động của false positive và false negative trong chính sách dự kiến.
4. So sánh baseline và mô hình khác theo cùng điều kiện.
5. Nêu các yếu tố có thể ảnh hưởng: mất cân bằng, trùng lặp, dữ liệu cũ, lệch miền hoặc giới hạn preprocessing.
6. Nêu rõ kết luận nào chưa thể đưa ra do thiếu dữ liệu/thử nghiệm.

### Kiểm thử hệ thống trong lab

Chỉ kiểm thử trên môi trường và dữ liệu được phép. Các trường hợp nên có gồm request hợp lệ, schema sai, body vượt giới hạn, encoding không hỗ trợ, trường lặp và model service không sẵn sàng. Ghi expected behavior, actual behavior và trạng thái pass/fail. Không gửi kiểm thử đến hệ thống bên thứ ba hoặc traffic production.

| Nhóm kiểm thử | Mục tiêu | Kết quả |
|---|---|---|
| Unit: parser/preprocessing | Kiểm tra quy tắc xử lý đầu vào | Chưa thực hiện |
| Integration: API/inference | Kiểm tra luồng từ API đến quyết định | Chưa thực hiện |
| Regression | Bảo đảm mẫu đã xác minh không đổi kết quả ngoài dự kiến | Chưa thực hiện |
| Input validation | Kiểm tra giới hạn và schema | Chưa thực hiện |
| Performance | Đo latency/tài nguyên theo cấu hình ghi lại | Chưa thực hiện |

## 3.5. Hồ sơ cần lưu để tái lập

Trước khi hoàn tất Chương 3, lưu hoặc dẫn đến các bằng chứng sau:

- Manifest dataset với nguồn, license, hash, schema, số record và phân bố nhãn.
- Script preprocessing, script chia tập và seed.
- File cấu hình của các lần chạy.
- Phiên bản môi trường phụ thuộc.
- Log huấn luyện và đánh giá; không chứa bí mật hoặc dữ liệu cá nhân.
- Artifact mô hình cùng manifest, nếu được phép lưu.
- Ma trận nhầm lẫn và bảng metric được tạo từ kết quả test thật.
- Test report và hướng dẫn tái lập từng lệnh.

# Chương 4. Kết luận

Chương này sẽ được hoàn thiện sau khi thực nghiệm: tổng hợp mục tiêu đạt được, kết quả chính, giới hạn về dataset/mô hình/chính sách và các hướng phát triển. Không kết luận về độ chính xác, khả năng triển khai hay mức độ bảo vệ khi chưa có bằng chứng tương ứng.

# Tài liệu tham khảo

[1] OWASP Foundation, “Web Application Firewall,” https://owasp.org/www-community/Web_Application_Firewall (truy cập ngày: TBD).

[2] OWASP Foundation, “OWASP Top 10,” https://owasp.org/Top10/ (truy cập ngày: TBD).

[3] OWASP Foundation, “Web Security Testing Guide,” https://owasp.org/www-project-web-security-testing-guide/ (truy cập ngày: TBD).

[4] R. Fielding, M. Nottingham, J. Reschke, “HTTP Semantics,” RFC 9110, https://www.rfc-editor.org/rfc/rfc9110 (truy cập ngày: TBD).

[5] R. Fielding, M. Nottingham, J. Reschke, “HTTP/1.1,” RFC 9112, https://www.rfc-editor.org/rfc/rfc9112 (truy cập ngày: TBD).

[6] scikit-learn Developers, “Model evaluation: quantifying the quality of predictions,” https://scikit-learn.org/stable/modules/model_evaluation.html (truy cập ngày: TBD).

[7] scikit-learn Developers, “Feature extraction of text data,” https://scikit-learn.org/stable/modules/feature_extraction.html (truy cập ngày: TBD).

[8] Nhóm TF, “Tài liệu nghiên cứu về tường lửa ứng dụng web, payload HTTP, mô hình học máy/học sâu và đánh giá mô hình,” thư mục `03-AI-WAF/Research/` trong repository. Đây là tài liệu định hướng nội bộ; cần bổ sung trích dẫn công trình học thuật độc lập trước khi nộp bản cuối.

> Cập nhật ngày truy cập tài liệu và bổ sung bài báo/dataset đã thực sự đọc, xác minh. Kiểm tra license và metadata của dataset trước khi mô tả hoặc sử dụng.
