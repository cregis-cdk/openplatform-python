"""SDK identification constants.

Kept in one place so the ``User-Agent`` and ``X-SDK-*`` request headers stay in
sync with ``pyproject.toml``.
"""

SDK_NAME = "github.com/cregis-kit/openplatform-python"

SDK_VERSION = "0.1.0"

SDK_LANGUAGE = "python"

USER_AGENT = "{}/{} ({})".format(SDK_NAME, SDK_VERSION, SDK_LANGUAGE)

__all__ = ["SDK_NAME", "SDK_VERSION", "SDK_LANGUAGE", "USER_AGENT"]
