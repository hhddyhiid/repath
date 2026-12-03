import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

os.environ["REPATH_QUIET"] = "1"

from app.server import RateLimiter, client_key, create_server  # noqa: E402
from app.service import RepathService  # noqa: E402
from app.store import Store  # noqa: E402


class ApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.service = RepathService(store=Store(os.path.join(cls.tmp.name, "api.db")))
        cls.server = create_server("127.0.0.1", 0, cls.service)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.service.store.close()
        cls.tmp.cleanup()

    # ------------------------------------------------------------- helpers
    def get(self, path: str):
        url = f"http://127.0.0.1:{self.port}{path}"
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.status, response.headers, response.read()

    def get_json(self, path: str):
        status, _headers, body = self.get(path)
        return status, json.loads(body.decode("utf-8"))

    def post_json(self, path: str, payload: dict | None = None, raw: bytes | None = None):
        url = f"http://127.0.0.1:{self.port}{path}"
        data = raw if raw is not None else json.dumps(payload or {}).encode("utf-8")
        request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8") or "{}")


class HealthTests(ApiTestCase):
    def test_health_endpoint(self):
        status, payload = self.get_json("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")
        self.assertGreater(payload["model_samples"], 250)

    def test_catalog_endpoint(self):
        status, payload = self.get_json("/api/catalog")
        self.assertEqual(status, 200)
        self.assertEqual(len(payload["profiles"]), 3)
        self.assertEqual(payload["rules_version"], "2026-12-03.6")

    def test_demo_items_endpoint(self):
        status, payload = self.get_json("/api/demo")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(payload["items"]), 5)

    def test_index_page_is_served(self):
        status, headers, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn(b"Repath", body)

    def test_korean_language_pack_is_served(self):
        status, headers, body = self.get("/i18n.js")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers["Content-Type"])
        self.assertIn("분리배출", body.decode("utf-8"))

    def test_the_page_switches_language_without_inline_script(self):
        _status, _headers, body = self.get("/")
        html = body.decode("utf-8")
        self.assertIn('src="/i18n.js"', html)
        self.assertIn('data-i18n="heroTitle"', html)
        self.assertNotIn("onclick", html)

    def test_traversal_is_blocked(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get("/../app/service.py")
        self.assertEqual(ctx.exception.code, 404)

    def test_unknown_api_returns_404(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get("/api/nope")
        self.assertEqual(ctx.exception.code, 404)


class AnalyzeEndpointTests(ApiTestCase):
    def test_analyze_returns_a_decision(self):
        status, payload = self.post_json("/api/analyze", {"item": "dead AA batteries", "profile": "seoul"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["route"]["id"], "hazardous_dropoff")

    def test_analyze_uses_profile(self):
        _, seoul = self.post_json("/api/analyze", {"item": "greasy pizza box", "profile": "seoul"})
        _, eu = self.post_json("/api/analyze", {"item": "greasy pizza box", "profile": "eu_generic"})
        self.assertEqual(seoul["route"]["id"], "general_waste")
        self.assertEqual(eu["route"]["id"], "compost")

    def test_korean_input_is_routed(self):
        status, payload = self.post_json("/api/analyze", {"item": "소주병", "profile": "seoul"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["route"]["id"], "deposit_return")

    def test_security_headers_are_sent(self):
        status, headers, _body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("default-src 'self'", headers["Content-Security-Policy"])
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(headers["Referrer-Policy"], "no-referrer")

    def test_missing_item_is_a_400(self):
        status, payload = self.post_json("/api/analyze", {})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "bad_request")

    def test_bad_profile_is_a_400(self):
        status, payload = self.post_json("/api/analyze", {"item": "soup can", "profile": "mars"})
        self.assertEqual(status, 400)
        self.assertIn("profile", payload["error"]["message"])

    def test_invalid_json_is_a_400(self):
        status, payload = self.post_json("/api/analyze", raw=b"{not json")
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "bad_request")

    def test_oversized_body_is_rejected(self):
        status, payload = self.post_json("/api/analyze", raw=b"x" * (70 * 1024))
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "bad_request")

    def test_batch_endpoint(self):
        status, payload = self.post_json(
            "/api/batch", {"text": "soup can\nwine bottle\nold sofa", "profile": "eu_generic"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["count"], 3)

    def test_stats_accumulate_and_reset(self):
        self.post_json("/api/analyze", {"item": "soup can"})
        _, stats = self.get_json("/api/stats")
        self.assertGreaterEqual(stats["decisions"], 1)
        _, reset = self.post_json("/api/reset", {})
        self.assertGreaterEqual(reset["deleted"], 1)
        _, after = self.get_json("/api/stats")
        self.assertEqual(after["decisions"], 0)

    def test_unknown_endpoint_is_a_404(self):
        status, payload = self.post_json("/api/unknown", {})
        self.assertEqual(status, 404)


class RateLimiterTests(unittest.TestCase):
    def test_limiter_blocks_after_limit(self):
        limiter = RateLimiter(limit=3, window=60)
        self.assertTrue(limiter.allow("1.2.3.4"))
        self.assertTrue(limiter.allow("1.2.3.4"))
        self.assertTrue(limiter.allow("1.2.3.4"))
        self.assertFalse(limiter.allow("1.2.3.4"))

    def test_limiter_is_per_client(self):
        limiter = RateLimiter(limit=1, window=60)
        self.assertTrue(limiter.allow("a"))
        self.assertTrue(limiter.allow("b"))


class ProxyClientKeyTests(unittest.TestCase):
    """R-P1-7: behind Render every visitor shares the proxy address."""

    def test_forwarded_for_wins_behind_a_proxy(self):
        self.assertEqual(client_key("10.0.0.1", "203.0.113.7", True), "203.0.113.7")

    def test_first_hop_is_used(self):
        self.assertEqual(client_key("10.0.0.1", "203.0.113.7, 10.0.0.9", True), "203.0.113.7")

    def test_socket_peer_is_used_without_a_header(self):
        self.assertEqual(client_key("10.0.0.1", None, True), "10.0.0.1")

    def test_forged_garbage_falls_back_to_the_peer(self):
        self.assertEqual(client_key("10.0.0.1", "not-an-ip", True), "10.0.0.1")

    def test_header_is_ignored_when_the_proxy_is_untrusted(self):
        self.assertEqual(client_key("10.0.0.1", "203.0.113.7", False), "10.0.0.1")

    def test_ipv6_is_accepted(self):
        self.assertEqual(client_key(None, "2001:db8::1", True), "2001:db8::1")


class ProxyRateLimitTests(unittest.TestCase):
    """Two visitors behind one proxy must not share a bucket."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.service = RepathService(store=Store(os.path.join(cls.tmp.name, "proxy.db")))
        cls.server = create_server("127.0.0.1", 0, cls.service)
        cls.server.limiter = RateLimiter(limit=1, window=60)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.service.store.close()
        cls.tmp.cleanup()

    def request_with_forwarded_for(self, address: str) -> int:
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/health", headers={"X-Forwarded-For": address}
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status
        except urllib.error.HTTPError as exc:
            return exc.code

    def test_separate_visitors_get_separate_buckets(self):
        self.assertEqual(self.request_with_forwarded_for("198.51.100.1"), 200)
        self.assertEqual(self.request_with_forwarded_for("198.51.100.2"), 200)
        self.assertEqual(self.request_with_forwarded_for("198.51.100.1"), 429)


if __name__ == "__main__":
    unittest.main()
