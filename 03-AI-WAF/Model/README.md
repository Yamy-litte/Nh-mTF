# Model

Thư mục này dành cho model và artifact huấn luyện. Hiện chưa huấn luyện hay lưu model.

## Nội dung dự kiến

- Training manifest.
- Preprocessing artifact.
- Model binary hoặc ONNX/TorchScript export.
- Evaluation report.
- Confusion matrix.
- Model card tóm tắt giới hạn.

Không công bố metric hoặc claim đã đánh giá. Lưu model lớn bằng Git LFS hoặc external storage chỉ khi nhóm thống nhất.

## Manifest mẫu

```json
{
  "status": "not_trained",
  "model_name": "TBD",
  "dataset_sha256": "TBD",
  "preprocessing_version": "TBD",
  "metrics": null
}
```
