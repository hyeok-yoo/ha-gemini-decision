"""Gemini Decision: AI task evaluation with Gemini Decision models."""

# Import the class, not the module: our own ai_task platform module would
# shadow the name `ai_task` on this package once it is loaded.
from homeassistant.components.ai_task import AITaskEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import LOGGER

PLATFORMS = [Platform.AI_TASK]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Gemini Decision from a config entry."""
    if not hasattr(AITaskEntityFeature, "EVALUATE"):
        LOGGER.error("Gemini Decision needs Home Assistant 2026.11 or newer")
        return False
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
