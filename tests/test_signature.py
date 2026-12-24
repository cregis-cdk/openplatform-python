import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "src"))
sys.path.insert(0, _HERE)

from cregis_kit_openplatform import (  # noqa: E402
    SignatureType,
    build_basic_info,
    build_basic_info_with_authorization,
    calculate_basic_signature,
    calculate_resource_signature,
    generate_nonce,
    get_timestamp,
    is_timestamp_valid,
    is_valid_uuid,
    md5,
    serialize_sorted_json,
    serialize_with_sorted_keys,
    sort_keys,
)
from support import TEST_APP_ID, TEST_APP_SECRET, TEST_AUTHORIZATION_ID  # noqa: E402

APP_ID = TEST_APP_ID
APP_SECRET = TEST_APP_SECRET
AUTHORIZATION_ID = TEST_AUTHORIZATION_ID
TIMESTAMP = 1742947200
NONCE = "abc123def456"


class TestMd5(unittest.TestCase):
    def test_md5_of_empty_object_json(self):
        self.assertEqual(md5("{}"), "99914b932bd37a50b983c5e7c90ae93b")

    def test_md5_of_known_string(self):
        self.assertEqual(md5('{"key":"value"}'), "a7353f7cddce808de0032747a0b7be50")


class TestNonce(unittest.TestCase):
    def test_default_is_32_alphanumeric(self):
        nonce = generate_nonce()
        self.assertEqual(len(nonce), 32)
        self.assertTrue(nonce.isalnum())
        self.assertRegex(nonce, r"^[A-Za-z0-9]{32}$")

    def test_custom_length(self):
        self.assertRegex(generate_nonce(16), r"^[A-Za-z0-9]{16}$")


class TestTimestamp(unittest.TestCase):
    def test_returns_unix_seconds(self):
        import time

        ts = get_timestamp()
        self.assertLessEqual(abs(ts - int(time.time())), 1)

    def test_is_timestamp_valid(self):
        now = get_timestamp()
        self.assertTrue(is_timestamp_valid(now))
        self.assertTrue(is_timestamp_valid(now - 300))
        self.assertFalse(is_timestamp_valid(now - 301))


class TestUuid(unittest.TestCase):
    def test_accepts_valid_v4_uuid(self):
        self.assertTrue(is_valid_uuid(APP_ID))

    def test_rejects_invalid_strings(self):
        self.assertFalse(is_valid_uuid("not-a-uuid"))
        self.assertFalse(is_valid_uuid(""))


class TestSorting(unittest.TestCase):
    def test_sorts_keys_and_uses_compact_json_without_ascii_escaping(self):
        self.assertEqual(
            serialize_with_sorted_keys({"b": "中文", "a": 1}),
            '{"a":1,"b":"中文"}',
        )

    def test_drops_none_object_values(self):
        self.assertEqual(
            serialize_with_sorted_keys({"a": None, "b": 1}),
            '{"b":1}',
        )

    def test_none_inside_list_becomes_empty_object(self):
        self.assertEqual(serialize_with_sorted_keys({"items": [None, {"b": 1, "a": 2}]}), '{"items":[{},{"a":2,"b":1}]}')

    def test_treats_none_top_level_as_empty_object(self):
        self.assertEqual(serialize_with_sorted_keys(None), "{}")

    def test_normalizes_integral_floats_and_non_finite(self):
        self.assertEqual(
            serialize_with_sorted_keys({"amount": 100.0, "bad": float("nan"), "ratio": 1.5}),
            '{"amount":100,"bad":null,"ratio":1.5}',
        )

    def test_preserves_array_order_but_sorts_nested_objects(self):
        a = serialize_with_sorted_keys({"items": [{"b": 1, "a": 2}, {"c": 3}]})
        b = serialize_with_sorted_keys({"items": [{"a": 2, "b": 1}, {"c": 3}]})
        self.assertEqual(a, b)
        c = serialize_with_sorted_keys({"items": [{"c": 3}, {"b": 1, "a": 2}]})
        self.assertNotEqual(a, c)

    def test_sort_keys_does_not_mutate_input(self):
        original = {"b": 2, "a": 1}
        sort_keys(original)
        self.assertEqual(list(original.keys()), ["b", "a"])

    def test_callback_serializer_keeps_nulls(self):
        self.assertEqual(
            serialize_sorted_json({"b": None, "a": {"d": None, "c": 1}}),
            '{"a":{"c":1,"d":null},"b":null}',
        )


