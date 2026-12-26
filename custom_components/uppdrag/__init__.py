"""Uppdragscentralen – barnens uppdrag och veckopeng i Home Assistant."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType

from . import services, websocket
from .const import CARD_URL, PANEL_URL, STATIC_URL, STATS_CARD_URL, VERSION
from .manager import UppdragManager

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR]

type UppdragConfigEntry = ConfigEntry[UppdragManager]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    services.async_register(hass)
    websocket.async_register(hass)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), cache_headers=False)]
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: UppdragConfigEntry) -> bool:
    manager = UppdragManager(hass, entry)
    await manager.async_load()
    entry.runtime_data = manager

    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name="uppdrag-panel",
        sidebar_title="Uppdrag",
        sidebar_icon="mdi:rocket-launch",
        module_url=f"{STATIC_URL}/uppdrag-panel.js?v={VERSION}",
        embed_iframe=False,
        require_admin=False,
    )
    # Dashboardkortet (custom:uppdrag-card) laddas automatiskt, ingen resurs behöver läggas till.
    frontend.add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
    frontend.add_extra_js_url(hass, f"{STATS_CARD_URL}?v={VERSION}")
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: UppdragConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        frontend.async_remove_panel(hass, PANEL_URL)
        frontend.remove_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
        frontend.remove_extra_js_url(hass, f"{STATS_CARD_URL}?v={VERSION}")
        await entry.runtime_data.async_unload()
    return unloaded


async def _async_reload(hass: HomeAssistant, entry: UppdragConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
