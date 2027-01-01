"""HTTP client used by the Streamlit test screen to call the FastAPI service.

Everything that can go wrong on the way (API not running, wrong key, rate limit, HTML error
page from a proxy) becomes an `ApiReply` with `ok=False`, so the screen can show a message
instead of crashing. This module knows nothing about Streamlit, so it is tested on its own.
"""

import time
from dataclasses import dataclass, field

import httpx


@dataclass(frozen=True)
class ApiReply:
    ok: bool
    answer: str = ""
    refused: bool = False
    sources: list[dict] = field(default_factory=list)  # file_name, section, location, score
    request_id: str = ""
    error_code: str = ""  # the API's error.code, or "unreachable" / "bad_response"
    error_message: str = ""
    latency_ms: int = 0


def ask_api(
    base_url: str,
    api_key: str,
    question: str,
    category: str | None = None,
    timeout: float = 60.0,
    transport: httpx.BaseTransport | None = None,
) -> ApiReply:
    """POST /ask. Never raises for network or API errors: read `ok` on the result."""
    body = {"question": question}
    if category:
        body["category"] = category
    started = time.perf_counter()
    try:
        with httpx.Client(transport=transport, timeout=timeout) as client:
            response = client.post(
                f"{base_url.rstrip('/')}/ask", json=body, headers={"X-API-Key": api_key}
            )
    except (httpx.HTTPError, httpx.InvalidURL) as error:
        return ApiReply(
            ok=False,
            error_code="unreachable",
            error_message=f"Could not reach the API ({type(error).__name__}).",
        )
    latency_ms = round((time.perf_counter() - started) * 1000)

    try:
        data = response.json()
    except ValueError:
        return ApiReply(
            ok=False,
            error_code="bad_response",
            error_message=f"The API answered HTTP {response.status_code} without JSON.",
            latency_ms=latency_ms,
        )

    if response.is_success and isinstance(data, dict) and "answer" in data:
        return ApiReply(
            ok=True,
            answer=data["answer"],
            refused=bool(data.get("refused", False)),
            sources=data.get("sources", []),
            request_id=data.get("request_id", ""),
            latency_ms=latency_ms,
        )

    error = data.get("error") if isinstance(data, dict) else None
    if isinstance(error, dict):
        return ApiReply(
            ok=False,
            error_code=error.get("code", "http_error"),
            error_message=error.get("message", ""),
            request_id=error.get("request_id", ""),
            latency_ms=latency_ms,
        )
    return ApiReply(
        ok=False,
        error_code="bad_response",
        error_message=f"Unexpected answer from the API (HTTP {response.status_code}).",
        latency_ms=latency_ms,
    )


def check_health(
    base_url: str, timeout: float = 3.0, transport: httpx.BaseTransport | None = None
) -> bool:
    """True if GET /health answers 200 (the API is up and reaches its database)."""
    try:
        with httpx.Client(transport=transport, timeout=timeout) as client:
            return client.get(f"{base_url.rstrip('/')}/health").status_code == 200
    except (httpx.HTTPError, httpx.InvalidURL):
        return False


def pick_keys(api_keys: dict[str, str]) -> dict[str, str]:
    """{key: role} from the settings -> {role: first key of that role}."""
    keys: dict[str, str] = {}
    for key, role in api_keys.items():
        keys.setdefault(role, key)
    return keys
