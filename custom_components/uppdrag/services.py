"""Tjänster (service actions) som automationer, skript och dashboards använder."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN
from .helpers import get_manager
from .manager import UppdragManager

QUEST_ID = vol.Required("quest_id")

CREATE_SCHEMA = vol.Schema(
    {
        vol.Required("title"): cv.string,
        vol.Required("points"): vol.All(vol.Coerce(int), vol.Range(min=1, max=1000)),
        vol.Optional("description", default=""): cv.string,
        vol.Optional("icon", default="star"): cv.string,
        vol.Optional("kids"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("expires_in"): cv.time_period,
        vol.Optional("verify_entity_id"): cv.entity_id,
        vol.Optional("verify_state", default="on"): cv.string,
        vol.Optional("unique_key"): cv.string,
        vol.Optional("source"): cv.string,
    }
)
CLAIM_SCHEMA = vol.Schema({QUEST_ID: cv.string, vol.Optional("kid"): cv.string})
APPROVE_SCHEMA = vol.Schema({QUEST_ID: cv.string})
REJECT_SCHEMA = vol.Schema({QUEST_ID: cv.string, vol.Optional("reason", default=""): cv.string})
CANCEL_SCHEMA = vol.Schema(
    {
        vol.Optional("quest_id"): cv.string,
        vol.Optional("unique_key"): cv.string,
        vol.Optional("reason", default=""): cv.string,
    }
)
PAYOUT_SCHEMA = vol.Schema(
    {vol.Required("kid"): cv.string, vol.Optional("amount"): vol.All(vol.Coerce(int), vol.Range(min=1))}
)
ADJUST_SCHEMA = vol.Schema(
    {
        vol.Required("kid"): cv.string,
        vol.Required("points"): vol.All(vol.Coerce(int), vol.NotIn([0])),
        vol.Optional("reason", default=""): cv.string,
    }
)
GOAL_SCHEMA = vol.Schema(
    {
        vol.Required("owner"): cv.string,
        vol.Required("title"): cv.string,
        vol.Required("target"): vol.All(vol.Coerce(int), vol.Range(min=1)),
    }
)


async def _require_parent(manager: UppdragManager, call: ServiceCall) -> str:
    user_id = call.context.user_id
    if not await manager.is_parent(user_id):
        raise ServiceValidationError("Bara föräldrar kan göra det här")
    return user_id or "automation"


async def _actor_kid(manager: UppdragManager, call: ServiceCall) -> str:
    """Spelaren är den som anropar. Skript och föräldrar får ange `kid` (t.ex. en fysisk knapp)."""
    user_id = call.context.user_id
    wanted = call.data.get("kid")
    if user_id and manager.is_player(user_id) and not (wanted and await manager.is_parent(user_id)):
        return user_id
    if user_id is None or await manager.is_parent(user_id):
        return manager.resolve_kid(wanted)
    raise ServiceValidationError("Du är inte med i Uppdragscentralen")


def async_register(hass: HomeAssistant) -> None:
    async def create_quest(call: ServiceCall) -> ServiceResponse:
        manager = get_manager(hass)
        await _require_parent(manager, call)
        data: dict[str, Any] = call.data
        verify = None
        if data.get("verify_entity_id"):
            verify = {"entity_id": data["verify_entity_id"], "state": data["verify_state"]}
        quest, created = await manager.async_create(
            data["title"],
            data["points"],
            description=data["description"],
            icon=data["icon"],
            kids=data.get("kids"),
            expires_in=data.get("expires_in"),
            verify=verify,
            unique_key=data.get("unique_key"),
            source=data.get("source"),
        )
        return {"quest_id": quest["id"], "created": created}

    async def claim_quest(call: ServiceCall) -> None:
        manager = get_manager(hass)
        await manager.async_claim(call.data["quest_id"], await _actor_kid(manager, call))

    async def complete_quest(call: ServiceCall) -> None:
        manager = get_manager(hass)
        await manager.async_complete(call.data["quest_id"], await _actor_kid(manager, call))

    async def release_quest(call: ServiceCall) -> None:
        manager = get_manager(hass)
        await manager.async_release(call.data["quest_id"], await _actor_kid(manager, call))

    async def approve_quest(call: ServiceCall) -> None:
        manager = get_manager(hass)
        await manager.async_approve(call.data["quest_id"], await _require_parent(manager, call))

    async def reject_quest(call: ServiceCall) -> None:
        manager = get_manager(hass)
        await _require_parent(manager, call)
        await manager.async_reject(call.data["quest_id"], call.data["reason"])

    async def cancel_quest(call: ServiceCall) -> None:
        manager = get_manager(hass)
        await _require_parent(manager, call)
        quest_id, key = call.data.get("quest_id"), call.data.get("unique_key")
        if not quest_id and not key:
            raise ServiceValidationError("Ange quest_id eller unique_key")
        await manager.async_cancel(quest_id, key, call.data["reason"])

    async def payout(call: ServiceCall) -> None:
        manager = get_manager(hass)
        await _require_parent(manager, call)
        await manager.async_payout(manager.resolve_kid(call.data["kid"]), call.data.get("amount"))

    async def adjust_points(call: ServiceCall) -> None:
        manager = get_manager(hass)
        await _require_parent(manager, call)
        await manager.async_adjust(manager.resolve_kid(call.data["kid"]), call.data["points"], call.data["reason"])

    async def set_goal(call: ServiceCall) -> None:
        manager = get_manager(hass)
        await _require_parent(manager, call)
        await manager.async_set_goal(call.data["owner"], call.data["title"], call.data["target"])

    reg = hass.services.async_register
    reg(DOMAIN, "create_quest", create_quest, CREATE_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    reg(DOMAIN, "claim_quest", claim_quest, CLAIM_SCHEMA)
    reg(DOMAIN, "complete_quest", complete_quest, CLAIM_SCHEMA)
    reg(DOMAIN, "release_quest", release_quest, CLAIM_SCHEMA)
    reg(DOMAIN, "approve_quest", approve_quest, APPROVE_SCHEMA)
    reg(DOMAIN, "reject_quest", reject_quest, REJECT_SCHEMA)
    reg(DOMAIN, "cancel_quest", cancel_quest, CANCEL_SCHEMA)
    reg(DOMAIN, "payout", payout, PAYOUT_SCHEMA)
    reg(DOMAIN, "adjust_points", adjust_points, ADJUST_SCHEMA)
    reg(DOMAIN, "set_goal", set_goal, GOAL_SCHEMA)
