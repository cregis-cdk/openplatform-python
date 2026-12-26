"""HTTP client for the Cregis OpenPlatform API.

Uses only the standard library (``urllib.request``) so the SDK has zero runtime
dependencies. A custom :class:`Transport` can be injected for tests or proxies.
"""

from __future__ import annotations

import json
import logging
import socket
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional

from .config import SDKConfig
from .errors import SDKError, SDKErrorCode
from .version import SDK_LANGUAGE, SDK_NAME, SDK_VERSION, USER_AGENT

logger = logging.getLogger("cregis_cdk_openplatform")


@dataclass
class HTTPResponse:
    """Minimal transport-level response."""

    status_code: int
    body: bytes = b""
    headers: Dict[str, str] = field(default_factory=dict)


class Transport:
    """Transport interface; inject a custom implementation for tests/proxies."""

    def request(
        self,
        method: str,
        url: str,
        headers: Optional[Mapping[str, str]] = None,
        body: Optional[bytes] = None,
        timeout: Optional[float] = None,
    ) -> HTTPResponse:  # pragma: no cover - interface
        raise NotImplementedError


def _headers_to_dict(headers: Any) -> Dict[str, str]:
    if headers is None:
        return {}
    try:
        return {str(k): str(v) for k, v in headers.items()}
    except AttributeError:
        return {}


class UrllibTransport(Transport):
    """Default transport backed by :mod:`urllib.request`.

    ``opener`` may be a custom ``urllib.request.OpenerDirector`` (e.g. for
    proxies or retries). HTTP error responses (4xx/5xx) are returned as normal
    :class:`HTTPResponse` objects so :class:`HttpClient` can map their bodies.
    """

    def __init__(self, opener: Optional[urllib.request.OpenerDirector] = None) -> None:
        self._opener = opener

    def request(
        self,
        method: str,
        url: str,
        headers: Optional[Mapping[str, str]] = None,
        body: Optional[bytes] = None,
        timeout: Optional[float] = None,
    ) -> HTTPResponse:
        req = urllib.request.Request(
            url,
            data=body,
            headers=dict(headers or {}),
            method=method.upper(),
        )
        try:
            if self._opener is not None:
                response = self._opener.open(req, timeout=timeout)
            else:
                response = urllib.request.urlopen(req, timeout=timeout)
            try:
                status = getattr(response, "status", None)
                if status is None:
                    status = response.getcode()
                return HTTPResponse(
                    int(status),
                    response.read(),
                    _headers_to_dict(getattr(response, "headers", None)),
                )
            finally:
                close = getattr(response, "close", None)
                if close is not None:
                    close()
        except urllib.error.HTTPError as exc:
            try:
                payload = exc.read()
            except Exception:  # pragma: no cover - defensive
                payload = b""
            finally:
                exc.close()
            return HTTPResponse(int(exc.code), payload, _headers_to_dict(exc.headers))


def _status_message(status: int) -> str:
    mapping = {
        400: "Bad request",
        401: "Unauthorized",
        403: "Forbidden",
        404: "Not found",
        429: "Rate limit exceeded",
        500: "Internal server error",
        502: "Bad gateway",
        503: "Service unavailable",
        504: "Gateway timeout",
    }
    return mapping.get(status, "HTTP {}".format(status))


def _try_parse_json(body: Any) -> Any:
    if body is None:
        return None
    if isinstance(body, (bytes, bytearray)):
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError:
            return None
    else:
        text = body
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError:
        return None


