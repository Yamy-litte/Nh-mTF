import asyncio
import json
import logging
import math
import os
import smtplib
import time
from collections import deque
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Dict
from urllib.parse import parse_qsl

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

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
MAX_BODY_BYTES: int = WAF_CONFIG.get("max_body_bytes", 1_048_576)
UPSTREAM_TIMEOUT: float = WAF_CONFIG.get("upstream_timeout_ms", 2000) / 1000.0
ML_SERVICE_URL: str = WAF_CONFIG.get("ml_service_url", "http://127.0.0.1:8000/predict")
ML_MODEL_NAME: str = WAF_CONFIG.get("ml_model_name", "cnn1d")
ML_TIMEOUT: float = WAF_CONFIG.get("ml_timeout_ms", 500) / 1000.0
TAU_LOW: float = WAF_CONFIG.get("tau_low", 0.40)
TAU_HIGH: float = WAF_CONFIG.get("tau_high", 0.75)
REVIEW_TIMEOUT: int = WAF_CONFIG.get("review_timeout_seconds", 30)
BRUTE_FORCE_ATTEMPT_LIMIT: int = WAF_CONFIG.get("brute_force_attempt_limit", 5)
BRUTE_FORCE_WINDOW_SECONDS: int = WAF_CONFIG.get("brute_force_window_seconds", 60)
ALERTS_PATH = PROJECT_ROOT / "configs" / "alerts.env"

LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="AI-WAF Reverse Proxy", version="2.0.0")
_request_counter = 0
logger = logging.getLogger(__name__)
firewall_enabled = True
pending_requests: Dict[str, Dict[str, Any]] = {}
pending_events: Dict[str, asyncio.Event] = {}
recent_alerts = deque(maxlen=50)
failed_login_attempts: Dict[str, deque] = {}

REMEDIATION_ADVICE = {
    "SQLI": "SQL Injection: dùng prepared statement/parameterized query; không ghép dữ liệu người dùng trực tiếp vào câu SQL.",
    "XSS": "XSS: encode dữ liệu theo ngữ cảnh HTML/JavaScript, làm sạch HTML được phép và bật Content-Security-Policy phù hợp.",
    "PATH_TRAVERSAL": "Path Traversal: chuẩn hóa đường dẫn, giới hạn trong thư mục cho phép và từ chối đường dẫn thoát khỏi thư mục gốc.",
    "AUTOMATED_SCANNER": "User-Agent khớp công cụ dò quét đã biết: kiểm tra nguồn request, giới hạn tần suất endpoint nhạy cảm và bật MFA cho đăng nhập.",
    "BRUTE_FORCE": "Brute Force: giới hạn tốc độ đăng nhập, bật MFA, dùng trì hoãn hoặc khóa tạm thời có kiểm soát và cảnh báo các lần thất bại lặp lại.",
    "SUSPICIOUS": "Dữ liệu đáng ngờ: kiểm tra request và xác thực đầu vào theo allowlist trước khi xử lý.",
    "UNCLASSIFIED": "Bất thường chưa phân loại: kiểm tra endpoint và dấu hiệu; không kết luận loại tấn công chỉ dựa trên điểm AI.",
}


def remediation_for(category: str) -> str:
    return REMEDIATION_ADVICE.get(category, REMEDIATION_ADVICE["UNCLASSIFIED"])


def is_static_asset_request(method: str, path: str, query_string: str, body: bytes) -> bool:
    static_extensions = (
        ".avif", ".css", ".gif", ".ico", ".jpeg", ".jpg", ".js",
        ".png", ".svg", ".webp", ".woff", ".woff2",
    )
    return (
        method in ("GET", "HEAD")
        and (path.startswith("/assets/") or "/" in path)
        and not path.endswith("/")
        and path.lower().endswith(static_extensions)
        and not query_string
        and not body
    )


def is_benign_navigation_request(method: str, path: str, query_string: str, body: bytes) -> bool:
    return (
        method in ("GET", "HEAD")
        and path.lower() in ("", "/", "/index.html")
        and not query_string
        and not body
    )

