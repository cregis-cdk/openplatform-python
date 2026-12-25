"""Cregis OpenPlatform SDK error model.

Mirrors the Node.js SDK ``error.ts``: every failed call raises :class:`SDKError`.
Business codes from the gateway or custody backend are preserved verbatim in
``error.api_code`` and mapped to a symbolic :class:`SDKErrorCode` in
``error.code`` with custody metadata (constant name, meaning, category and
whether a retry can help).
"""

from __future__ import annotations

import traceback
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Union

from .custody_errors import (
    CUSTODY_ERROR_INFO,
    CustodyErrorCode,
    CustodyErrorInfo,
    get_custody_error_info_by_code,
)


class SDKErrorCode(str, Enum):
    """SDK internal / mapped error codes (values match the Node SDK)."""

    # Configuration errors
    CONFIG_MISSING_BASE_URL = "CONFIG_MISSING_BASE_URL"
    CONFIG_MISSING_APP_ID = "CONFIG_MISSING_APP_ID"
    CONFIG_MISSING_APP_SECRET = "CONFIG_MISSING_APP_SECRET"
    CONFIG_INVALID_APP_ID = "CONFIG_INVALID_APP_ID"

    # Token errors
    TOKEN_NOT_FOUND = "TOKEN_NOT_FOUND"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    TOKEN_REFRESH_FAILED = "TOKEN_REFRESH_FAILED"

    # Signature errors
    SIGNATURE_INVALID = "SIGNATURE_INVALID"
    SIGNATURE_TIMESTAMP_INVALID = "SIGNATURE_TIMESTAMP_INVALID"
    SIGNATURE_NONCE_MISSING = "SIGNATURE_NONCE_MISSING"

    # HTTP errors
    HTTP_REQUEST_FAILED = "HTTP_REQUEST_FAILED"
    HTTP_TIMEOUT = "HTTP_TIMEOUT"
    HTTP_NETWORK_ERROR = "HTTP_NETWORK_ERROR"

    # API errors
    API_ERROR = "API_ERROR"
    API_UNAUTHORIZED = "API_UNAUTHORIZED"
    API_FORBIDDEN = "API_FORBIDDEN"
    API_NOT_FOUND = "API_NOT_FOUND"
    API_CONFLICT = "API_CONFLICT"
    API_RATE_LIMITED = "API_RATE_LIMITED"
    API_SERVER_ERROR = "API_SERVER_ERROR"

    # Validation errors
    VALIDATION_ERROR = "VALIDATION_ERROR"
    VALIDATION_MISSING_REQUIRED = "VALIDATION_MISSING_REQUIRED"
    VALIDATION_INVALID_FORMAT = "VALIDATION_INVALID_FORMAT"

    # Custody business errors (4xxxx / 300004 / 120042 after the gateway)
    CUSTODY_VALIDATION_ERROR = "CUSTODY_VALIDATION_ERROR"
    CUSTODY_STATE_ERROR = "CUSTODY_STATE_ERROR"
    CUSTODY_RESOURCE_NOT_EXISTS = "CUSTODY_RESOURCE_NOT_EXISTS"
    CUSTODY_INSUFFICIENT_FUNDS = "CUSTODY_INSUFFICIENT_FUNDS"
    CUSTODY_BUSINESS_ERROR = "CUSTODY_BUSINESS_ERROR"

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.value


