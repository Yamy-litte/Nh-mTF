import asyncio
import os
import tempfile
import unittest
from collections import deque
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from fastapi import Response
from httpx import ASGITransport

from src.waf_proxy import app as waf


class WafReviewFlowTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.previous_enabled = waf.firewall_enabled
        self.previous_timeout = waf.REVIEW_TIMEOUT
        self.previous_log_path = waf.LOG_PATH
        self.previous_alerts = list(waf.recent_alerts)
        self.previous_login_failures = {
            ip: list(attempts) for ip, attempts in waf.failed_login_attempts.items()
        }
        self.original_inspect = waf.inspect_with_ml_or_fallback
        self.original_forward = waf.forward_to_backend
        self.audit_dir = tempfile.TemporaryDirectory()
        waf.LOG_PATH = Path(self.audit_dir.name) / "audit.jsonl"
        waf.firewall_enabled = True
        waf.REVIEW_TIMEOUT = 30
        waf.pending_requests.clear()
        waf.pending_events.clear()
        waf.recent_alerts.clear()
        waf.failed_login_attempts.clear()
        self.inspect = patch.object(
            waf,
            "inspect_with_ml_or_fallback",
            new=AsyncMock(return_value=("LOG", 0.55, None, "ML_MODEL", False, None)),
        )
        self.forward = patch.object(
            waf,
            "forward_to_backend",
            new=AsyncMock(return_value=Response(content="upstream", status_code=200)),
        )
        self.inspect_mock = self.inspect.start()
        self.forward_mock = self.forward.start()
        self.client = httpx.AsyncClient(
            transport=ASGITransport(app=waf.app),
            base_url="http://127.0.0.1",
        )

    async def asyncTearDown(self):
        await self.client.aclose()
        self.inspect.stop()
        self.forward.stop()
        waf.firewall_enabled = self.previous_enabled
        waf.REVIEW_TIMEOUT = self.previous_timeout
        waf.LOG_PATH = self.previous_log_path
        waf.recent_alerts.clear()
        waf.recent_alerts.extend(self.previous_alerts)
        waf.failed_login_attempts.clear()
        waf.failed_login_attempts.update(
            {ip: deque(attempts) for ip, attempts in self.previous_login_failures.items()}
        )
        self.audit_dir.cleanup()
        waf.pending_requests.clear()
        waf.pending_events.clear()

    async def test_reviewed_request_is_forwarded_only_after_allow(self):
        request_task = asyncio.create_task(self.client.get("/search?q=review"))
        for _ in range(20):
            if waf.pending_requests:
                break
            await asyncio.sleep(0.005)
        self.assertEqual(len(waf.pending_requests), 1)
        request_id = next(iter(waf.pending_requests))

        decision_response = await self.client.post(
            f"/__waf/admin/requests/{request_id}/decision",
            json={"decision": "ALLOW"},
        )
        self.assertEqual(decision_response.status_code, 200)
        response = await request_task

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["x-waf-decision"], "ALLOW")
        self.forward_mock.assert_awaited_once()
        alerts_response = await self.client.get("/__waf/admin/alerts")
        alert = alerts_response.json()["alerts"][0]
        self.assertEqual(alert["decision"], "ALLOW")
        self.assertEqual(alert["review_decision"], "ALLOW")

    async def test_suspicious_rule_is_sent_for_user_review_even_with_low_model_score(self):
        self.inspect_mock.return_value = ("ALLOW", 0.10, None, "ML_MODEL", False, None)
        request_task = asyncio.create_task(
            self.client.get("/rest/products/search?q=select%20name%20from%20products")
        )
        for _ in range(20):
            if waf.pending_requests:
                break
            await asyncio.sleep(0.005)

        self.assertEqual(len(waf.pending_requests), 1)
        request_id, entry = next(iter(waf.pending_requests.items()))
        self.assertEqual(entry["decision_source"], "RULE_REVIEW")
        self.assertEqual(entry["attack_category"], "SUSPICIOUS")
        self.assertIn("select name from", entry["detection_evidence"])
        self.forward_mock.assert_not_awaited()

        decision_response = await self.client.post(
            f"/__waf/admin/requests/{request_id}/decision",
            json={"decision": "ALLOW"},
        )
        response = await request_task

        self.assertEqual(decision_response.status_code, 200)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["x-waf-decision"], "ALLOW")
        self.assertEqual(response.headers["x-waf-source"], "RULE_REVIEW")
        self.assertEqual(response.headers["x-waf-category"], "SUSPICIOUS")
        self.forward_mock.assert_awaited_once()

    async def test_backend_is_asked_for_uncompressed_response(self):
        request = waf.Request(
            {
                "type": "http",
                "asgi": {"version": "3.0"},
                "http_version": "1.1",
                "method": "GET",
                "scheme": "http",
                "path": "/",
                "raw_path": b"/",
                "query_string": b"",
                "headers": [(b"accept-encoding", b"gzip, br, zstd")],
                "client": ("127.0.0.1", 12345),
                "server": ("127.0.0.1", 8080),
            }
        )
        client = AsyncMock()
        client.request.return_value = httpx.Response(200, content=b"<html></html>")
        client_context = MagicMock()
        client_context.__aenter__ = AsyncMock(return_value=client)
        client_context.__aexit__ = AsyncMock(return_value=None)

        with patch.object(waf.httpx, "AsyncClient", return_value=client_context):
            await self.original_forward(
                request, "/", "", b"", dict(request.headers), "ALLOW", "req-test"
            )

        forwarded_headers = client.request.await_args.kwargs["headers"]
        self.assertEqual(forwarded_headers["Accept-Encoding"], "identity")

    async def test_review_timeout_blocks_instead_of_forwarding(self):
        waf.REVIEW_TIMEOUT = 0.01
        response = await self.client.get("/search?q=unreviewed")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["decision"], "BLOCK")
        self.forward_mock.assert_not_awaited()

    async def test_high_confidence_attack_is_blocked_automatically(self):
        self.inspect_mock.return_value = ("BLOCK", 0.91, None, "ML_MODEL", False, None)
        response = await self.client.get("/search?q=high-risk")
        alerts_response = await self.client.get("/__waf/admin/alerts")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.headers["x-waf-decision"], "BLOCK")
        self.forward_mock.assert_not_awaited()
        self.assertEqual(alerts_response.status_code, 200)
        alert = alerts_response.json()["alerts"][0]
        self.assertEqual(alert["decision"], "BLOCK")
        self.assertEqual(alert["attack_probability"], 0.91)
        self.assertEqual(alert["request_id"], response.headers["x-waf-request-id"])

    async def test_explicit_login_sqli_signature_overrides_borderline_ml_score(self):
        response = await self.client.post(
            "/rest/user/login",
            json={"email": "' OR 1=1--", "password": "x"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["category"], "SQLI")
        self.assertIn("' or 1=1--", response.json()["detection_evidence"])
        self.assertIn("prepared statement", response.json()["remediation_advice"])
        self.inspect_mock.assert_awaited_once()
        self.forward_mock.assert_not_awaited()

    async def test_static_product_assets_do_not_enter_ml_review_queue(self):
        response = await self.client.get(
            "/assets/public/images/products/sample.avif"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["x-waf-source"], "STATIC_ASSET")
        self.inspect_mock.assert_not_awaited()
        self.assertEqual(len(waf.pending_requests), 0)

    async def test_juice_shop_home_page_is_forwarded_without_ml_false_positive(self):
        response = await self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["x-waf-source"], "BENIGN_NAVIGATION")
        self.inspect_mock.assert_not_awaited()
        self.forward_mock.assert_awaited_once()
        self.assertEqual(len(waf.pending_requests), 0)

    async def test_index_page_is_forwarded_without_ml_false_positive(self):
        response = await self.client.get("/index.html")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["x-waf-source"], "BENIGN_NAVIGATION")
        self.inspect_mock.assert_not_awaited()
        self.forward_mock.assert_awaited_once()

    async def test_frontend_bundle_asset_is_forwarded_without_ml_review(self):
        response = await self.client.get("/main.js")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["x-waf-source"], "STATIC_ASSET")
        self.inspect_mock.assert_not_awaited()
        self.forward_mock.assert_awaited_once()

    async def test_scanner_header_on_static_asset_is_still_inspected(self):
        response = await self.client.get(
            "/main.js",
            headers={"User-Agent": "sqlmap/1.8"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["category"], "AUTOMATED_SCANNER")
        self.inspect_mock.assert_awaited_once()

    async def test_custom_header_sqli_on_navigation_is_still_inspected(self):
        response = await self.client.get(
            "/",
            headers={"X-Custom-Debug": "' OR 1=1--"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["category"], "SQLI")
        self.inspect_mock.assert_awaited_once()

    async def test_static_asset_path_with_attack_query_is_still_inspected(self):
        response = await self.client.get(
            "/assets/public/images/products/sample.avif?q=1%27%20OR%201%3D1--"
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["category"], "SQLI")
        self.inspect_mock.assert_awaited_once()

    async def test_xss_signature_is_blocked_with_specific_evidence_and_advice(self):
        response = await self.client.get(
            "/rest/products/search?q=%3Csvg%20onload%3Dalert(1)%3E"
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["category"], "XSS")
        self.assertIn("onload=", response.json()["detection_evidence"])
        self.assertIn("encode", response.json()["remediation_advice"])
        self.forward_mock.assert_not_awaited()

    async def test_single_parent_traversal_is_blocked_as_path_traversal(self):
        response = await self.client.get(
            "/rest/files/download?file=../etc/passwd"
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["category"], "PATH_TRAVERSAL")
        self.assertIn("../", response.json()["detection_evidence"])
        self.assertIn("thư mục", response.json()["remediation_advice"])
        self.forward_mock.assert_not_awaited()

    async def test_known_scanner_user_agent_is_classified_with_evidence(self):
        response = await self.client.get(
            "/api/Products",
            headers={"User-Agent": "sqlmap/1.8"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["category"], "AUTOMATED_SCANNER")
        self.assertIn("sqlmap", response.json()["detection_evidence"])
        self.assertIn("User-Agent", response.json()["remediation_advice"])
        self.forward_mock.assert_not_awaited()

    async def test_five_failed_logins_block_the_next_attempt_as_brute_force(self):
        self.inspect_mock.return_value = ("ALLOW", 0.1, None, "ML_MODEL", False, None)
        self.forward_mock.return_value = Response(status_code=401)
        login_body = {"email": "victim@example.com", "password": "wrong"}

        for _ in range(waf.BRUTE_FORCE_ATTEMPT_LIMIT):
            response = await self.client.post("/rest/user/login", json=login_body)
            self.assertEqual(response.status_code, 401)

        self.inspect_mock.reset_mock()
        self.forward_mock.reset_mock()
        response = await self.client.post("/rest/user/login", json=login_body)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.headers["x-waf-decision"], "BLOCK")
        self.assertEqual(response.headers["x-waf-source"], "BRUTE_FORCE_RATE_LIMIT")
        self.assertEqual(response.json()["category"], "BRUTE_FORCE")
        self.assertIn("5 failed login attempts", response.json()["detection_evidence"])
        self.assertIn("MFA", response.json()["remediation_advice"])
        self.inspect_mock.assert_not_awaited()
        self.forward_mock.assert_not_awaited()

        # A brute-force block must appear in Detection History, even after
        # the in-memory alert cache is cleared (simulating a WAF restart).
        waf.recent_alerts.clear()
        alerts_response = await self.client.get("/__waf/admin/alerts")
        self.assertEqual(alerts_response.status_code, 200)
        alerts = alerts_response.json()["alerts"]
        brute_force_alert = next(
            alert for alert in alerts
            if alert["request_id"] == response.headers["x-waf-request-id"]
        )
        self.assertEqual(brute_force_alert["decision"], "BLOCK")
        self.assertEqual(brute_force_alert["attack_category"], "BRUTE_FORCE")
        self.assertEqual(brute_force_alert["http_status_returned"], 403)

    async def test_successful_login_clears_failed_login_counter(self):
        self.inspect_mock.return_value = ("ALLOW", 0.1, None, "ML_MODEL", False, None)
        self.forward_mock.return_value = Response(status_code=401)
        for _ in range(2):
            await self.client.post(
                "/rest/user/login",
                json={"email": "victim@example.com", "password": "wrong"},
            )

        self.forward_mock.return_value = Response(status_code=200)
        success = await self.client.post(
            "/rest/user/login",
            json={"email": "victim@example.com", "password": "correct"},
        )

        self.assertEqual(success.status_code, 200)
        self.assertNotIn("127.0.0.1", waf.failed_login_attempts)

    async def test_firewall_off_bypasses_inspection_and_forwards(self):
        await self.client.put("/__waf/admin/status", json={"enabled": False})
        response = await self.client.get("/search?q=uninspected")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["x-waf-source"], "FIREWALL_DISABLED")
        self.inspect_mock.assert_not_awaited()
        self.forward_mock.assert_awaited_once()

    async def test_disabling_firewall_releases_requests_waiting_for_review(self):
        request_task = asyncio.create_task(self.client.get("/search?q=queued"))
        for _ in range(20):
            if waf.pending_requests:
                break
            await asyncio.sleep(0.005)
        self.assertEqual(len(waf.pending_requests), 1)

        await self.client.put("/__waf/admin/status", json={"enabled": False})
        response = await request_task

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["x-waf-decision"], "ALLOW")
        self.forward_mock.assert_awaited_once()

    async def test_remote_client_cannot_use_dashboard_controls(self):
        remote_client = httpx.AsyncClient(
            transport=ASGITransport(app=waf.app, client=("203.0.113.10", 12345)),
            base_url="http://waf.local",
        )
        try:
            response = await remote_client.put(
                "/__waf/admin/status", json={"enabled": False}
            )
        finally:
            await remote_client.aclose()
        self.assertEqual(response.status_code, 403)

    async def test_ml_failure_uses_rule_fallback(self):
        decision = await self.original_inspect(
            "test-request",
            "127.0.0.1",
            "GET",
            "/search",
            "",
            "[uri] /search?q=1 union select password from users [body] [hdr]",
            {
                "mode": "ML_V2",
                "ml_service_url": "http://127.0.0.1:1/predict",
                "ml_timeout_ms": 50,
                "ml_model_name": "sklearn_tfidf",
            },
        )
        self.assertEqual(decision[0], "BLOCK")
        self.assertEqual(decision[3], "FALLBACK_RULE")
        self.assertTrue(decision[4])

    async def test_email_alert_excludes_query_and_request_body(self):
        entry = {
            "decision": "BLOCK",
            "attack_category": "SQLI",
            "detection_evidence": "RULE-SQLI-001",
            "request_id": "req-test",
            "timestamp": "2026-12-31T00:00:00Z",
            "method": "POST",
            "path": "/login",
            "query": "secret-query",
            "request_body": "secret-body",
        }
        smtp_settings = {
            "WAF_SMTP_HOST": "smtp.gmail.com",
            "WAF_SMTP_PORT": "465",
            "WAF_SMTP_USERNAME": "demo@example.com",
            "WAF_SMTP_APP_PASSWORD": "not-a-real-secret",
            "WAF_ALERT_FROM": "demo@example.com",
            "WAF_ALERT_TO": "alert@example.com",
        }
        with patch.dict(os.environ, smtp_settings), patch.object(waf.smtplib, "SMTP_SSL") as smtp:
            waf.send_email_alert_sync(entry)
        sent_message = smtp.return_value.__enter__.return_value.send_message.call_args.args[0]
        body = sent_message.get_content()
        self.assertIn("req-test", body)
        self.assertIn("RULE-SQLI-001", body)
        self.assertNotIn("secret-query", body)
        self.assertNotIn("secret-body", body)


if __name__ == "__main__":
    unittest.main()
