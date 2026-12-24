"""Signature utilities for the Cregis OpenPlatform API.

Implements the message signature algorithm for API authentication. The output
is byte-for-byte compatible with the Node.js and Java SDKs and with the
gateway's verification logic.

Basic (``/oauth/*``)::

    signature = MD5(appSecret + appId + timestamp + nonce + MD5(sortedBusinessJSON))

Resource (``/third-party/*``)::

    signature = MD5(appSecret + appId + authorizationId + timestamp + nonce + MD5(sortedBusinessJSON))

``sortedBusinessJSON`` is a JSON serialization whose object keys are sorted
recursively (including objects nested inside arrays; array element order is
preserved). See :func:`sort_keys` for the exact null handling.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import secrets
import time
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Union

NONCE_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"

_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


class SignatureType(str, Enum):
    """Signature flavours used by the gateway."""

    #: Basic signature for OAuth endpoints.
    BASIC = "basic"
    #: Resource signature for third-party endpoints (includes authorizationId).
    RESOURCE = "resource"

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.value


def md5(data: str) -> str:
    """Return the lowercase hex MD5 digest of ``data`` (UTF-8 encoded)."""
    return hashlib.md5(data.encode("utf-8")).hexdigest()


def generate_nonce(length: int = 32) -> str:
    """Generate a cryptographically secure alphanumeric nonce.

    Mirrors the Node ``crypto.randomInt`` / Java ``SecureRandom`` implementations.
    """
    return "".join(secrets.choice(NONCE_CHARS) for _ in range(length))


def get_timestamp() -> int:
    """Get the current Unix timestamp in **seconds**."""
    return int(time.time())


def is_valid_uuid(value: str) -> bool:
    """Validate a v1-v5 UUID string (same regex as the Node SDK)."""
    return isinstance(value, str) and bool(_UUID_RE.match(value))


def _normalize_scalar(value: Any) -> Any:
    """Normalize a scalar so ``json.dumps`` matches ``JSON.stringify``.

    - ``float`` with an integral value (e.g. ``100.0``) is rendered as ``100``
      like JavaScript numbers.
    - Non-finite floats (``NaN`` / ``inf``) are rendered as ``null`` like
      ``JSON.stringify`` (``NaN`` / ``Infinity`` -> ``null``).
    """
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        if value.is_integer():
            return int(value)
        return value
    return value


def sort_keys(obj: Any) -> Any:
    """Recursively sort object keys, mirroring the Node SDK's ``sortKeys``.

    Behaviour replicated from ``signature.ts``:

    - ``None`` (at the top level) becomes ``{}``.
    - Mappings are copied with keys sorted alphabetically; entries whose value
      is ``None`` are **dropped** (Node drops both ``null`` and ``undefined``
      object properties). Python only has ``None``, so ``None`` maps to the
      "absent" case here — exactly like Node's ``null`` handling.
    - Lists keep their element order, but every element is recursively sorted;
      a ``None`` element inside a list becomes ``{}`` (Node:
      ``sortKeys(null) -> {}``).
    - Scalars are returned as-is, except that integral floats are normalised to
      ``int`` and non-finite floats become ``None`` (rendered as ``null``) so
      the JSON output matches JS ``JSON.stringify``.
    """
    if obj is None:
        return {}
    if isinstance(obj, (list, tuple)):
        return [sort_keys(item) for item in obj]
    if isinstance(obj, Mapping):
        sorted_obj: Dict[str, Any] = {}
        for key in sorted(obj.keys(), key=lambda k: str(k)):
            value = obj[key]
            if value is not None:
                sorted_obj[str(key)] = sort_keys(value)
        return sorted_obj
    return _normalize_scalar(obj)


def sort_object_keys(obj: Any) -> Any:
    """Recursively sort object keys **keeping** null values.

    Mirrors the Node callback service's private ``sortObjectKeys`` (used for
    the callback payload digest): arrays keep element order, objects are key
    sorted, ``None`` is preserved (serialized as ``null``).
    """
    if obj is None:
        return None
    if isinstance(obj, (list, tuple)):
        return [sort_object_keys(item) for item in obj]
    if isinstance(obj, Mapping):
        sorted_obj: Dict[str, Any] = {}
        for key in sorted(obj.keys(), key=lambda k: str(k)):
            sorted_obj[str(key)] = sort_object_keys(obj[key])
        return sorted_obj
    return _normalize_scalar(obj)


def _dump_json(value: Any) -> str:
    # separators and ensure_ascii match JS JSON.stringify output for the cases
    # the gateway cares about (no whitespace, non-ASCII kept verbatim).
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def serialize_with_sorted_keys(obj: Optional[Mapping[str, Any]]) -> str:
    """Serialize a business payload to JSON with recursively sorted keys.

    ``None`` is treated as an empty object (``{}``).
    """
    if obj is None:
        obj = {}
    return _dump_json(sort_keys(obj))


def serialize_sorted_json(obj: Any) -> str:
    """Sort keys keeping nulls and serialize without whitespace."""
    return _dump_json(sort_object_keys(obj))


def calculate_basic_signature(
    app_id: str,
    app_secret: str,
    timestamp: Union[int, str],
    nonce: str,
    business: Optional[Mapping[str, Any]],
) -> str:
    """Calculate the Basic signature for OAuth endpoints."""
    serialized_business = serialize_with_sorted_keys(business)
    business_md5 = md5(serialized_business)
    # signString = appId + timestamp + nonce + businessMd5
    sign_string = "{}{}{}{}".format(app_id, timestamp, nonce, business_md5)
    return md5("{}{}".format(app_secret, sign_string))


def calculate_resource_signature(
    app_id: str,
    app_secret: str,
    authorization_id: str,
    timestamp: Union[int, str],
    nonce: str,
    business: Optional[Mapping[str, Any]],
) -> str:
    """Calculate the Resource signature for third-party endpoints."""
    serialized_business = serialize_with_sorted_keys(business)
    business_md5 = md5(serialized_business)
    sign_string = "{}{}{}{}{}".format(
        app_id, authorization_id, timestamp, nonce, business_md5
    )
    return md5("{}{}".format(app_secret, sign_string))


def build_basic_info(
    app_id: str,
    app_secret: str,
    business: Optional[Mapping[str, Any]],
    timestamp: Optional[int] = None,
    nonce: Optional[str] = None,
) -> Dict[str, Any]:
    """Build the ``basic`` block for a Basic-signed request.

    ``timestamp`` (Unix seconds) and ``nonce`` are generated when omitted.
    """
    ts = get_timestamp() if timestamp is None else int(timestamp)
    n = generate_nonce() if nonce is None else nonce
    return {
        "appId": app_id,
        "timestamp": ts,
        "nonce": n,
        "signature": calculate_basic_signature(app_id, app_secret, ts, n, business),
    }


def build_basic_info_with_authorization(
    app_id: str,
    app_secret: str,
    authorization_id: str,
    business: Optional[Mapping[str, Any]],
    timestamp: Optional[int] = None,
    nonce: Optional[str] = None,
) -> Dict[str, Any]:
    """Build the ``basic`` block for a Resource-signed request."""
    ts = get_timestamp() if timestamp is None else int(timestamp)
    n = generate_nonce() if nonce is None else nonce
    return {
        "appId": app_id,
        "timestamp": ts,
        "nonce": n,
        "signature": calculate_resource_signature(
            app_id, app_secret, authorization_id, ts, n, business
        ),
        "authorizationId": authorization_id,
    }


def is_timestamp_valid(timestamp: Union[int, float], tolerance_seconds: int = 300) -> bool:
    """Verify a Unix-seconds timestamp is within ``tolerance_seconds`` of now."""
    now = get_timestamp()
    return abs(now - timestamp) <= tolerance_seconds


__all__ = [
    "NONCE_CHARS",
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
]
