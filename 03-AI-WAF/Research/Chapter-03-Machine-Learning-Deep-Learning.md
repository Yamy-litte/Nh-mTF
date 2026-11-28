# Chapter 3 - Machine Learning và Deep Learning

## 3.1 Phân loại payload

Phân loại payload là bài toán supervised classification hoặc anomaly detection tùy dữ liệu. Nhãn đề xuất: benign, injection-like, traversal, XSS, malformed hoặc unknown.

## 3.2 Baseline ML

TF-IDF character n-grams kết hợp Logistic Regression hoặc Linear SVM là baseline đề xuất. Ưu điểm: dễ huấn luyện, giải thích feature và ít tài nguyên. Hạn chế: khó bắt quan hệ dài và biến thể phức tạp.

## 3.3 Deep Learning

Text CNN có thể phát hiện pattern local. BiLSTM quan tâm order; Transformer cung cấp ngữ cảnh mạnh nhưng cần tài nguyên và dữ liệu phù hợp. Không chấp nhận DL vì tên gọi hiện đại; cần baseline và độ lợi thực nghiệm.

## 3.4 Train/validation/test

Split phải độc lập và có stratification nếu có phân phối nhãn. Với URL family hoặc campaign, chia theo source để tránh leakage. Preprocessing và vectorizer fit chỉ trên training.

## 3.5 Calibration

Confidence raw không nhất thiết là xác suất. Calibration có thể dùng validation-only nếu cần và không làm tăng metric bằng split test.

## 3.6 Metric

- Precision: tỷ lệ dự đoán positive đúng.
- Recall: tỷ lệ positive thực tế được phát hiện.
- F1: trung bình điều hòa precision/recall.
- False positive: payload benign bị block.
- False negative: payload nguy hiểm bị allow.
- PR-AUC/ROC-AUC dùng theo tình huống.

Không tự tạo số liệu. Mọi metric phải ghi mẫu test, seed, tool version và confidence interval khi khả dụng.

## Tài liệu tham khảo chính

- scikit-learn documentation: https://scikit-learn.org/stable/
- PyTorch documentation: https://pytorch.org/docs/
- TensorFlow documentation: https://www.tensorflow.org/