def is_socketio_polling_request(method: str, path: str) -> bool:
    """Treat Socket.IO HTTP polling/heartbeat traffic as routine transport traffic."""
    return method in ("GET", "POST") and path.rstrip("/").lower() == "/socket.io"



def get_recent_login_failure_count(client_ip: str, now: float | None = None) -> int:
    attempts = failed_login_attempts.get(client_ip)
    if attempts is None:
        return 0
    current_time = time.monotonic() if now is None else now
    while attempts and current_time - attempts[0] >= BRUTE_FORCE_WINDOW_SECONDS:
        attempts.popleft()
    if not attempts:
        failed_login_attempts.pop(client_ip, None)
        return 0
    return len(attempts)


def record_failed_login(client_ip: str, now: float | None = None) -> None:
    current_time = time.monotonic() if now is None else now
    get_recent_login_failure_count(client_ip, current_time)
    failed_login_attempts.setdefault(client_ip, deque()).append(current_time)


def redact_sensitive_fields(value: Any) -> Any:
    sensitive_markers = ("password", "passwd", "token", "secret", "authorization", "cookie", "api_key", "apikey", "otp")
    if isinstance(value, dict):
        redacted = {}
        for key, item in value.items():
            key_text = str(key).lower().replace("-", "_")
            redacted[key] = "[REDACTED]" if any(marker in key_text for marker in sensitive_markers) else redact_sensitive_fields(item)
        return redacted
    if isinstance(value, list):
        return [redact_sensitive_fields(item) for item in value]
    return value


def build_review_request_details(client_ip: str, query_string: str, headers_dict: Dict[str, str], body_text: str) -> Dict[str, Any]:
    sensitive_markers = ("password", "passwd", "token", "secret", "authorization", "cookie", "api_key", "apikey", "otp")
    safe_query = []
    for key, value in parse_qsl(query_string, keep_blank_values=True):
        if any(marker in key.lower().replace("-", "_") for marker in sensitive_markers):
            value = "[REDACTED]"
        safe_query.append(f"{key}={value}")

    hidden_headers = {"authorization", "cookie", "set-cookie", "proxy-authorization"}
    safe_headers = []
    for key, value in headers_dict.items():
        key_lower = key.lower().replace("-", "_")
        if key_lower in hidden_headers or any(marker in key_lower for marker in sensitive_markers):
            safe_headers.append({"name": key, "value": "[REDACTED]"})
        else:
            safe_headers.append({"name": key, "value": value[:2000]})
    content_type = headers_dict.get("content-type", "")
    body_preview = body_text[:16000]
    body_truncated = len(body_text) > 16000
    if "application/json" in content_type.lower():
        try:
            body_preview = json.dumps(redact_sensitive_fields(json.loads(body_preview)), ensure_ascii=False, indent=2)
        except (ValueError, TypeError):
            body_preview = "[Không thể phân tích JSON; nội dung được ẩn để tránh lộ dữ liệu nhạy cảm.]"
    elif "application/x-www-form-urlencoded" in content_type.lower():
        fields = []
        for key, value in parse_qsl(body_preview, keep_blank_values=True):
            if any(marker in key.lower().replace("-", "_") for marker in sensitive_markers):
                value = "[REDACTED]"
            fields.append(f"{key}={value}")
        body_preview = "&".join(fields)
    elif "multipart/form-data" in content_type.lower():
        body_preview = "[Nội dung multipart/form-data được ẩn trong bản xem trước.]"
    else:
        import re
        body_preview = re.sub(
            r"(?i)(password|passwd|token|secret|authorization|api[_-]?key|otp)(\s*[=:]\s*)([^&\s,;}]+)",
            r"\1\2[REDACTED]",
            body_preview,
        )
    return {
        "client_ip": client_ip,
        "query_string": "&".join(safe_query),
        "content_type": content_type or "Không xác định",
        "headers": safe_headers,
        "body": body_preview or "(Request không có body)",
        "body_truncated": body_truncated,
    }


def load_alert_settings() -> Dict[str, str]:
    settings = dict(os.environ)
    if not ALERTS_PATH.exists():
        return settings
    with ALERTS_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            settings.setdefault(key.strip(), value.strip().strip("\"'"))
    return settings


