"""HTTP client for OpenAI-compatible model list endpoints."""

from __future__ import annotations

import json
import socket
from collections.abc import Mapping
from dataclasses import dataclass
from time import monotonic
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .constants import DEFAULT_TIMEOUT_SECONDS
from .models import Provider


@dataclass(frozen=True)
class RemoteModel:
    """A model returned by a provider's model-list endpoint."""

    id: str
    name: str
    context_window: int | None = None
    max_tokens: int | None = None
    supports_reasoning: bool = False
    supports_images: bool = False


@dataclass(frozen=True)
class ConnectionResult:
    """Safe summary of a model-list connection attempt."""

    ok: bool
    message: str
    status_code: int | None
    model_count: int
    elapsed_ms: int


class ApiClientError(RuntimeError):
    """A safe, user-facing API request or response error."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class HttpResponse(Protocol):
    status: int

    def read(self) -> bytes:
        ...

    def __enter__(self) -> "HttpResponse":
        ...

    def __exit__(self, *args: object) -> bool | None:
        ...


class HttpTransport(Protocol):
    def open(self, request: Request, timeout: float) -> HttpResponse:
        ...


class UrllibTransport:
    """Default transport backed by Python's standard-library HTTP client."""

    def open(self, request: Request, timeout: float) -> HttpResponse:
        return urlopen(request, timeout=timeout)  # noqa: S310 - URL is user-configured.


class ApiClient:
    """Fetch and test model lists without exposing API credentials."""

    def __init__(
        self,
        transport: HttpTransport | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        self._transport = transport or UrllibTransport()
        self._timeout = timeout

    def fetch_models(self, provider: Provider, api_key: str | None) -> list[RemoteModel]:
        """Fetch model entries from the provider's `/models` endpoint."""

        _status_code, models, _elapsed_ms = self._request_models(provider, api_key)
        return models

    def test_connection(self, provider: Provider, api_key: str | None) -> ConnectionResult:
        """Probe the provider and return a safe result instead of raising."""

        started = monotonic()
        try:
            status_code, models, elapsed_ms = self._request_models(provider, api_key)
        except ApiClientError as exc:
            return ConnectionResult(
                ok=False,
                message=str(exc),
                status_code=exc.status_code,
                model_count=0,
                elapsed_ms=_elapsed_ms(started),
            )
        return ConnectionResult(
            ok=True,
            message=f"Connection succeeded; found {len(models)} model(s)",
            status_code=status_code,
            model_count=len(models),
            elapsed_ms=elapsed_ms,
        )

    def _request_models(
        self,
        provider: Provider,
        api_key: str | None,
    ) -> tuple[int, list[RemoteModel], int]:
        url = build_models_url(provider.base_url)
        headers = {
            "Accept": "application/json",
            "User-Agent": "OMP-Provider-Manager/1.0",
        }
        if provider.auth == "apiKey" and api_key and provider.auth_header:
            headers["Authorization"] = f"Bearer {api_key}"
        request = Request(url, headers=headers, method="GET")
        started = monotonic()
        try:
            with self._transport.open(request, timeout=self._timeout) as response:
                status_code = getattr(response, "status", None)
                if status_code is None:
                    status_code = response.getcode()  # type: ignore[attr-defined]
                if not 200 <= status_code < 300:
                    raise ApiClientError(
                        f"request failed with HTTP {status_code}",
                        status_code=status_code,
                    )
                body = response.read()
        except ApiClientError:
            raise
        except HTTPError as exc:
            raise ApiClientError(
                f"request failed with HTTP {exc.code}",
                status_code=exc.code,
            ) from exc
        except (TimeoutError, socket.timeout):
            raise ApiClientError("request timed out") from None
        except (URLError, OSError):
            raise ApiClientError("request could not reach the provider") from None

        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ApiClientError("provider returned invalid JSON") from None

        models = _parse_models_payload(payload)
        return status_code, models, _elapsed_ms(started)


def build_models_url(base_url: str) -> str:
    """Append `/models` to an API root while preserving `/v1` paths."""

    if not isinstance(base_url, str) or not base_url.strip():
        raise ApiClientError("base URL is required")
    return f"{base_url.strip().rstrip('/')}/models"


def _parse_models_payload(payload: Any) -> list[RemoteModel]:
    if isinstance(payload, Mapping):
        items = payload.get("data")
        if items is None:
            items = payload.get("models")
        if items is None and isinstance(payload.get("result"), list):
            items = payload.get("result")
    elif isinstance(payload, list):
        items = payload
    else:
        items = None
    if not isinstance(items, list):
        raise ApiClientError("provider response must contain a model list")

    models: list[RemoteModel] = []
    seen_ids: set[str] = set()
    for item in items:
        if not isinstance(item, Mapping):
            if isinstance(item, str) and item.strip():
                item = {"id": item.strip()}
            else:
                continue
        raw_id = (
            item.get("id")
            or item.get("name")
            or item.get("model")
            or item.get("model_id")
            or item.get("slug")
        )
        if not isinstance(raw_id, str) or not raw_id.strip():
            continue
        model_id = raw_id.strip()
        if model_id in seen_ids:
            continue
        seen_ids.add(model_id)
        raw_name = item.get("name") or item.get("display_name")
        name = raw_name.strip() if isinstance(raw_name, str) and raw_name.strip() else model_id

        supports_reasoning = bool(
            item.get("supportsReasoning")
            or item.get("supports_reasoning")
            or item.get("reasoning")
            or item.get("thinking")
        )
        supports_images = bool(
            item.get("supportsImages")
            or item.get("supports_images")
            or item.get("supportsImage")
            or item.get("image")
            or item.get("vision")
            or item.get("multimodal")
        )
        lower_id = model_id.lower()
        if not supports_reasoning and any(k in lower_id for k in ("r1", "reasoning", "thinking", "o1-", "o3-", "deepseek-r1")):
            supports_reasoning = True
        if not supports_images and any(k in lower_id for k in ("vision", "vl-", "-vl", "4o", "gemini", "claude-3")):
            supports_images = True

        models.append(RemoteModel(
            id=model_id,
            name=name,
            context_window=_positive_int(item.get("contextWindow", item.get("context_window", item.get("context_length")))),
            max_tokens=_positive_int(item.get("maxTokens", item.get("max_tokens", item.get("max_output_tokens")))),
            supports_reasoning=supports_reasoning,
            supports_images=supports_images,
        ))
    if not models and items:
        raise ApiClientError("no valid models found in provider response")
    return models


def _positive_int(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None
    return value


def _elapsed_ms(started: float) -> int:
    return max(0, int((monotonic() - started) * 1000))
