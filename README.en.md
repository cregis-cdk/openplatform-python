<p align="center">English | <a href="./README.md">简体中文</a></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/cregis-cdk/.github/main/assets/logo-horizontal-white.svg">
    <img src="https://raw.githubusercontent.com/cregis-cdk/.github/main/assets/logo-horizontal.svg" width="320" alt="Cregis CDK">
  </picture>
</p>

<p align="center">
  <a href="https://cregis-cdk.github.io">Website</a> ·
  <a href="https://github.com/cregis-cdk">GitHub Org</a> ·
  <a href="https://github.com/cregis-cdk/openplatform-python">Python SDK</a>
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License: MIT"></a>
  <a href="https://docs.python.org/3/"><img src="https://img.shields.io/badge/python-3.9%2B-3776AB.svg" alt="Python 3.9+"></a>
  <a href="https://pypi.org/project/cregis-cdk-openplatform/"><img src="https://img.shields.io/badge/pypi-cregis--cdk--openplatform-blue.svg" alt="PyPI: cregis-cdk-openplatform"></a>
</p>

# Cregis OpenPlatform Python SDK

## Introduction

The official Python SDK (server-side) for Cregis Custody OpenPlatform. The distribution package is `cregis-cdk-openplatform`, the import module is `cregis_cdk_openplatform`, and the current version is `0.1.1`. It covers all 26 business endpoints for **OAuth authorization, merchant / user / Board, Treasury Unit, address management, coins / fund control / whitelist, payout and pooling, task approval, transaction record queries, and callback signature verification**.

- **Zero runtime dependencies**: uses only the Python standard library (`urllib.request`, `hashlib`, `hmac`, `json`, `secrets`)
- **Synchronous HTTP**: built on the standard library `urllib.request` (zero dependencies); callback verification additionally provides `on_callback_async`
- **Automatic signing**: Basic (OAuth / merchant registration without `authorization_id`) and Resource (business endpoints carrying `authorizationId`)
- **Protocol-consistent**: canonical `business` serialization (recursive key sorting of nested objects / objects inside arrays, null / numeric handling) matches the Node SDK, Java SDK, and gateway validation logic
- **Unified error model**: `SDKError` preserves the gateway / custody business code `api_code`, `trace_id`, constant name `api_constant`, category and `is_retryable`; includes a built-in table of 35 custody business codes
- **Callback verification**: HMAC-SHA256 + `X-App-Id` check + `X-Timestamp` replay window (constant-time comparison)
- **Complete typing**: full `TypedDict` request / response definitions, shipped with `py.typed`
- **Injectable Transport**: custom `Transport` / `HttpClient` for testing, proxying and retries

## Access Modes & Vault Environment

The OpenPlatform supports three access modes. **The vault runtime environment (TEE) is determined by the creation method and the authorizing subject**:

| Access Mode | Identity Relationship | Authorization & Calls | Who Determines the Vault Environment |
| --- | --- | --- | --- |
| 1. Target enterprise authorizes the developer to act on its behalf | Developer has no Custody enterprise identity; the target enterprise does | The target enterprise completes authorization on the authorization page; the developer uses `authorizationId` to create treasury units, initiate payouts, etc. on behalf of the target enterprise | Target enterprise (its enterprise environment in Custody) |
| 2. Developer's own enterprise, creating treasury units for target customers | Developer has a Custody enterprise identity; target customers do not need one | The developer enterprise authorizes its own app, then creates treasury units for direct use by target customers | Developer enterprise (DEDICATED enterprises use an independent TEE) |
| 3. Developer's own enterprise, creating enterprises on behalf of target customers | Developer has a Custody enterprise identity; customer enterprises are provisioned by the platform | The host enterprise (the developer's own enterprise) completes authorization first, then calls `registerMerchant` to provision the customer enterprise, vault and project | Host enterprise authorization determines the sharing scope (see below) |

**Vault Runtime Environment (TEE) Notes**

- Enterprises **created directly through the Custody platform** are **DEDICATED enterprises** with an independent TEE environment.
- Enterprises created through the **third-party platform API** (`merchant/register`) are all **SHARED TEE types**, in one of two sharing modes:
  - **Public security domain**: when no independent DEDICATED enterprise provides a TEE environment, the enterprise shares the platform's public TEE security environment.
  - **Private security domain**: when the business service provider (developer) has registered a DEDICATED enterprise in Custody, the enterprises it provisions for merchants share that independent TEE (private security domain).
- In mode 3, the environment of hosted enterprises is determined automatically by the host enterprise authorization — no environment parameters are needed.
- Corresponding SDK methods: authorization `sdk.get_authorization_url(...)`; mode 3 enterprise provisioning `sdk.register_merchant(request, authorization_id)`.

---

## Table of Contents

