import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "src"))
sys.path.insert(0, _HERE)

from cregis_cdk_openplatform import (  # noqa: E402
    CUSTODY_ERROR_INFO,
    CUSTODY_ERRORS_BY_ROUTE,
    CustodyErrorCode,
    ErrorCodeMessages,
    SDKError,
    SDKErrorCode,
    get_custody_error_info,
    is_custody_error,
    is_retryable_error,
)


class TestSDKError(unittest.TestCase):
    def test_exposes_code_http_status_details_and_retryable(self):
        err = SDKError(SDKErrorCode.API_ERROR, "boom", 500, {"traceId": "t1"})
        self.assertEqual(err.name, "SDKError")
        self.assertEqual(str(err), "boom")
        self.assertEqual(err.code, SDKErrorCode.API_ERROR)
        self.assertEqual(err.error_code, SDKErrorCode.API_ERROR)
        self.assertEqual(err.http_status, 500)
        self.assertEqual(err.details, {"traceId": "t1"})
        self.assertEqual(err.trace_id, "t1")
        self.assertTrue(err.is_retryable)

    def test_is_not_retryable_for_4xx(self):
        self.assertFalse(SDKError(SDKErrorCode.API_ERROR, "bad", 400).is_retryable)

    def test_is_retryable_for_timeout_code(self):
        self.assertTrue(
            SDKError(SDKErrorCode.HTTP_TIMEOUT, "timeout").is_retryable
        )

    def test_network_error_code_is_retryable(self):
        self.assertTrue(
            SDKError(SDKErrorCode.HTTP_NETWORK_ERROR, "network", 0).is_retryable
        )

    def test_to_dict_serializes(self):
        err = SDKError(SDKErrorCode.API_ERROR, "boom")
        data = err.to_dict()
        self.assertEqual(data["code"], "API_ERROR")
        self.assertEqual(data["name"], "SDKError")
        self.assertEqual(data["message"], "boom")
        self.assertIn("isRetryable", data)
        self.assertIn("apiConstant", data)

    def test_network_error_helper_detects_timeout(self):
        err = SDKError.network_error(Exception("socket timeout"))
        self.assertEqual(err.code, SDKErrorCode.HTTP_TIMEOUT)
        err2 = SDKError.network_error(Exception("connection refused"))
        self.assertEqual(err2.code, SDKErrorCode.HTTP_NETWORK_ERROR)

    def test_config_error_helper(self):
        err = SDKError.config_error(
            SDKErrorCode.CONFIG_MISSING_BASE_URL, "base_url is required"
        )
        self.assertEqual(err.code, SDKErrorCode.CONFIG_MISSING_BASE_URL)
        self.assertIsNone(err.http_status)


class TestFromApiResponse(unittest.TestCase):
    def test_maps_gateway_codes(self):
        cases = [
            (40001, SDKErrorCode.VALIDATION_MISSING_REQUIRED),
            (40002, SDKErrorCode.VALIDATION_INVALID_FORMAT),
            (40101, SDKErrorCode.API_UNAUTHORIZED),
            (40102, SDKErrorCode.API_UNAUTHORIZED),
            (40103, SDKErrorCode.API_UNAUTHORIZED),
            (40104, SDKErrorCode.API_UNAUTHORIZED),
            (40105, SDKErrorCode.API_UNAUTHORIZED),
            (40106, SDKErrorCode.API_UNAUTHORIZED),
            (40107, SDKErrorCode.API_UNAUTHORIZED),
            (40301, SDKErrorCode.API_FORBIDDEN),
            (40401, SDKErrorCode.API_NOT_FOUND),
            (40901, SDKErrorCode.API_CONFLICT),
            (40902, SDKErrorCode.API_CONFLICT),
            (42901, SDKErrorCode.API_RATE_LIMITED),
            (500, SDKErrorCode.API_SERVER_ERROR),
            (50001, SDKErrorCode.API_SERVER_ERROR),
            (50301, SDKErrorCode.API_SERVER_ERROR),
        ]
        for code, expected in cases:
            with self.subTest(code=code):
                err = SDKError.from_api_response(code, "x", 400, "t")
                self.assertEqual(err.code, expected)
                self.assertEqual(err.api_code, code)
                self.assertEqual(err.details, {"traceId": "t", "apiCode": code})

    def test_unknown_4xxxx_maps_to_api_error_with_code_in_message(self):
        err = SDKError.from_api_response(45000, "custom", 400, "t")
        self.assertEqual(err.code, SDKErrorCode.API_ERROR)
        self.assertIn("[45000]", str(err))

    def test_unknown_code_keeps_message(self):
        err = SDKError.from_api_response(99999, "weird", 400)
        self.assertEqual(err.code, SDKErrorCode.API_ERROR)
        self.assertEqual(str(err), "weird")
        self.assertIsNone(err.api_constant)

    def test_none_message_defaults_to_unknown_error(self):
        err = SDKError.from_api_response(40401, None, 404)
        self.assertIn("Unknown error", str(err))


