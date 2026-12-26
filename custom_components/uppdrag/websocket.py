"""WebSocket-API som panelen använder."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError

from .helpers import get_manager


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_state)
    websocket_api.async_register_command(hass, ws_subscribe)
    websocket_api.async_register_command(hass, ws_stats)


@websocket_api.websocket_command({vol.Required("type"): "uppdrag/state"})
@websocket_api.async_response
async def ws_state(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    try:
        manager = get_manager(hass)
    except ServiceValidationError as err:
        connection.send_error(msg["id"], "not_ready", str(err))
        return
    connection.send_result(msg["id"], manager.state_for(connection.user))


@websocket_api.websocket_command({vol.Required("type"): "uppdrag/subscribe"})
@websocket_api.async_response
async def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    try:
        manager = get_manager(hass)
    except ServiceValidationError as err:
        connection.send_error(msg["id"], "not_ready", str(err))
        return

    @callback
    def forward(event: dict[str, Any]) -> None:
        connection.send_message(websocket_api.event_message(msg["id"], event))

    connection.subscriptions[msg["id"]] = manager.add_listener(forward)
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "uppdrag/stats", vol.Optional("kid"): str})
@websocket_api.async_response
async def ws_stats(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    try:
        manager = get_manager(hass)
        result = manager.stats_for(connection.user, msg.get("kid"))
    except ServiceValidationError as err:
        connection.send_error(msg["id"], "not_allowed", str(err))
        return
    connection.send_result(msg["id"], result)