def send_email_alert_sync(entry: Dict[str, Any]) -> None:
    settings = load_alert_settings()
    host = settings.get("WAF_SMTP_HOST", "")
    username = settings.get("WAF_SMTP_USERNAME", "")
    password = settings.get("WAF_SMTP_APP_PASSWORD", "")
    recipient = settings.get("WAF_ALERT_TO", "")
    sender = settings.get("WAF_ALERT_FROM", username)
    if not all((host, username, password, recipient, sender)):
        return

    message = EmailMessage()
    message["Subject"] = f"AI-WAF: {entry['decision']} {entry['attack_category']}"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        "AI-WAF phát hiện một request cần chú ý.\n\n"
        f"Quyết định: {entry['decision']}\n"
        f"Loại phát hiện: {entry['attack_category']}\n"
        f"Dấu hiệu: {entry['detection_evidence']}\n"
        f"Khuyến nghị: {entry.get('remediation_advice', '')}\n"
        f"Request ID: {entry['request_id']}\n"
        f"Thời điểm UTC: {entry['timestamp']}\n"
        f"Endpoint: {entry['method']} {entry['path']}\n"
        "Mở dashboard: http://localhost:4200\n"
        "\nEmail không chứa URL query, header, hoặc request body.\n"
    )
    port = int(settings.get("WAF_SMTP_PORT", "465"))
    with smtplib.SMTP_SSL(host, port, timeout=5) as smtp:
        smtp.login(username, password)
        smtp.send_message(message)


async def send_email_alert(entry: Dict[str, Any]) -> None:
    settings = load_alert_settings()
    if not any(
        settings.get(key)
        for key in ("WAF_SMTP_HOST", "WAF_SMTP_USERNAME", "WAF_SMTP_APP_PASSWORD", "WAF_ALERT_TO")
    ):
        return
    required = ("WAF_SMTP_HOST", "WAF_SMTP_USERNAME", "WAF_SMTP_APP_PASSWORD", "WAF_ALERT_TO")
    missing = [key for key in required if not settings.get(key)]
    if missing:
        logger.error("Email alerts are configured incompletely; missing: %s", ", ".join(missing))
        return
    try:
        await asyncio.to_thread(send_email_alert_sync, entry)
    except (OSError, smtplib.SMTPException, ValueError) as exc:
        logger.error("Could not send AI-WAF email alert for %s: %s", entry["request_id"], exc)


def is_local_admin_request(request: Request) -> bool:
    return request.client is not None and request.client.host in ("127.0.0.1", "::1", "testclient")


class FirewallUpdate(BaseModel):
    enabled: bool


class ReviewDecision(BaseModel):
    decision: str


@app.get("/__waf/admin/status")
async def get_firewall_status(request: Request):
    if not is_local_admin_request(request):
        raise HTTPException(status_code=403, detail="Local dashboard access only")
    return {
        "enabled": firewall_enabled,
        "tau_low": TAU_LOW,
        "tau_high": TAU_HIGH,
        "review_timeout_seconds": REVIEW_TIMEOUT,
        "pending_count": len(pending_requests),
        "brute_force_attempt_limit": BRUTE_FORCE_ATTEMPT_LIMIT,
        "brute_force_window_seconds": BRUTE_FORCE_WINDOW_SECONDS,
    }


@app.put("/__waf/admin/status")
async def update_firewall_status(payload: FirewallUpdate, request: Request):
    global firewall_enabled
    if not is_local_admin_request(request):
        raise HTTPException(status_code=403, detail="Local dashboard access only")
    firewall_enabled = payload.enabled
    if not firewall_enabled:
        for request_id, entry in list(pending_requests.items()):
            entry["review_decision"] = "ALLOW"
            pending_events[request_id].set()
    logger.warning("AI-WAF firewall %s from local dashboard", "enabled" if firewall_enabled else "disabled")
    return {"enabled": firewall_enabled}


@app.get("/__waf/admin/requests")
async def get_pending_requests(request: Request):
    if not is_local_admin_request(request):
        raise HTTPException(status_code=403, detail="Local dashboard access only")
    return {"requests": list(pending_requests.values())}


