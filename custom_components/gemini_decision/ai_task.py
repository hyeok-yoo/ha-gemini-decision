"""AI task evaluation entity backed by Gemini Decision models."""

import base64
from typing import Any, override

from homeassistant.components import ai_task, conversation
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.json import json_dumps

from .api import DecisionError, async_create_decision
from .const import CONF_MODEL, DEFAULT_MODEL


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the evaluation entity."""
    async_add_entities([GeminiDecisionEntity(entry)])


def _read_attachments(
    attachments: list[conversation.Attachment],
) -> list[dict[str, Any]]:
    """Read attachments as inline content blocks."""
    content: list[dict[str, Any]] = []
    for attachment in attachments:
        mime_type = attachment.mime_type.partition(";")[0].strip().lower()
        if mime_type == "image/jpg":
            mime_type = "image/jpeg"
        try:
            data = base64.b64encode(attachment.path.read_bytes()).decode("ascii")
        except OSError as err:
            raise HomeAssistantError("Unable to read evaluation attachment") from err
        content_type = mime_type.partition("/")[0]
        if content_type not in ("image", "audio", "video"):
            content_type = "document"
        content.append({"type": content_type, "data": data, "mime_type": mime_type})
    return content


def _parse_answer(
    question_id: str, question: dict[str, Any], answer: Any
) -> ai_task.EvaluationAnswer:
    """Convert one API answer to an AI task answer, validating it."""
    if not isinstance(answer, dict) or answer.get("type") != question["type"]:
        raise HomeAssistantError(
            f"Gemini returned an unexpected answer type for question {question_id}"
        )
    try:
        if question["type"] == "noul":
            return ai_task.NoulAnswer(noul=float(answer["noul"]))
        if question["type"] == "choice":
            probabilities = {k: float(v) for k, v in answer["probabilities"].items()}
            if (
                answer["choice"] not in question["criteria"]
                or probabilities.keys() != question["criteria"].keys()
            ):
                raise HomeAssistantError(
                    f"Gemini returned an invalid choice for question {question_id}"
                )
            return ai_task.ChoiceAnswer(
                choice=answer["choice"], probabilities=probabilities
            )
        levels = [str(level) for level in range(len(question["criteria"]))]
        if answer["probabilities"].keys() != set(levels):
            raise HomeAssistantError(
                f"Gemini returned invalid score levels for question {question_id}"
            )
        return ai_task.ScoreAnswer(
            score=float(answer["score"]),
            probabilities=[float(answer["probabilities"][lv]) for lv in levels],
        )
    except (KeyError, TypeError, ValueError, AttributeError) as err:
        raise HomeAssistantError(
            f"Gemini returned a malformed answer for question {question_id}"
        ) from err


class GeminiDecisionEntity(ai_task.AITaskEntity):
    """Evaluate questions with the Gemini Decisions API."""

    _attr_has_entity_name = False
    _attr_supported_features = (
        ai_task.AITaskEntityFeature.EVALUATE
        | ai_task.AITaskEntityFeature.SUPPORT_ATTACHMENTS
    )

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the entity."""
        self._entry = entry
        self._attr_name = entry.title
        self._attr_unique_id = entry.entry_id

    @override
    async def _async_evaluate(
        self, task: ai_task.EvaluationTask
    ) -> ai_task.EvaluationTaskResult:
        """Evaluate questions."""
        questions = {
            question_id: dict(question)
            for question_id, question in task.questions.items()
        }

        state = task.state
        state_text = state if isinstance(state, str) else json_dumps(state)
        decision_input: str | list[dict[str, Any]] = state_text
        if task.attachments:
            content: list[dict[str, Any]] = []
            if state is not None:
                content.append({"type": "text", "text": state_text})
            content.extend(
                await self.hass.async_add_executor_job(
                    _read_attachments, task.attachments
                )
            )
            decision_input = content

        try:
            response = await async_create_decision(
                async_get_clientsession(self.hass),
                self._entry.data[CONF_API_KEY],
                self._entry.options.get(CONF_MODEL, DEFAULT_MODEL),
                decision_input,
                questions,
            )
        except DecisionError as err:
            raise HomeAssistantError(f"Error evaluating with Gemini: {err}") from err

        feedback = response.get("promptFeedback") or response.get("prompt_feedback")
        if isinstance(feedback, dict) and (
            reason := feedback.get("blockReason") or feedback.get("block_reason")
        ):
            raise HomeAssistantError(f"Gemini blocked the evaluation input: {reason}")

        raw_answers = response.get("answers") or {}
        if not isinstance(raw_answers, dict) or (
            raw_answers.keys() != task.questions.keys()
        ):
            raise HomeAssistantError(
                "Gemini returned answers that do not match the questions"
            )

        return ai_task.EvaluationTaskResult(
            answers={
                question_id: _parse_answer(
                    question_id, dict(question), raw_answers[question_id]
                )
                for question_id, question in task.questions.items()
            }
        )
