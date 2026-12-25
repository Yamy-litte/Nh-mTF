import json
from pathlib import Path

import httpx


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WAF_BASE_URL = "http://127.0.0.1:8080"
FIXTURES_PATH = PROJECT_ROOT / "fixtures" / "request_fixtures.json"
LOG_PATH = PROJECT_ROOT / "logs" / "waf_audit.jsonl"


def main():
    if LOG_PATH.exists():
        LOG_PATH.unlink()

    with FIXTURES_PATH.open("r", encoding="utf-8") as f:
        fixtures = json.load(f)

    print("=" * 126)
    print(
        f"{'ID':<8} | {'METHOD':<6} | {'PATH':<10} | {'EXPECTED':<8} | {'ACTUAL':<8} | "
        f"{'SCORE':<7} | {'SOURCE':<13} | {'FALLBACK':<8} | {'HTTP':<5} | {'STATUS'}"
    )
    print("=" * 126)

    passed = 0
    with httpx.Client(base_url=WAF_BASE_URL, timeout=5.0) as client:
        for item in fixtures:
            fid = item["fixture_id"]
            method = item["method"]
            path = item["path"]
            query = item.get("query", "")
            url = f"{path}?{query}" if query else path
            headers = dict(item.get("headers", {}))
            headers["X-Test-Request-ID"] = fid
            body = item.get("body", "")

            resp = client.request(
                method=method,
                url=url,
                headers=headers,
                content=body.encode("utf-8") if body else None,
            )

            if resp.status_code == 403:
                actual_decision = "BLOCK"
            else:
                actual_decision = resp.headers.get("X-WAF-Decision", "UNKNOWN")
            score = resp.headers.get("X-WAF-Score", "-")
            source = resp.headers.get("X-WAF-Source", "-")
            fallback = resp.headers.get("X-WAF-Fallback", "-")

            is_ok = actual_decision == item["expected_decision"]
            if is_ok:
                passed += 1
            status_str = "PASS" if is_ok else "FAIL"

            print(
                f"{fid:<8} | {method:<6} | {path:<10} | {item['expected_decision']:<8} | "
                f"{actual_decision:<8} | {score:<7} | {source:<13} | {fallback:<8} | "
                f"{resp.status_code:<5} | {status_str}"
            )

    print("=" * 126)
    print(f"Summary: {passed}/{len(fixtures)} fixtures matched expected Tri-Zone decisions.")
    if LOG_PATH.exists():
        print(f"Audit log: {LOG_PATH}")
    else:
        print(f"ERROR: WAF did not create the audit log at {LOG_PATH}.", flush=True)


if __name__ == "__main__":
    main()
