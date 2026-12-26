import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "src"))
sys.path.insert(0, _HERE)

from cregis_cdk_openplatform import (  # noqa: E402
    CregisCdkClient,
    SDKConfig,
    SDKError,
    SDKErrorCode,
    calculate_basic_signature,
    calculate_resource_signature,
)
from cregis_cdk_openplatform.http import HttpClient  # noqa: E402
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

RAK = TEST_AUTHORIZATION_ID


class _RecordingTestBase(unittest.TestCase):
    def setUp(self):
        self.transport = FakeTransport()
        self.sdk = make_sdk(self.transport)

    def last_request(self):
        call = self.transport.last_call
        body = call.json
        self.assertIsInstance(body, dict)
        self.assertIn("basic", body)
        self.assertIn("business", body)
        return call, body

    def assert_basic_signature(self, body):
        basic = body["basic"]
        self.assertEqual(basic["appId"], TEST_APP_ID)
        self.assertIsInstance(basic["timestamp"], int)
        self.assertEqual(len(basic["nonce"]), 32)
        self.assertNotIn("authorizationId", basic)
        self.assertEqual(
            basic["signature"],
            calculate_basic_signature(
                TEST_APP_ID,
                TEST_APP_SECRET,
                basic["timestamp"],
                basic["nonce"],
                body["business"],
            ),
        )

    def assert_resource_signature(self, body, authorization_id=RAK):
        basic = body["basic"]
        self.assertEqual(basic["appId"], TEST_APP_ID)
        self.assertEqual(basic["authorizationId"], authorization_id)
        self.assertIsInstance(basic["timestamp"], int)
        self.assertEqual(len(basic["nonce"]), 32)
        self.assertEqual(
            basic["signature"],
            calculate_resource_signature(
                TEST_APP_ID,
                TEST_APP_SECRET,
                authorization_id,
                basic["timestamp"],
                basic["nonce"],
                body["business"],
            ),
        )


class TestConfig(unittest.TestCase):
    def test_constructs_with_sdk_config(self):
        sdk = CregisCdkClient(
            SDKConfig(
                base_url=TEST_BASE_URL, app_id=TEST_APP_ID, app_secret=TEST_APP_SECRET
            )
        )
        self.assertEqual(sdk.get_config()["base_url"], TEST_BASE_URL)

    def test_constructs_with_keyword_args(self):
        sdk = CregisCdkClient(
            base_url=TEST_BASE_URL,
            app_id=TEST_APP_ID,
            app_secret=TEST_APP_SECRET,
            timeout=5,
            debug=False,
        )
        cfg = sdk.get_config()
        self.assertEqual(cfg["base_url"], TEST_BASE_URL)
        self.assertEqual(cfg["app_id"], TEST_APP_ID)

    def test_constructs_with_camel_case_mapping(self):
        sdk = CregisCdkClient(
            {
                "baseUrl": TEST_BASE_URL,
                "appId": TEST_APP_ID,
                "appSecret": TEST_APP_SECRET,
                "timeout": 12,
                "callbackTimestampToleranceMs": 1000,
            }
        )
        cfg = sdk.get_config()
        self.assertEqual(cfg["base_url"], TEST_BASE_URL)
        self.assertEqual(cfg["app_id"], TEST_APP_ID)
        self.assertEqual(cfg["timeout"], 12)
        self.assertEqual(sdk._config.app_secret, TEST_APP_SECRET)
        self.assertEqual(sdk._config.callback_timestamp_tolerance_ms, 1000)

    def test_constructs_with_snake_case_mapping(self):
        cfg = SDKConfig.from_mapping(
            {
                "base_url": TEST_BASE_URL,
                "app_id": TEST_APP_ID,
                "app_secret": TEST_APP_SECRET,
            }
        )
        self.assertEqual(cfg.base_url, TEST_BASE_URL)
        self.assertEqual(cfg.timeout, 30.0)

    def test_constructs_with_mapping_positional(self):
        sdk = CregisCdkClient(
            {
                "base_url": TEST_BASE_URL,
                "app_id": TEST_APP_ID,
                "app_secret": TEST_APP_SECRET,
            }
        )
        self.assertEqual(sdk.get_config()["app_id"], TEST_APP_ID)

    def test_rejects_missing_base_url(self):
        with self.assertRaises(SDKError) as ctx:
            CregisCdkClient(SDKConfig(base_url="", app_id=TEST_APP_ID, app_secret=TEST_APP_SECRET))
        self.assertEqual(ctx.exception.code, SDKErrorCode.CONFIG_MISSING_BASE_URL)

    def test_rejects_missing_app_id(self):
        with self.assertRaises(SDKError) as ctx:
            CregisCdkClient(SDKConfig(base_url=TEST_BASE_URL, app_id="", app_secret=TEST_APP_SECRET))
        self.assertEqual(ctx.exception.code, SDKErrorCode.CONFIG_MISSING_APP_ID)

    def test_rejects_non_uuid_app_id(self):
        with self.assertRaises(SDKError) as ctx:
            CregisCdkClient(
                SDKConfig(
                    base_url=TEST_BASE_URL,
                    app_id="not-a-uuid",
                    app_secret=TEST_APP_SECRET,
                )
            )
        self.assertEqual(ctx.exception.code, SDKErrorCode.CONFIG_INVALID_APP_ID)

    def test_rejects_missing_app_secret(self):
        with self.assertRaises(SDKError) as ctx:
            CregisCdkClient(SDKConfig(base_url=TEST_BASE_URL, app_id=TEST_APP_ID, app_secret=""))
        self.assertEqual(ctx.exception.code, SDKErrorCode.CONFIG_MISSING_APP_SECRET)

    def test_get_config_never_exposes_secret(self):
        sdk = make_sdk(timeout=5, debug=True)
        cfg = sdk.get_config()
        self.assertEqual(
            cfg,
            {
                "base_url": TEST_BASE_URL,
                "app_id": TEST_APP_ID,
                "timeout": 5,
                "debug": True,
            },
        )
        self.assertNotIn(TEST_APP_SECRET, str(cfg))
        self.assertNotIn(TEST_APP_SECRET, repr(sdk._config))

    def test_injected_transport_is_used(self):
        transport = FakeTransport([ok_response({"id": 1})])
        sdk = make_sdk(transport)
        self.assertEqual(sdk.list_treasury_units(RAK), {"id": 1})
        self.assertEqual(len(transport.calls), 1)

    def test_injected_http_client_is_used(self):
        transport = FakeTransport([ok_response({"id": 2})])
        cfg = SDKConfig(
            base_url=TEST_BASE_URL, app_id=TEST_APP_ID, app_secret=TEST_APP_SECRET
        )
        sdk = CregisCdkClient(cfg, http_client=HttpClient(cfg, transport=transport))
        self.assertEqual(sdk.list_treasury_units(RAK), {"id": 2})


