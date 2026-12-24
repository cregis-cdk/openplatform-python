# Cregis OpenPlatform Python SDK

Cregis 托管开放平台官方 Python SDK（服务端），覆盖 **OAuth 授权、财务单元（Treasury Unit）、地址管理、币种 / 资金控制 / 白名单、出金与归集、任务审批、商户 / 用户 / Board 管理、交易记录查询、回调验签** 全部 26 个业务接口。

**当前版本：0.1.0**

**技术特性**

- **零运行时依赖**：仅使用 Python 标准库（`urllib.request`、`hashlib`、`hmac`、`json`）
- 支持 **Python >= 3.9**（本地开发使用 Python 3.15）
- 自动签名：Basic（OAuth / 商户注册）与 Resource（业务接口，含 `authorizationId`）
- 签名序列化与 Node.js / Java SDK 及网关校验逻辑完全一致（嵌套对象 / 数组内对象递归 key 排序）
- 统一错误模型 `SDKError`，保留网关 / custody 业务码 `api_code`、`trace_id`、常量名 `api_constant` 与是否可重试
- 全量 `TypedDict` 请求 / 响应类型定义（与接口 JSON 字段一一对应）
- 回调验签：HMAC-SHA256 + `X-App-Id` 校验 + `X-Timestamp` 重放窗口
- 可注入自定义 HTTP Transport（便于测试 / 代理）

---

## 目录

