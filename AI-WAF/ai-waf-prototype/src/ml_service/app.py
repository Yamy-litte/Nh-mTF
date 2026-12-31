import os
import time
import math
from pathlib import Path
from typing import Optional

import joblib
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="AI-WAF ML Inference Service", version="2.0")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS_DIR = os.path.join(BASE_DIR, "models")
MODEL_PATH = Path(MODELS_DIR) / "ai_waf_pipeline.joblib"

TAU_LOW = 0.40
TAU_HIGH = 0.75
MODEL = None


def map_decision(prob: float) -> str:
    if prob < TAU_LOW:
        return "ALLOW"
    elif prob < TAU_HIGH:
        return "LOG"
    else:
        return "BLOCK"


@app.on_event("startup")
def load_models():
    global MODEL
    if MODEL_PATH.exists():
        MODEL = joblib.load(MODEL_PATH)
        print(f"[ML-SERVICE] Loaded scikit-learn pipeline from {MODEL_PATH}")
    else:
        print(f"[ML-SERVICE] Model not found at {MODEL_PATH}; inference is unavailable")


class PredictRequest(BaseModel):
    request_id: str
    timestamp: str
    client_ip: str = "127.0.0.1"
    method: str
    path: str
    raw_payload: str
    canonical_payload: str
    model_name: Optional[str] = "sklearn_tfidf"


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
        "model_loaded": MODEL is not None,
        "model_name": "sklearn_tfidf",
    }


@app.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    t0 = time.perf_counter()
    model_choice = (req.model_name or "sklearn_tfidf").lower()
    text = req.canonical_payload or ""

    if model_choice != "sklearn_tfidf":
        raise HTTPException(status_code=400, detail=f"Unsupported model_name: {model_choice}")
    if MODEL is None:
        raise HTTPException(status_code=503, detail="scikit-learn model not loaded")
    try:
        prob = float(MODEL.predict_proba([text])[0][1])
    except (AttributeError, IndexError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=500, detail="Model returned an invalid prediction") from exc

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    if not math.isfinite(prob) or not 0.0 <= prob <= 1.0:
        raise HTTPException(status_code=500, detail="Model returned an invalid probability")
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
