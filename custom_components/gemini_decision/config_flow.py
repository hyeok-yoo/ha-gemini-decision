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


class GeminiDecisionConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Gemini Decision."""

    VERSION = 1

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the API key."""
        errors: dict[str, str] = {}
        if user_input is not None:
            api_key = (user_input.get(CONF_API_KEY) or "").strip()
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

        schema = pb.Schema(
            {
                pb.Required(CONF_API_KEY): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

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
