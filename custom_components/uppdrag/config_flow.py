"""Inställningar: vilka som är barn och föräldrar, tysta timmar och notisgräns."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TimeSelector,
)

from .const import (
    CONF_KIDS,
    CONF_MAX_PUSH,
    CONF_PARENTS,
    CONF_QUIET_END,
    CONF_QUIET_START,
    DEFAULT_MAX_PUSH,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    DOMAIN,
)


class UppdragConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            admins = [
                u.id
                for u in await self.hass.auth.async_get_users()
                if u.is_admin and u.is_active and not u.system_generated
            ]
            return self.async_create_entry(
                title="Uppdragscentralen", data={}, options={CONF_PARENTS: admins, CONF_KIDS: []}
            )
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: Any) -> OptionsFlow:
        return UppdragOptionsFlow()


class UppdragOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            user_input[CONF_MAX_PUSH] = int(user_input.get(CONF_MAX_PUSH, DEFAULT_MAX_PUSH))
            return self.async_create_entry(data=user_input)

        users = [u for u in await self.hass.auth.async_get_users() if u.is_active and not u.system_generated]
        options = [SelectOptionDict(value=u.id, label=u.name) for u in users]
        valid = {o["value"] for o in options}
        current = self.config_entry.options

        def only_valid(key: str) -> list[str]:
            return [uid for uid in current.get(key, []) if uid in valid]

        schema = vol.Schema(
            {
                vol.Required(CONF_KIDS, default=only_valid(CONF_KIDS)): SelectSelector(
                    SelectSelectorConfig(options=options, multiple=True, mode=SelectSelectorMode.DROPDOWN)
                ),
                vol.Required(CONF_PARENTS, default=only_valid(CONF_PARENTS)): SelectSelector(
                    SelectSelectorConfig(options=options, multiple=True, mode=SelectSelectorMode.DROPDOWN)
                ),
                vol.Required(
                    CONF_QUIET_START, default=current.get(CONF_QUIET_START, DEFAULT_QUIET_START)
                ): TimeSelector(),
                vol.Required(CONF_QUIET_END, default=current.get(CONF_QUIET_END, DEFAULT_QUIET_END)): TimeSelector(),
                vol.Required(CONF_MAX_PUSH, default=current.get(CONF_MAX_PUSH, DEFAULT_MAX_PUSH)): NumberSelector(
                    NumberSelectorConfig(min=0, max=30, step=1, mode=NumberSelectorMode.BOX)
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
