import json
import os
import time
import math
import re
from typing import Optional

import joblib
import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from scipy.sparse import hstack, csr_matrix

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
import tensorflow as tf
from tensorflow.keras.preprocessing.sequence import pad_sequences

app = FastAPI(title="AI-WAF ML Inference Service", version="2.0")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS_DIR = os.path.join(BASE_DIR, "models")

TAU_LOW = 0.40
TAU_HIGH = 0.75
MAX_SEQ_LEN = 512

artifacts = {
    "cnn1d_model": None,
    "char_tokenizer": None,
    "xgb_model": None,
    "tabular_vectorizer": None,
}

SUSPICIOUS_KEYWORDS = [
    "select", "union", "drop", "insert", "delete", "script", "alert",
    "onerror", "onload", "iframe", "javascript:", "../", "etc/passwd", "sqlmap", "hydra"
]


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    length = len(s)
    return -sum((c / length) * math.log2(c / length) for c in freq.values())


def extract_lexical_features(text: str) -> np.ndarray:
    length = len(text)
    special_chars = len(re.findall(r"['\"<>;()/%\\=-]", text))
    digit_count = sum(ch.isdigit() for ch in text)
    kw_count = sum(text.count(kw) for kw in SUSPICIOUS_KEYWORDS)
    ent = shannon_entropy(text)
    return np.array([[length, special_chars, digit_count, kw_count, ent]], dtype=np.float32)


def map_decision(prob: float) -> str:
    if prob < TAU_LOW:
        return "ALLOW"
    elif prob < TAU_HIGH:
        return "LOG"
    else:
        return "BLOCK"


@app.on_event("startup")
def load_models():
    print("[ML-SERVICE] Loading model artifacts from:", MODELS_DIR)
    cnn_path = os.path.join(MODELS_DIR, "cnn1d_model.keras")
    tok_path = os.path.join(MODELS_DIR, "char_tokenizer.json")
    if os.path.exists(cnn_path) and os.path.exists(tok_path):
        artifacts["cnn1d_model"] = tf.keras.models.load_model(cnn_path)
        with open(tok_path, "r", encoding="utf-8") as f:
            tok_data = json.load(f)
        if isinstance(tok_data, str):
            artifacts["char_tokenizer"] = tf.keras.preprocessing.text.tokenizer_from_json(tok_data)
        else:
            artifacts["char_tokenizer"] = tf.keras.preprocessing.text.tokenizer_from_json(json.dumps(tok_data))
        print("  -> [OK] Loaded 1D-CNN and char_tokenizer.json")
    else:
        print("  -> [WARN] 1D-CNN model or tokenizer not found")

    xgb_path = os.path.join(MODELS_DIR, "xgboost_model.joblib")
    vec_path = os.path.join(MODELS_DIR, "tabular_vectorizer.joblib")
    if os.path.exists(xgb_path) and os.path.exists(vec_path):
        artifacts["xgb_model"] = joblib.load(xgb_path)
        artifacts["tabular_vectorizer"] = joblib.load(vec_path)
        print("  -> [OK] Loaded XGBoost and tabular_vectorizer.joblib")
    else:
        print("  -> [WARN] XGBoost model or vectorizer not found")


class PredictRequest(BaseModel):
    request_id: str
    timestamp: str
    client_ip: str = "127.0.0.1"
    method: str
    path: str
    raw_payload: str
    canonical_payload: str
    model_name: Optional[str] = "cnn1d"


class PredictResponse(BaseModel):
    request_id: str
    model_name: str
    prediction: int
    attack_probability: float
    decision: str
    matched_rule: Optional[str] = None
    inference_latency_ms: float
    fallback_used: bool = False


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "cnn1d_loaded": artifacts["cnn1d_model"] is not None,
        "xgboost_loaded": artifacts["xgb_model"] is not None,
    }


@app.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    t0 = time.perf_counter()
    model_choice = (req.model_name or "cnn1d").lower()
    text = req.canonical_payload or ""

    if model_choice == "cnn1d":
        if artifacts["cnn1d_model"] is None or artifacts["char_tokenizer"] is None:
            raise HTTPException(status_code=503, detail="1D-CNN model not loaded")
        seq = artifacts["char_tokenizer"].texts_to_sequences([text])
        padded = pad_sequences(seq, maxlen=MAX_SEQ_LEN, padding="post", truncating="post")
        prob = float(artifacts["cnn1d_model"].predict(padded, verbose=0)[0][0])

    elif model_choice == "xgboost":
        if artifacts["xgb_model"] is None or artifacts["tabular_vectorizer"] is None:
            raise HTTPException(status_code=503, detail="XGBoost model not loaded")
        tfidf_vec = artifacts["tabular_vectorizer"].transform([text])
        lex_vec = csr_matrix(extract_lexical_features(text))
        X = hstack([tfidf_vec, lex_vec])
        prob = float(artifacts["xgb_model"].predict_proba(X)[0][1])

    else:
        raise HTTPException(status_code=400, detail=f"Unsupported model_name: {model_choice}")

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    decision = map_decision(prob)
    pred_label = 1 if prob >= 0.50 else 0

    return PredictResponse(
        request_id=req.request_id,
        model_name=model_choice,
        prediction=pred_label,
        attack_probability=round(prob, 4),
        decision=decision,
        matched_rule=None,
        inference_latency_ms=latency_ms,
        fallback_used=False,
    )
