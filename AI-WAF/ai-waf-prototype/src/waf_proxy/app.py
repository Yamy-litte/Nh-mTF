import json
import logging
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from src.common.parser import build_raw_payload, canonicalize_text
from src.common.rule_engine import evaluate_rules


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "configs" / "waf_config.json"
with CONFIG_PATH.open("r", encoding="utf-8") as f:
    WAF_CONFIG: Dict[str, Any] = json.load(f)

BACKEND_URL: str = WAF_CONFIG["backend_url"]
LOG_PATH = Path(WAF_CONFIG["audit_log_path"])
if not LOG_PATH.is_absolute():
    LOG_PATH = PROJECT_ROOT / LOG_PATH
MAX_DEPTH: int = WAF_CONFIG.get("canonicalization_max_depth", 2)
UPSTREAM_TIMEOUT: float = WAF_CONFIG.get("upstream_timeout_ms", 2000) / 1000.0
ML_SERVICE_URL: str = WAF_CONFIG.get("ml_service_url", "http://127.0.0.1:8000/predict")
ML_MODEL_NAME: str = WAF_CONFIG.get("ml_model_name", "cnn1d")
ML_TIMEOUT: float = WAF_CONFIG.get("ml_timeout_ms", 500) / 1000.0

LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="AI-WAF Reverse Proxy", version="2.0.0")
_request_counter = 0
logger = logging.getLogger(__name__)


def generate_request_id() -> str:
    global _request_counter
    _request_counter += 1
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"req-{date_part}-{_request_counter:06d}"


def write_audit_log(entry: Dict[str, Any]) -> None:
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def decision_headers(
    request_id: str,
    decision: str,
    attack_probability: float,
    decision_source: str,
    fallback_used: bool,
    total_latency_ms: float,
) -> Dict[str, str]:
    return {
        "X-WAF-Request-ID": request_id,
        "X-WAF-Decision": decision,
        "X-WAF-Score": str(attack_probability),
        "X-WAF-Source": decision_source,
        "X-WAF-Fallback": str(fallback_used).lower(),
        "X-WAF-Latency-Ms": str(total_latency_ms),
    }


async def inspect_with_ml_or_fallback(
    request_id: str,
    client_ip: str,
    method: str,
    path: str,
    raw_payload: str,
    canonical_payload: str,
    config: Dict[str, Any],
):
    mode = config.get("mode", "RULE_V1")
    if mode != "ML_V2":
        res = evaluate_rules(canonical_payload)
        return res.decision, res.simulated_score, res.matched_rule, "RULE_V1", False, res.category

    ml_url = config.get("ml_service_url", "http://127.0.0.1:8000/predict")
    timeout_sec = config.get("ml_timeout_ms", 500) / 1000.0
    payload = {
        "request_id": request_id,
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "client_ip": client_ip,
        "method": method,
        "path": path,
        "raw_payload": raw_payload,
        "canonical_payload": canonical_payload,
        "model_name": config.get("ml_model_name", "cnn1d"),
    }
    try:
        async with httpx.AsyncClient(timeout=timeout_sec) as client:
            resp = await client.post(ml_url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, dict):
            raise ValueError("ML service response must be a JSON object")
        decision = data["decision"]
        attack_probability = float(data["attack_probability"])
        matched_rule = data.get("matched_rule")
        if (
            decision not in ("ALLOW", "LOG", "BLOCK")
            or not math.isfinite(attack_probability)
            or not 0.0 <= attack_probability <= 1.0
            or (matched_rule is not None and not isinstance(matched_rule, str))
        ):
            raise ValueError("ML service response contains invalid prediction fields")
        return decision, attack_probability, matched_rule, "ML_MODEL", False, None
    except (httpx.RequestError, httpx.HTTPStatusError, ValueError, KeyError, TypeError) as exc:
        logger.warning("ML inference failed; using rule fallback: %s", exc)
        res = evaluate_rules(canonical_payload)
        return res.decision, res.simulated_score, res.matched_rule, "FALLBACK_RULE", True, res.category


