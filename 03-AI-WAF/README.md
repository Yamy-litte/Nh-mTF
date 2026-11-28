# InfoSec for Website

## ML/DL-based Web Application Firewall (AI-WAF) for HTTP Payload Classification

AI-WAF là đề xuất nghiên cứu và kiến trúc của Nhóm TF. Mục tiêu là phân loại payload HTTP thành Allow, Block hoặc Log bằng mô hình ML/DL, kết hợp quy tắc guardrails và cơ sở dữ liệu an toàn. Đây không phải yêu cầu bắt buộc của giảng viên và chưa có bằng chứng huấn luyện hoặc triển khai đầy đủ.

## Mục tiêu và phạm vi

- Nghiên cứu WAF và phân tích HTTP payload.
- Khảo sát dataset công khai phù hợp.
- Xây dựng baseline ML/DL có thể tái lập.
- Đánh giá bằng precision, recall, F1-score và false positive/negative.
- Đề xuất kiến trúc nhận request và trả Allow/Block/Log.
- Kiểm thử toàn hệ thống trong lab cô lập.

Khi nào chưa thực hiện: mọi phần model, metric và benchmark đều ghi `Chưa thực nghiệm`.

## Kiến trúc tổng thể đề xuất

```text
HTTP Client
    |
    v
Frontend Demo (tùy chọn)
    |
    v
Backend API / Reverse Proxy
    ├── Request parsing và validation
    ├── Feature extraction/preprocessing
    ├── Rule-based guardrails
    ├── Model inference
    └── Decision engine: Allow / Block / Log
             |
             +--> Test target trong lab
             +--> Audit log
             +--> Model registry/storage
```

Luồng:

1. Backend nhận HTTP request.
2. Giới hạn kích thước, encoding và timeout.
3. Chuẩn hóa method, headers, URL và body theo schema.
4. Guardrails có thể từ chối payload nguy hiểm ngay lập tức nếu quy tắc nhóm chủ động thiết kế.
5. Model dự đoán nhãn; output chỉ là mức hỗ trợ nếu confidence thấp.
6. Decision engine áp dụng policy và ghi Allow/Block/Log.
7. Log lưu request ID, hash payload, label, confidence và rule/model version; không lưu secret hoặc payload thô nhạy cảm.

## Công nghệ bắt buộc và đề xuất

Công nghệ **bắt buộc để hoàn thành đồ án**:

- Ngôn ngữ Python cho baseline và backend.
- FastAPI hoặc framework tương đương để API.
- Dataset có nguồn rõ ràng và license cho phép nghiên cứu.
- Unit/integration tests.
- Structured JSON log.
- Git và tài liệu bằng chứng.

Công nghệ **đề xuất của Nhóm TF**:

| Thành phần | Đề xuất | Lý do đánh giá | Công nghệ thay thế |
|---|---|---|---|
| ML baseline | scikit-learn TF-IDF + Logistic Regression/Linear SVM | nhanh, dễ tái lập, baseline rõ | Naive Bayes |
| DL | Text CNN hoặc BiLSTM/Transformer | nghiệm cứu ngữ cảnh và sequence | 1D-CNN |
| Backend | FastAPI + Pydantic | async, type validation, tài liệu API | Flask/Django |
| Frontend | React hoặc HTML/JS nhỏ | demo dễ, không bắt buộc | Streamlit |
| Serving | ONNX hoặc TorchScript | đóng gói mô hình, export thử nghiệm | joblib/pickle |
| Test | pytest | thống kê và API test đơn giản | unittest |

Chỉ coi là đề xuất; nhóm phải ghi chấp thuận, benchmark và rủi ro trước khi chọn công nghệ chính thức.

## Yêu cầu môi trường

