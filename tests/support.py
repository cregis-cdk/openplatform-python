"""Shared helpers for the offline unit tests (no network access)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from cregis_cdk_openplatform import CregisCdkClient
from cregis_cdk_openplatform.http import HTTPResponse

TEST_APP_ID = "00000000-0000-4000-8000-000000000000"
TEST_APP_SECRET = "test-app-secret"
TEST_AUTHORIZATION_ID = "11111111-1111-4111-8111-111111111111"
TEST_BASE_URL = "https://custody-sit.cregis.ae/openplatform"
TEST_UNIT_ID = 80


@dataclass
class TransportCall:
    method: str
    url: str
    headers: Dict[str, str]
    body: Optional[bytes]
    timeout: Optional[float]

    @property
    def json(self) -> Any:
        if not self.body:
            return None
        return json.loads(self.body.decode("utf-8"))


def json_response(payload: Any, status: int = 200) -> HTTPResponse:
    return HTTPResponse(
        status_code=status,
        body=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )


def ok_response(data: Any = None, code: int = 0) -> HTTPResponse:
    payload: Dict[str, Any] = {"code": code, "message": "ok"}
    if data is not None:
        payload["data"] = data
    return json_response(payload)


class FakeTransport:
    """Transport stub that records every request and replays queued responses."""

    def __init__(
        self,
        responses: Optional[List[Any]] = None,
        handler: Optional[Callable[[TransportCall], Any]] = None,
    ) -> None:
        self.calls: List[TransportCall] = []
        self._responses: List[Any] = list(responses or [])
        self._handler = handler

    def enqueue(self, response: Any) -> None:
        self._responses.append(response)

    def request(
        self,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        body: Optional[bytes] = None,
        timeout: Optional[float] = None,
    ) -> HTTPResponse:
        call = TransportCall(
            method=method,
            url=url,
            headers=dict(headers or {}),
            body=body,
            timeout=timeout,
        )
        self.calls.append(call)
        if self._handler is not None:
            response = self._handler(call)
        elif self._responses:
            response = self._responses.pop(0)
        else:
            response = ok_response({})
        if isinstance(response, BaseException):
            raise response
        return response

    @property
    def last_call(self) -> TransportCall:
        return self.calls[-1]


def make_sdk(transport: Optional[FakeTransport] = None, **overrides: Any) -> CregisCdkClient:
    kwargs: Dict[str, Any] = {
        "base_url": TEST_BASE_URL,
        "app_id": TEST_APP_ID,
        "app_secret": TEST_APP_SECRET,
    }
    kwargs.update(overrides)
    return CregisCdkClient(transport=transport, **kwargs)
