"""Callback signature verification (HMAC-SHA256).

Mirrors the Node.js SDK ``callback.service.ts``:

- Business parameter callback::

      HMAC-SHA256(appSecret, appId + "." + timestamp + "." + md5(sortedJSON(data)))

- Global Application callback (``X-Event`` present)::

      HMAC-SHA256(appSecret, appId + "." + event + "." + timestamp + "." + md5(sortedJSON(data)))

``timestamp`` is Unix **milliseconds** (string). ``data`` is the parsed callback
body; it participates in the signature so tampering of the body is detected.
"""

from __future__ import annotations

import hashlib
import hmac
from typing import Any, Mapping, Optional

from .signature import md5, serialize_sorted_json


class CallbackService:
    """Callback signature builder / verifier (stateless)."""

    def build_data_digest(self, data: Any) -> str:
        """Deterministic digest of the payload: sorted-key JSON + MD5."""
        return md5(serialize_sorted_json(data))

    def build_signature(
        self,
        app_secret: str,
        app_id: str,
        timestamp: str,
        event: Optional[str] = None,
        data: Optional[Mapping[str, Any]] = None,
    ) -> str:
        """Build the callback signature (HMAC-SHA256, lowercase hex)."""
        sign_data = app_id
        if event:
            sign_data += "." + event
        sign_data += "." + str(timestamp)
        if data is not None:
            sign_data += "." + self.build_data_digest(data)
        return hmac.new(
            app_secret.encode("utf-8"),
            sign_data.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def verify_signature(
        self,
        app_secret: str,
        app_id: str,
        timestamp: str,
        signature: str,
        event: Optional[str] = None,
        data: Optional[Mapping[str, Any]] = None,
    ) -> bool:
        """Verify a callback signature in constant time.

        Returns ``True`` when the signature is valid, ``False`` otherwise.
        """
        if not isinstance(signature, str) or not signature:
            return False
        expected = self.build_signature(app_secret, app_id, timestamp, event, data)
        return hmac.compare_digest(expected, signature)


__all__ = ["CallbackService"]