- [Introduction](#introduction)
- [Access Modes & Vault Environment](#access-modes--vault-environment)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
  - [Constructor and Configuration Options](#constructor-and-configuration-options)
  - [Injecting a Custom Transport](#injecting-a-custom-transport)
- [Authentication and Signing](#authentication-and-signing)
  - [Two Signature Types](#two-signature-types)
  - [sortedBusinessJSON Serialization Rules](#sortedbusinessjson-serialization-rules)
  - [Request Headers and Version](#request-headers-and-version)
  - [Reusable Signing Utilities](#reusable-signing-utilities)
- [API Reference](#api-reference)
  - [Conventions](#conventions)
  - [OAuth Authorization](#oauth-authorization)
  - [Merchant / User / Board](#merchant--user--board)
  - [Treasury Unit](#treasury-unit)
  - [Address Management](#address-management)
  - [Coins / Fund Control / Whitelist](#coins--fund-control--whitelist)
  - [Payout and Pooling](#payout-and-pooling)
  - [Task Approval](#task-approval)
  - [Transaction Records](#transaction-records)
- [Callback Verification](#callback-verification)
  - [Verifying with on_callback](#verifying-with-on_callback)
  - [Low-level CallbackService](#low-level-callbackservice)
- [Error Handling](#error-handling)
  - [Error Code Mapping](#error-code-mapping)
  - [Retry Determination](#retry-determination)
  - [Helper Functions and Constants](#helper-functions-and-constants)
- [Data Types](#data-types)
- [Environment URLs](#environment-urls)
- [Related Links](#related-links)
- [License](#license)

---

## Requirements

- Python >= 3.9 (`pyproject.toml` declares `requires-python = ">=3.9"`)
- No third-party runtime dependencies (`dependencies = []`)
- Type checking is optional: `py.typed` is shipped with the package, so mypy / pyright recognize types directly

---

## Installation

```bash
pip install cregis-cdk-openplatform
```

Install from source (local development):

```bash
pip install .
```

Distribution package name `cregis-cdk-openplatform`, import module name `cregis_cdk_openplatform`:

```python
from cregis_cdk_openplatform import CregisCdkClient
```

---

## Quick Start

Full flow: initialize the client → get the authorization URL → list treasury unit accounts → initiate a payout → submit approval.

```python
from cregis_cdk_openplatform import CregisCdkClient, SDKError

sdk = CregisCdkClient(
    base_url="https://custody-sit.cregis.ae/openplatform",       # SIT
    app_id="550e8400-e29b-41d4-a716-446655440000",              # must be a UUID
    app_secret="your-app-secret",
)

try:
    # 1. Get the authorization URL (Basic signature) and hand it to the frontend to open
    auth = sdk.get_authorization_url({
        "state": "random-state-string",
        "callback": "https://your-app.com/oauth/callback",
    })
    print("open in browser:", auth["authorizeUrl"])

    # 2. After the user confirms on the authorization page, the frontend returns the authorization record ID to the backend
    #    all subsequent business endpoints use it as authorization_id (Resource signature)
    authorization_id = "your-authorization-id"

    # 3. List treasury unit accounts and find the payout account
    unit_id = 80
    accounts = sdk.list_unit_account(authorization_id, unit_id)
    payout_account = next(a for a in accounts if a["type"] == "PAYOUT")

    # 4. Initiate payout: returns an approval task; task["taskId"] is used to submit approval later
    task = sdk.create_payout(authorization_id, {
        "unitId": unit_id,
        "fromAccountId": payout_account["id"],
        "fromAddress": "<payout account address>",
        "payTo": [{"to": "0x0000000000000000000000000000000000000001", "amount": 100}],
        "coinId": payout_account["coinId"],
        "network": payout_account["network"],
        "orderId": "ORDER-20261224-001",
        "merchantType": "NON_FINANCIAL_CORPORATE",
    })
    print("payout task:", task["taskId"], task["state"])

    # 5. Submit approval (confirmed=True approves, False rejects)
    sdk.submit_task(authorization_id, task["taskId"], {"confirmed": True})
    print("task submitted")
except SDKError as err:
    print("SDK error:", err.code, err.api_code, err.trace_id, str(err))
```

> **Request objects** are plain `dict`s (`TypedDict` is only for static type hints; at runtime they are `dict`s).
> Field names match the API JSON (camelCase, e.g. `unitId`, `coinIds`, `payTo`), while method names and parameters use snake_case (e.g. `authorization_id`, `cus_account_id`).
> `get_authorization_url` returns `{"authorizeUrl": ..., "expiresIn": ...}` (`expiresIn` is in seconds); `authorizationId` is returned to the frontend by the authorization page / Web SDK—save it on the backend as the `authorization_id` for subsequent calls.

---

## Configuration

### Constructor and Configuration Options

`CregisCdkClient` supports three construction styles; use any one of them:

```python
from cregis_cdk_openplatform import CregisCdkClient, SDKConfig

# 1) SDKConfig object
sdk = CregisCdkClient(SDKConfig(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id="550e8400-e29b-41d4-a716-446655440000",
    app_secret="your-app-secret",
))

# 2) Mapping (snake_case or camelCase keys both work; unknown keys are ignored)
sdk = CregisCdkClient({
    "baseUrl": "https://custody-sit.cregis.ae/openplatform",
    "appId": "550e8400-e29b-41d4-a716-446655440000",
    "appSecret": "your-app-secret",
})

# 3) Keyword arguments
sdk = CregisCdkClient(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id="550e8400-e29b-41d4-a716-446655440000",
    app_secret="your-app-secret",
    timeout=30,
    debug=False,
)
```

`SDKConfig` fields:

| Parameter | Type | Required | Default | Description |
|------|------|------|------|------|
| `base_url` | `str` | Yes | — | Gateway URL, e.g. `https://custody-sit.cregis.ae/openplatform` (a trailing `/` is normalized automatically) |
| `app_id` | `str` | Yes | — | Application ID (must be a valid UUID) |
| `app_secret` | `str` | Yes | — | Application secret |
| `timeout` | `float` | No | `30` | HTTP request timeout, in **seconds** |
| `debug` | `bool` | No | `False` | Output request / callback verification debug logs (`logging` logger `cregis_cdk_openplatform`) |
| `callback_timestamp_tolerance_ms` | `int` | No | `300000` (5 minutes) | Allowed clock skew for callback `X-Timestamp` (milliseconds); set to `0` to disable replay window checking |

`CregisCdkClient` additionally accepts two optional constructor parameters (keyword-only):

| Parameter | Type | Description |
|------|------|------|
| `transport` | `Transport` | Inject a custom HTTP Transport (default `UrllibTransport()`) |
| `http_client` | `HttpClient` | Directly inject a complete `HttpClient` (takes precedence over `transport`) |

When `config` is passed, keyword arguments (`base_url` / `app_id` / `app_secret` / `timeout` / `debug` / `callback_timestamp_tolerance_ms`) override the corresponding fields.

Invalid configuration raises `SDKError` at construction time: `CONFIG_MISSING_BASE_URL` / `CONFIG_MISSING_APP_ID` / `CONFIG_MISSING_APP_SECRET` / `CONFIG_INVALID_APP_ID`.

```python
sdk.get_config()  # => {"base_url": ..., "app_id": ..., "timeout": ..., "debug": ...}
```

Neither `get_config()` nor `repr(SDKConfig)` exposes `app_secret`. `sdk.http` returns the underlying `HttpClient`; `sdk.callback_service` returns the built-in `CallbackService`.

### Injecting a Custom Transport

```python
from cregis_cdk_openplatform import CregisCdkClient, UrllibTransport
from cregis_cdk_openplatform.http import HTTPResponse

class MyTransport:
    def request(self, method, url, headers, body, timeout):
        # custom sending logic
        return HTTPResponse(status_code=200, body=b'{"code":0,"message":"ok","data":{}}')

sdk = CregisCdkClient(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id="550e8400-e29b-41d4-a716-446655440000",
    app_secret="your-app-secret",
    transport=MyTransport(),
)

# or use a custom urllib opener (proxy, retries, etc.)
import urllib.request

transport = UrllibTransport(
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
)
```

---

## Authentication and Signing

The SDK computes signatures automatically; no manual handling is needed. The request body format is fixed:

```json
{
  "basic": {
    "appId": "...",
    "timestamp": 1742947200,
    "nonce": "32-character random alphanumeric",
    "signature": "32-character lowercase md5",
    "authorizationId": "(Resource signature only)"
  },
  "business": { "...business parameters..." }
}
```

### Two Signature Types

| Scenario | Signature String | Endpoints Used |
|------|--------|----------|
| Basic | `MD5(appSecret + appId + timestamp + nonce + MD5(sortedBusinessJSON))` | `get_authorization_url`, `register_merchant` without `authorization_id` |
| Resource | `MD5(appSecret + appId + authorizationId + timestamp + nonce + MD5(sortedBusinessJSON))` | all other business endpoints, `register_merchant` with `authorization_id` |

### sortedBusinessJSON Serialization Rules

Consistent with the Node SDK's `sortKeys`, the Java SDK's `Signer.sortKeys`, and gateway validation logic:

1. **Object keys are recursively sorted lexicographically**; array element order is preserved, but objects inside arrays are also recursively sorted (including object arrays such as `coinIds`, `primaryManager`, `payTo`).
2. **Null handling**: Python only has `None`. `None` in object properties is **dropped** (equivalent to `null` / `undefined` object properties being dropped in Node); `None` in arrays becomes `{}`; a top-level `None` is treated as `{}`.
3. **Numbers**: integer-valued `float`s (e.g. `100.0`) are normalized to `100`; `NaN` / `inf` output `null` (consistent with JS `JSON.stringify`).
4. **JSON formatting**: compact separators `(",", ":")`, `ensure_ascii=False` (Chinese is not escaped).

> The callback payload digest (see [Callback Verification](#callback-verification)) uses a different rule: keys are recursively sorted but `None` values are **preserved** (consistent with the Node callback service's `sortObjectKeys`).

### Request Headers and Version

The SDK automatically attaches the following request headers:

| Header | Value |
|--------|----|
| `Content-Type` | `application/json` |
| `Accept` | `application/json` |
| `User-Agent` | `github.com/cregis-cdk/openplatform-python/0.1.1 (python)` |
| `X-SDK-Name` | `github.com/cregis-cdk/openplatform-python` |
| `X-SDK-Version` | `0.1.1` |
| `X-SDK-Language` | `python` |

Corresponding exported constants: `SDK_NAME`, `SDK_VERSION`, `SDK_LANGUAGE`, `USER_AGENT`.

Other conventions:

- `timestamp` is Unix **seconds**; the gateway tolerates ±5 minutes; generated automatically for each request.
- `nonce` is 32 random alphanumeric characters (cryptographically secure random from `secrets`), generated randomly for each request.

### Reusable Signing Utilities

```python
from cregis_cdk_openplatform import (
    calculate_basic_signature,
    calculate_resource_signature,
    build_basic_info,
    build_basic_info_with_authorization,
    sort_keys,
    serialize_with_sorted_keys,
    md5,
    generate_nonce,
    get_timestamp,
    is_valid_uuid,
    is_timestamp_valid,
    SignatureType,
)

signature = calculate_basic_signature(
    app_id="550e8400-e29b-41d4-a716-446655440000",
    app_secret="your-app-secret",
    timestamp=1742947200,
    nonce="abc123def456",
    business={"key": "value"},
)
print(signature)
```

Full export list: `md5`, `generate_nonce`, `get_timestamp`, `is_valid_uuid`, `is_timestamp_valid`, `sort_keys`, `sort_object_keys`, `serialize_with_sorted_keys`, `serialize_sorted_json`, `calculate_basic_signature`, `calculate_resource_signature`, `build_basic_info`, `build_basic_info_with_authorization`, `SignatureType` (`BASIC` / `RESOURCE`).

---

## API Reference

### Conventions

- All endpoints use `POST`; the SDK automatically appends the `/api/thirdparty/...` path; do not include a trailing path in `base_url`.
- Except for `get_authorization_url`, the first argument of every method is `authorization_id` (the authorization record ID, i.e. the `authorizationId` obtained by the frontend).
- Return values are the `data` unwrapped from the gateway response envelope; `PaginatedResponse` has the shape `{records, total, current, size, pages?, orders?}`.
- Request parameters are plain `dict`s (`TypedDict` is only for static type hints); field names match the API JSON (camelCase).

### OAuth Authorization

> The authorization page language is carried by the returned `authorizeUrl`: the gateway writes a `language` parameter based on the request language (`Accept-Language`, `zh` / `en`), and the authorization page follows it automatically — no extra parameter is needed.

| Method | Endpoint | Signature | Returns |
|------|------|------|------|
| `get_authorization_url(params)` | `/api/thirdparty/oauth/authorizeUrl` | Basic | `GetAuthorizationUrlResult` |

- `params` (`GetAuthorizationUrlRequest`, all optional) may contain `permissions` (requested permissions, e.g. `["read"]`), `state` (anti-CSRF state value), `callback` (callback notification URL after authorization completes), `token` (custom business token used for identity mapping); `redirectUri` is deprecated and will not be sent.
- Returns `{"authorizeUrl": ..., "expiresIn": ...}` (`expiresIn` in seconds). `authorizationId` is returned to the frontend by the authorization page / Web SDK; save it on the backend as the `authorization_id` for subsequent calls.
- `oauth/verify` is an internal endpoint of the Custody callback gateway and is not provided by the SDK.

### Merchant / User / Board

| Method | Endpoint | Signature | Returns |
|------|------|------|------|
| `register_merchant(request, authorization_id=None)` | `/api/thirdparty/merchant/register` | Basic (no `authorization_id`) / Resource (with `authorization_id`) | `MerchantRegisterResult` |
| `add_user(authorization_id, request)` | `/api/thirdparty/user/add` | Resource | `ConsoleUser` |
| `init_board(authorization_id, request)` | `/api/thirdparty/board/init` | Resource | `MerchantBoard` |
| `update_board(authorization_id, request)` | `/api/thirdparty/board/update` | Resource | `WCCIPCmdAuditTask` |

- **`register_merchant(request, authorization_id=None)`**:
  - **Not passed** (or passed as an empty string): uses Basic signing and requires no `authorizationId`; the request requires `legalName` (`appId` is injected by the gateway from `basic.appId`, no need to pass it).
  - **Passed**: switches to Resource signing and carries it in `basic.authorizationId`; the gateway determines the ownership from the authorization record. Typical scenario: to host a customer enterprise's vault in that enterprise's **DEDICATED enterprise TEE environment**, just pass the `authorization_id` corresponding to that enterprise.
  - Returns `MerchantRegisterResult` (`ecode` / `vaultCode` / `authorizedId` / `alreadyExists`, etc.).
- The `add_user` request requires `email`, `password`; optional `publicKey`, `ecode`, `role`.
- The `init_board` request requires `guardians`, `threshold`; optional `lang`, `note`.
- `update_board` goes through the approval flow and returns an approval task `WCCIPCmdAuditTask`, not the updated Board.

### Treasury Unit

| Method | Endpoint | Signature | Returns |
|------|------|------|------|
| `create_treasury_unit(authorization_id, request)` | `/api/thirdparty/treasury/create` | Resource | `CreateTreasuryUnitResponse` (= `TreasuryUnit`) |
| `create_custom_unit(authorization_id, request)` | `/api/thirdparty/treasury/create-custom` | Resource | `TreasuryUnit` |
| `list_treasury_units(authorization_id, options=None)` | `/api/thirdparty/treasury/list` | Resource | `List[TreasuryUnit]` |
| `list_unit_account(authorization_id, unit_id)` | `/api/thirdparty/treasury/list-unit-account/{unitId}` | Resource | `List[UnitAccount]` |

- The `create_treasury_unit` request requires `unitName`, `businessScope`, `topology`, `coinIds`, `primaryManager`, `payoutManager`; `create_custom_unit` requires `unitName`, `coinIds`, `fundControls`.
- `list_treasury_units`'s `options` is `{pageSize?, pageNum?, sortFields?}` (`0` / empty values are omitted); when not passed, sends an empty `business` `{}`.
- `list_unit_account`'s `unit_id` is in the path; the signed `business` is `{}`.

### Address Management

| Method | Endpoint | Signature | Returns |
|------|------|------|------|
| `get_treasury_unit_address(authorization_id, request)` | `/api/thirdparty/treasury/address` | Resource | `PaginatedResponse` (`ProjectUnitAccountAddress`) |
| `get_unit_address_by_account(authorization_id, cus_account_id, request=None)` | `/api/thirdparty/treasury/address-by-account/{cusAccountId}` | Resource | `PaginatedResponse` (`ProjectUnitAccountAddress`) |
| `create_unit_address(authorization_id, request)` | `/api/thirdparty/treasury/create-unit-address/{unitId}/{accountType}/{network}/{coinId}/{number}` | Resource | `List[AccountAddressVO]` |
| `create_unit_address_by_account(authorization_id, cus_account_id, number)` | `/api/thirdparty/treasury/create-unit-address-by-account/{cusAccountId}/{number}` | Resource | `List[AccountAddressVO]` |

- `GetUnitAddressRequest` fields: `unitId`, `accountType`, `coinId`, `network`, `pageSize`, `pageNum` (all optional); `accountType + coinId + network` is recommended to be passed together, with values coming from `list_unit_account`.
- When `get_unit_address_by_account`'s `request` is `None`, sends an empty `business` `{}`.
- `create_unit_address` requires `unitId`, `accountType`, `network`, `coinId`, `number`; these parameters go in the path (path segments are encoded per `encodeURIComponent` rules), and the signed `business` is `{}`.
- `create_unit_address_by_account`'s `number` is the number of new addresses.

```python
addresses = sdk.get_unit_address_by_account(
    authorization_id,
    10001,
    {"accountType": "PAYIN", "coinId": "USDT", "network": "TRC20"},
)
print(addresses["total"], addresses["records"])
```

### Coins / Fund Control / Whitelist

| Method | Endpoint | Signature | Returns |
|------|------|------|------|
| `add_coins(authorization_id, request)` | `/api/thirdparty/treasury/add-coins` | Resource | `List[WCCIPCmdAuditTask]` |
| `update_fund_control(authorization_id, request)` | `/api/thirdparty/treasury/fund-control-update` | Resource | `WCCIPCmdAuditTask` |
| `update_whitelist(authorization_id, request)` | `/api/thirdparty/treasury/whitelist-update` | Resource | `WCCIPCmdAuditTask` |

- `add_coins` requires `treasuryUnitId`, `coinIds`; optional `accountFundControls`, `note`.
- `update_fund_control` requires `cusAccountId`, `treasuryUnitId`, `fundControls`; optional `businessId`, `note`.
- `update_whitelist` requires `treasuryUnitId`, `cusAccountId`; optional `addItems`, `removeItems`, `allowListEnabled`, `businessId`, `lang`, `note`.

### Payout and Pooling

| Method | Endpoint | Signature | Returns |
|------|------|------|------|
| `create_payout(authorization_id, request)` | `/api/thirdparty/treasury/payout` | Resource | `WCCIPCmdAuditTask` |
| `pooling(authorization_id, request)` | `/api/thirdparty/treasury/pooling` | Resource | `ProjectUnitTransferOutOrder` |

- `create_payout` requires `payTo`, `fromAccountId`, `unitId`, `coinId`, `network`, `fromAddress`, `orderId`, `merchantType`; each `payTo` element is `{to, amount}` (optional `kyaRiskScore`, `ruleNames`); optional `operation` (`withdraw` / `allocate` / `payout`), `toCusAccountId`, `username`, `userId`, `note`, `lang`, `initiator`, `travelRule`. Returns an approval task `WCCIPCmdAuditTask`; use `submit_task` to submit it.
- `pooling` requires `unitId`, `fromAccountId`, `address`, `amount`, `coinId`, `network`; optional `lang`, `note`, `includes`, `excludes`.
- Pooling source accounts only support platform-created acquiring accounts; otherwise it returns `120042 ONLY_ACQUIRING_ACCOUNT_ALLOWED`.

### Task Approval

| Method | Endpoint | Signature | Returns |
|------|------|------|------|
| `submit_task(authorization_id, task_id, request)` | `/api/thirdparty/treasury/submit-task/{taskId}` | Resource | `None` |
| `list_tasks(authorization_id, options=None)` | `/api/thirdparty/treasury/tasks` | Resource | `PaginatedResponse` (`WCCIPCmdAuditTask`) |
| `get_task_detail(authorization_id, query)` | `/api/thirdparty/task/detail` | Resource | `List[WCCIPCmdAuditTask]` |

- The `submit_task` request requires `confirmed` (`True` approve, `False` reject); optional `signatures` (`Dict[str, List[str]]`); on success returns `None` (ignores the response `data`).
- `list_tasks`'s `options` is `TaskListQuery`: `{pageNum?, pageSize?, businessId?, taskType?, taskId?, state?}` (keys with `None` values are omitted).
- `get_task_detail`'s `query` is `TaskDetailQuery`: `{businessId, taskType}`; returns a **plain array** (no pagination envelope), unlike `list_tasks`.

### Transaction Records

| Method | Endpoint | Signature | Returns |
|------|------|------|------|
| `list_transfer_out_orders(authorization_id, options=None)` | `/api/thirdparty/treasury/transfer-out-orders` | Resource | `PaginatedResponse` (`ProjectUnitTransferOutOrder`) |
| `list_transfer_in_orders(authorization_id, options=None)` | `/api/thirdparty/treasury/transfer-in-orders` | Resource | `PaginatedResponse` (`ProjectUnitTransferInOrder`) |
| `list_activities(authorization_id, options=None)` | `/api/thirdparty/treasury/activities` | Resource | `PaginatedResponse` (`ProjectUnitActivity`) |
| `list_fund_records(authorization_id, options=None)` | `/api/thirdparty/treasury/fund-records` | Resource | `PaginatedResponse` (`ProjectUnitFundRecord`) |
| `list_unit_fund_records(authorization_id, options=None)` | `/api/thirdparty/treasury/unit-fund-records` | Resource | `PaginatedResponse` (`ProjectUnitLedgerFundRecord`) |

The `options` of all the above methods is `PaginationQuery`:

| Field | Type | Description |
|------|------|------|
| `pageIndex` | `int` | Page number; `0` is preserved |
| `pageSize` | `int` | Page size (`0` / empty values are omitted) |
| `sortFields` | `str` | Sort fields (empty string is omitted) |
| `queryList` | `List[QueryCondition]` | Query conditions: `{key, value, oper?, join?}` |

```python
page = sdk.list_activities(
    authorization_id,
    {
        "pageIndex": 0,
        "pageSize": 20,
        "queryList": [{"key": "coinId", "value": "USDT", "oper": "="}],
    },
)
for activity in page["records"]:
    print(activity["id"], activity["type"], activity["amount"])
```

---

## Callback Verification

### Verifying with on_callback

Callback metadata is in the request headers (`headers` is case-insensitive); business data is in the request body `body`:

| Header | Description |
|--------|------|
| `X-App-Id` | Application ID; must match the configured `app_id` |
| `X-Timestamp` | Unix **millisecond** timestamp (string) |
| `X-Signature` | HMAC-SHA256 hexadecimal, optionally prefixed with `sha256=` |
| `X-Event` | Optional; present for global event callbacks |

```python
import time

from cregis_cdk_openplatform import CallbackService, CregisCdkClient, SDKError, SDKErrorCode

APP_ID = "550e8400-e29b-41d4-a716-446655440000"
APP_SECRET = "your-app-secret"

sdk = CregisCdkClient(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id=APP_ID,
    app_secret=APP_SECRET,
)

def handle_callback(payload, event):
    # payload is the callback body; event comes from X-Event and is None when missing
    print("event:", event, "payload:", payload)

# callback sent by the platform (here CallbackService reproduces the signature for local self-testing)
payload = {"unitId": 80, "orderId": "ORD-20261224-001"}
timestamp = str(int(time.time() * 1000))
signature = CallbackService().build_signature(
    app_secret=APP_SECRET,
    app_id=APP_ID,
    timestamp=timestamp,
    event="transaction.completed",
    data=payload,
)
req = {
    "headers": {
        "X-App-Id": APP_ID,
        "X-Timestamp": timestamp,
        "X-Signature": "sha256=" + signature,
        "X-Event": "transaction.completed",
    },
    "body": payload,
}

try:
    sdk.on_callback(req, handle_callback)
except SDKError as err:
    if err.code == SDKErrorCode.SIGNATURE_INVALID:
        # verification failed: return 4xx and do not execute business logic
        print("invalid callback:", err.message)
    else:
        raise
```

`on_callback(req, handler)` validates the following in order before calling `handler(payload, event)`:

1. Missing `X-Signature` / `X-Timestamp` / `X-App-Id` → `SDKError(SIGNATURE_INVALID)`;
2. `X-App-Id` must match the configured `app_id`, otherwise `SDKError(SIGNATURE_INVALID)`;
3. `X-Timestamp` (milliseconds) must fall within the `callback_timestamp_tolerance_ms` (default 5 minutes) window; skipped when configured as `0`;
4. HMAC-SHA256 signature verification passes (`hmac.compare_digest` constant-time comparison); failure throws `SDKError(SIGNATURE_INVALID)`;
5. Only after all checks pass is `handler(payload, event)` called, and its return value is returned.

Signing algorithm:

```
Without event: HMAC-SHA256(appSecret, appId + "." + timestamp + "." + md5(sortedJSON(data)))
With event:    HMAC-SHA256(appSecret, appId + "." + event + "." + timestamp + "." + md5(sortedJSON(data)))
```

where `sortedJSON(data)` recursively sorts keys, preserves array order, and **preserves `null` values** (unlike the request signature's `sortedBusinessJSON`); `data` is the parsed callback body.

> Verification relies on the raw content of the callback body: before calling `on_callback`, do not filter fields, convert types, or remove empty values from the body.

`handler` may be a synchronous function or an `async` function:

- Synchronous function: `on_callback` returns its return value directly.
- `async` function: executed by the SDK via `asyncio.run` in a synchronous context and the result is returned; if inside an existing event loop (e.g. an async web framework), use `await sdk.on_callback_async(req, handler)`—calling `on_callback` directly raises `RuntimeError`.

```python
async def handle_callback_async(payload, event):
    ...

result = await sdk.on_callback_async(req, handle_callback_async)
```

### Low-level CallbackService

```python
from cregis_cdk_openplatform import CallbackService

service = CallbackService()

signature = service.build_signature(
    app_secret="your-app-secret",
    app_id="550e8400-e29b-41d4-a716-446655440000",
    timestamp="1766620800000",
    event="transaction.completed",
    data={"taskId": "T-1", "amount": "100"},
)

ok = service.verify_signature(
    app_secret="your-app-secret",
    app_id="550e8400-e29b-41d4-a716-446655440000",
    timestamp="1766620800000",
    signature=signature,
    event="transaction.completed",
    data={"taskId": "T-1", "amount": "100"},
)  # True
```

When `data` is not passed (`None`), the signature string does not include the payload digest; passing `{}` still includes the digest (`md5("{}")`). `build_data_digest(data)` returns the payload digest separately.

---

## Error Handling

All failed calls raise `SDKError`.

| Attribute / Method | Description |
|-------------|------|
| `code` / `error_code` | Classified `SDKErrorCode` (`str` enum, e.g. `SDKErrorCode.CUSTODY_STATE_ERROR == "CUSTODY_STATE_ERROR"`) |
| `message` | Human-readable error message (equivalent to `str(err)`) |
| `api_code` | Raw business code returned by the gateway / custody (e.g. `400030`); `None` for transport-layer errors |
| `api_constant` / `constant` | Custody constant name (e.g. `"BOARD_NOT_EXIST"`), otherwise `None` |
| `api_meaning` | English meaning of the custody business code |
| `category` | Custody category: `VALIDATION` / `AUTH` / `STATE` / `CAPACITY` / `INFRA`; `None` for non-custody errors |
| `trace_id` | `traceId` from the gateway response |
| `http_status` | HTTP status code; `0` for transport-layer errors; `None` for configuration errors |
| `details` | API response's `{"apiCode": ..., "traceId": ...}` (`None` if absent) |
| `is_retryable` | Whether the error is retryable (see [Retry Determination](#retry-determination)) |
| `to_dict()` / `to_json()` | Serialize to a JSON-friendly dict (including `name` / `code` / ... / `stack`) |

```python
from cregis_cdk_openplatform import (
    CregisCdkClient,
    SDKError,
    SDKErrorCode,
    is_custody_error,
    is_retryable_error,
)

sdk = CregisCdkClient(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id="550e8400-e29b-41d4-a716-446655440000",
    app_secret="your-app-secret",
)

try:
    sdk.create_payout("your-authorization-id", {
        "unitId": 80,
        "fromAccountId": 10001,
        "fromAddress": "0x0000000000000000000000000000000000000000",
        "payTo": [{"to": "0x0000000000000000000000000000000000000001", "amount": 100}],
        "coinId": "USDT",
        "network": "TRC20",
        "orderId": "ORDER-20261224-001",
        "merchantType": "NON_FINANCIAL_CORPORATE",
    })
except SDKError as err:
    print(err.code)          # e.g. SDKErrorCode.CUSTODY_STATE_ERROR
    print(err.api_code)      # e.g. 400030
    print(err.api_constant)  # e.g. "BOARD_NOT_EXIST"
    print(err.category)      # e.g. "STATE"
    print(err.http_status)   # e.g. 200 / 400 / 0
    print(err.trace_id)      # gateway traceId
    print(err.is_retryable)  # False
    if err.code == SDKErrorCode.CUSTODY_INSUFFICIENT_FUNDS:
        ...
    if is_custody_error(err):
        print(err.to_dict())
    if is_retryable_error(err):
        ...  # safe to retry
```

### Error Code Mapping

| Source | `api_code` | `code` |
|------|------------|--------|
| Gateway | `40001` | `VALIDATION_MISSING_REQUIRED` |
| Gateway | `40002` | `VALIDATION_INVALID_FORMAT` |
| Gateway | `40101`–`40107` | `API_UNAUTHORIZED` |
| Gateway | `40301` | `API_FORBIDDEN` |
| Gateway | `40401` | `API_NOT_FOUND` |
| Gateway | `40901` / `40902` | `API_CONFLICT` |
| Gateway | `42901` | `API_RATE_LIMITED` |
| Gateway | `500` (upstream non-2xx; the gateway discards the upstream response body) | `API_SERVER_ERROR` |
| Gateway | `50001` / `50301` | `API_SERVER_ERROR` |
| Custody | `400103` (`THIRD_PARTY_RESOURCE_KEY_NOT_EXISTS`) | `CUSTODY_RESOURCE_NOT_EXISTS` |
| Custody | `300004` / `400440` | `CUSTODY_INSUFFICIENT_FUNDS` |
| Custody | category `VALIDATION` (e.g. `400216`, `120042`) | `CUSTODY_VALIDATION_ERROR` |
| Custody | category `STATE` (e.g. `400030`, `400006`) | `CUSTODY_STATE_ERROR` |
| Custody | other registered codes (e.g. `400441`, `400012`) | `CUSTODY_BUSINESS_ERROR` |
| Unknown | other `40000`–`49999` | `API_ERROR` (message includes `[code]`) |
| Transport | — (`api_code` is `None`) | `HTTP_TIMEOUT` / `HTTP_NETWORK_ERROR` |
| Response parsing | — | `API_ERROR` (invalid JSON / empty response / missing `code`) |

- A response envelope with `code` of `0` or `200` is treated as success and returns `data` (when there is no `data` field, returns the entire response body).
- When HTTP status >= 400 and the response body is not a `{code, message}` envelope: a semantic message is produced from the HTTP status (`Bad request` / `Unauthorized` / `Forbidden` / `Not found` / `Rate limit exceeded` / `Internal server error`, etc.), with `code` being `API_SERVER_ERROR` (>= 500) or `API_ERROR` (otherwise).
- All 35 custody business codes with their meanings and categories are in `CUSTODY_ERROR_INFO` (identical entry-by-entry to the Node SDK).

### Retry Determination

- Custody business codes prioritize the `retryable` flag in the error registry (e.g. `400441` is `True`, `400030` is `False`).
- Other errors: HTTP status >= 500 is `True`; transport-layer timeout / network errors (`HTTP_TIMEOUT` / `HTTP_NETWORK_ERROR`) are `True`; all others (4xx, etc.) are `False`.
- `is_retryable_error(error)` is a safe wrapper for `error.is_retryable` (returns `False` for non-`SDKError` values).

### Helper Functions and Constants

| Name | Description |
|------|------|
| `is_custody_error(error)` | Whether this is a registered custody business-code error |
| `is_retryable_error(error)` | Whether this is a retryable error |
| `get_custody_error_info(code)` | Returns `CustodyErrorInfo` (`constant` / `meaning` / `meaning_zh` / `category` / `retryable`), or `None` if not found |
| `CustodyErrorCode` | 35 custody business code constants (`CustodyErrorCode.BOARD_NOT_EXIST == 400030`) |
| `CUSTODY_ERROR_INFO` | `code -> CustodyErrorInfo` registry |
| `CUSTODY_ERRORS_BY_ROUTE` | Gateway `routeId` → list of custody business codes that endpoint may return |
| `ErrorCodeMessages` | `SDKErrorCode -> default message text` |
| `SDKErrorCode` | SDK error code enum (compatible alias `ErrorCode`) |
| `CustodyErrorInfo` | Custody error metadata (compatible alias `CustodyErrorDetail`) |

---

## Data Types

Type definitions live in `cregis_cdk_openplatform.types` and are exported at the package top level:

- **Request types**: `CreatePayoutRequest`, `CreateTreasuryUnitRequest`, `CreateCustomUnitRequest`, `MerchantRegisterRequest`, `InitBoardRequest`, `UpdateBoardRequest`, `CreateUnitAddressRequest`, `GetUnitAddressRequest`, `PoolingRequest`, `AddUnitCoinsRequest`, `FundControlUpdateRequest`, `WhitelistUpdateRequest`, `SubmitTaskRequest`, `AddUserRequest`, `GetAuthorizationUrlRequest`, `TaskListQuery`, `TaskDetailQuery`, `PaginationQuery`, `QueryCondition`, etc. Request types are split into a required-fields base class + optional-fields subclass (`total=False`); all fields of `GetAuthorizationUrlRequest` are optional.
- **Response types**: `TreasuryUnit`, `PaginatedResponse`, `ProjectUnitAccountAddress`, `AccountAddressVO`, `UnitAccount`, `WCCIPCmdAuditTask`, `ProjectUnitActivity`, `ProjectUnitTransferOutOrder`, `ProjectUnitTransferInOrder`, `ProjectUnitFundRecord`, `ProjectUnitLedgerFundRecord`, `MerchantRegisterResult`, `Merchant`, `ConsoleUser`, `MerchantBoard`, etc., all `total=False` (the gateway may omit some fields in different environments); `GetAuthorizationUrlResult`'s `authorizeUrl` / `expiresIn` are both required.
- **Enum values** are given as `Literal` type aliases: `BusinessScope`, `Topology`, `AccountType`, `VaultAccountType`, `PayoutOperation`, `MerchantType`, `AuditTaskStatus`, `TransferOutOrderStatus`, `TransferInOrderStatus`, `ActivityStatus`, `TxType`, `LangCode`, `CallbackEventType`, etc.
- **Compatible aliases**: `CreateTreasuryUnitResponse` (= `TreasuryUnit`), `UnitAddress` (= `ProjectUnitAccountAddress`), `AuditTask` (= `WCCIPCmdAuditTask`), `LegacyCreateTreasuryUnitResponse` (legacy response shape).
- **Callback types**: `CallbackPayload` (`Dict[str, Any]`), `CallbackRequest` (`{headers, body}`).
- `PaginatedResponse` is `{records, total, current, size, pages?, orders?}`.

```python
from typing import cast

from cregis_cdk_openplatform import CregisCdkClient, CreatePayoutRequest, WCCIPCmdAuditTask

sdk = CregisCdkClient(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id="550e8400-e29b-41d4-a716-446655440000",
    app_secret="your-app-secret",
)

request: CreatePayoutRequest = {
    "unitId": 80,
    "fromAccountId": 10001,
    "fromAddress": "0x0000000000000000000000000000000000000000",
    "payTo": [{"to": "0x0000000000000000000000000000000000000001", "amount": 100}],
    "coinId": "USDT",
    "network": "TRC20",
    "orderId": "ORDER-20261224-001",
    "merchantType": "NON_FINANCIAL_CORPORATE",
}

task = cast(WCCIPCmdAuditTask, sdk.create_payout("your-authorization-id", request))
```

---

## Environment URLs

| Environment | `base_url` |
|------|------------|
| Local | `http://127.0.0.1:1000` |
| SIT sandbox | `https://custody-sit.cregis.ae/openplatform` |
| Keyfort sandbox | `https://custody.cregis.ae/openplatform` |
| Keyfort production | `https://keyfort.cregis.com/openplatform` |

The SDK automatically appends the `/api/thirdparty/...` path; a trailing `/` in `base_url` is normalized automatically. `authorization_id` / `app_secret` are not interchangeable across environments.

---

## Related Links

- Website: <https://cregis-cdk.github.io>
- GitHub org: <https://github.com/cregis-cdk>
- Python SDK repository: <https://github.com/cregis-cdk/openplatform-python>
- PyPI: <https://pypi.org/project/cregis-cdk-openplatform/>
- Issues: <https://github.com/cregis-cdk/openplatform-python/issues>

---

## License

MIT License; see [LICENSE](./LICENSE) for details.
