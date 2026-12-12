"""Gemensamma hjälpfunktioner."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from .const import DOMAIN
from .manager import UppdragManager


def get_manager(hass: HomeAssistant) -> UppdragManager:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    raise ServiceValidationError("Uppdragscentralen är inte konfigurerad eller har inte startat än")