class HttpClient:
    """HTTP client handling signing-envelope unwrapping and error mapping."""

    def __init__(self, config: SDKConfig, transport: Optional[Transport] = None) -> None:
        self._config = config
        self._base_url = config.base_url.rstrip("/")
        self._timeout = config.timeout
        self._debug = config.debug
        self._transport: Transport = transport if transport is not None else UrllibTransport()
        self._headers: Dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
            "X-SDK-Name": SDK_NAME,
            "X-SDK-Version": SDK_VERSION,
            "X-SDK-Language": SDK_LANGUAGE,
        }

    @property
    def transport(self) -> Transport:
        return self._transport

    @property
    def config(self) -> SDKConfig:
        return self._config

    def _build_url(
        self, path: str, params: Optional[Mapping[str, Any]] = None
    ) -> str:
        if not path.startswith("/"):
            path = "/" + path
        url = self._base_url + path
        if params:
            filtered = [(k, v) for k, v in params.items() if v is not None]
            if filtered:
                url += ("&" if "?" in url else "?") + urllib.parse.urlencode(
                    filtered, doseq=True
                )
        return url

    def request(
        self,
        method: str,
        path: str,
        data: Optional[Mapping[str, Any]] = None,
        params: Optional[Mapping[str, Any]] = None,
    ) -> Any:
        url = self._build_url(path, params)
        body: Optional[bytes] = None
        if data is not None:
            body = json.dumps(
                data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
            ).encode("utf-8")

        if self._debug:
            logger.debug(
                "[CregisCdkClient] -> %s %s body=%s",
                method.upper(),
                url,
                body.decode("utf-8") if body is not None else None,
            )

        try:
            response = self._transport.request(
                method.upper(),
                url,
                dict(self._headers),
                body,
                self._timeout,
            )
        except SDKError:
            raise
        except (socket.timeout, TimeoutError) as exc:
            raise SDKError(
                SDKErrorCode.HTTP_TIMEOUT, "Request timeout", 0
            ) from exc
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            if isinstance(reason, (socket.timeout, TimeoutError)):
                raise SDKError(
                    SDKErrorCode.HTTP_TIMEOUT, "Request timeout", 0
                ) from exc
            lowered = str(exc).lower()
            if "timed out" in lowered or "timeout" in lowered:
                raise SDKError(
                    SDKErrorCode.HTTP_TIMEOUT, "Request timeout", 0
                ) from exc
            raise SDKError(
                SDKErrorCode.HTTP_NETWORK_ERROR,
                "Network error: {}".format(exc),
                0,
            ) from exc
        except OSError as exc:
            raise SDKError(
                SDKErrorCode.HTTP_NETWORK_ERROR,
                "Network error: {}".format(exc),
                0,
            ) from exc

        if self._debug:
            logger.debug(
                "[CregisCdkClient] <- HTTP %s %s",
                response.status_code,
                (response.body or b"")[:2000],
            )

        if response.status_code >= 400:
            raise self._error_from_http(response)

        payload = self._parse_response_json(response)
        return self._handle_response(payload, response.status_code)

    def _parse_response_json(self, response: HTTPResponse) -> Any:
        body = response.body
        if isinstance(body, (bytes, bytearray)):
            try:
                text = body.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise SDKError(
                    SDKErrorCode.API_ERROR,
                    "Failed to parse response: {}".format(exc),
                    response.status_code,
                ) from exc
        else:
            text = body if isinstance(body, str) else ""
        if not text:
            raise SDKError(
                SDKErrorCode.API_ERROR,
                "Failed to parse response: empty body",
                response.status_code,
            )
        try:
            return json.loads(text)
        except ValueError as exc:
            raise SDKError(
                SDKErrorCode.API_ERROR,
                "Failed to parse response: {}".format(exc),
                response.status_code,
            ) from exc

    def _error_from_http(self, response: HTTPResponse) -> SDKError:
        payload = _try_parse_json(response.body)
        if isinstance(payload, Mapping) and "code" in payload:
            return SDKError.from_api_response(
                payload.get("code"),
                payload.get("message") or "Unknown error",
                response.status_code,
                payload.get("traceId"),
            )
        code = (
            SDKErrorCode.API_SERVER_ERROR
            if response.status_code >= 500
            else SDKErrorCode.API_ERROR
        )
        return SDKError(code, _status_message(response.status_code), response.status_code)

    def _handle_response(self, payload: Any, status_code: int) -> Any:
        if not isinstance(payload, Mapping) or "code" not in payload:
            raise SDKError(
                SDKErrorCode.API_ERROR, "Invalid API response", status_code
            )
        code = payload.get("code")
        message = payload.get("message") or "Unknown error"
        if code == 0 or code == 200:
            if "data" not in payload:
                return payload
            return payload.get("data")
        raise SDKError.from_api_response(
            code, message, status_code, payload.get("traceId")
        )

    def get(
        self, path: str, params: Optional[Mapping[str, Any]] = None
    ) -> Any:
        return self.request("GET", path, params=params)

    def post(
        self, path: str, data: Optional[Mapping[str, Any]] = None
    ) -> Any:
        return self.request("POST", path, data=data)

    def put(
        self, path: str, data: Optional[Mapping[str, Any]] = None
    ) -> Any:
        return self.request("PUT", path, data=data)

    def delete(
        self, path: str, params: Optional[Mapping[str, Any]] = None
    ) -> Any:
        return self.request("DELETE", path, params=params)


__all__ = ["HTTPResponse", "Transport", "UrllibTransport", "HttpClient"]
