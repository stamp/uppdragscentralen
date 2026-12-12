"""Sensorer: poängsaldo per barn och räknare för uppdrag."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .engine import CLAIMED, OPEN, WAITING
from .manager import UppdragManager


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    manager: UppdragManager = entry.runtime_data
    entities: list[SensorEntity] = [KidPointsSensor(manager, entry, kid_id) for kid_id in manager.kids]
    entities += [
        QuestCountSensor(manager, entry, "open", "Öppna uppdrag", (OPEN,)),
        QuestCountSensor(manager, entry, "claimed", "Pågående uppdrag", (CLAIMED,)),
        QuestCountSensor(manager, entry, "waiting", "Väntar på godkännande", (WAITING,)),
    ]
    async_add_entities(entities)


class _Base(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, manager: UppdragManager, entry: ConfigEntry) -> None:
        self._manager = manager
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Uppdragscentralen", manufacturer="Stamps Teknik"
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._manager.add_listener(self._on_change))

    @callback
    def _on_change(self, _event: dict[str, Any]) -> None:
        self.async_write_ha_state()


class KidPointsSensor(_Base):
    _attr_icon = "mdi:star-circle"
    _attr_native_unit_of_measurement = "poäng"
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(self, manager: UppdragManager, entry: ConfigEntry, kid_id: str) -> None:
        super().__init__(manager, entry)
        self._kid_id = kid_id
        self._attr_unique_id = f"{entry.entry_id}_{kid_id}_points"
        self._attr_name = f"{manager.kids[kid_id]['name']} saldo"

    @property
    def native_value(self) -> int:
        return self._manager.engine.balance(self._kid_id)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        summary = self._manager.kid_summary(self._kid_id)
        goal = summary["goal"] or {}
        return {
            "kid_id": self._kid_id,
            "xp": summary["xp"],
            "level": summary["level"],
            "rank": summary["rank"],
            "streak_days": summary["streak"],
            "waiting_for_approval": summary["waiting"],
            "goal_title": goal.get("title"),
            "goal_target": goal.get("target"),
        }


class QuestCountSensor(_Base):
    _attr_icon = "mdi:rocket-launch"
    _attr_native_unit_of_measurement = "st"

    def __init__(
        self, manager: UppdragManager, entry: ConfigEntry, key: str, name: str, states: tuple[str, ...]
    ) -> None:
        super().__init__(manager, entry)
        self._states = states
        self._attr_unique_id = f"{entry.entry_id}_count_{key}"
        self._attr_name = name

    @property
    def native_value(self) -> int:
        return sum(self._manager.count_state(state) for state in self._states)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"quests": self._manager.brief_quests(self._states)}