@app.get("/__waf/admin/alerts")
async def get_recent_alerts(request: Request):
    if not is_local_admin_request(request):
        raise HTTPException(status_code=403, detail="Local dashboard access only")

    # The in-memory deque is useful for live updates, but it is not durable.
    # Rebuild the history from the audit log so blocked events survive WAF restarts.
    alerts_by_id: Dict[str, Dict[str, Any]] = {}
    for entry in recent_alerts:
        request_id = entry.get("request_id")
        if request_id:
            alerts_by_id[request_id] = dict(entry)

    if LOG_PATH.exists():
        try:
            with LOG_PATH.open("r", encoding="utf-8") as audit_file:
                for line in audit_file:
                    try:
                        entry = json.loads(line)
                    except (json.JSONDecodeError, TypeError):
                        continue
                    request_id = entry.get("request_id")
                    is_detection = (
                        entry.get("decision") == "BLOCK"
                        or entry.get("review_decision") == "ALLOW"
                        or entry.get("decision_source") in ("ML_OBSERVATION_ONLY", "RULE_OBSERVATION")
                    )
                    if request_id and is_detection:
                        alerts_by_id[request_id] = {
                            **entry,
                            **alerts_by_id.get(request_id, {}),
                        }
        except OSError as exc:
            logger.error("Could not read WAF detection history: %s", exc)

    alerts = sorted(
        alerts_by_id.values(),
        key=lambda entry: entry.get("timestamp", ""),
        reverse=True,
    )
    return {"alerts": alerts[:50]}


@app.post("/__waf/admin/requests/{request_id}/decision")
async def decide_pending_request(request_id: str, payload: ReviewDecision, request: Request):
    if not is_local_admin_request(request):
        raise HTTPException(status_code=403, detail="Local dashboard access only")
    if payload.decision not in ("ALLOW", "BLOCK"):
        raise HTTPException(status_code=422, detail="Decision must be ALLOW or BLOCK")
    entry = pending_requests.get(request_id)
    event = pending_events.get(request_id)
    if entry is None or event is None:
        raise HTTPException(status_code=404, detail="Request is no longer awaiting review")
    entry["review_decision"] = payload.decision
    event.set()
    return {"request_id": request_id, "decision": payload.decision}


async def forward_to_backend(
    request: Request,
    path: str,
    query_string: str,
    body_bytes: bytes,
    headers_dict: Dict[str, str],
    decision: str,
    request_id: str,
) -> Response:
    target_url = f"{BACKEND_URL}{path}"
    if query_string:
        target_url = f"{target_url}?{query_string}"
    forward_headers = {
        k: v for k, v in headers_dict.items()
        if k.lower() not in ("host", "content-length", "connection", "accept-encoding")
    }
    forward_headers["Accept-Encoding"] = "identity"
    forward_headers["X-WAF-Decision"] = decision
    forward_headers["X-WAF-Request-ID"] = request_id
    async with httpx.AsyncClient(timeout=UPSTREAM_TIMEOUT, follow_redirects=False) as client:
        upstream_resp = await client.request(
            method=request.method,
            url=target_url,
            headers=forward_headers,
            content=body_bytes,
        )
    response_headers = {
        key: value for key, value in upstream_resp.headers.items()
        if key.lower() not in (
            "content-length", "transfer-encoding", "connection", "content-encoding", "set-cookie"
        )
    }
    response = Response(
        content=upstream_resp.content,
        status_code=upstream_resp.status_code,
        headers=response_headers,
    )
    for cookie in upstream_resp.headers.get_list("set-cookie"):
        response.headers.append("set-cookie", cookie)
    return response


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
    attack_category: str | None,
) -> Dict[str, str]:
    headers = {
        "X-WAF-Request-ID": request_id,
        "X-WAF-Decision": decision,
        "X-WAF-Score": str(attack_probability),
        "X-WAF-Source": decision_source,
        "X-WAF-Fallback": str(fallback_used).lower(),
        "X-WAF-Latency-Ms": str(total_latency_ms),
    }
    if attack_category and attack_category not in ("BENIGN", "UNINSPECTED"):
        headers["X-WAF-Category"] = attack_category
    return headers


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