class TestOAuthEndpoint(_RecordingTestBase):
    def test_get_authorization_url(self):
        self.sdk.get_authorization_url(
            {"permissions": ["read"], "state": "s", "callback": "cb", "token": "tk"}
        )
        call, body = self.last_request()
        self.assertEqual(call.method, "POST")
        self.assertEqual(
            call.url, TEST_BASE_URL + "/api/thirdparty/oauth/authorizeUrl"
        )
        self.assertEqual(
            body["business"],
            {"permissions": ["read"], "state": "s", "callback": "cb", "token": "tk"},
        )
        self.assert_basic_signature(body)

    def test_omits_unset_optional_fields(self):
        self.sdk.get_authorization_url({"state": "s"})
        _, body = self.last_request()
        self.assertEqual(body["business"], {"state": "s"})
        self.assert_basic_signature(body)

    def test_does_not_send_deprecated_redirect_uri(self):
        self.sdk.get_authorization_url(
            {"permissions": ["read"], "state": "s", "redirectUri": "https://example.com/cb"}
        )
        _, body = self.last_request()
        self.assertEqual(body["business"], {"permissions": ["read"], "state": "s"})


class TestTreasuryUnitEndpoints(_RecordingTestBase):
    def test_create_treasury_unit(self):
        req = {
            "unitName": "U",
            "businessScope": "DEDICATED_ACCOUNT",
            "topology": "ORBIT",
            "coinIds": [{"coinId": "CLCC", "network": "ethereum-sepolia"}],
            "primaryManager": [{"coinId": "CLCC", "fundControlRules": []}],
            "payoutManager": [{"coinId": "CLCC", "fundControlRules": []}],
        }
        self.sdk.create_treasury_unit(RAK, req)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/treasury/create")
        self.assertEqual(body["business"], req)
        self.assert_resource_signature(body)

    def test_create_custom_unit(self):
        req = {"unitName": "C", "coinIds": [], "fundControls": []}
        self.sdk.create_custom_unit(RAK, req)
        call, body = self.last_request()
        self.assertEqual(
            call.url, TEST_BASE_URL + "/api/thirdparty/treasury/create-custom"
        )
        self.assertEqual(body["business"], req)
        self.assert_resource_signature(body)

    def test_list_treasury_units_maps_options(self):
        self.sdk.list_treasury_units(
            RAK, {"pageSize": 10, "pageNum": 1, "sortFields": "createTime_d"}
        )
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/treasury/list")
        self.assertEqual(
            body["business"],
            {"pageSize": 10, "pageNum": 1, "sortFields": "createTime_d"},
        )
        self.assert_resource_signature(body)

    def test_list_treasury_units_without_options_sends_empty_business(self):
        self.sdk.list_treasury_units(RAK)
        _, body = self.last_request()
        self.assertEqual(body["business"], {})
        self.assert_resource_signature(body)

    def test_list_treasury_units_omits_falsy_options(self):
        self.sdk.list_treasury_units(RAK, {"pageSize": 0, "pageNum": 0, "sortFields": ""})
        _, body = self.last_request()
        self.assertEqual(body["business"], {})

    def test_get_treasury_unit_address(self):
        req = {"unitId": 1, "accountType": "PRIMARY", "coinId": "CLCC", "network": "ethereum"}
        self.sdk.get_treasury_unit_address(RAK, req)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/treasury/address")
        self.assertEqual(body["business"], req)
        self.assert_resource_signature(body)

    def test_get_unit_address_by_account(self):
        self.sdk.get_unit_address_by_account(RAK, 42, {"accountType": "PAYOUT"})
        call, body = self.last_request()
        self.assertEqual(
            call.url,
            TEST_BASE_URL + "/api/thirdparty/treasury/address-by-account/42",
        )
        self.assertEqual(body["business"], {"accountType": "PAYOUT"})
        self.assert_resource_signature(body)

    def test_get_unit_address_by_account_default_request(self):
        self.sdk.get_unit_address_by_account(RAK, 42)
        _, body = self.last_request()
        self.assertEqual(body["business"], {})

    def test_pooling(self):
        req = {
            "unitId": 1,
            "fromAccountId": 2,
            "address": "0xabc",
            "amount": 100,
            "coinId": "USDT",
            "network": "TRC20",
        }
        self.sdk.pooling(RAK, req)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/treasury/pooling")
        self.assertEqual(body["business"], req)
        self.assert_resource_signature(body)

    def test_list_unit_account(self):
        self.sdk.list_unit_account(RAK, 7)
        call, body = self.last_request()
        self.assertEqual(
            call.url, TEST_BASE_URL + "/api/thirdparty/treasury/list-unit-account/7"
        )
        self.assertEqual(body["business"], {})
        self.assert_resource_signature(body)

    def test_create_unit_address(self):
        self.sdk.create_unit_address(
            RAK,
            {
                "unitId": 1,
                "accountType": "PAYOUT",
                "network": "TRC20",
                "coinId": "USDT",
                "number": 3,
            },
        )
        call, body = self.last_request()
        self.assertEqual(
            call.url,
            TEST_BASE_URL
            + "/api/thirdparty/treasury/create-unit-address/1/PAYOUT/TRC20/USDT/3",
        )
        self.assertEqual(body["business"], {})
        self.assert_resource_signature(body)

    def test_create_unit_address_encodes_path_segments(self):
        self.sdk.create_unit_address(
            RAK,
            {
                "unitId": 1,
                "accountType": "PAYOUT",
                "network": "ethereum/main net",
                "coinId": "USDT",
                "number": 2,
            },
        )
        call, _ = self.last_request()
        self.assertTrue(
            call.url.endswith(
                "/create-unit-address/1/PAYOUT/ethereum%2Fmain%20net/USDT/2"
            )
        )

    def test_create_unit_address_by_account(self):
        self.sdk.create_unit_address_by_account(RAK, 5, 2)
        call, body = self.last_request()
        self.assertEqual(
            call.url,
            TEST_BASE_URL + "/api/thirdparty/treasury/create-unit-address-by-account/5/2",
        )
        self.assertEqual(body["business"], {})
        self.assert_resource_signature(body)


