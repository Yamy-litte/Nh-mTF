# Chapter 5 - Model Evaluation

## 5.1 Phương pháp đánh giá

Tách train/validation/test. Training chỉ xem train; tuning chỉ dùng validation; test là assessment cuối khi thiết kế đã cố định.

## 5.2 Confusion matrix

Mỗi nhãn cần xét theo true positive, false positive, true negative và false negative. Với bài toán allow/block, false negative thường là risk khác so với false positive; cần metric kết hợp.

## 5.3 Metric

- Accuracy không nên dùng duy nhất khi dữ liệu mất cân bằng.
- Macro-F1 cho mỗi lớp bình quân.
- Weighted-F1 có thể bị lệch bởi lớp lớn.
- Precision/recall theo từng lớp.
- PR-AUC phù hợp khi positive rare và threshold quan trọng.

## 5.4 Cross-validation

Dùng repeated stratified cross-validation hoặc nhóm theo source nếu dữ liệu có campaign family. Độ ổn định model cần confidence interval hoặc phân bố scores, không ghi mean duy nhất nếu chưa đủ thông tin.

## 5.5 Robustness

Kiểm tra:

- Encoding/normalization thay đổi.
- Payload variant.
- Unknown field hoặc OOV token.
- Dataset shift.
- Calibrated/uncalibrated confidence.
- Inference latency và resource usage.

## 5.6 Kết quả chưa xác minh

Repository này chưa chạy training. Không được tạo metric hoặc tuyên bố model vượt baseline trước khi có output test reproducible.

## Tài liệu tham khảo chính

- scikit-learn Model Evaluation: https://scikit-learn.org/stable/modules/model_evaluation.html
- Google Machine Learning Crash Course: https://developers.google.com/machine-learning/crash-course
