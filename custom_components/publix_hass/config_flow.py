"""Config flow for Publix Sale Watch."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_API_KEY, CONF_STORE_NUMBER, CONF_WATCH_LIST, DOMAIN


def parse_watch_list(raw: str) -> list[str]:
    """Comma/semicolon/newline separated; HA dialogs eat Shift+Enter."""
    return [item.strip() for item in re.split(r"[,;\n]+", raw) if item.strip()]


class PublixConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    def async_get_options_flow(entry):
        return PublixOptionsFlow(entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            watch_list = parse_watch_list(user_input[CONF_WATCH_LIST])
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


class PublixOptionsFlow(config_entries.OptionsFlow):
    """Edit the watch list after setup."""

    def __init__(self, entry) -> None:
        self._entry = entry

    async def async_step_init(self, user_input=None):
        errors: dict[str, str] = {}
        if user_input is not None:
            watch_list = parse_watch_list(user_input[CONF_WATCH_LIST])
            if not watch_list:
                errors[CONF_WATCH_LIST] = "empty_watch_list"
            else:
                return self.async_create_entry(
                    title="", data={CONF_WATCH_LIST: watch_list}
                )
        current = self._entry.options.get(
            CONF_WATCH_LIST, self._entry.data[CONF_WATCH_LIST]
        )
        schema = vol.Schema(
            {vol.Required(CONF_WATCH_LIST, default=", ".join(current)): str}
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