class TestCustodyCodes(unittest.TestCase):
    def test_board_not_exist_metadata(self):
        err = SDKError.from_api_response(400030, "BOARD_NOT_EXIST", 200, "t")
        self.assertEqual(err.code, SDKErrorCode.CUSTODY_STATE_ERROR)
        self.assertEqual(err.api_code, 400030)
        self.assertEqual(err.api_constant, "BOARD_NOT_EXIST")
        self.assertEqual(err.constant, "BOARD_NOT_EXIST")
        self.assertEqual(err.category, "STATE")
        self.assertIn("BOARD_NOT_EXIST", str(err))
        self.assertFalse(err.is_retryable)

    def test_account_not_exist_meaning(self):
        err = SDKError.from_api_response(400006, "ACCOUNT_NOT_EXIST", 200)
        self.assertEqual(err.code, SDKErrorCode.CUSTODY_STATE_ERROR)
        self.assertIn("does not belong to this company", str(err))
        self.assertIn("账户不存在", get_custody_error_info(400006).meaning_zh)

    def test_resource_key_not_exists_maps_to_custody_resource_not_exists(self):
        err = SDKError.from_api_response(400103, "THIRD_PARTY_RESOURCE_KEY_NOT_EXISTS", 200)
        self.assertEqual(err.code, SDKErrorCode.CUSTODY_RESOURCE_NOT_EXISTS)

    def test_balance_codes_map_to_insufficient_funds(self):
        for code in (300004, 400440):
            with self.subTest(code=code):
                err = SDKError.from_api_response(code, "X", 200)
                self.assertEqual(err.code, SDKErrorCode.CUSTODY_INSUFFICIENT_FUNDS)

    def test_network_not_support_maps_to_validation(self):
        err = SDKError.from_api_response(400216, "NETWORK_NOT_SUPPORT", 200)
        self.assertEqual(err.code, SDKErrorCode.CUSTODY_VALIDATION_ERROR)

    def test_infra_codes_are_retryable(self):
        err = SDKError.from_api_response(400441, "ADDRESS_BALANCE_CHECK_FAILED", 200)
        self.assertEqual(err.category, "INFRA")
        self.assertTrue(err.is_retryable)

    def test_gateway_500_is_server_error_and_retryable(self):
        err = SDKError.from_api_response(500, "Request failed with status code 502", 500)
        self.assertEqual(err.code, SDKErrorCode.API_SERVER_ERROR)
        self.assertIsNone(err.api_constant)
        self.assertTrue(err.is_retryable)

    def test_helpers(self):
        self.assertTrue(is_custody_error(SDKError.from_api_response(400030, "x", 200)))
        self.assertFalse(is_custody_error(SDKError.from_api_response(40102, "x", 401)))
        self.assertFalse(is_custody_error(ValueError("x")))
        self.assertTrue(is_retryable_error(SDKError.from_api_response(400441, "x", 200)))
        self.assertFalse(is_retryable_error(SDKError.from_api_response(400030, "x", 200)))
        self.assertFalse(is_retryable_error(ValueError("x")))

    def test_registry_consistency(self):
        for name in dir(CustodyErrorCode):
            if name.startswith("_"):
                continue
            code = getattr(CustodyErrorCode, name)
            if not isinstance(code, int):
                continue
            info = CUSTODY_ERROR_INFO[code]
            self.assertEqual(info.constant, name)
            self.assertTrue(info.meaning)
            self.assertTrue(info.meaning_zh)
            self.assertIn(info.category, ("VALIDATION", "AUTH", "STATE", "CAPACITY", "INFRA"))
            self.assertIsInstance(info.retryable, bool)

    def test_registry_has_35_entries(self):
        self.assertEqual(len(CUSTODY_ERROR_INFO), 35)

    def test_routes_registry(self):
        self.assertIn(
            CustodyErrorCode.ACCOUNT_BALANCE_NOT_ENOUGH,
            CUSTODY_ERRORS_BY_ROUTE["treasury-payout"],
        )
        self.assertIn(
            CustodyErrorCode.SIGNER_NOT_EXIST_OR_NOT_ENOUGH,
            CUSTODY_ERRORS_BY_ROUTE["board-init"],
        )

    def test_get_custody_error_info_returns_none_for_unknown(self):
        self.assertIsNone(get_custody_error_info(123456))


class TestErrorCodeMessages(unittest.TestCase):
    def test_has_a_message_for_every_sdk_error_code(self):
        for code in SDKErrorCode:
            with self.subTest(code=code):
                self.assertTrue(ErrorCodeMessages.get(code))


if __name__ == "__main__":
    unittest.main()
