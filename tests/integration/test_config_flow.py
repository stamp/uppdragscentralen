"""Konfigurationsflöde och alternativ mot riktig Home Assistant."""

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.auth.const import GROUP_ID_USER
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.uppdrag.const import DOMAIN


@pytest.fixture(autouse=True)
def no_frontend(hass: HomeAssistant):
    hass.config.components.update({"frontend", "panel_custom"})
    hass.data[DATA_EXTRA_MODULE_URL] = set()
    with (
        patch("homeassistant.components.panel_custom.async_register_panel", AsyncMock()),
        patch("homeassistant.components.frontend.async_remove_panel"),
    ):
        yield


async def test_user_flow_creates_single_entry(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    if result["type"] == FlowResultType.FORM:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == FlowResultType.CREATE_ENTRY

    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert again["type"] == FlowResultType.ABORT


async def test_options_flow_saves_kids_and_parents(hass: HomeAssistant, hass_admin_user):
    kid = await hass.auth.async_create_user("Elin", group_ids=[GROUP_ID_USER])
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    if result["type"] == FlowResultType.FORM:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    entry = result["result"]
    await hass.async_block_till_done()

    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["type"] == FlowResultType.FORM
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"kids": [kid.id], "parents": [hass_admin_user.id]}
    )
    assert done["type"] == FlowResultType.CREATE_ENTRY
    assert entry.options["kids"] == [kid.id]
    assert entry.options["parents"] == [hass_admin_user.id]