class TestBasicSignature(unittest.TestCase):
    def test_matches_golden_value(self):
        sig = calculate_basic_signature(
            APP_ID, APP_SECRET, TIMESTAMP, NONCE, {"key": "value"}
        )
        self.assertEqual(sig, "ef2f001fc1afbd56b4008bef79bda694")

    def test_is_stable_for_identical_inputs(self):
        a = calculate_basic_signature(APP_ID, APP_SECRET, TIMESTAMP, NONCE, {"key": "value"})
        b = calculate_basic_signature(APP_ID, APP_SECRET, TIMESTAMP, NONCE, {"key": "value"})
        self.assertEqual(a, b)

    def test_sorts_business_keys_order_independent(self):
        a = calculate_basic_signature(APP_ID, APP_SECRET, TIMESTAMP, NONCE, {"a": 1, "b": 2})
        b = calculate_basic_signature(APP_ID, APP_SECRET, TIMESTAMP, NONCE, {"b": 2, "a": 1})
        self.assertEqual(a, b)

    def test_sorts_keys_inside_objects_nested_in_arrays(self):
        a = calculate_basic_signature(
            APP_ID,
            APP_SECRET,
            TIMESTAMP,
            NONCE,
            {
                "coinIds": [{"coinId": "CLCC", "network": "ethereum-sepolia"}],
                "primaryManager": [{"unitId": 1, "coinId": "CLCC"}],
            },
        )
        b = calculate_basic_signature(
            APP_ID,
            APP_SECRET,
            TIMESTAMP,
            NONCE,
            {
                "primaryManager": [{"coinId": "CLCC", "unitId": 1}],
                "coinIds": [{"network": "ethereum-sepolia", "coinId": "CLCC"}],
            },
        )
        self.assertEqual(a, b)

    def test_preserves_array_element_order(self):
        a = calculate_basic_signature(APP_ID, APP_SECRET, TIMESTAMP, NONCE, {"items": [{"i": 1}, {"i": 2}]})
        b = calculate_basic_signature(APP_ID, APP_SECRET, TIMESTAMP, NONCE, {"items": [{"i": 2}, {"i": 1}]})
        self.assertNotEqual(a, b)


class TestResourceSignature(unittest.TestCase):
    def test_matches_golden_value_and_differs_from_basic(self):
        sig = calculate_resource_signature(
            APP_ID, APP_SECRET, AUTHORIZATION_ID, TIMESTAMP, NONCE, {"key": "value"}
        )
        self.assertEqual(sig, "68002763ce9a8b5ca6f5a2d9199056d6")
        self.assertNotEqual(
            sig,
            calculate_basic_signature(APP_ID, APP_SECRET, TIMESTAMP, NONCE, {"key": "value"}),
        )


class TestBuildBasicInfo(unittest.TestCase):
    def test_builds_basic_info(self):
        info = build_basic_info(
            APP_ID, APP_SECRET, {"key": "value"}, timestamp=TIMESTAMP, nonce=NONCE
        )
        self.assertEqual(info["appId"], APP_ID)
        self.assertEqual(info["timestamp"], TIMESTAMP)
        self.assertEqual(info["nonce"], NONCE)
        self.assertEqual(info["signature"], "ef2f001fc1afbd56b4008bef79bda694")
        self.assertNotIn("authorizationId", info)

    def test_auto_generates_timestamp_and_nonce(self):
        info = build_basic_info(APP_ID, APP_SECRET, {"key": "value"})
        self.assertIsInstance(info["timestamp"], int)
        self.assertEqual(len(info["nonce"]), 32)
        self.assertRegex(info["signature"], r"^[0-9a-f]{32}$")

    def test_builds_resource_info_with_authorization_id(self):
        info = build_basic_info_with_authorization(
            APP_ID,
            APP_SECRET,
            AUTHORIZATION_ID,
            {"key": "value"},
            timestamp=TIMESTAMP,
            nonce=NONCE,
        )
        self.assertEqual(info["authorizationId"], AUTHORIZATION_ID)
        self.assertEqual(info["signature"], "68002763ce9a8b5ca6f5a2d9199056d6")
        self.assertRegex(info["signature"], r"^[0-9a-f]{32}$")


class TestSignatureType(unittest.TestCase):
    def test_enum_values(self):
        self.assertEqual(SignatureType.BASIC.value, "basic")
        self.assertEqual(SignatureType.RESOURCE.value, "resource")


if __name__ == "__main__":
    unittest.main()
