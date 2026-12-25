import json
import math
import re
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import tensorflow as tf
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from sklearn.model_selection import train_test_split
from tensorflow.keras import layers, models
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.preprocessing.text import Tokenizer
from xgboost import XGBClassifier

# Cố định seed tuyệt đối để tái lập kết quả
SEED = 42
np.random.seed(SEED)
tf.random.set_seed(SEED)

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_CSV = ROOT_DIR / "data" / "processed_http_payloads.csv"
MODELS_DIR = ROOT_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

MAX_SEQ_LEN = 512
TAU_LOW = 0.40
TAU_HIGH = 0.75

SUSPICIOUS_KEYWORDS = [
    "select", "union", "drop", "insert", "delete", "script", "alert",
    "onerror", "onload", "iframe", "javascript:", "../", "etc/passwd", "sqlmap", "hydra"
]

def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    probs = [s.count(c) / len(s) for c in set(s)]
    return -sum(p * math.log2(p) for p in probs if p > 0)

def extract_lexical_features(texts: list[str]) -> np.ndarray:
    feats = []
    for t in texts:
        length = len(t)
        special_chars = len(re.findall(r"['\"<>;()/%\\=-]", t))
        digit_count = sum(ch.isdigit() for ch in t)
        kw_count = sum(t.count(kw) for kw in SUSPICIOUS_KEYWORDS)
        ent = shannon_entropy(t)
        feats.append([length, special_chars, digit_count, kw_count, ent])
    return np.array(feats, dtype=np.float32)

def compute_metrics(y_true, y_prob, threshold=0.50):
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred).tolist()
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "confusion_matrix": cm
    }

def build_dnn(input_dim: int) -> models.Model:
    model = models.Sequential([
        layers.Input(shape=(input_dim,)),
        layers.Dense(128),
        layers.BatchNormalization(),
        layers.Activation("relu"),
        layers.Dropout(0.3),
        layers.Dense(64),
        layers.BatchNormalization(),
        layers.Activation("relu"),
        layers.Dropout(0.3),
        layers.Dense(1, activation="sigmoid")
    ])
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="binary_crossentropy", metrics=["accuracy"])
    return model

def build_1d_cnn(vocab_size: int, max_len: int = MAX_SEQ_LEN) -> models.Model:
    inp = layers.Input(shape=(max_len,))
    emb = layers.Embedding(input_dim=vocab_size, output_dim=32)(inp)

    branches = []
    for k in (3, 5, 7):
        c = layers.Conv1D(filters=64, kernel_size=k, activation="relu", padding="same")(emb)
        p = layers.GlobalMaxPooling1D()(c)
        branches.append(p)

    merged = layers.Concatenate()(branches)
    drop = layers.Dropout(0.3)(merged)
    out = layers.Dense(1, activation="sigmoid")(drop)

    model = models.Model(inputs=inp, outputs=out)
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="binary_crossentropy", metrics=["accuracy"])
    return model

