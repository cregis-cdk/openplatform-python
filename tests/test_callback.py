import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "src"))
sys.path.insert(0, _HERE)

import asyncio  # noqa: E402
import hashlib  # noqa: E402
import hmac  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402

from cregis_kit_openplatform import (  # noqa: E402
    CallbackService,
    SDKError,
    SDKErrorCode,
)
from support import (  # noqa: E402
    TEST_APP_ID,
    TEST_APP_SECRET,
    make_sdk,
)

APP_ID = TEST_APP_ID
APP_SECRET = TEST_APP_SECRET
TIMESTAMP = "1713600000000"
EVENT = "transaction.completed"


def _sort_object_keys(obj):
    if obj is None or not isinstance(obj, (dict, list)):
        return obj
    if isinstance(obj, list):
        return [_sort_object_keys(item) for item in obj]
    return {k: _sort_object_keys(obj[k]) for k in sorted(obj.keys())}


def reference_signature(app_secret, app_id, timestamp, event=None, data=None):
    sign_data = app_id
    if event:
        sign_data += "." + event
    sign_data += "." + timestamp
    if data is not None:
        digest = hashlib.md5(
            json.dumps(_sort_object_keys(data), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        sign_data += "." + digest
    return hmac.new(app_secret.encode("utf-8"), sign_data.encode("utf-8"), hashlib.sha256).hexdigest()


class TestCallbackServiceVerify(unittest.TestCase):
    def setUp(self):
        self.service = CallbackService()

    def test_verifies_without_event(self):
        signature = reference_signature(APP_SECRET, APP_ID, TIMESTAMP)
        self.assertTrue(
            self.service.verify_signature(APP_SECRET, APP_ID, TIMESTAMP, signature)
        )

    def test_verifies_with_event(self):
        signature = reference_signature(APP_SECRET, APP_ID, TIMESTAMP, EVENT)
        self.assertTrue(
            self.service.verify_signature(APP_SECRET, APP_ID, TIMESTAMP, signature, event=EVENT)
        )

    def test_verifies_with_event_and_data(self):
        data = {"taskId": "T-1", "amount": "100"}
        signature = reference_signature(APP_SECRET, APP_ID, TIMESTAMP, EVENT, data)
        self.assertTrue(
            self.service.verify_signature(
                APP_SECRET, APP_ID, TIMESTAMP, signature, event=EVENT, data=data
            )
        )

    def test_rejects_invalid_signature(self):
        self.assertFalse(
            self.service.verify_signature(
                APP_SECRET, APP_ID, TIMESTAMP, "invalid-signature-hex"
            )
        )

    def test_rejects_tampered_data(self):
        data = {"taskId": "T-1", "amount": "100"}
        signature = reference_signature(APP_SECRET, APP_ID, TIMESTAMP, EVENT, data)
        tampered = {"taskId": "T-1", "amount": "999"}
        self.assertFalse(
            self.service.verify_signature(
                APP_SECRET, APP_ID, TIMESTAMP, signature, event=EVENT, data=tampered
            )
        )

    def test_rejects_signature_signed_with_wrong_secret(self):
        signature = reference_signature("wrong-secret", APP_ID, TIMESTAMP)
        self.assertFalse(
            self.service.verify_signature(APP_SECRET, APP_ID, TIMESTAMP, signature)
        )

    def test_empty_dict_data_is_included_in_digest(self):
        signature = reference_signature(APP_SECRET, APP_ID, TIMESTAMP, None, {})
        self.assertTrue(
            self.service.verify_signature(
                APP_SECRET, APP_ID, TIMESTAMP, signature, data={}
            )
        )
        signature_without_data = reference_signature(APP_SECRET, APP_ID, TIMESTAMP)
        self.assertNotEqual(signature, signature_without_data)

    def test_none_signature_returns_false(self):
        self.assertFalse(
            self.service.verify_signature(APP_SECRET, APP_ID, TIMESTAMP, None)
        )

    def test_rejects_non_string_signature(self):
        self.assertFalse(
            self.service.verify_signature(APP_SECRET, APP_ID, TIMESTAMP, 123)
        )


class TestCallbackServiceBuild(unittest.TestCase):
    def setUp(self):
        self.service = CallbackService()

    def test_build_without_event(self):
        self.assertEqual(
            self.service.build_signature(APP_SECRET, APP_ID, TIMESTAMP),
            reference_signature(APP_SECRET, APP_ID, TIMESTAMP),
        )

    def test_build_with_event(self):
        self.assertEqual(
            self.service.build_signature(APP_SECRET, APP_ID, TIMESTAMP, EVENT),
            reference_signature(APP_SECRET, APP_ID, TIMESTAMP, EVENT),
        )

    def test_build_with_event_and_data(self):
        data = {"b": "中文", "a": [1, {"y": 2, "x": 3}]}
        self.assertEqual(
            self.service.build_signature(APP_SECRET, APP_ID, TIMESTAMP, EVENT, data),
            reference_signature(APP_SECRET, APP_ID, TIMESTAMP, EVENT, data),
        )


class TestOnCallback(unittest.TestCase):
    def _sdk(self, **overrides):
        return make_sdk(**overrides)

    def _request(self, data, event=None, ts=None, app_id=None, signature=None, headers=True):
        ts = str(int(time.time() * 1000)) if ts is None else ts
        request_app_id = app_id if app_id is not None else APP_ID
        if signature is None:
            signature = reference_signature(APP_SECRET, request_app_id, ts, event, data)
        header_map = {
            "X-App-Id": request_app_id,
            "X-Timestamp": ts,
            "X-Signature": "sha256=" + signature,
        }
        if event:
            header_map["X-Event"] = event
        if not headers:
            return {"headers": {}, "body": data}
        return {"headers": header_map, "body": data}

    def test_valid_callback_calls_handler(self):
        sdk = self._sdk()
        data = {"unitId": 123, "orderId": "ORD-001"}
        seen = []

        def handler(payload, event):
            seen.append((payload, event))
            return "handled"

        result = sdk.on_callback(self._request(data), handler)
        self.assertEqual(result, "handled")
        self.assertEqual(seen, [(data, None)])

    def test_accepts_lowercase_headers(self):
        sdk = self._sdk()
        data = {"unitId": 1}
        ts = str(int(time.time() * 1000))
        signature = reference_signature(APP_SECRET, APP_ID, ts, None, data)
        req = {
            "headers": {
                "x-app-id": APP_ID,
                "x-timestamp": ts,
                "x-signature": "sha256=" + signature,
            },
            "body": data,
        }
        calls = []
        sdk.on_callback(req, lambda payload, event: calls.append(payload))
        self.assertEqual(calls, [data])

    def test_accepts_bare_signature_without_sha256_prefix(self):
        sdk = self._sdk()
        data = {"unitId": 1}
        ts = str(int(time.time() * 1000))
        signature = reference_signature(APP_SECRET, APP_ID, ts, None, data)
        req = {
            "headers": {
                "X-App-Id": APP_ID,
                "X-Timestamp": ts,
                "X-Signature": signature,
            },
            "body": data,
        }
        sdk.on_callback(req, lambda payload, event: None)

    def test_passes_event_name(self):
        sdk = self._sdk()
        data = {"unitId": 123, "txHash": "0xabc"}
        seen = []
        sdk.on_callback(
            self._request(data, event=EVENT), lambda payload, event: seen.append(event)
        )
        self.assertEqual(seen, [EVENT])

    def test_awaits_async_handler(self):
        sdk = self._sdk()
        data = {"unitId": 123}
        state = {"resolved": False}

        async def handler(payload, event):
            await asyncio.sleep(0)
            state["resolved"] = True
            return payload

        result = sdk.on_callback(self._request(data), handler)
        self.assertTrue(state["resolved"])
        self.assertEqual(result, data)

    def test_on_callback_async_runs_inside_event_loop(self):
        sdk = self._sdk()
        data = {"unitId": 5}
        seen = []

        async def handler(payload, event):
            await asyncio.sleep(0)
            seen.append((payload, event))
            return "async-result"

        async def main():
            return await sdk.on_callback_async(
                self._request(data, event=EVENT), handler
            )

        self.assertEqual(asyncio.run(main()), "async-result")
        self.assertEqual(seen, [(data, EVENT)])

    def test_async_handler_inside_running_loop_raises_helpful_error(self):
        sdk = self._sdk()
        data = {"unitId": 5}

        async def handler(payload, event):
            return payload

        async def main():
            with self.assertRaises(RuntimeError):
                sdk.on_callback(self._request(data), handler)

        asyncio.run(main())

    def test_invalid_signature_raises(self):
        sdk = self._sdk()
        req = self._request({"unitId": 1}, signature="invalid")
        with self.assertRaises(SDKError) as ctx:
            sdk.on_callback(req, lambda payload, event: None)
        self.assertEqual(ctx.exception.code, SDKErrorCode.SIGNATURE_INVALID)

    def test_missing_app_id_header_raises(self):
        sdk = self._sdk()
        req = {
            "headers": {
                "x-timestamp": str(int(time.time() * 1000)),
                "x-signature": "sha256=some",
            },
            "body": {},
        }
        with self.assertRaises(SDKError) as ctx:
            sdk.on_callback(req, lambda payload, event: None)
        self.assertEqual(ctx.exception.code, SDKErrorCode.SIGNATURE_INVALID)

    def test_missing_timestamp_header_raises(self):
        sdk = self._sdk()
        req = {
            "headers": {"x-app-id": APP_ID, "x-signature": "sha256=some"},
            "body": {},
        }
        with self.assertRaises(SDKError) as ctx:
            sdk.on_callback(req, lambda payload, event: None)
        self.assertEqual(ctx.exception.code, SDKErrorCode.SIGNATURE_INVALID)

    def test_missing_signature_header_raises(self):
        sdk = self._sdk()
        req = {
            "headers": {
                "x-app-id": APP_ID,
                "x-timestamp": str(int(time.time() * 1000)),
            },
            "body": {},
        }
        with self.assertRaises(SDKError) as ctx:
            sdk.on_callback(req, lambda payload, event: None)
        self.assertEqual(ctx.exception.code, SDKErrorCode.SIGNATURE_INVALID)

    def test_tampered_body_raises(self):
        sdk = self._sdk()
        ts = str(int(time.time() * 1000))
        signature = reference_signature(APP_SECRET, APP_ID, ts, None, {"taskId": "TSK-001"})
        req = {
            "headers": {
                "x-app-id": APP_ID,
                "x-timestamp": ts,
                "x-signature": "sha256=" + signature,
            },
            "body": {"taskId": "TSK-999"},
        }
        with self.assertRaises(SDKError) as ctx:
            sdk.on_callback(req, lambda payload, event: None)
        self.assertEqual(ctx.exception.code, SDKErrorCode.SIGNATURE_INVALID)

    def test_rejects_app_id_mismatch(self):
        sdk = self._sdk()
        other_app_id = "22222222-2222-4222-8222-222222222222"
        req = self._request({"unitId": 1}, app_id=other_app_id)
        with self.assertRaises(SDKError) as ctx:
            sdk.on_callback(req, lambda payload, event: None)
        self.assertEqual(ctx.exception.code, SDKErrorCode.SIGNATURE_INVALID)
        self.assertIn("appId", str(ctx.exception))

    def test_rejects_stale_timestamp(self):
        sdk = self._sdk()
        stale = str(int(time.time() * 1000) - 10 * 60 * 1000)
        req = self._request({"unitId": 1}, ts=stale)
        with self.assertRaises(SDKError) as ctx:
            sdk.on_callback(req, lambda payload, event: None)
        self.assertEqual(ctx.exception.code, SDKErrorCode.SIGNATURE_INVALID)
        self.assertIn("timestamp", str(ctx.exception))

    def test_rejects_non_numeric_timestamp(self):
        sdk = self._sdk()
        req = self._request({"unitId": 1}, ts="not-a-number")
        with self.assertRaises(SDKError) as ctx:
            sdk.on_callback(req, lambda payload, event: None)
        self.assertEqual(ctx.exception.code, SDKErrorCode.SIGNATURE_INVALID)

    def test_honours_custom_tolerance_window(self):
        sdk = self._sdk(callback_timestamp_tolerance_ms=15 * 60 * 1000)
        ten_minutes_ago = str(int(time.time() * 1000) - 10 * 60 * 1000)
        req = self._request({"unitId": 1}, ts=ten_minutes_ago)
        seen = []
        sdk.on_callback(req, lambda payload, event: seen.append(payload))
        self.assertEqual(seen, [{"unitId": 1}])

    def test_skips_replay_window_when_tolerance_is_zero(self):
        sdk = self._sdk(callback_timestamp_tolerance_ms=0)
        long_ago = str(int(time.time() * 1000) - 24 * 60 * 60 * 1000)
        req = self._request({"unitId": 1}, ts=long_ago)
        seen = []
        sdk.on_callback(req, lambda payload, event: seen.append(payload))
        self.assertEqual(seen, [{"unitId": 1}])


if __name__ == "__main__":
    unittest.main()
