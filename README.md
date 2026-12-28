<p align="center"><a href="./README.en.md">English</a> | 简体中文</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/cregis-cdk/.github/main/assets/logo-horizontal-white.svg">
    <img src="https://raw.githubusercontent.com/cregis-cdk/.github/main/assets/logo-horizontal.svg" width="320" alt="Cregis CDK">
  </picture>
</p>

<p align="center">
  <a href="https://cregis-cdk.github.io">官网</a> ·
  <a href="https://github.com/cregis-cdk">GitHub 组织</a> ·
  <a href="https://github.com/cregis-cdk/openplatform-python">Python SDK</a>
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License: MIT"></a>
  <a href="https://docs.python.org/3/"><img src="https://img.shields.io/badge/python-3.9%2B-3776AB.svg" alt="Python 3.9+"></a>
  <a href="https://pypi.org/project/cregis-cdk-openplatform/"><img src="https://img.shields.io/badge/pypi-cregis--cdk--openplatform-blue.svg" alt="PyPI: cregis-cdk-openplatform"></a>
</p>

# Cregis OpenPlatform Python SDK

## 简介

Cregis Custody OpenPlatform 的官方 Python SDK（服务端），发行包 `cregis-cdk-openplatform`，导入模块 `cregis_cdk_openplatform`，当前版本 `0.1.0`。覆盖 **OAuth 授权、商户 / 用户 / Board、财务单元（Treasury Unit）、地址管理、币种 / 资金控制 / 白名单、出金与归集、任务审批、交易记录查询、回调验签** 全部 26 个业务接口。

- **零运行时依赖**：仅使用 Python 标准库（`urllib.request`、`hashlib`、`hmac`、`json`、`secrets`）
- **同步 HTTP**：基于标准库 `urllib.request`（零依赖）；回调验签另提供 `on_callback_async`
- **自动签名**：Basic（OAuth / 未传 `authorization_id` 的商户注册）与 Resource（业务接口，携带 `authorizationId`）
- **协议一致**：`business` 规范化（嵌套对象 / 数组内对象递归 key 排序、空值 / 数字处理）与 Node SDK、Java SDK 及网关校验逻辑一致
- **统一错误模型**：`SDKError` 保留网关 / custody 业务码 `api_code`、`trace_id`、常量名 `api_constant`、分类与 `is_retryable`；内置 35 个 custody 业务码表
- **回调验签**：HMAC-SHA256 + `X-App-Id` 校验 + `X-Timestamp` 重放窗口（常量时间比较）
- **完整类型**：全量 `TypedDict` 请求 / 响应定义，随包提供 `py.typed`
- **可注入 Transport**：自定义 `Transport` / `HttpClient` 便于测试、代理与重试

## 接入模式与金库环境

开放平台支持三种接入模式。**金库运行环境（TEE）随创建方式与授权主体确定**：

| 接入模式 | 身份关系 | 授权与调用 | 金库环境由谁决定 |
| --- | --- | --- | --- |
| 1. 目标企业授权开发者代操作 | 开发者无 Custody 企业身份，目标企业有 | 目标企业完成授权页授权，开发者用 `authorizationId` 代目标企业创建财务单元、发起出金等 | 目标企业（其在 Custody 的企业环境） |
| 2. 开发者自有企业，创建财务单元供目标客户使用 | 开发者有 Custody 企业身份，目标客户无需有 | 开发者企业授权自己的应用，再创建财务单元直接给目标客户使用 | 开发者企业（DEDICATED 企业使用独立 TEE） |
| 3. 开发者自有企业，代目标客户创建企业 | 开发者有 Custody 企业身份，客户企业由平台代建 | 宿主企业（开发者自己的企业）先完成授权，再调用 `registerMerchant` 代建客户企业、金库与项目 | 宿主企业授权决定共享范围（见下） |

**金库运行环境（TEE）说明**

- 通过 **Custody 平台直接创建**的企业是 **DEDICATED 企业**，拥有独立 TEE 环境。
- 通过**三方平台接口**（`merchant/register`）创建的企业都是 **SHARED 共享 TEE 类型**，分两种共享模式：
  - **公共安全域**：没有独立的 DEDICATED 企业提供 TEE 环境时，企业共享平台公共 TEE 安全环境。
  - **私有安全域**：业务服务商（开发者）在 Custody 注册了 DEDICATED 企业时，其为商户代建的企业共享该独立 TEE（私有安全域）。
- 模式 3 代建企业的环境归属由宿主企业授权自动确定，无需自行传入环境参数。
- 本 SDK 对应方法：授权 `sdk.get_authorization_url(...)`；模式 3 代建企业 `sdk.register_merchant(request, authorization_id)`。

---

## 目录

