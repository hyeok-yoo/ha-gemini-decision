"""Minimal client for the Gemini Decisions REST API.

Talks HTTP directly so the integration does not depend on (or conflict with)
the google-genai version that Home Assistant pins for its own integration.
"""

import asyncio
from typing import Any

import aiohttp

from .const import API_BASE, LOGGER, REQUEST_TIMEOUT, RETRY_DELAYS, RETRY_STATUSES


class DecisionError(Exception):
    """Error talking to the Decisions API."""


class InvalidAuth(DecisionError):
    """The API key was rejected."""


def _error_message(status: int, body: Any) -> str:
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        message = body["error"].get("message")
        if message:
            return f"{status}: {message}"
    return f"HTTP {status}"


async def _request(
    session: aiohttp.ClientSession,
    method: str,
    path: str,
    api_key: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Send a request, retrying transient failures."""
    url = f"{API_BASE}/{path}"
    headers = {"x-goog-api-key": api_key}
    for attempt in range(len(RETRY_DELAYS) + 1):
        retry = attempt < len(RETRY_DELAYS)
        try:
            async with session.request(
                method,
                url,
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as resp:
                try:
                    body = await resp.json(content_type=None)
                except ValueError:
                    body = None
                if resp.status == 200 and isinstance(body, dict):
                    return body
                if resp.status in (401, 403):
                    raise InvalidAuth(_error_message(resp.status, body))
                if resp.status in RETRY_STATUSES and retry:
                    LOGGER.debug("Decisions API returned %s, retrying", resp.status)
                else:
                    raise DecisionError(_error_message(resp.status, body))
        except (TimeoutError, aiohttp.ClientError) as err:
            if not retry:
                raise DecisionError(f"Connection error: {err}") from err
            LOGGER.debug("Decisions API connection error, retrying: %s", err)
        await asyncio.sleep(RETRY_DELAYS[attempt])
    raise DecisionError("Unreachable")  # pragma: no cover


async def async_validate_key(session: aiohttp.ClientSession, api_key: str) -> None:
    """Check that the API key works."""
    await _request(session, "GET", "models?pageSize=1", api_key)


async def async_create_decision(
    session: aiohttp.ClientSession,
    api_key: str,
    model: str,
    decision_input: str | list[dict[str, Any]],
    questions: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Create a decision and return the raw response."""
    return await _request(
        session,
        "POST",
        "decisions",
        api_key,
        {"model": model, "input": decision_input, "questions": questions},
    )