#: Error codes mapping for display (mirrors Node ``ErrorCodeMessages``).
ErrorCodeMessages: Dict[SDKErrorCode, str] = {
    SDKErrorCode.CONFIG_MISSING_BASE_URL: "Configuration missing: baseUrl is required",
    SDKErrorCode.CONFIG_MISSING_APP_ID: "Configuration missing: appId is required",
    SDKErrorCode.CONFIG_MISSING_APP_SECRET: "Configuration missing: appSecret is required",
    SDKErrorCode.CONFIG_INVALID_APP_ID: "Configuration invalid: appId must be a valid UUID",
    SDKErrorCode.TOKEN_NOT_FOUND: "Token not found in response",
    SDKErrorCode.TOKEN_EXPIRED: "Access token has expired",
    SDKErrorCode.TOKEN_REFRESH_FAILED: "Failed to refresh access token",
    SDKErrorCode.SIGNATURE_INVALID: "Invalid request signature",
    SDKErrorCode.SIGNATURE_TIMESTAMP_INVALID: "Request timestamp is invalid or expired",
    SDKErrorCode.SIGNATURE_NONCE_MISSING: "Request nonce is missing",
    SDKErrorCode.HTTP_REQUEST_FAILED: "HTTP request failed",
    SDKErrorCode.HTTP_TIMEOUT: "Request timed out",
    SDKErrorCode.HTTP_NETWORK_ERROR: "Network connection error",
    SDKErrorCode.API_ERROR: "API request failed",
    SDKErrorCode.API_UNAUTHORIZED: "Authentication failed",
    SDKErrorCode.API_FORBIDDEN: "Access forbidden",
    SDKErrorCode.API_NOT_FOUND: "Resource not found",
    SDKErrorCode.API_CONFLICT: "Resource conflict",
    SDKErrorCode.API_RATE_LIMITED: "Rate limit exceeded",
    SDKErrorCode.API_SERVER_ERROR: "Server error",
    SDKErrorCode.VALIDATION_ERROR: "Validation error",
    SDKErrorCode.VALIDATION_MISSING_REQUIRED: "Missing required field",
    SDKErrorCode.VALIDATION_INVALID_FORMAT: "Invalid field format",
    SDKErrorCode.CUSTODY_VALIDATION_ERROR: "Custody rejected the request (invalid parameters or business rule)",
    SDKErrorCode.CUSTODY_STATE_ERROR: "Custody rejected the request because of the current state (missing/duplicate/pending)",
    SDKErrorCode.CUSTODY_RESOURCE_NOT_EXISTS: "resourceKey does not exist or is not active in custody (400103)",
    SDKErrorCode.CUSTODY_INSUFFICIENT_FUNDS: "Insufficient balance or poolable amount in custody",
    SDKErrorCode.CUSTODY_BUSINESS_ERROR: "Other custody business error (see apiCode/apiConstant)",
}


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def map_api_error(code: Any, message: str) -> Dict[str, Any]:
    """Map a gateway/custody business code to ``(code, message)``.

    Gateway codes keep their original semantics; custody business codes are
    looked up in :data:`CUSTODY_ERROR_INFO` and mapped to category-specific SDK
    error codes. ``error.api_code`` / ``error.api_constant`` keep the exact
    code and symbol for precise handling.
    """
    # ---- gateway codes (openplatform-api-service) ----
    if code == 40001:
        return {
            "code": SDKErrorCode.VALIDATION_MISSING_REQUIRED,
            "message": "Missing required parameter: {}".format(message),
        }
    if code == 40002:
        return {
            "code": SDKErrorCode.VALIDATION_INVALID_FORMAT,
            "message": "Invalid parameter format: {}".format(message),
        }
    if code in (40101, 40102, 40103, 40104, 40105, 40106, 40107):
        return {
            "code": SDKErrorCode.API_UNAUTHORIZED,
            "message": "Authentication failed: {}".format(message),
        }
    if code == 40301:
        return {
            "code": SDKErrorCode.API_FORBIDDEN,
            "message": "Access denied: {}".format(message),
        }
    if code == 40401:
        return {
            "code": SDKErrorCode.API_NOT_FOUND,
            "message": "Resource not found: {}".format(message),
        }
    if code in (40901, 40902):
        return {
            "code": SDKErrorCode.API_CONFLICT,
            "message": "Conflict: {}".format(message),
        }
    if code == 42901:
        return {
            "code": SDKErrorCode.API_RATE_LIMITED,
            "message": "Rate limit exceeded: {}".format(message),
        }
    if code == 500:
        return {
            "code": SDKErrorCode.API_SERVER_ERROR,
            "message": "Upstream failure (gateway dropped custody body): {}".format(message),
        }
    if code == 50001:
        return {
            "code": SDKErrorCode.API_SERVER_ERROR,
            "message": "Server error: {}".format(message),
        }
    if code == 50301:
        return {
            "code": SDKErrorCode.API_SERVER_ERROR,
            "message": "Service unavailable: {}".format(message),
        }

    # ---- custody business codes (docs/third-party-api-error-codes.md) ----
    info = CUSTODY_ERROR_INFO.get(code) if _is_int(code) else None
    if info is not None:
        prefix = "Custody error [{}] {}".format(code, info.constant)
        if message and message != info.constant:
            text = "{}: {}".format(prefix, message)
        else:
            text = "{}: {}".format(prefix, info.meaning)
        if code == CustodyErrorCode.THIRD_PARTY_RESOURCE_KEY_NOT_EXISTS:
            return {"code": SDKErrorCode.CUSTODY_RESOURCE_NOT_EXISTS, "message": text}
        if code in (
            CustodyErrorCode.ACCOUNT_BALANCE_NOT_ENOUGH,
            CustodyErrorCode.ADDRESS_BALANCE_NOT_ENOUGH,
        ):
            return {"code": SDKErrorCode.CUSTODY_INSUFFICIENT_FUNDS, "message": text}
        if info.category == "VALIDATION":
            return {"code": SDKErrorCode.CUSTODY_VALIDATION_ERROR, "message": text}
        if info.category == "STATE":
            return {"code": SDKErrorCode.CUSTODY_STATE_ERROR, "message": text}
        return {"code": SDKErrorCode.CUSTODY_BUSINESS_ERROR, "message": text}

    if _is_int(code) and 40000 <= code < 50000:
        return {
            "code": SDKErrorCode.API_ERROR,
            "message": "API error [{}]: {}".format(code, message),
        }
    return {"code": SDKErrorCode.API_ERROR, "message": message}


