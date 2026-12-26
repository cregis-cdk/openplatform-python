"""Cregis Custody OpenPlatform official Python SDK.

Server-side SDK covering OAuth authorization, treasury units, addresses,
coins / fund-control / whitelist, payouts, pooling, task approval, merchant /
user / board management, transaction queries and callback verification.
"""

from __future__ import annotations

from .callback import CallbackService
from .client import CregisCdkClient, CregisSDK
from .config import (
    DEFAULT_CALLBACK_TOLERANCE_MS,
    DEFAULT_TIMEOUT_SECONDS,
    SDKConfig,
    validate_config,
)
from .custody_errors import (
    CUSTODY_ERROR_INFO,
    CUSTODY_ERRORS_BY_ROUTE,
    CustodyErrorCode,
    CustodyErrorInfo,
)
from .errors import (
    ErrorCodeMessages,
    SDKError,
    SDKErrorCode,
    get_custody_error_info,
    is_custody_error,
    is_retryable_error,
    map_api_error,
)
from .http import HTTPResponse, HttpClient, Transport, UrllibTransport
from .signature import (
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
    sort_object_keys,
)
from .types import *  # noqa: F401,F403
from .types import __all__ as _types_all
from .version import SDK_LANGUAGE, SDK_NAME, SDK_VERSION, USER_AGENT

#: Compatibility alias (mirrors Node's ``ErrorCode`` export).
ErrorCode = SDKErrorCode

#: Compatibility alias (mirrors Node's ``CustodyErrorDetail`` export).
CustodyErrorDetail = CustodyErrorInfo

__version__ = SDK_VERSION

__all__ = [
    "CregisCdkClient",
    "CregisSDK",
    "SDKConfig",
    "validate_config",
    "SDKError",
    "SDKErrorCode",
    "ErrorCode",
    "ErrorCodeMessages",
    "is_custody_error",
    "is_retryable_error",
    "get_custody_error_info",
    "map_api_error",
    "CustodyErrorCode",
    "CustodyErrorInfo",
    "CustodyErrorDetail",
    "CUSTODY_ERROR_INFO",
    "CUSTODY_ERRORS_BY_ROUTE",
    "CallbackService",
    "SignatureType",
    "md5",
    "generate_nonce",
    "get_timestamp",
    "is_valid_uuid",
    "sort_keys",
    "sort_object_keys",
    "serialize_with_sorted_keys",
    "serialize_sorted_json",
    "calculate_basic_signature",
    "calculate_resource_signature",
    "build_basic_info",
    "build_basic_info_with_authorization",
    "is_timestamp_valid",
    "HTTPResponse",
    "Transport",
    "UrllibTransport",
    "HttpClient",
    "SDK_NAME",
    "SDK_VERSION",
    "SDK_LANGUAGE",
    "USER_AGENT",
    "DEFAULT_TIMEOUT_SECONDS",
    "DEFAULT_CALLBACK_TOLERANCE_MS",
    "__version__",
] + list(_types_all)