class TestMerchantUserBoardEndpoints(_RecordingTestBase):
    def test_register_merchant_without_authorization_uses_basic_signature(self):
        req = {"legalName": "Acme", "appId": TEST_APP_ID}
        self.sdk.register_merchant(req)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/merchant/register")
        self.assertEqual(body["business"], req)
        self.assert_basic_signature(body)

    def test_register_merchant_with_authorization_id_uses_resource_signature(self):
        req = {"legalName": "Acme", "appId": TEST_APP_ID}
        self.sdk.register_merchant(req, RAK)
        _, body = self.last_request()
        self.assertEqual(body["business"], req)
        self.assert_resource_signature(body)

    def test_register_merchant_accepts_keyword_authorization_id(self):
        req = {"legalName": "Acme", "appId": TEST_APP_ID}
        self.sdk.register_merchant(req, authorization_id=RAK)
        _, body = self.last_request()
        self.assert_resource_signature(body)

    def test_register_merchant_ignores_empty_authorization_id(self):
        self.sdk.register_merchant({"legalName": "Acme", "appId": TEST_APP_ID}, "")
        _, body = self.last_request()
        self.assert_basic_signature(body)

    def test_add_user(self):
        req = {"email": "u@b.com", "password": "Str0ng!Passw0rd"}
        self.sdk.add_user(RAK, req)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/user/add")
        self.assertEqual(body["business"], req)
        self.assert_resource_signature(body)

    def test_init_board(self):
        req = {"guardians": ["g1"], "threshold": 1}
        self.sdk.init_board(RAK, req)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/board/init")
        self.assertEqual(body["business"], req)
        self.assert_resource_signature(body)

    def test_update_board(self):
        req = {"threshold": 2, "validUntilTime": 1440, "businessId": "B-1"}
        self.sdk.update_board(RAK, req)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/board/update")
        self.assertEqual(body["business"], req)
        self.assertEqual(body["basic"]["authorizationId"], RAK)
        self.assert_resource_signature(body)


