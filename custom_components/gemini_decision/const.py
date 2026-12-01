"""Constants for Gemini Decision."""

import logging

DOMAIN = "gemini_decision"
LOGGER = logging.getLogger(__package__)

DEFAULT_TITLE = "Google AI Evaluation"
CONF_MODEL = "model"
DEFAULT_MODEL = "models/gemini-decision-1"

API_BASE = "https://generativelanguage.googleapis.com/v1beta"
REQUEST_TIMEOUT = 60
# Same statuses the official SDK retries
RETRY_STATUSES = {408, 409, 429, 500, 502, 503, 504}
RETRY_DELAYS = (1.0, 3.0)