- [安装](#安装)
- [快速开始](#快速开始)
- [配置](#配置)
- [认证与签名](#认证与签名)
- [API Reference](#api-reference)
- [回调验签](#回调验签)
- [错误处理](#错误处理)
- [数据类型](#数据类型)
- [环境](#环境)
- [与 Node / Java SDK 的差异与约定](#与-node--java-sdk-的差异与约定)
- [开发与测试](#开发与测试)

---

## 安装

```bash
pip install cregis-kit-openplatform
```

从源码安装 / 本地开发：

```bash
pip install .
```

导入包名为 `cregis_kit_openplatform`：

```python
from cregis_kit_openplatform import CregisSDK
```

要求 Python >= 3.9，无第三方运行时依赖。

---

## 快速开始

```python
from cregis_kit_openplatform import CregisSDK

sdk = CregisSDK(
    base_url="https://custody-sit.cregis.ae/openplatform",  # SIT
    app_id="your-app-id-uuid",
    app_secret="your-app-secret",
)

# 1. 获取授权地址，交给前端打开
#    注意：当前网关把 permissions 序列化为 JSON，授权页却按逗号拆分，
#    传入非空数组会导致授权页初始化失败，因此这里省略 permissions。
result = sdk.get_authorization_url({
    "state": "random-state-string",
    "callback": "https://your-app.com/oauth/callback",
})
authorize_url = result["authorizeUrl"]

# 2. 把 authorize_url 交给前端打开授权页
#    用户授权成功后，授权页 / Web SDK 会把 authorizeId 返回给前端，请在你的后端保存
authorize_id = "<authorizeId 由授权页返回，请在你的后端保存>"

# 3. 后续所有业务接口都使用 authorize_id（即 authorizationId）
accounts = sdk.list_unit_account(authorize_id, 80)
payin = next(a for a in accounts if a["type"] == "PAYIN")

addresses = sdk.get_unit_address_by_account(
    authorize_id,
    payin["id"],
    {
        "unitId": 80,
        "coinId": payin["coinId"],
        "network": payin["network"],
    },
)

# 4. 发起出金（返回审批任务，需签名后提交）
task = sdk.create_payout(authorize_id, {
    "unitId": 80,
    "fromAccountId": payin["id"],
    "fromAddress": "<出金地址>",
    "payTo": [{"to": "0x0000000000000000000000000000000000000000", "amount": 100}],
    "coinId": payin["coinId"],
    "network": payin["network"],
    "orderId": "ORDER-20261019-001",
    "merchantType": "NON_FINANCIAL_CORPORATE",
})

sdk.submit_task(authorize_id, task["taskId"], {"confirmed": True})
```

> **请求对象**是普通 `dict`（`TypedDict` 仅是静态类型提示，运行时就是 `dict`）。
> 字段名与接口 JSON 保持一致（camelCase，如 `unitName`、`coinIds`、`payTo`），方法名与函数参数使用 snake_case（如 `authorization_id`、`cus_account_id`）。

---

## 配置

`CregisSDK` 支持三种构造方式，任选其一：

```python
from cregis_kit_openplatform import CregisSDK, SDKConfig

# 1) SDKConfig 对象
sdk = CregisSDK(SDKConfig(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id="your-app-id-uuid",
    app_secret="your-app-secret",
))

# 2) 映射（snake_case 或 camelCase key 均可）
sdk = CregisSDK({
    "baseUrl": "https://custody-sit.cregis.ae/openplatform",
    "appId": "your-app-id-uuid",
    "appSecret": "your-app-secret",
})

# 3) 关键字参数
sdk = CregisSDK(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id="your-app-id-uuid",
    app_secret="your-app-secret",
    timeout=30,
)
```

| 参数 | 类型 | 必填 | 默认 | 说明 |
|------|------|------|------|------|
| `base_url` | `str` | 是 | — | 网关地址，如 `https://custody-sit.cregis.ae/openplatform`（末尾斜杠会被归一化） |
| `app_id` | `str` | 是 | — | 应用 ID（UUID） |
| `app_secret` | `str` | 是 | — | 应用密钥 |
| `timeout` | `float` | 否 | `30` | HTTP 请求超时，单位 **秒**（与 Node SDK 的毫秒不同） |
| `debug` | `bool` | 否 | `False` | 输出请求 / 回调验签调试日志（`logging` logger `cregis_kit_openplatform`） |
| `callback_timestamp_tolerance_ms` | `int` | 否 | `300000`（5 分钟） | 回调 `X-Timestamp` 允许的时钟偏差，单位毫秒；设为 `0` 关闭重放窗口校验 |

无效配置会在构造时抛出 `SDKError`（`CONFIG_MISSING_BASE_URL` / `CONFIG_MISSING_APP_ID` / `CONFIG_MISSING_APP_SECRET` / `CONFIG_INVALID_APP_ID`）。

```python
sdk.get_config()  # {"base_url": ..., "app_id": ..., "timeout": ..., "debug": ...}
```

`get_config()` 与 `repr(SDKConfig)` 永远不会暴露 `app_secret`。

### 注入自定义 Transport（测试 / 代理）

```python
from cregis_kit_openplatform import CregisSDK, UrllibTransport
from cregis_kit_openplatform.http import HTTPResponse

class MyTransport:
    def request(self, method, url, headers, body, timeout):
        # 自定义发送逻辑
        return HTTPResponse(status_code=200, body=b'{"code":0,"message":"ok","data":{}}')

sdk = CregisSDK(
    base_url="https://custody-sit.cregis.ae/openplatform",
    app_id="your-app-id-uuid",
    app_secret="your-app-secret",
    transport=MyTransport(),          # 任意实现上述 request 方法的对象
)

# 或使用自定义 urllib opener（代理、重试等）
import urllib.request
transport = UrllibTransport(opener=urllib.request.build_opener(urllib.request.ProxyHandler({...})))
```

---

## 认证与签名

SDK 会自动计算签名，无需手动处理。请求体格式固定为：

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
| Basic | `MD5(appSecret + appId + timestamp + nonce + MD5(sortedBusinessJSON))` | OAuth（`get_authorization_url`）、未传 `authorization_id` 的 `register_merchant` |
| Resource | `MD5(appSecret + appId + authorizationId + timestamp + nonce + MD5(sortedBusinessJSON))` | 所有业务接口、传入 `authorization_id` 的 `register_merchant` |

### `sortedBusinessJSON` 序列化规则

与 Node SDK 的 `sortKeys` / Java SDK 的 `Signer.sortKeys` 以及网关校验逻辑保持一致：

1. **对象 key 递归按字典序排序**；数组元素顺序保留，但数组内的对象同样递归排序（含 `coinIds`、`primaryManager`、`payTo` 等对象数组）。
2. **空值处理**：Python 只有 `None`，没有 `undefined`。对象属性中的 `None` 会被**丢弃**（等价于 Node 中 `undefined` / `null` 对象属性被丢弃）；数组中的 `None` 会变成 `{}`（与 Node `sortKeys(null) -> {}` 一致）。
3. **数字**：整数型 `float`（如 `100.0`）规范化为 `100`；`NaN` / `inf` 输出 `null`，与 JS `JSON.stringify` 一致。
4. **JSON 格式**：紧凑分隔符 `(",", ":")`，`ensure_ascii=False`（中文不转义），非 ASCII 字符保持原样。

> 回调载荷摘要的序列化（见[回调验签](#回调验签)）使用另一套规则：key 递归排序但**保留** `null` 值（与 Node 回调服务 `sortObjectKeys` 一致）。

### 其它

- `timestamp` 为 Unix **秒**，网关容差 ±5 分钟；每次请求随机生成。
- `nonce` 为 32 位随机字母数字（`secrets` 密码学安全随机数）。
- 请求头：`Content-Type: application/json`、`Accept: application/json`、`User-Agent: github.com/cregis-kit/openplatform-python/0.1.0 (python)`、`X-SDK-Name`、`X-SDK-Version: 0.1.0`、`X-SDK-Language: python`。

### 可复用的签名工具

```python
from cregis_kit_openplatform import (
    calculate_basic_signature, calculate_resource_signature,
    build_basic_info, build_basic_info_with_authorization,
    sort_keys, serialize_with_sorted_keys, md5, generate_nonce,
    get_timestamp, is_valid_uuid, is_timestamp_valid, SignatureType,
)

signature = calculate_basic_signature(
    app_id="...", app_secret="...", timestamp=1742947200,
    nonce="abc123def456", business={"key": "value"},
)  # -> "ef2f001fc1afbd56b4008bef79bda694"
```

---

## API Reference

所有接口均以 `POST` 调用（SDK 自动拼接 `/api/thirdparty/...`，`base_url` 不要带尾部路径）。

| 方法 | 路径 | 签名 | 返回 |
|------|------|------|------|
| `get_authorization_url(params)` | `/api/thirdparty/oauth/authorizeUrl` | Basic | `GetAuthorizationUrlResult` |
| `create_treasury_unit(authorization_id, request)` | `/api/thirdparty/treasury/create` | Resource | `TreasuryUnit` |
| `create_custom_unit(authorization_id, request)` | `/api/thirdparty/treasury/create-custom` | Resource | `TreasuryUnit` |
| `list_treasury_units(authorization_id, options=None)` | `/api/thirdparty/treasury/list` | Resource | `List[TreasuryUnit]`（不分页包装） |
| `get_treasury_unit_address(authorization_id, request)` | `/api/thirdparty/treasury/address` | Resource | `PaginatedResponse[ProjectUnitAccountAddress]` |
| `get_unit_address_by_account(authorization_id, cus_account_id, request=None)` | `/api/thirdparty/treasury/address-by-account/{cusAccountId}` | Resource | `PaginatedResponse[ProjectUnitAccountAddress]` |
| `pooling(authorization_id, request)` | `/api/thirdparty/treasury/pooling` | Resource | `ProjectUnitTransferOutOrder` |
| `list_unit_account(authorization_id, unit_id)` | `/api/thirdparty/treasury/list-unit-account/{unitId}` | Resource | `List[UnitAccount]` |
| `create_unit_address(authorization_id, request)` | `/api/thirdparty/treasury/create-unit-address/{unitId}/{accountType}/{network}/{coinId}/{number}` | Resource | `List[AccountAddressVO]` |
| `create_unit_address_by_account(authorization_id, cus_account_id, number)` | `/api/thirdparty/treasury/create-unit-address-by-account/{cusAccountId}/{number}` | Resource | `List[AccountAddressVO]` |
| `register_merchant(request, authorization_id=None)` | `/api/thirdparty/merchant/register` | Basic（未传 `authorization_id`）/ Resource（传入） | `MerchantRegisterResult` |
| `add_user(authorization_id, request)` | `/api/thirdparty/user/add` | Resource | `ConsoleUser` |
| `init_board(authorization_id, request)` | `/api/thirdparty/board/init` | Resource | `MerchantBoard` |
| `update_board(authorization_id, request)` | `/api/thirdparty/board/update` | Resource | `WCCIPCmdAuditTask` |
| `add_coins(authorization_id, request)` | `/api/thirdparty/treasury/add-coins` | Resource | `List[WCCIPCmdAuditTask]` |
| `update_fund_control(authorization_id, request)` | `/api/thirdparty/treasury/fund-control-update` | Resource | `WCCIPCmdAuditTask` |
| `update_whitelist(authorization_id, request)` | `/api/thirdparty/treasury/whitelist-update` | Resource | `WCCIPCmdAuditTask` |
| `create_payout(authorization_id, request)` | `/api/thirdparty/treasury/payout` | Resource | `WCCIPCmdAuditTask` |
| `list_transfer_out_orders(authorization_id, options=None)` | `/api/thirdparty/treasury/transfer-out-orders` | Resource | `PaginatedResponse[ProjectUnitTransferOutOrder]` |
| `list_transfer_in_orders(authorization_id, options=None)` | `/api/thirdparty/treasury/transfer-in-orders` | Resource | `PaginatedResponse[ProjectUnitTransferInOrder]` |
| `submit_task(authorization_id, task_id, request)` | `/api/thirdparty/treasury/submit-task/{taskId}` | Resource | `None`（忽略响应 `data`） |
| `list_tasks(authorization_id, options=None)` | `/api/thirdparty/treasury/tasks` | Resource | `PaginatedResponse[WCCIPCmdAuditTask]` |
| `get_task_detail(authorization_id, query)` | `/api/thirdparty/task/detail` | Resource | `List[WCCIPCmdAuditTask]`（不分页包装） |
| `list_activities(authorization_id, options=None)` | `/api/thirdparty/treasury/activities` | Resource | `PaginatedResponse[ProjectUnitActivity]` |
| `list_fund_records(authorization_id, options=None)` | `/api/thirdparty/treasury/fund-records` | Resource | `PaginatedResponse[ProjectUnitFundRecord]` |
| `list_unit_fund_records(authorization_id, options=None)` | `/api/thirdparty/treasury/unit-fund-records` | Resource | `PaginatedResponse[ProjectUnitLedgerFundRecord]` |

### 分页与查询参数

`PaginationQuery`（`list_transfer_out_orders` / `list_transfer_in_orders` / `list_activities` / `list_fund_records` / `list_unit_fund_records` 的 `options`）：

| 字段 | 类型 | 说明 |
|------|------|------|
| `pageIndex` | `int` | 页码，`0` 会被保留 |
| `pageSize` | `int` | 每页数量（`0` / 空值会被省略） |
| `sortFields` | `str` | 排序字段（空字符串会被省略） |
| `queryList` | `List[QueryCondition]` | 查询条件：`{key, value, oper?, join?}` |

`list_treasury_units` 的 `options` 为 `{pageSize?, pageNum?, sortFields?}`（按 Node SDK 语义，`0` / 空值会被省略）。

`list_tasks` 的 `options` 为 `TaskListQuery`：`{pageNum?, pageSize?, businessId?, taskType?, taskId?, state?}`（值为 `None` 的 key 会被省略）。

`get_task_detail` 的 `query` 为 `TaskDetailQuery`：`{businessId, taskType}`。

### 重要接口说明

- **`get_authorization_url(params)`**：`params` 可包含 `permissions`、`state`、`callback`、`token`；`redirectUri` 已废弃且不会被发送。返回 `{"authorizeUrl": ..., "expiresIn": ...}`。
- **`register_merchant(request, authorization_id=None)`**：不传 `authorization_id` 时使用 Basic 签名（不需要 `authorizeId`）；传入（位置参数或关键字参数）时使用 Resource 签名并在 `basic.authorizationId` 中携带。
- **`create_unit_address`**：路径片段按 `encodeURIComponent` 规则编码。
- **`get_unit_address_by_account` / `get_treasury_unit_address`**：`accountType + coinId + network` 建议一起传入，取值来自 `list_unit_account`。
- **`create_payout`**：`payTo`、`fromAccountId`、`unitId`、`coinId`、`network`、`fromAddress`、`orderId`、`merchantType` 为必填；返回审批任务 `WCCIPCmdAuditTask`，用 `submit_task` 提交。
- **`update_board` / `update_fund_control` / `update_whitelist` / `create_payout`**：均返回审批任务（`WCCIPCmdAuditTask`）。
- **`get_task_detail`**：返回数组（无分页包装），与 `list_tasks` 的 `PaginatedResponse` 不同。
- **`submit_task`**：成功时返回 `None`。

---

## 回调验签

### `on_callback(req, handler)`

```python
from cregis_kit_openplatform import CregisSDK, SDKError

sdk = CregisSDK(base_url=..., app_id=..., app_secret=...)

# req: {"headers": {...}, "body": {...}}
# headers 大小写不敏感（X-App-Id / X-Timestamp / X-Signature / 可选 X-Event）
req = {
    "headers": {
        "x-app-id": "your-app-id-uuid",
        "x-timestamp": "1713600000000",       # 毫秒时间戳
        "x-signature": "sha256=<hex>",        # 可带 sha256= 前缀
        "x-event": "transaction.completed",   # 全局事件回调时存在
    },
    "body": {"unitId": 123, "orderId": "ORD-001"},
}

def handler(payload, event):
    # payload 即回调 body；event 来自 X-Event，缺失时为 None
    print(event, payload["orderId"])

try:
    sdk.on_callback(req, handler)
except SDKError as err:
    if err.code == "SIGNATURE_INVALID":
        # 验签失败：返回 4xx，不要执行业务逻辑
        ...
```

校验顺序与规则（与 Node SDK 一致）：

1. `X-Signature` / `X-Timestamp` / `X-App-Id` 缺失 → `SDKError(SIGNATURE_INVALID)`。
2. `X-App-Id` 必须与配置的 `app_id` 一致，否则 `SDKError(SIGNATURE_INVALID)`。
3. `X-Timestamp`（毫秒）必须落在 `callback_timestamp_tolerance_ms`（默认 5 分钟）窗口内；配置为 `0` 时跳过该校验。
4. 校验 HMAC-SHA256 签名，失败抛 `SDKError(SIGNATURE_INVALID)`。
5. 仅当全部通过才调用 `handler(payload, event)`。

签名算法：

```
无 event：HMAC-SHA256(appSecret, appId + "." + timestamp + "." + md5(sortedJSON(data)))
有 event：HMAC-SHA256(appSecret, appId + "." + event + "." + timestamp + "." + md5(sortedJSON(data)))
```

其中 `sortedJSON(data)` 对 key 递归排序、数组顺序保留、**保留 `null` 值**；`data` 为解析后的回调 body。

> 验签依赖回调 body 的原始内容：调用 `on_callback` 之前不要对 body 做字段过滤、类型转换或删除空值。

`handler` 可以是同步函数，也可以是 `async` 函数：

- 同步函数：`on_callback` 直接返回其返回值。
- `async` 函数：在同步上下文中由 SDK 通过 `asyncio.run` 执行并返回结果；如果在已有事件循环中（如 async Web 框架），请使用 `await sdk.on_callback_async(req, handler)`。

### 底层 `CallbackService`

```python
from cregis_kit_openplatform import CallbackService

service = CallbackService()

signature = service.build_signature(
    app_secret="...", app_id="...", timestamp="1713600000000",
    event="transaction.completed", data={"taskId": "T-1", "amount": "100"},
)

ok = service.verify_signature(
    app_secret="...", app_id="...", timestamp="1713600000000",
    signature=signature, event="transaction.completed",
    data={"taskId": "T-1", "amount": "100"},
)  # True（内部使用 hmac.compare_digest 常量时间比较）
```

`data` 不传（`None`）时签名串不包含载荷摘要；传入 `{}` 也会计入摘要（`md5("{}")`）。

---

## 错误处理

所有失败的调用都会抛出 `SDKError`。

| 属性 / 方法 | 说明 |
|-------------|------|
| `code` / `error_code` | 分类后的 `SDKErrorCode`（字符串枚举，如 `"CUSTODY_STATE_ERROR"`） |
| `message` | 可读错误信息（`str(err)`） |
| `api_code` | 网关 / custody 返回的原始业务码（如 `400030`）；传输层错误为 `None` |
| `api_constant` / `constant` | custody 常量名（如 `"BOARD_NOT_EXIST"`），否则 `None` |
| `api_meaning` | custody 业务码的英文含义 |
| `category` | custody 分类：`VALIDATION` / `AUTH` / `STATE` / `CAPACITY` / `INFRA`，非 custody 错误为 `None` |
| `trace_id` | 响应的 `traceId` |
| `http_status` | HTTP 状态码；传输层错误为 `0`；配置错误为 `None` |
| `details` | `{"apiCode": ..., "traceId": ...}` |
| `is_retryable` | 是否可重试（custody 以登记表 `retryable` 为准，其余 HTTP 5xx / 超时 / 网络错误为 `True`） |
| `to_dict()` | 序列化为 dict（含 `name` / `code` / ... / `stack`） |

```python
from cregis_kit_openplatform import SDKError, is_custody_error, is_retryable_error

try:
    sdk.create_payout(authorize_id, request)
except SDKError as error:
    error.code          # SDKErrorCode.CUSTODY_STATE_ERROR
    error.api_code      # 400030
    error.api_constant  # "BOARD_NOT_EXIST"
    error.category      # "STATE"
    error.is_retryable  # False
    error.http_status   # 200 或 400 等
    error.trace_id      # 网关 traceId
```

### 错误码 → SDK 分类

| 业务码来源 | `api_code` | `code` | `is_retryable` |
|------------|------------|--------|----------------|
| 网关 | `40001` / `40002` | `VALIDATION_MISSING_REQUIRED` / `VALIDATION_INVALID_FORMAT` | 否 |
| 网关 | `40101`–`40107` | `API_UNAUTHORIZED` | 否 |
| 网关 | `40301` | `API_FORBIDDEN` | 否 |
| 网关 | `40401` | `API_NOT_FOUND` | 否 |
| 网关 | `40901` / `40902` | `API_CONFLICT` | 否 |
| 网关 | `42901` | `API_RATE_LIMITED` | 见 HTTP 状态判断 |
| 网关 | `500` | `API_SERVER_ERROR`（上游非 2xx，网关丢弃了上游响应体） | 是 |
| 网关 | `50001` / `50301` | `API_SERVER_ERROR` | 是 |
| Custody | `400103` | `CUSTODY_RESOURCE_NOT_EXISTS` | 否 |
| Custody | `300004` / `400440` | `CUSTODY_INSUFFICIENT_FUNDS` | 否 |
| Custody | 分类 `VALIDATION`（如 `400216`、`120042`） | `CUSTODY_VALIDATION_ERROR` | 否 |
| Custody | 分类 `STATE`（如 `400030`、`400006`） | `CUSTODY_STATE_ERROR` | 否 |
| Custody | `INFRA` 等其它已登记码（如 `400441`、`400012`） | `CUSTODY_BUSINESS_ERROR` / 对应分类 | 按登记表（INFRA 类为是） |
| 未知 | 其他 `4xxxx` | `API_ERROR` | 否 |
| 传输层 | —（无 `api_code`） | `HTTP_TIMEOUT` / `HTTP_NETWORK_ERROR` | 是 |
| 响应解析 | — | `API_ERROR`（非法 JSON / 缺少 `code`） | 否 |

HTTP 状态 >= 400 且响应体不是 `{code, message}` 信封时：状态码语义消息（`Bad request` / `Unauthorized` / `Not found` / `Rate limit exceeded` / `Internal server error` 等），`code` 为 `API_SERVER_ERROR`（>= 500）或 `API_ERROR`（其余）。

### 辅助函数与常量

| 名称 | 说明 |
|------|------|
| `is_custody_error(error)` | 是否为已登记的 custody 业务码错误 |
| `is_retryable_error(error)` | `error.is_retryable` 的安全封装（非 `SDKError` 返回 `False`） |
| `get_custody_error_info(code)` | 返回 `CustodyErrorInfo`（`constant` / `meaning` / `meaning_zh` / `category` / `retryable`），不存在返回 `None` |
| `CustodyErrorCode` | 35 个 custody 业务码常量（`CustodyErrorCode.BOARD_NOT_EXIST == 400030`） |
| `CUSTODY_ERROR_INFO` | `code -> CustodyErrorInfo` 登记表 |
| `CUSTODY_ERRORS_BY_ROUTE` | 网关 routeId → 该接口可能返回的 custody 业务码列表 |
| `ErrorCodeMessages` | `SDKErrorCode -> 默认提示文案` |

完整 35 个 custody 业务码及其含义、分类见 Node SDK README / `docs/third-party-api-error-codes.md`；本 SDK 的 `CUSTODY_ERROR_INFO` 与之逐条一致。

---

## 数据类型

类型定义位于 `cregis_kit_openplatform.types`（并在包顶层导出）：

- 请求字段使用接口 JSON 命名（camelCase），例如 `CreatePayoutRequest`、`CreateTreasuryUnitRequest`、`CreateCustomUnitRequest`、`MerchantRegisterRequest`、`InitBoardRequest`、`UpdateBoardRequest`、`CreateUnitAddressRequest`、`GetUnitAddressRequest`、`PoolingRequest`、`AddUnitCoinsRequest`、`FundControlUpdateRequest`、`WhitelistUpdateRequest`、`SubmitTaskRequest`、`TaskListQuery`、`TaskDetailQuery`、`PaginationQuery`、`QueryCondition`。
- 请求类型拆分为必填字段基类 + 可选字段子类（`total=False`）；`GetAuthorizationUrlRequest` 的全部字段均为可选（README 建议省略 `permissions`）。
- 响应类型（`TreasuryUnit`、`PaginatedResponse`、`ProjectUnitAccountAddress`、`AccountAddressVO`、`UnitAccount`、`WCCIPCmdAuditTask`、`ProjectUnitActivity`、`ProjectUnitTransferOutOrder`、`ProjectUnitTransferInOrder`、`ProjectUnitFundRecord`、`ProjectUnitLedgerFundRecord`、`MerchantRegisterResult`、`Merchant`、`ConsoleUser`、`MerchantBoard` 等）均为 `total=False`：网关在不同环境下可能省略部分字段。
- 枚举取值以 `Literal` 类型别名给出（`BusinessScope`、`Topology`、`AccountType`、`VaultAccountType`、`PayoutOperation`、`MerchantType`、`AuditTaskStatus`、`TransferOutOrderStatus`、`TransferInOrderStatus`、`ActivityStatus`、`TxType`、`LangCode` 等）。
- `PaginatedResponse` 为 `{records, total, current, size, pages?, orders?}`。

```python
from typing import cast
from cregis_kit_openplatform import CregisSDK, CreatePayoutRequest, WCCIPCmdAuditTask

task = cast(WCCIPCmdAuditTask, sdk.create_payout(authorize_id, request))
```

`SDKErrorCode` 为 `str` 枚举：`SDKErrorCode.CUSTODY_STATE_ERROR == "CUSTODY_STATE_ERROR"`。

---

## 环境

| 环境 | baseUrl |
|------|---------|
| 本地 | `http://127.0.0.1:1000` |
| SIT | `https://custody-sit.cregis.ae/openplatform` |
| 生产 | `https://custody.cregis.ae/openplatform` |

SDK 会自行拼接 `/api/thirdparty/...` 路径，`base_url` 不要带尾斜杠（带了也会自动归一化）。

---

## 与 Node / Java SDK 的差异与约定

- **命名**：方法名与参数使用 Python snake_case（`get_authorization_url`、`authorization_id`、`cus_account_id`）；请求 / 响应字段与接口 JSON 一致（camelCase）。
- **超时单位**：`timeout` 为**秒**（Node 为毫秒）；`callback_timestamp_tolerance_ms` 仍为毫秒（`X-Timestamp` 本身是毫秒）。
- **`None` / `undefined` 映射**：Python 无 `undefined`；签名序列化中对象属性里的 `None` 被丢弃（等价 Node 的 `null`/`undefined` 属性丢弃），数组中的 `None` 变为 `{}`；回调载荷摘要序列化保留 `null`。详见[签名序列化规则](#sortedbusinessjson-序列化规则)。
- **同步优先**：HTTP 调用为同步阻塞（`urllib`）；仅回调提供 `on_callback_async` 异步版本。
- **`submit_task`** 返回 `None`（与 Node 的 `void` 一致），忽略响应体。
- **`Accept: application/json`** 请求头为 Python 实现额外添加；其余 `User-Agent` / `X-SDK-*` 头与 Node/Java 约定一致。
- **`SDKError.message` / `error_code` / `constant`** 为 Node 风格兼容别名（Python 原生用 `str(error)` 与 `code` / `api_constant`）。
- **`SDKConfig` 映射构造**同时接受 snake_case 与 camelCase key；未知 key 会被忽略。
- **OAuth**：同 Node SDK，不提供 `oauth/verify` 方法（该接口是 Custody 回调网关的内部接口）；`authorizeId` 由授权页 / Web SDK 返回给前端，请在后端保存为后续 `authorization_id`。
- **请求类型**是普通 dict（`TypedDict`），也接受 dataclass（通过 `asdict`）或带 `to_dict()` 的对象。
- **`PaginatedResponse`** 在 Python `TypedDict` 中不做泛型参数化（兼容 Python 3.9），元素类型见方法说明。

---

## 开发与测试

```bash
# 运行全部离线单元测试（无需安装包，测试自动把 src 加入 sys.path）
python -m unittest discover -s tests -v
```

测试覆盖：签名黄金向量与 key 排序、空值 / 数字 / 中文序列化、回调验签（有效 / 无效 / 过期 / 篡改 / appId 不一致）、错误码映射与 custody 元数据、HTTP 状态与错误处理、全部 26 个业务接口的路径 / 请求体 / 签名（含本地 `http.server` 端到端）。

---

## 许可证

MIT License