class TestCoinsRulesEndpoints(_RecordingTestBase):
    def test_add_coins(self):
        req = {"treasuryUnitId": 1, "coinIds": [{"coinId": "USDT", "network": "TRC20"}]}
        self.sdk.add_coins(RAK, req)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/treasury/add-coins")
        self.assertEqual(body["business"], req)
        self.assert_resource_signature(body)

    def test_update_fund_control(self):
        req = {
            "treasuryUnitId": 1,
            "cusAccountId": 2,
            "fundControls": [],
            "businessId": "B-1",
        }
        self.sdk.update_fund_control(RAK, req)
        call, body = self.last_request()
        self.assertEqual(
            call.url,
            TEST_BASE_URL + "/api/thirdparty/treasury/fund-control-update",
        )
        self.assertEqual(body["business"]["businessId"], "B-1")
        self.assertEqual(body["business"], req)
        self.assert_resource_signature(body)

    def test_update_whitelist(self):
        req = {"treasuryUnitId": 1, "cusAccountId": 2, "addItems": [], "businessId": "B-1"}
        self.sdk.update_whitelist(RAK, req)
        call, body = self.last_request()
        self.assertEqual(
            call.url,
            TEST_BASE_URL + "/api/thirdparty/treasury/whitelist-update",
        )
        self.assertEqual(body["business"], req)
        self.assert_resource_signature(body)


class TestPayoutEndpoints(_RecordingTestBase):
    def test_create_payout(self):
        req = {
            "payTo": [{"to": "0x0000000000000000000000000000000000000000", "amount": 100}],
            "fromAccountId": 1,
            "unitId": 80,
            "coinId": "USDT",
            "network": "TRC20",
            "fromAddress": "TAddress",
            "orderId": "ORDER-1",
            "merchantType": "NON_FINANCIAL_CORPORATE",
        }
        self.sdk.create_payout(RAK, req)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/treasury/payout")
        self.assertEqual(body["business"], req)
        self.assert_resource_signature(body)

    def test_list_transfer_out_orders(self):
        self.sdk.list_transfer_out_orders(RAK, {"pageIndex": 0, "pageSize": 10})
        call, body = self.last_request()
        self.assertEqual(
            call.url, TEST_BASE_URL + "/api/thirdparty/treasury/transfer-out-orders"
        )
        self.assertEqual(body["business"], {"pageIndex": 0, "pageSize": 10})
        self.assert_resource_signature(body)

    def test_list_transfer_in_orders(self):
        self.sdk.list_transfer_in_orders(RAK, {"pageIndex": 0, "pageSize": 10})
        call, body = self.last_request()
        self.assertEqual(
            call.url, TEST_BASE_URL + "/api/thirdparty/treasury/transfer-in-orders"
        )
        self.assertEqual(body["business"], {"pageIndex": 0, "pageSize": 10})

    def test_query_options_with_query_list(self):
        options = {
            "pageIndex": 0,
            "pageSize": 20,
            "sortFields": "createTime_d",
            "queryList": [{"key": "coinId", "value": "USDT", "oper": "=", "join": "and"}],
        }
        self.sdk.list_activities(RAK, options)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/treasury/activities")
        self.assertEqual(body["business"], options)

    def test_query_options_omit_unset(self):
        self.sdk.list_activities(RAK, {})
        _, body = self.last_request()
        self.assertEqual(body["business"], {})


