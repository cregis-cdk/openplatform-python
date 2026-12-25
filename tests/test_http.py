import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "src"))
sys.path.insert(0, _HERE)

import json  # noqa: E402
import socket  # noqa: E402
import threading  # noqa: E402
import urllib.error  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402

from cregis_cdk_openplatform import (  # noqa: E402
    SDKConfig,
    SDKError,
    SDKErrorCode,
    USER_AGENT,
)
from cregis_cdk_openplatform.http import (  # noqa: E402
    HttpClient,
    HTTPResponse,
    UrllibTransport,
)
from support import (  # noqa: E402
    FakeTransport,
    TEST_APP_ID,
    TEST_APP_SECRET,
    TEST_AUTHORIZATION_ID,
    TEST_BASE_URL,
    json_response,
    make_sdk,
    ok_response,
)

CONFIG = SDKConfig(
    base_url=TEST_BASE_URL, app_id=TEST_APP_ID, app_secret=TEST_APP_SECRET
)


class TestHandleResponseUnwrapping(unittest.TestCase):
    def test_returns_data_when_code_is_0(self):
        transport = FakeTransport([json_response({"code": 0, "message": "ok", "data": {"id": 1}})])
        http = HttpClient(CONFIG, transport=transport)
        self.assertEqual(http.post("/x", {}), {"id": 1})

    def test_returns_data_when_code_is_200(self):
        transport = FakeTransport([json_response({"code": 200, "message": "ok", "data": [1, 2]})])
        http = HttpClient(CONFIG, transport=transport)
        self.assertEqual(http.post("/x", {}), [1, 2])

    def test_returns_whole_body_when_data_is_missing(self):
        body = {"code": 0, "message": "ok"}
        transport = FakeTransport([json_response(body)])
        http = HttpClient(CONFIG, transport=transport)
        self.assertEqual(http.post("/x", {}), body)

    def test_returns_none_when_data_is_null(self):
        transport = FakeTransport([json_response({"code": 0, "message": "ok", "data": None})])
        http = HttpClient(CONFIG, transport=transport)
        self.assertIsNone(http.post("/x", {}))

    def test_throws_mapped_sdk_error_for_non_success_code(self):
        transport = FakeTransport(
            [
                json_response(
                    {"code": 40001, "message": "missing unitId", "traceId": "trace-9"},
                    status=400,
                )
            ]
        )
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        err = ctx.exception
        self.assertEqual(err.code, SDKErrorCode.VALIDATION_MISSING_REQUIRED)
        self.assertEqual(err.http_status, 400)
        self.assertEqual(err.details["traceId"], "trace-9")
        self.assertEqual(err.details["apiCode"], 40001)

    def test_http_200_with_non_success_code_throws(self):
        transport = FakeTransport(
            [json_response({"code": 400103, "message": "THIRD_PARTY_RESOURCE_KEY_NOT_EXISTS"})]
        )
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        self.assertEqual(ctx.exception.code, SDKErrorCode.CUSTODY_RESOURCE_NOT_EXISTS)
        self.assertEqual(ctx.exception.http_status, 200)

    def test_unwraps_get_responses(self):
        transport = FakeTransport([json_response({"code": 0, "message": "ok", "data": {"a": 1}})])
        http = HttpClient(CONFIG, transport=transport)
        self.assertEqual(http.get("/x"), {"a": 1})

    def test_unwraps_put_responses(self):
        transport = FakeTransport(
            [json_response({"code": 0, "message": "ok", "data": {"updated": True}})]
        )
        http = HttpClient(CONFIG, transport=transport)
        self.assertEqual(http.put("/x", {}), {"updated": True})

    def test_unwraps_delete_responses(self):
        transport = FakeTransport(
            [json_response({"code": 0, "message": "ok", "data": {"deleted": True}})]
        )
        http = HttpClient(CONFIG, transport=transport)
        self.assertEqual(http.delete("/x"), {"deleted": True})


