"""Config flow for Publix Sale Watch."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_API_KEY, CONF_STORE_NUMBER, CONF_WATCH_LIST, DOMAIN


class PublixConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            watch_list = [
                line.strip()
                for line in user_input[CONF_WATCH_LIST].splitlines()
                if line.strip()
            ]
            if not watch_list:
                errors[CONF_WATCH_LIST] = "empty_watch_list"
            else:
                await self.async_set_unique_id(user_input[CONF_STORE_NUMBER])
                self._abort_if_unique_id_configured()
                data = {
                    CONF_STORE_NUMBER: user_input[CONF_STORE_NUMBER],
                    CONF_WATCH_LIST: watch_list,
                    CONF_API_KEY: user_input.get(CONF_API_KEY) or None,
                }
                return self.async_create_entry(
                    title=f"Publix #{data[CONF_STORE_NUMBER]}", data=data
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_STORE_NUMBER): str,
                vol.Required(CONF_WATCH_LIST): str,
                vol.Optional(CONF_API_KEY): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