Ví dụ:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install fastapi uvicorn scikit-learn pandas numpy pydantic pytest httpx
```

CUDA/GPU không bắt buộc; baseline CPU đủ để bắt đầu. Phiên bản package cần lock bằng `requirements.txt` hoặc công cụ tương đương sau khi thiết lập.

## Chuẩn bị dataset

Dataset phải được ghi:

- URL và license.
- Nguồn, thời gian tải.
- Số record.
- Phân bố nhãn.
- Encoding và schema.
- Cách chia train/validation/test.
- Rủi ro leakage.
- Hash của bản đã tải.

Ví dụ khảo sát public dataset nhưng không khẳng định chọn: CSIC 2010 HTTP Dataset, Kaggle Web Application Firewall Data và các corpus công khai có license phù hợp. Nhóm phải kiểm tra license trước commit.

Không commit dataset quá lớn. Git LFS hoặc storage ngoài repository cần được thống nhất.

## Preprocessing

Đầu vào đề xuất gồm method, path, query parameters, headers có allowlist và body. Mã hóa cần loại bỏ ambiguity:

- URL decode một lần hoặc nhiều lần theo policy đã ghi.
- Chuẩn hóa percent encoding.
- Hạn chế byte/control char.
- Loại bỏ hoặc hash secret/header nhạy cảm.
- Giới hạn độ dài theo từng trường.
- Lưu text gốc trong lab only nếu cần forensic; không đưa ra log mặc định.

Không loại trùng label theo cách tạo leakage. Ví dụ: cùng URL mẫu xuất hiện nhiều split là rủi ro nếu không chia theo source/request family.

## Baseline

Baseline đề xuất:

```text
TF-IDF character n-grams + Logistic Regression
```

Hoặc Linear SVM. Baseline dễ giải thích, nhanh và phù hợp payload nhỏ. Không công bố metric khi chưa chạy cross-validation/test trên split độc lập.

## Huấn luyện ML/DL

Ví dụ ML:

```python
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=100000)
classifier = LogisticRegression(class_weight="balanced", max_iter=1000)
```

Chưa chạy train hoặc tạo metric trong repository này.

Luồng đánh giá:

1. Split train/validation/test trước preprocessing fit.
2. Fit vectorizer chỉ trên train.
3. Train baseline trên train.
4. Tune trên validation, không dùng test nhiều lần.
5. Fit lại nếu quy trình được nhóm thống nhất.
6. Đánh giá test một lần và lưu confusion matrix.

DL chỉ nên bắt đầu khi baseline được chạy và có phân tích hạn chế/ROI; không khẳng định accuracy cao hơn.

## Lưu và tải model

```bash
mkdir -p artifacts/models
```

Manifest đề xuất:

```json
{
  "model_name": "<placeholder>",
  "model_version": "<not-trained>",
  "training_date": null,
  "dataset_hash": "<sha256>",
  "preprocessing_version": "<id>",
  "metrics": null
}
```

Không commit model binary lớn khi chưa quyết định LFS hoặc storage ngoài. Không ghi API key trong model config.

## Backend

Cấu trúc đề xuất:

```text
03-AI-WAF/Backend/
├── app/
├── tests/
├── requirements.txt
└── README.md
```

API endpoint đề xuất:

```text
POST /api/v1/analyze
GET  /api/v1/health
GET  /api/v1/decisions/{request_id}
```

Ví dụ phản hồi:

```json
{
  "request_id": "placeholder",
  "decision": "Log",
  "confidence": null,
  "model_version": "not-trained",
  "reason": "Pending implementation"
}
```

Không triển khai thành công dữ liệu trong giai đoạn tài liệu. Khi code được xây dựng, phải validate schema, giới hạn body và timeout.

## Frontend

Frontend là tùy chọn. Màn hình demo có thể gửi payload test đến backend và hiển thị Allow/Block/Log. Không hiển thị secret hoặc payload công khai nhạy cảm trong UI/URL.

Công nghệ đề xuất: React hoặc HTML/JS đơn giản. Không bắt buộc framework; nhóm phải ghi lý do nếu thay đổi.

## Policy Allow/Block/Log

Decision engine nên tách model và policy:

- `Allow`: không vượt rule; model không phát hiện.
- `Block`: rule chắc chắn hoặc model vượt threshold đã xác nhận.
- `Log`: không đủ confidence, payload hiếm, cần human review.

Threshold không được tự đặt accuracy cao giả. Trong giai đoạn chưa evaluation, threshold là `TBD`.

## Kiểm thử

Các nhóm test đề xuất:

- Unit: parser, normalizer, feature extraction.
- Security: oversized payload, invalid encoding, repeated slash, header/body mismatch.
- Integration: client -> backend -> model -> decision.
- Regression: payload mẫu được ghim, expected label do nhóm xác minh.
- Performance: latency, throughput, memory, p95/p99.
- Adversarial: payload biến thể, encoding, synonym; không chạy dồn vào hệ thống ngoài lab.

Không ghi expected accuracy cho tới khi test đã chạy.

## Khởi chạy toàn bộ

Sau khi triển khai backend và model:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r Backend/requirements.txt
uvicorn app.main:app --app-dir Backend --reload --host 127.0.0.1 --port 8000
```

Chạy frontend nếu có trên port riêng. Chỉ bind `127.0.0.1` hoặc mạng lab riêng trong giai đoạn phát triển.

## Log và kết quả

Log JSON đề xuất:

```json
{
  "request_id": "example-placeholder",
  "timestamp": "TBD",
  "decision": "Log",
  "model_version": "not-trained",
  "confidence": null,
  "payload_hash": "<sha256>",
  "rule_hits": []
}
```

Không lưu secret, Authorization header, cookie, private key hoặc payload thô. Truy cập log cần phân quyền trong lab.

## Lỗi thường gặp

- Dataset không chia độc lập làm leakage.
- Vectorizer fit trên toàn bộ data làm metric tăng giả.
- Percent-decoding nhiều lần làm thay đổi feature.
- Encoding không nhất quán giữa train và backend.
- Model confidence không tương đương calibration.
- Threshold block quá cao/thấp làm false positive/negative.
- Artifact/model mismatch.
- Commit dataset/model nhị phân quá lớn.
- Demo bind ra mạng ngoài mà chưa cấu hình auth.

## Thư mục liên quan

- [Research](Research/)
- [Dataset](Dataset/README.md)
- [Model](Model/README.md)
- [Backend](Backend/README.md)
- [Frontend](Frontend/README.md)
- [Tests](Tests/README.md)
- [Evidence](Evidence/README.md)
- [Report](Report/README.md)
