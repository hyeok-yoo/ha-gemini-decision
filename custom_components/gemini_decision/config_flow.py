"""Config flow for Gemini Decision."""

from typing import Any, override

import probatio as pb

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_API_KEY
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import DecisionError, InvalidAuth, async_validate_key
from .const import CONF_MODEL, DEFAULT_MODEL, DEFAULT_TITLE, DOMAIN, LOGGER

# Reuse the key of the built-in Google Generative AI integration when present
GOOGLE_AI_DOMAIN = "google_generative_ai_conversation"


class GeminiDecisionConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Gemini Decision."""

    VERSION = 1

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the API key.

        An empty key reuses the Google Generative AI integration's key. It is
        looked up here, never sent to the frontend as a default value.
        """
        errors: dict[str, str] = {}
        shared_key = self._google_ai_key()
        if user_input is not None:
            api_key = (user_input.get(CONF_API_KEY) or "").strip() or shared_key
            if not api_key:
                errors["base"] = "api_key_required"
            else:
                self._async_abort_entries_match({CONF_API_KEY: api_key})
                try:
                    await async_validate_key(
                        async_get_clientsession(self.hass), api_key
                    )
                except InvalidAuth:
                    errors["base"] = "invalid_auth"
                except DecisionError as err:
                    LOGGER.debug("Cannot connect: %s", err)
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(
                        title=DEFAULT_TITLE,
                        data={CONF_API_KEY: api_key},
                        options={CONF_MODEL: DEFAULT_MODEL},
                    )

        key_field = pb.Optional if shared_key else pb.Required
        schema = pb.Schema(
            {
                key_field(CONF_API_KEY): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    def _google_ai_key(self) -> str:
        """Return the Google Generative AI integration's API key, if any."""
        for entry in self.hass.config_entries.async_entries(GOOGLE_AI_DOMAIN):
            if key := entry.data.get(CONF_API_KEY):
                return str(key)
        return ""

    @staticmethod
    @override
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return GeminiDecisionOptionsFlow()


class GeminiDecisionOptionsFlow(OptionsFlow):
    """Change the model."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_MODEL, DEFAULT_MODEL)
        return self.async_show_form(
            step_id="init",
            data_schema=pb.Schema({pb.Required(CONF_MODEL, default=current): str}),
        )