class TestHttpErrors(unittest.TestCase):
    def test_http_400_without_envelope(self):
        transport = FakeTransport([HTTPResponse(400, b"bad request")])
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        err = ctx.exception
        self.assertEqual(err.code, SDKErrorCode.API_ERROR)
        self.assertEqual(err.message, "Bad request")
        self.assertEqual(err.http_status, 400)
        self.assertFalse(err.is_retryable)

    def test_http_500_without_envelope(self):
        transport = FakeTransport([HTTPResponse(500, b"oops")])
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        err = ctx.exception
        self.assertEqual(err.code, SDKErrorCode.API_SERVER_ERROR)
        self.assertEqual(err.message, "Internal server error")
        self.assertEqual(err.http_status, 500)
        self.assertTrue(err.is_retryable)

    def test_http_429_without_envelope(self):
        transport = FakeTransport([HTTPResponse(429, b"slow down")])
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        self.assertEqual(ctx.exception.message, "Rate limit exceeded")
        self.assertEqual(ctx.exception.http_status, 429)

    def test_http_unknown_status_message(self):
        transport = FakeTransport([HTTPResponse(418, b"teapot")])
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        self.assertEqual(ctx.exception.message, "HTTP 418")

    def test_http_error_with_envelope_body_is_mapped(self):
        body = json.dumps({"code": 40102, "message": "Invalid signature", "traceId": "tr"}).encode()
        transport = FakeTransport([HTTPResponse(401, body)])
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        err = ctx.exception
        self.assertEqual(err.code, SDKErrorCode.API_UNAUTHORIZED)
        self.assertEqual(err.api_code, 40102)
        self.assertEqual(err.http_status, 401)

    def test_network_error_maps_to_network_error_code(self):
        transport = FakeTransport([urllib.error.URLError("connection refused")])
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        self.assertEqual(ctx.exception.code, SDKErrorCode.HTTP_NETWORK_ERROR)
        self.assertEqual(ctx.exception.http_status, 0)
        self.assertTrue(ctx.exception.is_retryable)

    def test_timeout_maps_to_timeout_code(self):
        transport = FakeTransport([socket.timeout("timed out")])
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        self.assertEqual(ctx.exception.code, SDKErrorCode.HTTP_TIMEOUT)
        self.assertEqual(ctx.exception.http_status, 0)
        self.assertTrue(ctx.exception.is_retryable)

    def test_urlerror_with_timeout_reason_maps_to_timeout(self):
        transport = FakeTransport(
            [urllib.error.URLError(socket.timeout("timed out"))]
        )
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        self.assertEqual(ctx.exception.code, SDKErrorCode.HTTP_TIMEOUT)

    def test_invalid_json_response(self):
        transport = FakeTransport([HTTPResponse(200, b"not json")])
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        self.assertEqual(ctx.exception.code, SDKErrorCode.API_ERROR)
        self.assertEqual(ctx.exception.http_status, 200)

    def test_empty_response_body(self):
        transport = FakeTransport([HTTPResponse(200, b"")])
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        self.assertEqual(ctx.exception.code, SDKErrorCode.API_ERROR)

    def test_response_without_code_field(self):
        transport = FakeTransport([json_response({"message": "weird"})])
        http = HttpClient(CONFIG, transport=transport)
        with self.assertRaises(SDKError) as ctx:
            http.post("/x", {})
        self.assertEqual(ctx.exception.code, SDKErrorCode.API_ERROR)


class TestHttpRequestBuilding(unittest.TestCase):
    def test_applies_base_url_headers_and_timeout(self):
        transport = FakeTransport()
        http = HttpClient(CONFIG, transport=transport)
        http.post("/api/thirdparty/treasury/create", {"basic": {}, "business": {}})
        call = transport.last_call
        self.assertEqual(call.method, "POST")
        self.assertEqual(
            call.url, TEST_BASE_URL + "/api/thirdparty/treasury/create"
        )
        self.assertEqual(call.timeout, 30.0)
        self.assertEqual(call.headers["Content-Type"], "application/json")
        self.assertEqual(call.headers["User-Agent"], USER_AGENT)
        self.assertEqual(call.headers["X-SDK-Name"], "github.com/cregis-cdk/openplatform-python")
        self.assertEqual(call.headers["X-SDK-Version"], "0.1.0")
        self.assertEqual(call.headers["X-SDK-Language"], "python")
        self.assertEqual(call.json, {"basic": {}, "business": {}})

    def test_honours_explicit_timeout(self):
        transport = FakeTransport()
        cfg = SDKConfig(
            base_url=TEST_BASE_URL,
            app_id=TEST_APP_ID,
            app_secret=TEST_APP_SECRET,
            timeout=5.0,
        )
        http = HttpClient(cfg, transport=transport)
        http.get("/x")
        self.assertEqual(transport.last_call.timeout, 5.0)

    def test_base_url_trailing_slash_is_normalized(self):
        transport = FakeTransport()
        cfg = SDKConfig(
            base_url=TEST_BASE_URL + "/",
            app_id=TEST_APP_ID,
            app_secret=TEST_APP_SECRET,
        )
        http = HttpClient(cfg, transport=transport)
        http.post("/x", {})
        self.assertEqual(transport.last_call.url, TEST_BASE_URL + "/x")

    def test_serializes_body_compactly_without_ascii_escaping(self):
        transport = FakeTransport()
        http = HttpClient(CONFIG, transport=transport)
        http.post("/x", {"note": "中文", "amount": 100.0})
        self.assertEqual(transport.last_call.body, b'{"note":"\xe4\xb8\xad\xe6\x96\x87","amount":100.0}')

    def test_query_params_are_appended_and_none_filtered(self):
        transport = FakeTransport()
        http = HttpClient(CONFIG, transport=transport)
        http.get("/x", {"a": 1, "b": None, "c": "中"})
        self.assertEqual(
            transport.last_call.url,
            TEST_BASE_URL + "/x?a=1&c=%E4%B8%AD",
        )

    def test_transport_receives_uppercase_method(self):
        transport = FakeTransport()
        http = HttpClient(CONFIG, transport=transport)
        http.delete("/x")
        self.assertEqual(transport.last_call.method, "DELETE")


