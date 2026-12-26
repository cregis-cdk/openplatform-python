"""SDK configuration and validation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from .errors import SDKError, SDKErrorCode
from .signature import is_valid_uuid

DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_CALLBACK_TOLERANCE_MS = 5 * 60 * 1000


@dataclass
class SDKConfig:
    """Configuration for :class:`~cregis_cdk_openplatform.CregisCdkClient`.

    Attributes:
        base_url: Gateway base URL, e.g. ``https://custody-sit.cregis.ae/openplatform``.
        app_id: Application ID (UUID).
        app_secret: Application secret.
        timeout: HTTP timeout in **seconds** (default 30).
        debug: Enable debug logging of requests / callback verification.
        callback_timestamp_tolerance_ms: Max allowed clock skew for the callback
            ``X-Timestamp`` header in **milliseconds** (default 5 minutes). Set
            to ``0`` to disable the replay window.
    """

    base_url: str
    app_id: str
    app_secret: str
    timeout: float = DEFAULT_TIMEOUT_SECONDS
    debug: bool = False
    callback_timestamp_tolerance_ms: int = DEFAULT_CALLBACK_TOLERANCE_MS

    @classmethod
    def from_mapping(cls, mapping: Mapping[str, Any]) -> "SDKConfig":
        """Build a config from a mapping (accepts snake_case or camelCase keys)."""

        def _get(*names: str, default: Any = None) -> Any:
            for name in names:
                if name in mapping:
                    return mapping[name]
            return default

        timeout = _get("timeout", default=DEFAULT_TIMEOUT_SECONDS)
        tolerance = _get(
            "callback_timestamp_tolerance_ms",
            "callbackTimestampToleranceMs",
            default=DEFAULT_CALLBACK_TOLERANCE_MS,
        )
        return cls(
            base_url=_get("base_url", "baseUrl", default=""),
            app_id=_get("app_id", "appId", default=""),
            app_secret=_get("app_secret", "appSecret", default=""),
            timeout=DEFAULT_TIMEOUT_SECONDS if timeout is None else float(timeout),
            debug=bool(_get("debug", default=False)),
            callback_timestamp_tolerance_ms=(
                DEFAULT_CALLBACK_TOLERANCE_MS if tolerance is None else int(tolerance)
            ),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Return non-sensitive config values (never includes ``app_secret``)."""
        return {
            "base_url": self.base_url,
            "app_id": self.app_id,
            "timeout": self.timeout,
            "debug": self.debug,
        }

    def __repr__(self) -> str:  # never expose app_secret
        return (
            "SDKConfig(base_url={!r}, app_id={!r}, app_secret='***', timeout={!r}, "
            "debug={!r}, callback_timestamp_tolerance_ms={!r})".format(
                self.base_url,
                self.app_id,
                self.timeout,
                self.debug,
                self.callback_timestamp_tolerance_ms,
            )
        )


def validate_config(config: SDKConfig) -> None:
    """Validate a config, raising :class:`SDKError` (``CONFIG_*``) on failure."""
    if not config.base_url:
        raise SDKError.config_error(
            SDKErrorCode.CONFIG_MISSING_BASE_URL, "base_url is required"
        )
    if not config.app_id:
        raise SDKError.config_error(
            SDKErrorCode.CONFIG_MISSING_APP_ID, "app_id is required"
        )
    if not is_valid_uuid(config.app_id):
        raise SDKError.config_error(
            SDKErrorCode.CONFIG_INVALID_APP_ID, "app_id must be a valid UUID"
        )
    if not config.app_secret:
        raise SDKError.config_error(
            SDKErrorCode.CONFIG_MISSING_APP_SECRET, "app_secret is required"
        )


__all__ = [
    "SDKConfig",
    "validate_config",
    "DEFAULT_TIMEOUT_SECONDS",
    "DEFAULT_CALLBACK_TOLERANCE_MS",
]