class TestTaskEndpoints(_RecordingTestBase):
    def test_submit_task_returns_none(self):
        result = self.sdk.submit_task(RAK, "task-1", {"confirmed": True})
        call, body = self.last_request()
        self.assertEqual(
            call.url, TEST_BASE_URL + "/api/thirdparty/treasury/submit-task/task-1"
        )
        self.assertEqual(body["business"], {"confirmed": True})
        self.assert_resource_signature(body)
        self.assertIsNone(result)

    def test_list_tasks_with_all_filters(self):
        options = {
            "pageNum": 1,
            "pageSize": 10,
            "businessId": "B-1",
            "taskType": "orders",
            "taskId": "T-1",
            "state": "AUDITING",
        }
        self.sdk.list_tasks(RAK, options)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/treasury/tasks")
        self.assertEqual(body["business"], options)
        self.assertEqual(body["basic"]["authorizationId"], RAK)
        self.assert_resource_signature(body)

    def test_list_tasks_without_filters_sends_empty_business(self):
        self.sdk.list_tasks(RAK)
        _, body = self.last_request()
        self.assertEqual(body["business"], {})

    def test_list_tasks_skips_none_and_unknown_keys(self):
        self.sdk.list_tasks(
            RAK, {"taskId": "T-1", "state": None, "unknown": "x"}
        )
        _, body = self.last_request()
        self.assertEqual(body["business"], {"taskId": "T-1"})

    def test_get_task_detail(self):
        query = {"businessId": "B-1", "taskType": "issues"}
        self.sdk.get_task_detail(RAK, query)
        call, body = self.last_request()
        self.assertEqual(call.url, TEST_BASE_URL + "/api/thirdparty/task/detail")
        self.assertEqual(body["business"], query)
        self.assertEqual(body["basic"]["authorizationId"], RAK)
        self.assert_resource_signature(body)

    def test_list_fund_records(self):
        self.sdk.list_fund_records(RAK, {})
        call, body = self.last_request()
        self.assertEqual(
            call.url, TEST_BASE_URL + "/api/thirdparty/treasury/fund-records"
        )
        self.assertEqual(body["business"], {})

    def test_list_unit_fund_records(self):
        self.sdk.list_unit_fund_records(RAK, {})
        call, body = self.last_request()
        self.assertEqual(
            call.url,
            TEST_BASE_URL + "/api/thirdparty/treasury/unit-fund-records",
        )
        self.assertEqual(body["business"], {})


class TestResultHandling(unittest.TestCase):
    def test_returns_unwrapped_data(self):
        transport = FakeTransport(
            [ok_response({"records": [{"id": 1}], "total": 1, "current": 1, "size": 10})]
        )
        sdk = make_sdk(transport)
        result = sdk.list_treasury_units(RAK)
        self.assertEqual(result["records"], [{"id": 1}])

    def test_propagates_mapped_business_error(self):
        transport = FakeTransport(
            [json_response({"code": 400030, "message": "BOARD_NOT_EXIST", "traceId": "tr"})]
        )
        sdk = make_sdk(transport)
        with self.assertRaises(SDKError) as ctx:
            sdk.list_treasury_units(RAK)
        self.assertEqual(ctx.exception.code, SDKErrorCode.CUSTODY_STATE_ERROR)
        self.assertEqual(ctx.exception.api_code, 400030)
        self.assertEqual(ctx.exception.api_constant, "BOARD_NOT_EXIST")

    def test_propagates_http_error(self):
        transport = FakeTransport(
            [json_response({"code": 400103, "message": "THIRD_PARTY_RESOURCE_KEY_NOT_EXISTS"}, status=403)]
        )
        sdk = make_sdk(transport)
        with self.assertRaises(SDKError) as ctx:
            sdk.list_treasury_units(RAK)
        self.assertEqual(ctx.exception.code, SDKErrorCode.CUSTODY_RESOURCE_NOT_EXISTS)
        self.assertEqual(ctx.exception.http_status, 403)

    def test_timeout_propagates(self):
        transport = FakeTransport([TimeoutError("timed out")])
        sdk = make_sdk(transport)
        with self.assertRaises(SDKError) as ctx:
            sdk.list_treasury_units(RAK)
        self.assertEqual(ctx.exception.code, SDKErrorCode.HTTP_TIMEOUT)


if __name__ == "__main__":
    unittest.main()