def main():
    df = pd.read_csv(DATA_CSV)
    texts = df["canonical_payload"].astype(str).tolist()
    y = df["label"].astype(int).values

    # Chia tập phân tầng: 70% Train / 15% Val / 15% Test
    X_train_txt, X_temp_txt, y_train, y_temp = train_test_split(
        texts, y, test_size=0.30, stratify=y, random_state=SEED
    )
    X_val_txt, X_test_txt, y_val, y_test = train_test_split(
        X_temp_txt, y_temp, test_size=0.50, stratify=y_temp, random_state=SEED
    )

    print(f"[DATA SPLIT] Train: {len(y_train)} | Val: {len(y_val)} | Test: {len(y_test)}")

    # --- NHÁNH 1: TABULAR (TF-IDF char/word n-grams [2,4] + Lexical stats) ---
    tfidf = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=3000, sublinear_tf=True)
    X_train_tfidf = tfidf.fit_transform(X_train_txt)
    X_val_tfidf = tfidf.transform(X_val_txt)
    X_test_tfidf = tfidf.transform(X_test_txt)

    X_train_lex = extract_lexical_features(X_train_txt)
    X_val_lex = extract_lexical_features(X_val_txt)
    X_test_lex = extract_lexical_features(X_test_txt)

    X_train_tab = hstack([X_train_tfidf, csr_matrix(X_train_lex)]).tocsr()
    X_val_tab = hstack([X_val_tfidf, csr_matrix(X_val_lex)]).tocsr()
    X_test_tab = hstack([X_test_tfidf, csr_matrix(X_test_lex)]).tocsr()

    # 1. XGBoost
    print("\n[TRAINING] XGBoost...")
    xgb = XGBClassifier(
        n_estimators=200, max_depth=6, learning_rate=0.1,
        subsample=0.8, colsample_bytree=0.8, random_state=SEED,
        eval_metric="logloss", n_jobs=-1
    )
    xgb.fit(X_train_tab, y_train, eval_set=[(X_val_tab, y_val)], verbose=False)
    xgb_probs = xgb.predict_proba(X_test_tab)[:, 1]
    xgb_metrics = compute_metrics(y_test, xgb_probs, threshold=0.50)

    # 2. DNN
    print("[TRAINING] DNN...")
    dnn = build_dnn(X_train_tab.shape[1])
    dnn.fit(
        X_train_tab.toarray(), y_train,
        validation_data=(X_val_tab.toarray(), y_val),
        epochs=10, batch_size=64, verbose=0
    )
    dnn_probs = dnn.predict(X_test_tab.toarray(), verbose=0).ravel()
    dnn_metrics = compute_metrics(y_test, dnn_probs, threshold=0.50)

    # --- NHÁNH 2: SEQUENTIAL (Character-level L=512 cho 1D-CNN) ---
    char_tok = Tokenizer(char_level=True, lower=True, oov_token="<OOV>")
    char_tok.fit_on_texts(X_train_txt)
    vocab_size = len(char_tok.word_index) + 1

    X_train_seq = pad_sequences(char_tok.texts_to_sequences(X_train_txt), maxlen=MAX_SEQ_LEN, padding="post", truncating="post")
    X_val_seq = pad_sequences(char_tok.texts_to_sequences(X_val_txt), maxlen=MAX_SEQ_LEN, padding="post", truncating="post")
    X_test_seq = pad_sequences(char_tok.texts_to_sequences(X_test_txt), maxlen=MAX_SEQ_LEN, padding="post", truncating="post")

    # 3. 1D-CNN
    print("[TRAINING] 1D-CNN...")
    cnn = build_1d_cnn(vocab_size, MAX_SEQ_LEN)
    cnn.fit(
        X_train_seq, y_train,
        validation_data=(X_val_seq, y_val),
        epochs=10, batch_size=64, verbose=0
    )
    cnn_probs = cnn.predict(X_test_seq, verbose=0).ravel()
    cnn_metrics = compute_metrics(y_test, cnn_probs, threshold=0.50)

    # --- LƯU TOÀN BỘ ARTIFACT ---
    joblib.dump(xgb, MODELS_DIR / "xgboost_model.joblib")
    joblib.dump(tfidf, MODELS_DIR / "tabular_vectorizer.joblib")
    dnn.save(MODELS_DIR / "dnn_model.keras")
    cnn.save(MODELS_DIR / "cnn1d_model.keras")

    with (MODELS_DIR / "char_tokenizer.json").open("w", encoding="utf-8") as f:
        f.write(char_tok.to_json())

    metadata = {
        "seed": SEED,
        "max_seq_len": MAX_SEQ_LEN,
        "tau_low": TAU_LOW,
        "tau_high": TAU_HIGH,
        "dataset_path": str(DATA_CSV),
        "split_sizes": {"train": len(y_train), "val": len(y_val), "test": len(y_test)},
        "vocab_size": vocab_size,
        "metrics_test_set": {
            "xgboost": xgb_metrics,
            "dnn": dnn_metrics,
            "cnn1d": cnn_metrics
        }
    }
    with (MODELS_DIR / "model_metadata.json").open("w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    # --- IN BẢNG KẾT QUẢ ---
    print("\n" + "=" * 78)
    print(f"{'MODEL':<12} | {'ACC':<8} | {'PRECISION':<10} | {'RECALL':<8} | {'F1-SCORE':<8} | {'CONFUSION MATRIX'}")
    print("=" * 78)
    for name, m in metadata["metrics_test_set"].items():
        print(f"{name.upper():<12} | {m['accuracy']:<8.4f} | {m['precision']:<10.4f} | {m['recall']:<8.4f} | {m['f1_score']:<8.4f} | {m['confusion_matrix']}")
    print("=" * 78)
    print(f"[SUCCESS] All artifacts saved to: {MODELS_DIR.resolve()}")

if __name__ == "__main__":
    main()