@app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def waf_intercept(request: Request, full_path: str):
    start_ns = time.perf_counter_ns()
    request_id = request.headers.get("x-test-request-id") or generate_request_id()
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

    method = request.method
    path = "/" + full_path if not full_path.startswith("/") else full_path
    query_string = request.url.query
    body_bytes = await request.body()
    body_text = body_bytes.decode("utf-8", errors="replace")
    headers_dict = dict(request.headers)

    raw_payload = build_raw_payload(method, path, query_string, body_text, headers_dict)
    canonical_payload = canonicalize_text(raw_payload, max_depth=MAX_DEPTH)
    (
        decision,
        attack_probability,
        matched_rule,
        decision_source,
        fallback_used,
        attack_category,
    ) = await inspect_with_ml_or_fallback(
        request_id,
        request.client.host if request.client else "127.0.0.1",
        method,
        path,
        raw_payload,
        canonical_payload,
        WAF_CONFIG,
    )

    if decision == "BLOCK":
        total_latency_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000, 2)
        audit_entry = {
            "request_id": request_id,
            "timestamp": timestamp,
            "method": method,
            "path": path,
            "decision": "BLOCK",
            "http_status_returned": 403,
            "attack_probability": attack_probability,
            "matched_rule": matched_rule,
            "attack_category": attack_category,
            "decision_source": decision_source,
            "fallback_used": fallback_used,
            "total_waf_latency_ms": total_latency_ms,
        }
        write_audit_log(audit_entry)

        return JSONResponse(
            status_code=403,
            content={
                "waf_status": "BLOCKED",
                "request_id": request_id,
                "decision": "BLOCK",
                "matched_rule": matched_rule,
                "category": attack_category,
                "message": "Request rejected by AI-WAF.",
            },
            headers=decision_headers(
                request_id,
                decision,
                attack_probability,
                decision_source,
                fallback_used,
                total_latency_ms,
            ),
        )

    target_url = f"{BACKEND_URL}{path}"
    if query_string:
        target_url = f"{target_url}?{query_string}"

    forward_headers = {
        k: v
        for k, v in headers_dict.items()
        if k.lower() not in ("host", "content-length")
    }
    forward_headers["X-WAF-Decision"] = decision
    forward_headers["X-WAF-Request-ID"] = request_id

    try:
        async with httpx.AsyncClient(timeout=UPSTREAM_TIMEOUT) as client:
            upstream_resp = await client.request(
                method=method,
                url=target_url,
                headers=forward_headers,
                content=body_bytes,
            )
        status_code = upstream_resp.status_code
        resp_content = upstream_resp.content
        resp_media_type = upstream_resp.headers.get("content-type", "application/json")
    except httpx.RequestError as exc:
        total_latency_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000, 2)
        write_audit_log(
            {
                "request_id": request_id,
                "timestamp": timestamp,
                "method": method,
                "path": path,
                "decision": decision,
                "http_status_returned": 502,
                "attack_probability": attack_probability,
                "matched_rule": matched_rule,
                "attack_category": attack_category,
                "decision_source": decision_source,
                "fallback_used": fallback_used,
                "total_waf_latency_ms": total_latency_ms,
            }
        )
        return JSONResponse(
            status_code=502,
            content={"waf_status": "UPSTREAM_ERROR", "detail": str(exc)},
        )

    total_latency_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000, 2)
    audit_entry = {
        "request_id": request_id,
        "timestamp": timestamp,
        "method": method,
        "path": path,
        "decision": decision,
        "http_status_returned": status_code,
        "attack_probability": attack_probability,
        "matched_rule": matched_rule,
        "attack_category": attack_category,
        "decision_source": decision_source,
        "fallback_used": fallback_used,
        "total_waf_latency_ms": total_latency_ms,
    }
    write_audit_log(audit_entry)

    return Response(
        content=resp_content,
        status_code=status_code,
        media_type=resp_media_type,
        headers=decision_headers(
            request_id,
            decision,
            attack_probability,
            decision_source,
            fallback_used,
            total_latency_ms,
        ),
    )