class _Handler(BaseHTTPRequestHandler):
    recorded = []

    def log_message(self, format, *args):  # noqa: A002
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length else b""
        _Handler.recorded.append(
            {
                "path": self.path,
                "headers": {k.lower(): v for k, v in self.headers.items()},
                "body": body,
            }
        )
        if self.path.endswith("/treasury/tasks"):
            self._send(200, {"code": 0, "message": "ok", "data": {"records": [1], "total": 1}})
        elif self.path.endswith("/treasury/payout"):
            self._send(400, {"code": 400030, "message": "BOARD_NOT_EXIST"})
        elif self.path.endswith("/treasury/pooling"):
            self._send_text(500, "boom")
        else:
            self._send(404, {"code": 40401, "message": "not found"})

    def _send(self, status, payload):
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_text(self, status, text):
        raw = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class TestUrllibTransportAgainstLocalServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self):
        _Handler.recorded.clear()
        self.sdk = make_sdk(
            base_url="http://127.0.0.1:{}/openplatform".format(self.port)
        )

    def test_post_round_trip_sends_headers_and_unwraps_data(self):
        result = self.sdk.list_tasks(TEST_AUTHORIZATION_ID, {"pageNum": 1, "pageSize": 10})
        self.assertEqual(result, {"records": [1], "total": 1})
        record = _Handler.recorded[-1]
        self.assertEqual(record["path"], "/openplatform/api/thirdparty/treasury/tasks")
        self.assertEqual(record["headers"]["x-sdk-name"], "github.com/cregis-cdk/openplatform-python")
        self.assertEqual(record["headers"]["x-sdk-language"], "python")
        self.assertEqual(record["headers"]["user-agent"], USER_AGENT)
        body = json.loads(record["body"].decode("utf-8"))
        self.assertEqual(body["basic"]["authorizationId"], TEST_AUTHORIZATION_ID)
        self.assertEqual(body["business"], {"pageNum": 1, "pageSize": 10})

    def test_http_400_envelope_is_mapped_to_custody_error(self):
        with self.assertRaises(SDKError) as ctx:
            self.sdk.create_payout(
                TEST_AUTHORIZATION_ID,
                {
                    "payTo": [{"to": "0x0", "amount": 1}],
                    "fromAccountId": 1,
                    "unitId": 1,
                    "coinId": "USDT",
                    "network": "TRC20",
                    "fromAddress": "T",
                    "orderId": "O-1",
                    "merchantType": "NON_FINANCIAL_CORPORATE",
                },
            )
        err = ctx.exception
        self.assertEqual(err.code, SDKErrorCode.CUSTODY_STATE_ERROR)
        self.assertEqual(err.api_code, 400030)
        self.assertEqual(err.api_constant, "BOARD_NOT_EXIST")
        self.assertEqual(err.http_status, 400)

    def test_http_500_plain_body_maps_to_server_error(self):
        with self.assertRaises(SDKError) as ctx:
            self.sdk.pooling(
                TEST_AUTHORIZATION_ID,
                {
                    "unitId": 1,
                    "fromAccountId": 2,
                    "address": "0xabc",
                    "amount": 1,
                    "coinId": "USDT",
                    "network": "TRC20",
                },
            )
        self.assertEqual(ctx.exception.code, SDKErrorCode.API_SERVER_ERROR)
        self.assertEqual(ctx.exception.http_status, 500)

    def test_custom_opener_is_used(self):
        transport = UrllibTransport()
        self.assertIsNone(transport._opener)
        http = HttpClient(
            SDKConfig(
                base_url="http://127.0.0.1:{}/openplatform".format(self.port),
                app_id=TEST_APP_ID,
                app_secret=TEST_APP_SECRET,
            ),
            transport=transport,
        )
        result = http.post("/api/thirdparty/treasury/tasks", {})
        self.assertEqual(result["total"], 1)


if __name__ == "__main__":
    unittest.main()
