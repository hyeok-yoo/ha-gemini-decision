"""Tests for the Gemini Decision custom integration."""

from pathlib import Path
from unittest.mock import patch

import probatio
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.setup import async_setup_component

DOMAIN = "gemini_decision"
URL = "https://generativelanguage.googleapis.com/v1beta"
ENTITY = "ai_task.google_ai_evaluation"

QUESTIONS = {
    "daytime": {"type": "noul", "instructions": "Is it daytime?"},
    "mood": {
        "type": "choice",
        "instructions": "Room mood",
        "criteria": {"calm": "quiet", "busy": "noisy"},
    },
    "light": {
        "type": "score",
        "instructions": "How bright?",
        "criteria": ["dark", "dim", "bright"],
    },
}
ANSWERS = {
    "daytime": {"type": "noul", "noul": 0.9, "confidence": 0.8},
    "mood": {
        "type": "choice",
        "choice": "calm",
        "confidence": 0.7,
        "probabilities": {"calm": 0.7, "busy": 0.3},
    },
    "light": {
        "type": "score",
        "score": 1.8,
        "confidence": 0.6,
        "legend": {},
        "probabilities": {"2": 0.8, "0": 0.0, "1": 0.2},
    },
}


@pytest.fixture(autouse=True)
async def auto_enable(hass: HomeAssistant, enable_custom_integrations: None) -> None:
    """Enable custom integrations and set up core."""
    assert await async_setup_component(hass, "homeassistant", {})


@pytest.fixture(autouse=True)
def no_retry_delay():
    """Do not sleep between retries."""
    with patch("custom_components.gemini_decision.api.RETRY_DELAYS", (0.0, 0.0)):
        yield


@pytest.fixture
async def entry(hass: HomeAssistant) -> MockConfigEntry:
    """Set up an entry."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Google AI Evaluation",
        data={"api_key": "key"},
        options={"model": "models/gemini-decision-1"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _evaluate(hass: HomeAssistant, questions=QUESTIONS, state="sunny"):
    return await hass.services.async_call(
        "ai_task",
        "evaluate",
        {
            "task_name": "t",
            "entity_id": ENTITY,
            "state": state,
            "questions": questions,
        },
        blocking=True,
        return_response=True,
    )


async def test_config_flow_shared_key(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """An empty key reuses the Google AI key without sending it to the frontend."""
    MockConfigEntry(
        domain="google_generative_ai_conversation", data={"api_key": "shared"}
    ).add_to_hass(hass)
    aioclient_mock.get(f"{URL}/models?pageSize=1", json={"models": []})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    fields = probatio.to_field_list(
        result["data_schema"], custom_serializer=cv.custom_serializer
    )
    assert "shared" not in repr(fields)
    assert fields[0]["required"] is False
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"api_key": "shared"}
    assert result["options"] == {"model": "models/gemini-decision-1"}
    assert aioclient_mock.mock_calls[0][3] == {"x-goog-api-key": "shared"}


async def test_config_flow_own_key(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A typed key wins, and a key is required without the Google AI integration."""
    aioclient_mock.get(f"{URL}/models?pageSize=1", json={"models": []})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_key": "  "}
    )
    assert result["errors"] == {"base": "api_key_required"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_key": "mine"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"api_key": "mine"}


@pytest.mark.parametrize(
    ("status", "error"), [(403, "invalid_auth"), (400, "cannot_connect")]
)
async def test_config_flow_errors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status, error
) -> None:
    """Show errors for bad keys and failures."""
    aioclient_mock.get(f"{URL}/models?pageSize=1", status=status, json={})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"api_key": "bad"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}


async def test_options_flow(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Change the model."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"model": "models/other"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {"model": "models/other"}


async def test_evaluate(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, entry
) -> None:
    """Evaluate all question types."""
    aioclient_mock.post(f"{URL}/decisions", json={"answers": ANSWERS})
    response = await _evaluate(hass)
    assert response == {
        "answers": {
            "daytime": {"type": "noul", "noul": 0.9},
            "mood": {
                "type": "choice",
                "choice": "calm",
                "probabilities": {"calm": 0.7, "busy": 0.3},
            },
            "light": {
                "type": "score",
                "score": 1.8,
                "probabilities": [0.0, 0.2, 0.8],
            },
        }
    }
    _, _, payload, headers = aioclient_mock.mock_calls[0]
    assert headers == {"x-goog-api-key": "key"}
    assert payload == {
        "model": "models/gemini-decision-1",
        "input": "sunny",
        "questions": QUESTIONS,
    }


async def test_evaluate_json_state(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, entry
) -> None:
    """Non-string state is sent as JSON."""
    aioclient_mock.post(
        f"{URL}/decisions", json={"answers": {"daytime": ANSWERS["daytime"]}}
    )
    await _evaluate(hass, {"daytime": QUESTIONS["daytime"]}, state={"lux": 300})
    assert aioclient_mock.mock_calls[0][2]["input"] == '{"lux":300}'


async def test_retry(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, entry
) -> None:
    """Transient errors are retried."""
    aioclient_mock.post(f"{URL}/decisions", status=503, json={})
    with pytest.raises(HomeAssistantError, match="HTTP 503"):
        await _evaluate(hass)
    assert aioclient_mock.call_count == 3


@pytest.mark.parametrize(
    ("body", "status", "match"),
    [
        ({"error": {"message": "bad model"}}, 400, "400: bad model"),
        ({"answers": {}, "prompt_feedback": {"block_reason": "safety"}}, 200, "safety"),
        ({"answers": {"daytime": ANSWERS["daytime"]}}, 200, "do not match"),
        (
            {"answers": {**ANSWERS, "mood": ANSWERS["daytime"]}},
            200,
            "unexpected answer type for question mood",
        ),
        (
            {"answers": {**ANSWERS, "mood": {**ANSWERS["mood"], "choice": "x"}}},
            200,
            "invalid choice for question mood",
        ),
        (
            {
                "answers": {
                    **ANSWERS,
                    "light": {**ANSWERS["light"], "probabilities": {"0": 1.0}},
                }
            },
            200,
            "invalid score levels for question light",
        ),
        (
            {"answers": {**ANSWERS, "daytime": {"type": "noul"}}},
            200,
            "malformed answer for question daytime",
        ),
    ],
)
async def test_errors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    entry,
    body,
    status,
    match,
) -> None:
    """Bad responses raise errors."""
    aioclient_mock.post(f"{URL}/decisions", status=status, json=body)
    with pytest.raises(HomeAssistantError, match=match):
        await _evaluate(hass)


def test_read_attachments(tmp_path: Path) -> None:
    """Attachments become inline blocks with normalized MIME types."""
    from custom_components.gemini_decision.ai_task import _read_attachments  # noqa: PLC0415

    from homeassistant.components import conversation  # noqa: PLC0415

    img = tmp_path / "a.jpg"
    img.write_bytes(b"hi")
    doc = tmp_path / "b.csv"
    doc.write_bytes(b"x")
    blocks = _read_attachments(
        [
            conversation.Attachment(
                media_content_id="a", mime_type="image/jpg", path=img
            ),
            conversation.Attachment(
                media_content_id="b", mime_type="text/csv; charset=utf-8", path=doc
            ),
        ]
    )
    assert blocks == [
        {"type": "image", "data": "aGk=", "mime_type": "image/jpeg"},
        {"type": "document", "data": "eA==", "mime_type": "text/csv"},
    ]
    with pytest.raises(HomeAssistantError):
        _read_attachments(
            [
                conversation.Attachment(
                    media_content_id="c", mime_type="image/png", path=tmp_path / "no"
                )
            ]
        )
