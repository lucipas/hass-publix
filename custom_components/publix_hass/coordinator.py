"""Coordinator: poll savings, diff, fire sale events."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PublixApiError, PublixSearchClient, ScavioClient
from .const import (
    CONF_API_KEY,
    CONF_STORE_NUMBER,
    CONF_WATCH_LIST,
    DOMAIN,
    EVENT_SALE_STARTED,
    SCAN_INTERVAL_HOURS,
)
from .models import WatchResult, match_watch_list, new_sales

_LOGGER = logging.getLogger(__name__)


class PublixCoordinator(DataUpdateCoordinator[list[WatchResult]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(hours=SCAN_INTERVAL_HOURS),
        )
        session = async_get_clientsession(hass)
        store = entry.data[CONF_STORE_NUMBER]
        api_key = entry.data.get(CONF_API_KEY)
        self._client = (
            ScavioClient(session, store, api_key)
            if api_key
            else PublixSearchClient(session, store)
        )
        self._watch_list: list[str] = entry.options.get(
            CONF_WATCH_LIST, entry.data[CONF_WATCH_LIST]
        )
        self._previous: list[WatchResult] = []

    async def _async_update_data(self) -> list[WatchResult]:
        try:
            deals = await self._client.async_fetch_deals(self._watch_list)
        except PublixApiError as err:
            raise UpdateFailed(str(err)) from err
        results = match_watch_list(deals, self._watch_list)
        for fresh in new_sales(self._previous, results):
            self.hass.bus.async_fire(
                EVENT_SALE_STARTED,
                {
                    "product": fresh.keyword,
                    "deals": [
                        {
                            "title": d.title,
                            "savings_text": d.savings_text,
                            "price": d.price,
                            "deal_type": d.deal_type,
                            "valid_to": d.valid_to,
                            "url": d.url,
                        }
                        for d in fresh.deals
                    ],
                },
            )
        self._previous = results
        return results