- [简介](#简介)
- [接入模式与金库环境](#接入模式与金库环境)
- [环境要求](#环境要求)
- [安装](#安装)
- [快速开始](#快速开始)
- [配置](#配置)
  - [构造函数与配置项](#构造函数与配置项)
  - [注入自定义 Transport](#注入自定义-transport)
- [认证与签名](#认证与签名)
  - [两类签名](#两类签名)
  - [sortedBusinessJSON 序列化规则](#sortedbusinessjson-序列化规则)
  - [请求头与版本](#请求头与版本)
  - [可复用签名工具](#可复用签名工具)
- [API Reference](#api-reference)
  - [约定](#约定)
  - [OAuth 授权](#oauth-授权)
  - [商户 / 用户 / Board](#商户--用户--board)
  - [财务单元 Treasury Unit](#财务单元-treasury-unit)
  - [地址管理](#地址管理)
  - [币种 / 资金控制 / 白名单](#币种--资金控制--白名单)
  - [出金与归集](#出金与归集)
  - [任务审批](#任务审批)
  - [交易记录](#交易记录)
- [回调验签](#回调验签)
  - [使用 on_callback 验签](#使用-on_callback-验签)
  - [底层 CallbackService](#底层-callbackservice)
- [错误处理](#错误处理)
  - [错误码映射](#错误码映射)
  - [重试判断](#重试判断)
  - [辅助函数与常量](#辅助函数与常量)
- [数据类型](#数据类型)
- [环境地址](#环境地址)
- [相关链接](#相关链接)
- [License](#license)

---

## 环境要求

- Python >= 3.9（`pyproject.toml` 声明 `requires-python = ">=3.9"`）
- 无第三方运行时依赖（`dependencies = []`）
- 类型检查可选：随包提供 `py.typed`，mypy / pyright 可直接识别类型

---

## 安装

```bash
pip install cregis-cdk-openplatform
```

从源码安装（本地开发）：

```bash
pip install .
```

发行包名 `cregis-cdk-openplatform`，导入模块名 `cregis_cdk_openplatform`：

```python
from cregis_cdk_openplatform import CregisCdkClient
```

---

## 快速开始

完整流程：客户端初始化 → 获取授权 URL → 查询财务单元账户 → 发起出金 → 提交审批。

```python
from cregis_cdk_openplatform import CregisCdkClient, SDKError

sdk = CregisCdkClient(
    base_url="https://custody-sit.cregis.ae/openplatform",       # SIT
    app_id="550e8400-e29b-41d4-a716-446655440000",              # 必须是 UUID
    app_secret="your-app-secret",
)

try:
    # 1. 获取授权 URL（Basic 签名），交给前端打开
    auth = sdk.get_authorization_url({
        "state": "random-state-string",
        "callback": "https://your-app.com/oauth/callback",
    })
    print("open in browser:", auth["authorizeUrl"])

    # 2. 用户在授权页确认后，前端把授权记录 ID 回传给后端
    #    后续业务接口统一以它作为 authorization_id（Resource 签名）
    authorization_id = "your-authorization-id"

    # 3. 查询财务单元账户，找到出金账户
    unit_id = 80
    accounts = sdk.list_unit_account(authorization_id, unit_id)
    payout_account = next(a for a in accounts if a["type"] == "PAYOUT")

    # 4. 发起出金：返回审批任务，task["taskId"] 用于后续提交审批
    task = sdk.create_payout(authorization_id, {
        "unitId": unit_id,
        "fromAccountId": payout_account["id"],
        "fromAddress": "<出金账户地址>",
        "payTo": [{"to": "0x0000000000000000000000000000000000000001", "amount": 100}],
        "coinId": payout_account["coinId"],
        "network": payout_account["network"],
        "orderId": "ORDER-20261224-001",
        "merchantType": "NON_FINANCIAL_CORPORATE",
    })
    print("payout task:", task["taskId"], task["state"])

    # 5. 提交审批（confirmed=True 同意，False 拒绝）
    sdk.submit_task(authorization_id, task["taskId"], {"confirmed": True})
    print("task submitted")
except SDKError as err:
    print("SDK error:", err.code, err.api_code, err.trace_id, str(err))
```

> **请求对象**是普通 `dict`（`TypedDict` 仅作静态类型提示，运行时就是 `dict`）。
> 字段名与接口 JSON 保持一致（camelCase，如 `unitId`、`coinIds`、`payTo`），方法名与参数使用 snake_case（如 `authorization_id`、`cus_account_id`）。
> `get_authorization_url` 返回 `{"authorizeUrl": ..., "expiresIn": ...}`（`expiresIn` 单位为秒）；`authorizationId` 由授权页 / Web SDK 返回给前端，请在后端保存为后续的 `authorization_id`。

---

## 配置

### 构造函数与配置项

`CregisCdkClient` 支持三种构造方式，任选其一：

```python
from cregis_cdk_openplatform import CregisCdkClient, SDKConfig

# 1) SDKConfig 对象
sdk = CregisCdkClient(SDKConfig(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id="550e8400-e29b-41d4-a716-446655440000",
    app_secret="your-app-secret",
))

# 2) 映射（snake_case 或 camelCase key 均可，未知 key 忽略）
sdk = CregisCdkClient({
    "baseUrl": "https://custody-sit.cregis.ae/openplatform",
    "appId": "550e8400-e29b-41d4-a716-446655440000",
    "appSecret": "your-app-secret",
})

# 3) 关键字参数
sdk = CregisCdkClient(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id="550e8400-e29b-41d4-a716-446655440000",
    app_secret="your-app-secret",
    timeout=30,
    debug=False,
)
```

`SDKConfig` 字段：

| 参数 | 类型 | 必填 | 默认 | 说明 |
|------|------|------|------|------|
| `base_url` | `str` | 是 | — | 网关地址，如 `https://custody-sit.cregis.ae/openplatform`（末尾 `/` 自动归一化） |
| `app_id` | `str` | 是 | — | 应用 ID（必须是合法 UUID） |
| `app_secret` | `str` | 是 | — | 应用密钥 |
| `timeout` | `float` | 否 | `30` | HTTP 请求超时，单位 **秒** |
| `debug` | `bool` | 否 | `False` | 输出请求 / 回调验签调试日志（`logging` logger `cregis_cdk_openplatform`） |
| `callback_timestamp_tolerance_ms` | `int` | 否 | `300000`（5 分钟） | 回调 `X-Timestamp` 允许的时钟偏差（毫秒）；设为 `0` 关闭重放窗口校验 |

`CregisCdkClient` 额外接受两个可选构造参数（仅关键字）：

| 参数 | 类型 | 说明 |
|------|------|------|
| `transport` | `Transport` | 注入自定义 HTTP Transport（默认 `UrllibTransport()`） |
| `http_client` | `HttpClient` | 直接注入完整 `HttpClient`（优先级高于 `transport`） |

传入 `config` 时，关键字参数（`base_url` / `app_id` / `app_secret` / `timeout` / `debug` / `callback_timestamp_tolerance_ms`）会覆盖对应字段。

无效配置在构造时抛出 `SDKError`：`CONFIG_MISSING_BASE_URL` / `CONFIG_MISSING_APP_ID` / `CONFIG_MISSING_APP_SECRET` / `CONFIG_INVALID_APP_ID`。

```python
sdk.get_config()  # => {"base_url": ..., "app_id": ..., "timeout": ..., "debug": ...}
```

`get_config()` 与 `repr(SDKConfig)` 均不会暴露 `app_secret`。`sdk.http` 返回底层 `HttpClient`，`sdk.callback_service` 返回内置 `CallbackService`。

### 注入自定义 Transport

```python
from cregis_cdk_openplatform import CregisCdkClient, UrllibTransport
from cregis_cdk_openplatform.http import HTTPResponse

class MyTransport:
    def request(self, method, url, headers, body, timeout):
        # 自定义发送逻辑
        return HTTPResponse(status_code=200, body=b'{"code":0,"message":"ok","data":{}}')

sdk = CregisCdkClient(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id="550e8400-e29b-41d4-a716-446655440000",
    app_secret="your-app-secret",
    transport=MyTransport(),
)

# 或使用自定义 urllib opener（代理、重试等）
import urllib.request

transport = UrllibTransport(
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
)
```

---

## 认证与签名

SDK 自动计算签名，无需手动处理。请求体格式固定为：

```json
{
  "basic": {
    "appId": "...",
    "timestamp": 1742947200,
    "nonce": "32位随机字母数字",
    "signature": "32位小写md5",
    "authorizationId": "（仅 Resource 签名）"
  },
  "business": { "...业务参数..." }
}
```

### 两类签名

| 场景 | 签名串 | 使用接口 |
|------|--------|----------|
| Basic | `MD5(appSecret + appId + timestamp + nonce + MD5(sortedBusinessJSON))` | `get_authorization_url`、未传 `authorization_id` 的 `register_merchant` |
| Resource | `MD5(appSecret + appId + authorizationId + timestamp + nonce + MD5(sortedBusinessJSON))` | 其余全部业务接口、传入 `authorization_id` 的 `register_merchant` |

### sortedBusinessJSON 序列化规则

与 Node SDK 的 `sortKeys`、Java SDK 的 `Signer.sortKeys` 以及网关校验逻辑保持一致：

1. **对象 key 递归按字典序排序**；数组元素顺序保留，但数组内的对象同样递归排序（含 `coinIds`、`primaryManager`、`payTo` 等对象数组）。
2. **空值处理**：Python 只有 `None`。对象属性中的 `None` 会被**丢弃**（等价 Node 中对象属性 `null` / `undefined` 被丢弃）；数组中的 `None` 变为 `{}`；顶层 `None` 视为 `{}`。
3. **数字**：整数型 `float`（如 `100.0`）规范化为 `100`；`NaN` / `inf` 输出 `null`（与 JS `JSON.stringify` 一致）。
4. **JSON 格式**：紧凑分隔符 `(",", ":")`，`ensure_ascii=False`（中文不转义）。

> 回调载荷摘要（见[回调验签](#回调验签)）使用另一套规则：key 递归排序但**保留** `None` 值（与 Node 回调服务 `sortObjectKeys` 一致）。

### 请求头与版本

SDK 自动附带以下请求头：

| Header | 值 |
|--------|----|
| `Content-Type` | `application/json` |
| `Accept` | `application/json` |
| `User-Agent` | `github.com/cregis-cdk/openplatform-python/0.1.0 (python)` |
| `X-SDK-Name` | `github.com/cregis-cdk/openplatform-python` |
| `X-SDK-Version` | `0.1.0` |
| `X-SDK-Language` | `python` |

对应导出常量：`SDK_NAME`、`SDK_VERSION`、`SDK_LANGUAGE`、`USER_AGENT`。

其他约定：

- `timestamp` 为 Unix **秒**，网关容差 ±5 分钟；每次请求自动生成。
- `nonce` 为 32 位随机字母数字（`secrets` 密码学安全随机数），每次请求随机生成。

### 可复用签名工具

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

完整导出：`md5`、`generate_nonce`、`get_timestamp`、`is_valid_uuid`、`is_timestamp_valid`、`sort_keys`、`sort_object_keys`、`serialize_with_sorted_keys`、`serialize_sorted_json`、`calculate_basic_signature`、`calculate_resource_signature`、`build_basic_info`、`build_basic_info_with_authorization`、`SignatureType`（`BASIC` / `RESOURCE`）。

---

## API Reference

### 约定

- 所有接口均为 `POST`，SDK 自动拼接 `/api/thirdparty/...` 路径；`base_url` 不要带尾部路径。
- 除 `get_authorization_url` 外，方法的第一个参数均为 `authorization_id`（授权记录 ID，即前端拿到的 `authorizationId`）。
- 返回值为网关响应信封解包后的 `data`；`PaginatedResponse` 形如 `{records, total, current, size, pages?, orders?}`。
- 请求参数为普通 `dict`（`TypedDict` 仅作静态类型提示），字段名与接口 JSON 一致（camelCase）。

### OAuth 授权

> 授权页语言由返回的 `authorizeUrl` 携带：网关按 `oauth/authorizeUrl` 请求头中的语言（`Accept-Language`，支持 `zh` / `en`）在授权地址上写入 `language` 参数，授权页自动按该语言展示与调用接口，无需额外传参。

| 方法 | 接口 | 签名 | 返回 |
|------|------|------|------|
| `get_authorization_url(params)` | `/api/thirdparty/oauth/authorizeUrl` | Basic | `GetAuthorizationUrlResult` |

- `params`（`GetAuthorizationUrlRequest`，全部可选）可包含 `permissions`（申请权限，如 `["read"]`）、`state`（防 CSRF 状态值）、`callback`（授权完成后的回调通知地址）、`token`（自定义业务 token，用于身份映射）；`redirectUri` 已废弃且不会被发送。
- 返回 `{"authorizeUrl": ..., "expiresIn": ...}`（`expiresIn` 为秒）。`authorizationId` 由授权页 / Web SDK 返回给前端，请在后端保存为后续的 `authorization_id`。
- `oauth/verify` 属于 Custody 回调网关内部接口，SDK 不提供。

### 商户 / 用户 / Board

| 方法 | 接口 | 签名 | 返回 |
|------|------|------|------|
| `register_merchant(request, authorization_id=None)` | `/api/thirdparty/merchant/register` | Basic（未传 `authorization_id`）/ Resource（传入） | `MerchantRegisterResult` |
| `add_user(authorization_id, request)` | `/api/thirdparty/user/add` | Resource | `ConsoleUser` |
| `init_board(authorization_id, request)` | `/api/thirdparty/board/init` | Resource | `MerchantBoard` |
| `update_board(authorization_id, request)` | `/api/thirdparty/board/update` | Resource | `WCCIPCmdAuditTask` |

- **`register_merchant(request, authorization_id=None)`**：
  - **不传**（或传空字符串）：使用 Basic 签名，不需要 `authorizationId`；请求必填 `legalName`（`appId` 由网关按 `basic.appId` 自动注入，无需传递）。
  - **传入**：改用 Resource 签名并在 `basic.authorizationId` 中携带，由网关按授权记录确定归属。典型场景：把客户企业金库托管到该企业已开通的 **DEDICATED 企业 TEE 环境**时，只需传入该企业对应的 `authorization_id`。
  - 返回 `MerchantRegisterResult`（`ecode` / `vaultCode` / `authorizedId` / `alreadyExists` 等）。
- `add_user` 请求必填 `email`、`password`，可选 `publicKey`、`ecode`、`role`。
- `init_board` 请求必填 `guardians`、`threshold`，可选 `lang`、`note`。
- `update_board` 走审批流，返回审批任务 `WCCIPCmdAuditTask`，不是更新后的 Board。

### 财务单元 Treasury Unit

| 方法 | 接口 | 签名 | 返回 |
|------|------|------|------|
| `create_treasury_unit(authorization_id, request)` | `/api/thirdparty/treasury/create` | Resource | `CreateTreasuryUnitResponse`（= `TreasuryUnit`） |
| `create_custom_unit(authorization_id, request)` | `/api/thirdparty/treasury/create-custom` | Resource | `TreasuryUnit` |
| `list_treasury_units(authorization_id, options=None)` | `/api/thirdparty/treasury/list` | Resource | `List[TreasuryUnit]` |
| `list_unit_account(authorization_id, unit_id)` | `/api/thirdparty/treasury/list-unit-account/{unitId}` | Resource | `List[UnitAccount]` |

- `create_treasury_unit` 请求必填 `unitName`、`businessScope`、`topology`、`coinIds`、`primaryManager`、`payoutManager`；`create_custom_unit` 必填 `unitName`、`coinIds`、`fundControls`。
- `list_treasury_units` 的 `options` 为 `{pageSize?, pageNum?, sortFields?}`（`0` / 空值会被省略）；不传时发送空 `business` `{}`。
- `list_unit_account` 的 `unit_id` 在路径中，签名 `business` 为 `{}`。

### 地址管理

| 方法 | 接口 | 签名 | 返回 |
|------|------|------|------|
| `get_treasury_unit_address(authorization_id, request)` | `/api/thirdparty/treasury/address` | Resource | `PaginatedResponse`（`ProjectUnitAccountAddress`） |
| `get_unit_address_by_account(authorization_id, cus_account_id, request=None)` | `/api/thirdparty/treasury/address-by-account/{cusAccountId}` | Resource | `PaginatedResponse`（`ProjectUnitAccountAddress`） |
| `create_unit_address(authorization_id, request)` | `/api/thirdparty/treasury/create-unit-address/{unitId}/{accountType}/{network}/{coinId}/{number}` | Resource | `List[AccountAddressVO]` |
| `create_unit_address_by_account(authorization_id, cus_account_id, number)` | `/api/thirdparty/treasury/create-unit-address-by-account/{cusAccountId}/{number}` | Resource | `List[AccountAddressVO]` |

- `GetUnitAddressRequest` 字段：`unitId`、`accountType`、`coinId`、`network`、`pageSize`、`pageNum`（全部可选）；`accountType + coinId + network` 建议一起传入，取值来自 `list_unit_account`。
- `get_unit_address_by_account` 的 `request` 为 `None` 时发送空 `business` `{}`。
- `create_unit_address` 必填 `unitId`、`accountType`、`network`、`coinId`、`number`；这些参数走路径（路径片段按 `encodeURIComponent` 规则编码），签名 `business` 为 `{}`。
- `create_unit_address_by_account` 的 `number` 为新地址数量。

```python
addresses = sdk.get_unit_address_by_account(
    authorization_id,
    10001,
    {"accountType": "PAYIN", "coinId": "USDT", "network": "TRC20"},
)
print(addresses["total"], addresses["records"])
```

### 币种 / 资金控制 / 白名单

| 方法 | 接口 | 签名 | 返回 |
|------|------|------|------|
| `add_coins(authorization_id, request)` | `/api/thirdparty/treasury/add-coins` | Resource | `List[WCCIPCmdAuditTask]` |
| `update_fund_control(authorization_id, request)` | `/api/thirdparty/treasury/fund-control-update` | Resource | `WCCIPCmdAuditTask` |
| `update_whitelist(authorization_id, request)` | `/api/thirdparty/treasury/whitelist-update` | Resource | `WCCIPCmdAuditTask` |

- `add_coins` 必填 `treasuryUnitId`、`coinIds`；可选 `accountFundControls`、`note`。
- `update_fund_control` 必填 `cusAccountId`、`treasuryUnitId`、`fundControls`；可选 `businessId`、`note`。
- `update_whitelist` 必填 `treasuryUnitId`、`cusAccountId`；可选 `addItems`、`removeItems`、`allowListEnabled`、`businessId`、`lang`、`note`。

### 出金与归集

| 方法 | 接口 | 签名 | 返回 |
|------|------|------|------|
| `create_payout(authorization_id, request)` | `/api/thirdparty/treasury/payout` | Resource | `WCCIPCmdAuditTask` |
| `pooling(authorization_id, request)` | `/api/thirdparty/treasury/pooling` | Resource | `ProjectUnitTransferOutOrder` |

- `create_payout` 必填 `payTo`、`fromAccountId`、`unitId`、`coinId`、`network`、`fromAddress`、`orderId`、`merchantType`；`payTo` 元素为 `{to, amount}`（可选 `kyaRiskScore`、`ruleNames`）；可选 `operation`（`withdraw` / `allocate` / `payout`）、`toCusAccountId`、`username`、`userId`、`note`、`lang`、`initiator`、`travelRule`。返回审批任务 `WCCIPCmdAuditTask`，用 `submit_task` 提交。
- `pooling` 必填 `unitId`、`fromAccountId`、`address`、`amount`、`coinId`、`network`；可选 `lang`、`note`、`includes`、`excludes`。
- 归集来源账户仅支持 platform 创建的 acquiring 账户，否则返回 `120042 ONLY_ACQUIRING_ACCOUNT_ALLOWED`。

### 任务审批

| 方法 | 接口 | 签名 | 返回 |
|------|------|------|------|
| `submit_task(authorization_id, task_id, request)` | `/api/thirdparty/treasury/submit-task/{taskId}` | Resource | `None` |
| `list_tasks(authorization_id, options=None)` | `/api/thirdparty/treasury/tasks` | Resource | `PaginatedResponse`（`WCCIPCmdAuditTask`） |
| `get_task_detail(authorization_id, query)` | `/api/thirdparty/task/detail` | Resource | `List[WCCIPCmdAuditTask]` |

- `submit_task` 请求必填 `confirmed`（`True` 同意，`False` 拒绝），可选 `signatures`（`Dict[str, List[str]]`）；成功时返回 `None`（忽略响应 `data`）。
- `list_tasks` 的 `options` 为 `TaskListQuery`：`{pageNum?, pageSize?, businessId?, taskType?, taskId?, state?}`（值为 `None` 的 key 会被省略）。
- `get_task_detail` 的 `query` 为 `TaskDetailQuery`：`{businessId, taskType}`；返回**纯数组**（无分页信封），与 `list_tasks` 不同。

### 交易记录

| 方法 | 接口 | 签名 | 返回 |
|------|------|------|------|
| `list_transfer_out_orders(authorization_id, options=None)` | `/api/thirdparty/treasury/transfer-out-orders` | Resource | `PaginatedResponse`（`ProjectUnitTransferOutOrder`） |
| `list_transfer_in_orders(authorization_id, options=None)` | `/api/thirdparty/treasury/transfer-in-orders` | Resource | `PaginatedResponse`（`ProjectUnitTransferInOrder`） |
| `list_activities(authorization_id, options=None)` | `/api/thirdparty/treasury/activities` | Resource | `PaginatedResponse`（`ProjectUnitActivity`） |
| `list_fund_records(authorization_id, options=None)` | `/api/thirdparty/treasury/fund-records` | Resource | `PaginatedResponse`（`ProjectUnitFundRecord`） |
| `list_unit_fund_records(authorization_id, options=None)` | `/api/thirdparty/treasury/unit-fund-records` | Resource | `PaginatedResponse`（`ProjectUnitLedgerFundRecord`） |

以上方法的 `options` 均为 `PaginationQuery`：

| 字段 | 类型 | 说明 |
|------|------|------|
| `pageIndex` | `int` | 页码，`0` 会被保留 |
| `pageSize` | `int` | 每页数量（`0` / 空值会被省略） |
| `sortFields` | `str` | 排序字段（空字符串会被省略） |
| `queryList` | `List[QueryCondition]` | 查询条件：`{key, value, oper?, join?}` |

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

## 回调验签

### 使用 on_callback 验签

回调元数据在请求头（`headers` 大小写不敏感），业务数据在请求体 `body`：

| Header | 说明 |
|--------|------|
| `X-App-Id` | 应用 ID，必须与配置的 `app_id` 一致 |
| `X-Timestamp` | Unix **毫秒**时间戳（字符串） |
| `X-Signature` | HMAC-SHA256 十六进制，可带 `sha256=` 前缀 |
| `X-Event` | 可选；全局事件回调时存在 |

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
    # payload 即回调 body；event 来自 X-Event，缺失时为 None
    print("event:", event, "payload:", payload)

# 平台发出的回调（这里用 CallbackService 复现签名，便于本地自测）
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
        # 验签失败：返回 4xx，不要执行业务逻辑
        print("invalid callback:", err.message)
    else:
        raise
```

`on_callback(req, handler)` 在调用 `handler(payload, event)` 前依次校验：

1. `X-Signature` / `X-Timestamp` / `X-App-Id` 缺失 → `SDKError(SIGNATURE_INVALID)`；
2. `X-App-Id` 必须与配置的 `app_id` 一致，否则 `SDKError(SIGNATURE_INVALID)`；
3. `X-Timestamp`（毫秒）必须落在 `callback_timestamp_tolerance_ms`（默认 5 分钟）窗口内；配置为 `0` 时跳过该校验；
4. HMAC-SHA256 签名校验通过（`hmac.compare_digest` 常量时间比较），失败抛 `SDKError(SIGNATURE_INVALID)`；
5. 全部通过后才调用 `handler(payload, event)`，并返回 `handler` 的返回值。

签名算法：

```
无 event：HMAC-SHA256(appSecret, appId + "." + timestamp + "." + md5(sortedJSON(data)))
有 event：HMAC-SHA256(appSecret, appId + "." + event + "." + timestamp + "." + md5(sortedJSON(data)))
```

其中 `sortedJSON(data)` 对 key 递归排序、数组顺序保留、**保留 `null` 值**（与请求签名的 `sortedBusinessJSON` 不同）；`data` 为解析后的回调 body。

> 验签依赖回调 body 的原始内容：调用 `on_callback` 之前不要对 body 做字段过滤、类型转换或删除空值。

`handler` 可以是同步函数，也可以是 `async` 函数：

- 同步函数：`on_callback` 直接返回其返回值。
- `async` 函数：在同步上下文中由 SDK 通过 `asyncio.run` 执行并返回结果；如果在已有事件循环中（如 async Web 框架），请使用 `await sdk.on_callback_async(req, handler)`，直接调用 `on_callback` 会抛出 `RuntimeError`。

```python
async def handle_callback_async(payload, event):
    ...

result = await sdk.on_callback_async(req, handle_callback_async)
```

### 底层 CallbackService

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

`data` 不传（`None`）时签名串不包含载荷摘要；传入 `{}` 也会计入摘要（`md5("{}")`）。`build_data_digest(data)` 可单独取载荷摘要。

---

## 错误处理

所有失败的调用都会抛出 `SDKError`。

| 属性 / 方法 | 说明 |
|-------------|------|
| `code` / `error_code` | 分类后的 `SDKErrorCode`（`str` 枚举，如 `SDKErrorCode.CUSTODY_STATE_ERROR == "CUSTODY_STATE_ERROR"`） |
| `message` | 可读错误信息（等价 `str(err)`） |
| `api_code` | 网关 / custody 返回的原始业务码（如 `400030`）；传输层错误为 `None` |
| `api_constant` / `constant` | custody 常量名（如 `"BOARD_NOT_EXIST"`），否则 `None` |
| `api_meaning` | custody 业务码的英文含义 |
| `category` | custody 分类：`VALIDATION` / `AUTH` / `STATE` / `CAPACITY` / `INFRA`；非 custody 错误为 `None` |
| `trace_id` | 网关响应的 `traceId` |
| `http_status` | HTTP 状态码；传输层错误为 `0`；配置错误为 `None` |
| `details` | API 响应的 `{"apiCode": ..., "traceId": ...}`（无则为 `None`） |
| `is_retryable` | 是否可重试（见[重试判断](#重试判断)） |
| `to_dict()` / `to_json()` | 序列化为 JSON 友好 dict（含 `name` / `code` / ... / `stack`） |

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
    print(err.code)          # 如 SDKErrorCode.CUSTODY_STATE_ERROR
    print(err.api_code)      # 如 400030
    print(err.api_constant)  # 如 "BOARD_NOT_EXIST"
    print(err.category)      # 如 "STATE"
    print(err.http_status)   # 如 200 / 400 / 0
    print(err.trace_id)      # 网关 traceId
    print(err.is_retryable)  # False
    if err.code == SDKErrorCode.CUSTODY_INSUFFICIENT_FUNDS:
        ...
    if is_custody_error(err):
        print(err.to_dict())
    if is_retryable_error(err):
        ...  # 可安全重试
```

### 错误码映射

| 来源 | `api_code` | `code` |
|------|------------|--------|
| 网关 | `40001` | `VALIDATION_MISSING_REQUIRED` |
| 网关 | `40002` | `VALIDATION_INVALID_FORMAT` |
| 网关 | `40101`–`40107` | `API_UNAUTHORIZED` |
| 网关 | `40301` | `API_FORBIDDEN` |
| 网关 | `40401` | `API_NOT_FOUND` |
| 网关 | `40901` / `40902` | `API_CONFLICT` |
| 网关 | `42901` | `API_RATE_LIMITED` |
| 网关 | `500`（上游非 2xx，网关丢弃上游响应体） | `API_SERVER_ERROR` |
| 网关 | `50001` / `50301` | `API_SERVER_ERROR` |
| Custody | `400103`（`THIRD_PARTY_RESOURCE_KEY_NOT_EXISTS`） | `CUSTODY_RESOURCE_NOT_EXISTS` |
| Custody | `300004` / `400440` | `CUSTODY_INSUFFICIENT_FUNDS` |
| Custody | 分类为 `VALIDATION`（如 `400216`、`120042`） | `CUSTODY_VALIDATION_ERROR` |
| Custody | 分类为 `STATE`（如 `400030`、`400006`） | `CUSTODY_STATE_ERROR` |
| Custody | 其余已登记码（如 `400441`、`400012`） | `CUSTODY_BUSINESS_ERROR` |
| 未知 | 其他 `40000`–`49999` | `API_ERROR`（消息带 `[code]`） |
| 传输层 | —（`api_code` 为 `None`） | `HTTP_TIMEOUT` / `HTTP_NETWORK_ERROR` |
| 响应解析 | — | `API_ERROR`（非法 JSON / 空响应 / 缺少 `code`） |

- 响应信封 `code` 为 `0` 或 `200` 视为成功，返回 `data`（无 `data` 字段时返回整个响应体）。
- HTTP 状态 >= 400 且响应体不是 `{code, message}` 信封时：按 HTTP 状态给出语义消息（`Bad request` / `Unauthorized` / `Forbidden` / `Not found` / `Rate limit exceeded` / `Internal server error` 等），`code` 为 `API_SERVER_ERROR`（>= 500）或 `API_ERROR`（其余）。
- 完整 35 个 custody 业务码及其含义、分类见 `CUSTODY_ERROR_INFO`（与 Node SDK 逐条一致）。

### 重试判断

- custody 业务码优先使用错误登记表中的 `retryable`（如 `400441` 为 `True`，`400030` 为 `False`）。
- 其余错误：HTTP 状态 >= 500 为 `True`；传输层超时 / 网络错误（`HTTP_TIMEOUT` / `HTTP_NETWORK_ERROR`）为 `True`；其余（4xx 等）为 `False`。
- `is_retryable_error(error)` 是 `error.is_retryable` 的安全封装（非 `SDKError` 返回 `False`）。

### 辅助函数与常量

| 名称 | 说明 |
|------|------|
| `is_custody_error(error)` | 是否为已登记的 custody 业务码错误 |
| `is_retryable_error(error)` | 是否为可重试错误 |
| `get_custody_error_info(code)` | 返回 `CustodyErrorInfo`（`constant` / `meaning` / `meaning_zh` / `category` / `retryable`），不存在返回 `None` |
| `CustodyErrorCode` | 35 个 custody 业务码常量（`CustodyErrorCode.BOARD_NOT_EXIST == 400030`） |
| `CUSTODY_ERROR_INFO` | `code -> CustodyErrorInfo` 登记表 |
| `CUSTODY_ERRORS_BY_ROUTE` | 网关 `routeId` → 该接口可能返回的 custody 业务码列表 |
| `ErrorCodeMessages` | `SDKErrorCode -> 默认提示文案` |
| `SDKErrorCode` | SDK 错误码枚举（兼容别名 `ErrorCode`） |
| `CustodyErrorInfo` | custody 错误元数据（兼容别名 `CustodyErrorDetail`） |

---

## 数据类型

类型定义位于 `cregis_cdk_openplatform.types`，并在包顶层导出：

- **请求类型**：`CreatePayoutRequest`、`CreateTreasuryUnitRequest`、`CreateCustomUnitRequest`、`MerchantRegisterRequest`、`InitBoardRequest`、`UpdateBoardRequest`、`CreateUnitAddressRequest`、`GetUnitAddressRequest`、`PoolingRequest`、`AddUnitCoinsRequest`、`FundControlUpdateRequest`、`WhitelistUpdateRequest`、`SubmitTaskRequest`、`AddUserRequest`、`GetAuthorizationUrlRequest`、`TaskListQuery`、`TaskDetailQuery`、`PaginationQuery`、`QueryCondition` 等。请求类型拆分为必填字段基类 + 可选字段子类（`total=False`）；`GetAuthorizationUrlRequest` 的全部字段均为可选。
- **响应类型**：`TreasuryUnit`、`PaginatedResponse`、`ProjectUnitAccountAddress`、`AccountAddressVO`、`UnitAccount`、`WCCIPCmdAuditTask`、`ProjectUnitActivity`、`ProjectUnitTransferOutOrder`、`ProjectUnitTransferInOrder`、`ProjectUnitFundRecord`、`ProjectUnitLedgerFundRecord`、`MerchantRegisterResult`、`Merchant`、`ConsoleUser`、`MerchantBoard` 等，均为 `total=False`（网关在不同环境下可能省略部分字段）；`GetAuthorizationUrlResult` 的 `authorizeUrl` / `expiresIn` 均为必填。
- **枚举取值**以 `Literal` 类型别名给出：`BusinessScope`、`Topology`、`AccountType`、`VaultAccountType`、`PayoutOperation`、`MerchantType`、`AuditTaskStatus`、`TransferOutOrderStatus`、`TransferInOrderStatus`、`ActivityStatus`、`TxType`、`LangCode`、`CallbackEventType` 等。
- **兼容别名**：`CreateTreasuryUnitResponse`（= `TreasuryUnit`）、`UnitAddress`（= `ProjectUnitAccountAddress`）、`AuditTask`（= `WCCIPCmdAuditTask`）、`LegacyCreateTreasuryUnitResponse`（旧版响应形状）。
- **回调类型**：`CallbackPayload`（`Dict[str, Any]`）、`CallbackRequest`（`{headers, body}`）。
- `PaginatedResponse` 为 `{records, total, current, size, pages?, orders?}`。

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

## 环境地址

| 环境 | `base_url` |
|------|------------|
| 本地 | `http://127.0.0.1:1000` |
| SIT 沙箱 | `https://custody-sit.cregis.ae/openplatform` |
| Keyfort 沙箱 | `https://custody.cregis.ae/openplatform` |
| Keyfort 生产 | `https://keyfort.cregis.com/openplatform` |

SDK 会自动拼接 `/api/thirdparty/...` 路径；`base_url` 末尾的 `/` 会被自动归一化。不同环境的 `authorization_id` / `app_secret` 不可混用。

---

## 相关链接

- 官网：<https://cregis-cdk.github.io>
- GitHub 组织：<https://github.com/cregis-cdk>
- Python SDK 仓库：<https://github.com/cregis-cdk/openplatform-python>
- PyPI：<https://pypi.org/project/cregis-cdk-openplatform/>
- 问题反馈：<https://github.com/cregis-cdk/openplatform-python/issues>

---

## License

MIT License，详见 [LICENSE](./LICENSE)。
