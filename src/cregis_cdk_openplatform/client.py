"""Cregis OpenPlatform Python SDK client.

Mirrors the Node.js / Java SDKs: signing, all business endpoints, callback
verification and the unified error model.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import math
import time
import urllib.parse
from dataclasses import asdict, is_dataclass, replace
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple, Union

from .callback import CallbackService
from .config import (
    DEFAULT_CALLBACK_TOLERANCE_MS,
    DEFAULT_TIMEOUT_SECONDS,
    SDKConfig,
    validate_config,
)
from .errors import SDKError, SDKErrorCode
from .http import HttpClient, Transport
from .signature import (
    build_basic_info,
    build_basic_info_with_authorization,
    generate_nonce,
    get_timestamp,
)
from .types import (
    AccountAddressVO,
    AddUnitCoinsRequest,
    AddUserRequest,
    ConsoleUser,
    CreateCustomUnitRequest,
    CreatePayoutRequest,
    CreateTreasuryUnitRequest,
    CreateTreasuryUnitResponse,
    CreateUnitAddressRequest,
    FundControlUpdateRequest,
    GetAuthorizationUrlRequest,
    GetAuthorizationUrlResult,
    GetUnitAddressRequest,
    InitBoardRequest,
    MerchantBoard,
    MerchantRegisterRequest,
    MerchantRegisterResult,
    PaginatedResponse,
    PoolingRequest,
    ProjectUnitTransferOutOrder,
    SubmitTaskRequest,
    TaskDetailQuery,
    TaskListQuery,
    TreasuryUnit,
    UnitAccount,
    UpdateBoardRequest,
    WCCIPCmdAuditTask,
    WhitelistUpdateRequest,
)

logger = logging.getLogger("cregis_cdk_openplatform")

_PATH_SAFE = "-_.!~*'()"


def _encode_path_segment(value: Any) -> str:
    # Equivalent to JS encodeURIComponent.
    return urllib.parse.quote(str(value), safe=_PATH_SAFE)


def _to_business(value: Any) -> Dict[str, Any]:
    """Normalise a request input to a plain dict (TypedDict/dict/dataclass)."""
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    if isinstance(value, Mapping):
        return dict(value)
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict):
        result = to_dict()
        if isinstance(result, dict):
            return result
    raise TypeError(
        "request must be a dict/TypedDict mapping, got {}".format(type(value).__name__)
    )


class CregisCdkClient:
    """Cregis Custody OpenPlatform SDK client.

    Can be constructed from an :class:`SDKConfig`, a mapping, or keyword args::

        sdk = CregisCdkClient(SDKConfig(base_url=..., app_id=..., app_secret=...))
        sdk = CregisCdkClient({"baseUrl": ..., "appId": ..., "appSecret": ...})
        sdk = CregisCdkClient(base_url=..., app_id=..., app_secret=..., timeout=30)

    A custom :class:`~cregis_cdk_openplatform.http.Transport` may be injected
    via ``transport=`` for tests or proxies.
    """

    def __init__(
        self,
        config: Optional[Union[SDKConfig, Mapping[str, Any]]] = None,
        *,
        base_url: Optional[str] = None,
        app_id: Optional[str] = None,
        app_secret: Optional[str] = None,
        timeout: Optional[float] = None,
        debug: Optional[bool] = None,
        callback_timestamp_tolerance_ms: Optional[int] = None,
        transport: Optional[Transport] = None,
        http_client: Optional[HttpClient] = None,
    ) -> None:
        if config is not None:
            if isinstance(config, SDKConfig):
                cfg = config
            elif isinstance(config, Mapping):
                cfg = SDKConfig.from_mapping(config)
            else:
                raise TypeError("config must be SDKConfig or a mapping")
            overrides: Dict[str, Any] = {}
            if base_url is not None:
                overrides["base_url"] = base_url
            if app_id is not None:
                overrides["app_id"] = app_id
            if app_secret is not None:
                overrides["app_secret"] = app_secret
            if timeout is not None:
                overrides["timeout"] = float(timeout)
            if debug is not None:
                overrides["debug"] = bool(debug)
            if callback_timestamp_tolerance_ms is not None:
                overrides["callback_timestamp_tolerance_ms"] = int(
                    callback_timestamp_tolerance_ms
                )
            if overrides:
                cfg = replace(cfg, **overrides)
        else:
            cfg = SDKConfig(
                base_url=base_url if base_url is not None else "",
                app_id=app_id if app_id is not None else "",
                app_secret=app_secret if app_secret is not None else "",
                timeout=(
                    DEFAULT_TIMEOUT_SECONDS if timeout is None else float(timeout)
                ),
                debug=bool(debug) if debug is not None else False,
                callback_timestamp_tolerance_ms=(
                    DEFAULT_CALLBACK_TOLERANCE_MS
                    if callback_timestamp_tolerance_ms is None
                    else int(callback_timestamp_tolerance_ms)
                ),
            )

        validate_config(cfg)
        self._config = cfg
        self._http = (
            http_client if http_client is not None else HttpClient(cfg, transport=transport)
        )
        self._callback_service = CallbackService()

    # ============ Properties / utility ============

    @property
    def http(self) -> HttpClient:
        """Underlying :class:`HttpClient` (advanced use / tests)."""
        return self._http

    @property
    def callback_service(self) -> CallbackService:
        """Underlying :class:`CallbackService`."""
        return self._callback_service

    def get_config(self) -> Dict[str, Any]:
        """Return non-sensitive config values (never ``app_secret``)."""
        return self._config.to_dict()

    def _build_resource_request(
        self, authorization_id: str, business: Any
    ) -> Dict[str, Any]:
        business_dict = _to_business(business)
        timestamp = get_timestamp()
        nonce = generate_nonce()
        basic = build_basic_info_with_authorization(
            app_id=self._config.app_id,
            app_secret=self._config.app_secret,
            authorization_id=authorization_id,
            business=business_dict,
            timestamp=timestamp,
            nonce=nonce,
        )
        return {"basic": basic, "business": business_dict}

    @staticmethod
    def _build_query_options(options: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
        business: Dict[str, Any] = {}
        if not options:
            return business
        if options.get("pageIndex") is not None:
            business["pageIndex"] = options["pageIndex"]
        if options.get("pageSize"):
            business["pageSize"] = options["pageSize"]
        if options.get("sortFields"):
            business["sortFields"] = options["sortFields"]
        if options.get("queryList"):
            business["queryList"] = options["queryList"]
        return business

    # ============ OAuth / Authorization Methods ============

    def get_authorization_url(
        self, params: GetAuthorizationUrlRequest
    ) -> GetAuthorizationUrlResult:
        """Get the authorization URL for the OAuth flow.

        ``POST /api/thirdparty/oauth/authorizeUrl`` (Basic signature).
        """
        request = _to_business(params)
        business: Dict[str, Any] = {}
        if request.get("permissions") is not None:
            business["permissions"] = request["permissions"]
        if request.get("state") is not None:
            business["state"] = request["state"]
        if request.get("callback") is not None:
            business["callback"] = request["callback"]
        if request.get("token") is not None:
            business["token"] = request["token"]
        basic = build_basic_info(
            app_id=self._config.app_id,
            app_secret=self._config.app_secret,
            business=business,
        )
        return self._http.post(
            "/api/thirdparty/oauth/authorizeUrl",
            {"basic": basic, "business": business},
        )

    # ============ Treasury Unit Methods ============

    def create_treasury_unit(
        self, authorization_id: str, request: CreateTreasuryUnitRequest
    ) -> CreateTreasuryUnitResponse:
        """Create a new treasury unit. ``POST /api/thirdparty/treasury/create``."""
        body = self._build_resource_request(authorization_id, request)
        return self._http.post("/api/thirdparty/treasury/create", body)

    def create_custom_unit(
        self, authorization_id: str, request: CreateCustomUnitRequest
    ) -> TreasuryUnit:
        """Create a custom treasury unit. ``POST /api/thirdparty/treasury/create-custom``."""
        body = self._build_resource_request(authorization_id, request)
        return self._http.post("/api/thirdparty/treasury/create-custom", body)

    def list_treasury_units(
        self,
        authorization_id: str,
        options: Optional[Mapping[str, Any]] = None,
    ) -> List[TreasuryUnit]:
        """List treasury units. ``POST /api/thirdparty/treasury/list``."""
        business: Dict[str, Any] = {}
        if options:
            if options.get("pageSize"):
                business["pageSize"] = options["pageSize"]
            if options.get("pageNum"):
                business["pageNum"] = options["pageNum"]
            if options.get("sortFields"):
                business["sortFields"] = options["sortFields"]
        body = self._build_resource_request(authorization_id, business)
        return self._http.post("/api/thirdparty/treasury/list", body)

    def get_treasury_unit_address(
        self, authorization_id: str, request: GetUnitAddressRequest
    ) -> PaginatedResponse:
        """Get treasury unit addresses. ``POST /api/thirdparty/treasury/address``."""
        body = self._build_resource_request(authorization_id, request)
        return self._http.post("/api/thirdparty/treasury/address", body)

    def get_unit_address_by_account(
        self,
        authorization_id: str,
        cus_account_id: int,
        request: Optional[GetUnitAddressRequest] = None,
    ) -> PaginatedResponse:
        """Get unit addresses by account id.

        ``POST /api/thirdparty/treasury/address-by-account/{cusAccountId}``.
        """
        business = _to_business(request)
        body = self._build_resource_request(authorization_id, business)
        return self._http.post(
            "/api/thirdparty/treasury/address-by-account/{}".format(cus_account_id),
            body,
        )

    def pooling(
        self, authorization_id: str, request: PoolingRequest
    ) -> ProjectUnitTransferOutOrder:
        """Pooling request - sweep funds to the primary account.

        ``POST /api/thirdparty/treasury/pooling``.
        """
        body = self._build_resource_request(authorization_id, request)
        return self._http.post("/api/thirdparty/treasury/pooling", body)

    def list_unit_account(
        self, authorization_id: str, unit_id: int
    ) -> List[UnitAccount]:
        """List unit accounts.

        ``POST /api/thirdparty/treasury/list-unit-account/{unitId}``.
        """
        body = self._build_resource_request(authorization_id, {})
        return self._http.post(
            "/api/thirdparty/treasury/list-unit-account/{}".format(unit_id), body
        )

    def create_unit_address(
        self, authorization_id: str, request: CreateUnitAddressRequest
    ) -> List[AccountAddressVO]:
        """Create unit addresses by unit account type.

        ``POST /api/thirdparty/treasury/create-unit-address/{unitId}/{accountType}/{network}/{coinId}/{number}``.
        """
        req = _to_business(request)
        body = self._build_resource_request(authorization_id, {})
        segments = [
            req["unitId"],
            req["accountType"],
            req["network"],
            req["coinId"],
            req["number"],
        ]
        path = "/api/thirdparty/treasury/create-unit-address/" + "/".join(
            _encode_path_segment(value) for value in segments
        )
        return self._http.post(path, body)

    def create_unit_address_by_account(
        self, authorization_id: str, cus_account_id: int, number: int
    ) -> List[AccountAddressVO]:
        """Create unit addresses by account id.

        ``POST /api/thirdparty/treasury/create-unit-address-by-account/{cusAccountId}/{number}``.
        """
        body = self._build_resource_request(authorization_id, {})
        return self._http.post(
            "/api/thirdparty/treasury/create-unit-address-by-account/{}/{}".format(
                cus_account_id, number
            ),
            body,
        )

    # ============ Merchant / User / Board ============

    def register_merchant(
        self,
        request: MerchantRegisterRequest,
        authorization_id: Optional[str] = None,
    ) -> MerchantRegisterResult:
        """Register a merchant enterprise.

        ``POST /api/thirdparty/merchant/register``.

        ``authorization_id`` is optional: when provided the request is signed
        with the resource signature (``basic.authorizationId``); otherwise the
        Basic signature is used.
        """
        if authorization_id:
            body = self._build_resource_request(authorization_id, request)
            return self._http.post("/api/thirdparty/merchant/register", body)
        business = _to_business(request)
        basic = build_basic_info(
            app_id=self._config.app_id,
            app_secret=self._config.app_secret,
            business=business,
        )
        return self._http.post(
            "/api/thirdparty/merchant/register",
            {"basic": basic, "business": business},
        )

    def add_user(self, authorization_id: str, request: AddUserRequest) -> ConsoleUser:
        """Add a user. ``POST /api/thirdparty/user/add``."""
        body = self._build_resource_request(authorization_id, request)
        return self._http.post("/api/thirdparty/user/add", body)

    def init_board(
        self, authorization_id: str, request: InitBoardRequest
    ) -> MerchantBoard:
        """Initialize the guardian board. ``POST /api/thirdparty/board/init``."""
        body = self._build_resource_request(authorization_id, request)
        return self._http.post("/api/thirdparty/board/init", body)

    def update_board(
        self, authorization_id: str, request: UpdateBoardRequest
    ) -> WCCIPCmdAuditTask:
        """Update an existing board. ``POST /api/thirdparty/board/update``."""
        body = self._build_resource_request(authorization_id, request)
        return self._http.post("/api/thirdparty/board/update", body)

    # ============ Coins / Rules ============

    def add_coins(
        self, authorization_id: str, request: AddUnitCoinsRequest
    ) -> List[WCCIPCmdAuditTask]:
        """Add coins to a unit. ``POST /api/thirdparty/treasury/add-coins``."""
        body = self._build_resource_request(authorization_id, request)
        return self._http.post("/api/thirdparty/treasury/add-coins", body)

    def update_fund_control(
        self, authorization_id: str, request: FundControlUpdateRequest
    ) -> WCCIPCmdAuditTask:
        """Update fund control rules.

        ``POST /api/thirdparty/treasury/fund-control-update``.
        """
        body = self._build_resource_request(authorization_id, request)
        return self._http.post(
            "/api/thirdparty/treasury/fund-control-update", body
        )

    def update_whitelist(
        self, authorization_id: str, request: WhitelistUpdateRequest
    ) -> WCCIPCmdAuditTask:
        """Update the whitelist. ``POST /api/thirdparty/treasury/whitelist-update``."""
        body = self._build_resource_request(authorization_id, request)
        return self._http.post("/api/thirdparty/treasury/whitelist-update", body)

    # ============ Payout Methods ============

    def create_payout(
        self, authorization_id: str, request: CreatePayoutRequest
    ) -> WCCIPCmdAuditTask:
        """Create a payout order. ``POST /api/thirdparty/treasury/payout``."""
        body = self._build_resource_request(authorization_id, request)
        return self._http.post("/api/thirdparty/treasury/payout", body)

    def list_transfer_out_orders(
        self,
        authorization_id: str,
        options: Optional[Mapping[str, Any]] = None,
    ) -> PaginatedResponse:
        """List transfer-out orders.

        ``POST /api/thirdparty/treasury/transfer-out-orders``.
        """
        business = self._build_query_options(options)
        body = self._build_resource_request(authorization_id, business)
        return self._http.post(
            "/api/thirdparty/treasury/transfer-out-orders", body
        )

    def list_transfer_in_orders(
        self,
        authorization_id: str,
        options: Optional[Mapping[str, Any]] = None,
    ) -> PaginatedResponse:
        """List transfer-in orders.

        ``POST /api/thirdparty/treasury/transfer-in-orders``.
        """
        business = self._build_query_options(options)
        body = self._build_resource_request(authorization_id, business)
        return self._http.post(
            "/api/thirdparty/treasury/transfer-in-orders", body
        )

    # ============ Signature Task Methods ============

    def submit_task(
        self, authorization_id: str, task_id: str, request: SubmitTaskRequest
    ) -> None:
        """Submit a task approval/rejection.

        ``POST /api/thirdparty/treasury/submit-task/{taskId}``.
        """
        body = self._build_resource_request(authorization_id, request)
        self._http.post(
            "/api/thirdparty/treasury/submit-task/{}".format(task_id), body
        )
        return None

    def list_tasks(
        self,
        authorization_id: str,
        options: Optional[TaskListQuery] = None,
    ) -> PaginatedResponse:
        """List audit tasks. ``POST /api/thirdparty/treasury/tasks``."""
        business: Dict[str, Any] = {}
        if options:
            for key in (
                "pageNum",
                "pageSize",
                "businessId",
                "taskType",
                "taskId",
                "state",
            ):
                if options.get(key) is not None:
                    business[key] = options[key]
        body = self._build_resource_request(authorization_id, business)
        return self._http.post("/api/thirdparty/treasury/tasks", body)

    def get_task_detail(
        self, authorization_id: str, query: TaskDetailQuery
    ) -> List[WCCIPCmdAuditTask]:
        """Get task detail. ``POST /api/thirdparty/task/detail``.

        Returns a plain ``WCCIPCmdAuditTask[]`` array (no pagination envelope).
        """
        options = _to_business(query)
        business: Dict[str, Any] = {}
        if options.get("businessId") is not None:
            business["businessId"] = options["businessId"]
        if options.get("taskType") is not None:
            business["taskType"] = options["taskType"]
        body = self._build_resource_request(authorization_id, business)
        return self._http.post("/api/thirdparty/task/detail", body)

    # ============ Transaction Methods ============

    def list_activities(
        self,
        authorization_id: str,
        options: Optional[Mapping[str, Any]] = None,
    ) -> PaginatedResponse:
        """List activities. ``POST /api/thirdparty/treasury/activities``."""
        business = self._build_query_options(options)
        body = self._build_resource_request(authorization_id, business)
        return self._http.post("/api/thirdparty/treasury/activities", body)

    def list_fund_records(
        self,
        authorization_id: str,
        options: Optional[Mapping[str, Any]] = None,
    ) -> PaginatedResponse:
        """List account-level fund records.

        ``POST /api/thirdparty/treasury/fund-records``.
        """
        business = self._build_query_options(options)
        body = self._build_resource_request(authorization_id, business)
        return self._http.post("/api/thirdparty/treasury/fund-records", body)

    def list_unit_fund_records(
        self,
        authorization_id: str,
        options: Optional[Mapping[str, Any]] = None,
    ) -> PaginatedResponse:
        """List unit-level fund records.

        ``POST /api/thirdparty/treasury/unit-fund-records``.
        """
        business = self._build_query_options(options)
        body = self._build_resource_request(authorization_id, business)
        return self._http.post(
            "/api/thirdparty/treasury/unit-fund-records", body
        )

    # ============ Callback Methods ============

    def _verify_callback_request(
        self, req: Union[Mapping[str, Any], Any]
    ) -> Tuple[Any, Optional[str]]:
        headers_raw: Any = None
        body: Any = None
        if isinstance(req, Mapping):
            headers_raw = req.get("headers", {})
            body = req.get("body")
        else:
            headers_raw = getattr(req, "headers", None)
            body = getattr(req, "body", None)

        headers: Dict[str, str] = {}
        if headers_raw:
            try:
                items = headers_raw.items()
            except AttributeError:
                items = []
            for key, value in items:
                if value is not None:
                    headers[str(key).lower()] = value

        signature = headers.get("x-signature")
        timestamp = headers.get("x-timestamp")
        app_id = headers.get("x-app-id")
        event = headers.get("x-event")

        if isinstance(signature, str) and signature.startswith("sha256="):
            signature = signature[len("sha256="):]

        if not signature or not timestamp or not app_id:
            raise SDKError(
                SDKErrorCode.SIGNATURE_INVALID,
                "Missing required signature, timestamp or appId headers",
            )

        if app_id != self._config.app_id:
            raise SDKError(
                SDKErrorCode.SIGNATURE_INVALID,
                "Callback appId does not match the configured appId",
            )

        tolerance = self._config.callback_timestamp_tolerance_ms
        if tolerance > 0:
            try:
                ts = float(timestamp)
            except (TypeError, ValueError):
                ts = float("nan")
            if (
                not math.isfinite(ts)
                or abs(time.time() * 1000 - ts) > tolerance
            ):
                raise SDKError(
                    SDKErrorCode.SIGNATURE_INVALID,
                    "Callback timestamp outside the allowed window",
                )

        valid = self._callback_service.verify_signature(
            app_secret=self._config.app_secret,
            app_id=app_id,
            timestamp=timestamp,
            signature=signature,
            event=event,
            data=body,
        )
        if not valid:
            raise SDKError(
                SDKErrorCode.SIGNATURE_INVALID,
                "Invalid callback signature",
            )
        if self._config.debug:
            logger.debug(
                "[CregisCdkClient] Callback verified: event=%s timestamp=%s",
                event,
                timestamp,
            )
        return body, event

    def on_callback(
        self,
        req: Union[Mapping[str, Any], Any],
        handler: Callable[[Any, Optional[str]], Any],
    ) -> Any:
        """Verify a callback and dispatch to the business handler.

        ``req`` carries the metadata in ``headers`` (case-insensitive:
        ``X-App-Id`` / ``X-Timestamp`` / ``X-Signature`` / optional ``X-Event``)
        and the parsed payload in ``body``.

        Defences applied before the handler runs:

        - ``X-App-Id`` must match the configured ``app_id``
        - ``X-Timestamp`` (epoch milliseconds) must be within
          ``callback_timestamp_tolerance_ms`` (default 5 minutes; ``0`` disables)
        - the HMAC-SHA256 signature must verify over the parsed body

        Signature verification requires the body exactly as sent by the
        platform; do not mutate ``body`` before calling this method.

        The handler is invoked as ``handler(payload, event)`` where ``event`` is
        the ``X-Event`` header or ``None``. If the handler returns an awaitable
        it is awaited (sync callers); inside a running event loop use
        :meth:`on_callback_async` instead. Returns the handler's return value.
        """
        body, event = self._verify_callback_request(req)
        result = handler(body, event)
        if inspect.isawaitable(result):
            try:
                asyncio.get_running_loop()
            except RuntimeError:
                return asyncio.run(_await_result(result))
            close = getattr(result, "close", None)
            if callable(close):
                close()
            raise RuntimeError(
                "on_callback cannot await an async handler inside a running event "
                "loop; use await sdk.on_callback_async(req, handler) instead"
            )
        return result

    async def on_callback_async(
        self,
        req: Union[Mapping[str, Any], Any],
        handler: Callable[[Any, Optional[str]], Any],
    ) -> Any:
        """Async variant of :meth:`on_callback` (safe inside an event loop)."""
        body, event = self._verify_callback_request(req)
        result = handler(body, event)
        if inspect.isawaitable(result):
            return await result
        return result


async def _await_result(awaitable: Any) -> Any:
    return await awaitable


# Deprecated alias kept for backward compatibility.
CregisSDK = CregisCdkClient

__all__ = ["CregisCdkClient", "CregisSDK"]