ErrorCodeValue = Union[SDKErrorCode, int, str]


class SDKError(Exception):
    """Unified SDK exception.

    Attributes:
        code: Mapped :class:`SDKErrorCode` (or raw numeric code).
        error_code: Alias of ``code``.
        message: Human-readable message.
        http_status: HTTP status code when the failure came from an HTTP response
            (``0`` for transport failures, ``None`` for config/local errors).
        details: Extra context, e.g. ``{"apiCode": 400030, "traceId": "..."}``.
        api_code: Raw business code returned by the gateway/custody (``None``
            for transport errors).
        api_constant: Symbolic custody constant (e.g. ``"BOARD_NOT_EXIST"``).
        api_meaning: English meaning of the custody code.
        constant: Alias of ``api_constant``.
        category: Custody category (``VALIDATION`` / ``AUTH`` / ``STATE`` /
            ``CAPACITY`` / ``INFRA``) or ``None``.
        trace_id: Gateway trace id when present.
        is_retryable: Whether a plain retry can help.
    """

    def __init__(
        self,
        code: ErrorCodeValue,
        message: str,
        http_status: Optional[int] = None,
        details: Optional[Mapping[str, Any]] = None,
    ) -> None:
        if isinstance(code, str):
            try:
                code = SDKErrorCode(code)
            except ValueError:
                pass
        super().__init__(message)
        self.name = "SDKError"
        self.code: Union[SDKErrorCode, int, str] = code
        self.http_status = http_status
        self.details: Optional[Dict[str, Any]] = dict(details) if details is not None else None

        api_code = self.details.get("apiCode") if self.details else None
        self.api_code: Optional[int] = api_code if _is_int(api_code) else None
        info: Optional[CustodyErrorInfo] = (
            CUSTODY_ERROR_INFO.get(self.api_code) if self.api_code is not None else None
        )
        self.api_constant: Optional[str] = info.constant if info else None
        self.api_meaning: Optional[str] = info.meaning if info else None
        self.category: Optional[str] = info.category if info else None

        # Business errors are sticky unless the registry flags them as transient.
        self.is_retryable: bool = info.retryable if info else self._determine_retryable()

    @property
    def error_code(self) -> Union[SDKErrorCode, int, str]:
        """Alias of :attr:`code`."""
        return self.code

    @property
    def message(self) -> str:
        """Alias of ``str(error)`` (Node parity: ``error.message``)."""
        return str(self)

    @property
    def constant(self) -> Optional[str]:
        """Alias of :attr:`api_constant`."""
        return self.api_constant

    @property
    def trace_id(self) -> Optional[str]:
        """Gateway trace id from ``details`` when present."""
        if not self.details:
            return None
        value = self.details.get("traceId")
        return value if isinstance(value, str) else None

    def _determine_retryable(self) -> bool:
        # Retry on network errors, timeouts, and 5xx server errors.
        # NOTE: mirrors Node's exact truthiness logic (http_status 0 / None
        # fall through to the code list).
        if self.http_status:
            return self.http_status >= 500 or self.http_status == 0
        retryable_codes = (
            SDKErrorCode.HTTP_TIMEOUT,
            SDKErrorCode.HTTP_NETWORK_ERROR,
            SDKErrorCode.API_RATE_LIMITED,
            SDKErrorCode.API_SERVER_ERROR,
            429,
            500,
            502,
            503,
            504,
        )
        return self.code in retryable_codes

    @classmethod
    def from_api_response(
        cls,
        code: Any,
        message: Optional[str],
        http_status: Optional[int] = None,
        trace_id: Optional[str] = None,
    ) -> "SDKError":
        """Create an error from an API response envelope."""
        text = message if isinstance(message, str) and message else "Unknown error"
        mapped = map_api_error(code, text)
        return cls(
            mapped["code"],
            mapped["message"],
            http_status,
            {"traceId": trace_id, "apiCode": code},
        )

    @classmethod
    def config_error(cls, code: SDKErrorCode, message: str) -> "SDKError":
        """Create a configuration error."""
        return cls(code, message)

    @classmethod
    def network_error(cls, error: BaseException) -> "SDKError":
        """Create an error from a transport-level exception."""
        text = str(error)
        if "timeout" in text.lower() or "timed out" in text.lower():
            return cls(SDKErrorCode.HTTP_TIMEOUT, "Request timeout", 0)
        return cls(SDKErrorCode.HTTP_NETWORK_ERROR, "Network error: {}".format(text), 0)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to a JSON-friendly dict (mirrors Node ``toJSON``)."""
        stack = None
        if self.__traceback__ is not None:
            stack = "".join(
                traceback.format_exception(type(self), self, self.__traceback__)
            )
        return {
            "name": self.name,
            "code": self.code.value if isinstance(self.code, SDKErrorCode) else self.code,
            "message": str(self),
            "httpStatus": self.http_status,
            "apiCode": self.api_code,
            "apiConstant": self.api_constant,
            "apiMeaning": self.api_meaning,
            "category": self.category,
            "details": self.details,
            "isRetryable": self.is_retryable,
            "stack": stack,
        }

    to_json = to_dict

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return "SDKError(code={!r}, message={!r}, http_status={!r}, api_code={!r})".format(
            self.code, str(self), self.http_status, self.api_code
        )


def is_custody_error(error: Any) -> bool:
    """True when the error carries a registered custody business code."""
    return (
        isinstance(error, SDKError)
        and error.api_code is not None
        and error.api_code in CUSTODY_ERROR_INFO
    )


def is_retryable_error(error: Any) -> bool:
    """True when the error is safe to retry from a transport standpoint."""
    return isinstance(error, SDKError) and error.is_retryable


def get_custody_error_info(code: int) -> Optional[CustodyErrorInfo]:
    """Registry entry for a custody error code, or ``None``."""
    return get_custody_error_info_by_code(code)


__all__ = [
    "SDKErrorCode",
    "SDKError",
    "ErrorCodeMessages",
    "map_api_error",
    "is_custody_error",
    "is_retryable_error",
    "get_custody_error_info",
]