@app.api_route(
    "/{full_path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"],
)
async def waf_intercept(request: Request, full_path: str):
    start_ns = time.perf_counter_ns()
    request_id = request.headers.get("x-test-request-id") or generate_request_id()
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

    method = request.method
    path = "/" + full_path if not full_path.startswith("/") else full_path
    query_string = request.url.query
    body_bytes = await request.body()
    if len(body_bytes) > MAX_BODY_BYTES:
        return JSONResponse(status_code=413, content={"detail": "Request body exceeds the demo limit."})
    body_text = body_bytes.decode("utf-8", errors="replace")
    headers_dict = dict(request.headers)
    static_asset = is_static_asset_request(method, path, query_string, body_bytes)
    benign_navigation = is_benign_navigation_request(method, path, query_string, body_bytes)
    socketio_transport = is_socketio_polling_request(method, path)
    client_ip = request.client.host if request.client else "127.0.0.1"
    is_login_request = method == "POST" and path.rstrip("/").lower() == "/rest/user/login"
    prior_login_failures = (
        get_recent_login_failure_count(client_ip)
        if firewall_enabled and is_login_request
        else 0
    )
    brute_force_block = prior_login_failures >= BRUTE_FORCE_ATTEMPT_LIMIT
    forced_detection_evidence = None

    raw_payload = build_raw_payload(method, path, query_string, body_text, headers_dict)
    canonical_payload = canonicalize_text(raw_payload, max_depth=MAX_DEPTH)
    rule_evidence = evaluate_rules(canonical_payload)
    # Authentication failures must reach the backend so the WAF can count
    # real 401 responses. Explicit attack signatures are still evaluated first
    # and continue to BLOCK before this bypass can apply.
    # Once the brute-force threshold is reached, do not classify this
    # request as an ordinary authentication attempt or let bypass logic allow it.
    login_authentication = (
        is_login_request
        and rule_evidence.decision != "BLOCK"
        and not brute_force_block
    )
    inspection_bypass = (
        (static_asset or benign_navigation or socketio_transport)
        and rule_evidence.decision == "ALLOW"
    ) or login_authentication
    if not firewall_enabled:
        decision, attack_probability, matched_rule = "ALLOW", 0.0, None
        decision_source, fallback_used, attack_category = "FIREWALL_DISABLED", False, "UNINSPECTED"
    elif brute_force_block:
        decision, attack_probability, matched_rule = "BLOCK", 0.99, "RULE-BF-002"
        decision_source, fallback_used, attack_category = "BRUTE_FORCE_RATE_LIMIT", False, "BRUTE_FORCE"
        forced_detection_evidence = (
            f"Brute Force: đã ghi nhận {prior_login_failures} lần đăng nhập thất bại "
            f"trong {BRUTE_FORCE_WINDOW_SECONDS} giây (ngưỡng {BRUTE_FORCE_ATTEMPT_LIMIT}); "
            "AI-WAF tự động chặn request đăng nhập tiếp theo."
        )
    elif inspection_bypass:
        decision, attack_probability, matched_rule = "ALLOW", 0.0, None
        decision_source = "LOGIN_AUTHENTICATION" if login_authentication else ("BENIGN_NAVIGATION" if benign_navigation else "STATIC_ASSET")
        fallback_used, attack_category = False, "BENIGN"
    else:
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

    if firewall_enabled and not inspection_bypass and not brute_force_block:
        if rule_evidence.decision == "BLOCK":
            decision = "BLOCK"
            attack_probability = max(attack_probability, rule_evidence.simulated_score)
            matched_rule = rule_evidence.matched_rule
            decision_source = "RULE_SIGNATURE"
            attack_category = rule_evidence.category
        elif rule_evidence.decision == "LOG":
            # Weak heuristic matches are observations, not proof of an attack.
            # Forward the request and retain the finding in the audit history.
            attack_probability = max(attack_probability, rule_evidence.simulated_score)
            matched_rule = rule_evidence.matched_rule
            attack_category = rule_evidence.category
            if attack_probability >= TAU_HIGH:
                # High AI risk without a definitive signature requires human review.
                decision = "LOG"
                decision_source = "RULE_RISK_REVIEW"
            else:
                decision = "ALLOW"
                decision_source = "RULE_OBSERVATION"
        else:
            # AI-only high-risk findings require human review; lower scores are observations.
            if attack_probability >= TAU_HIGH:
                decision = "LOG"
                decision_source = "ML_RISK_REVIEW"
            else:
                decision = "ALLOW"
                decision_source = "ML_OBSERVATION_ONLY"
    elif inspection_bypass and not brute_force_block:
        decision = "ALLOW"

    if firewall_enabled and not inspection_bypass and not brute_force_block:
        matched_rule = matched_rule or rule_evidence.matched_rule
        if rule_evidence.category != "BENIGN":
            attack_category = rule_evidence.category
        elif attack_probability >= TAU_LOW and not attack_category:
            attack_category = "UNCLASSIFIED"
    elif inspection_bypass and not brute_force_block:
        matched_rule = None
    if not firewall_enabled:
        detection_evidence = "Inspection bypassed because firewall is disabled"
    elif inspection_bypass and benign_navigation:
        detection_evidence = "Benign page navigation; skipped AI classification"
    elif inspection_bypass and static_asset:
        detection_evidence = "Tài nguyên tĩnh hợp lệ; bỏ qua phân loại AI"
    elif inspection_bypass and socketio_transport:
        detection_evidence = "Lưu lượng Socket.IO polling/heartbeat; bỏ qua phân loại AI"
    elif inspection_bypass and login_authentication:
        detection_evidence = (
            "Request xác thực đăng nhập không khớp chữ ký tấn công; chuyển đến backend "
            "để xác thực. AI-WAF chỉ ghi nhận lần đăng nhập thất bại khi backend trả HTTP 401 "
            "và tự động chặn khi đạt ngưỡng Brute Force."
        )
    elif forced_detection_evidence:
        detection_evidence = forced_detection_evidence
    elif matched_rule and rule_evidence.matched_indicator:
        detection_evidence = f"{matched_rule}: {rule_evidence.matched_indicator}"
    elif decision_source in ("ML_RISK_REVIEW", "RULE_RISK_REVIEW"):
        detection_evidence = (
            f"Điểm nguy cơ {attack_probability:.0%} đạt ngưỡng cần duyệt thủ công "
            f"({TAU_HIGH:.0%}); không có chữ ký tấn công rõ ràng khớp. Request được giữ lại, chưa chuyển đến backend."
        )
    elif decision_source == "ML_OBSERVATION_ONLY":
        detection_evidence = (
            f"AI ghi nhận điểm bất thường {attack_probability:.0%}, nhưng không có chữ ký tấn công khớp; "
            "request được cho phép và lưu log để theo dõi."
        )
    elif decision_source == "RULE_OBSERVATION" and matched_rule:
        detection_evidence = f"Dấu hiệu heuristic {matched_rule} ({rule_evidence.matched_indicator}); chưa đủ căn cứ chặn, request được cho phép."
    else:
        detection_evidence = "Không phát hiện chữ ký tấn công."
    if attack_category not in ("BENIGN", "UNINSPECTED", None):
        remediation_advice = remediation_for(attack_category)
    else:
        remediation_advice = ""

    audit_entry = {
        "request_id": request_id,
        "timestamp": timestamp,
        "method": method,
        "path": path,
        "attack_probability": attack_probability,
        "matched_rule": matched_rule,
        "attack_category": attack_category,
        "detection_evidence": detection_evidence,
        "remediation_advice": remediation_advice,
        "decision_source": decision_source,
        "fallback_used": fallback_used,
    }

    if firewall_enabled and decision == "BLOCK":
        total_latency_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000, 2)
        audit_entry.update(
            decision="BLOCK",
            http_status_returned=403,
            total_waf_latency_ms=total_latency_ms,
            request_details=build_review_request_details(client_ip, query_string, headers_dict, body_text),
        )
        write_audit_log(audit_entry)
        recent_alerts.appendleft(audit_entry)
        asyncio.create_task(send_email_alert({**audit_entry, "detection_evidence": detection_evidence}))
        return JSONResponse(
            status_code=403,
            content={
                "waf_status": "BLOCKED",
                "request_id": request_id,
                "decision": "BLOCK",
                "matched_rule": matched_rule,
                "category": attack_category,
                "detection_evidence": detection_evidence,
                "remediation_advice": remediation_advice,
                "message": "Request rejected by AI-WAF.",
            },
            headers=decision_headers(
                request_id,
                decision,
                attack_probability,
                decision_source,
                fallback_used,
                total_latency_ms,
                attack_category,
            ),
        )

    if firewall_enabled and decision == "LOG":
        entry = {
            **audit_entry,
            "request_details": build_review_request_details(client_ip, query_string, headers_dict, body_text),
            "expires_at": (datetime.now(timezone.utc).timestamp() + REVIEW_TIMEOUT),
        }
        event = asyncio.Event()
        pending_requests[request_id] = entry
        pending_events[request_id] = event
        asyncio.create_task(send_email_alert({**entry, "decision": "REVIEW_REQUIRED"}))
        try:
            await asyncio.wait_for(event.wait(), timeout=REVIEW_TIMEOUT)
            decision = entry["review_decision"]
        except asyncio.TimeoutError:
            decision = "BLOCK"
            logger.warning("Review timed out; blocking request %s", request_id)
        finally:
            pending_requests.pop(request_id, None)
            pending_events.pop(request_id, None)

        if decision == "BLOCK":
            total_latency_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000, 2)
            audit_entry.update(
                decision="BLOCK",
                http_status_returned=403,
                total_waf_latency_ms=total_latency_ms,
                review_decision=entry.get("review_decision", "TIMEOUT"),
                request_details=build_review_request_details(client_ip, query_string, headers_dict, body_text),
            )
            write_audit_log(audit_entry)
            recent_alerts.appendleft(audit_entry)
            if entry.get("review_decision") is None:
                asyncio.create_task(send_email_alert({**audit_entry, "decision": "BLOCK_TIMEOUT"}))
            return JSONResponse(
                status_code=403,
                content={
                    "waf_status": "BLOCKED",
                    "request_id": request_id,
                    "decision": "BLOCK",
                    "category": attack_category,
                    "detection_evidence": detection_evidence,
                    "remediation_advice": remediation_advice,
                    "message": "Request blocked by dashboard decision or review timeout.",
                },
                headers=decision_headers(
                    request_id, "BLOCK", attack_probability, decision_source,
                    fallback_used, total_latency_ms, attack_category,
                ),
            )
        audit_entry["review_decision"] = "ALLOW"

    try:
        upstream_response = await forward_to_backend(
            request, path, query_string, body_bytes, headers_dict, decision, request_id
        )
    except httpx.RequestError as exc:
        total_latency_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000, 2)
        audit_entry.update(decision=decision, http_status_returned=502, total_waf_latency_ms=total_latency_ms)
        write_audit_log(audit_entry)
        return JSONResponse(
            status_code=502,
            content={"waf_status": "UPSTREAM_ERROR", "detail": str(exc)},
        )

    total_latency_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000, 2)
    if firewall_enabled and is_login_request:
        if upstream_response.status_code == 401:
            record_failed_login(client_ip)
        elif 200 <= upstream_response.status_code < 300:
            failed_login_attempts.pop(client_ip, None)

    audit_entry.update(
        decision=decision,
        http_status_returned=upstream_response.status_code,
        total_waf_latency_ms=total_latency_ms,
    )
    write_audit_log(audit_entry)
    if (
        audit_entry.get("review_decision") == "ALLOW"
        or decision_source in ("ML_OBSERVATION_ONLY", "RULE_OBSERVATION")
    ):
        recent_alerts.appendleft({**audit_entry, "request_details": build_review_request_details(client_ip, query_string, headers_dict, body_text)})

    upstream_response.headers.update(
        decision_headers(
            request_id,
            decision,
            attack_probability,
            decision_source,
            fallback_used,
            total_latency_ms,
            attack_category,
        )
    )
    return upstream_response
