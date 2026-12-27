"""One binary sensor per watched product: on sale or not."""

from __future__ import annotations

import re

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PublixCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: PublixCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            PublixWatchSensor(coordinator, entry, result.keyword)
            for result in coordinator.data
        ]
    )


class PublixWatchSensor(CoordinatorEntity[PublixCoordinator], BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_icon = "mdi:tag-outline"

    def __init__(
        self, coordinator: PublixCoordinator, entry: ConfigEntry, keyword: str
    ) -> None:
        super().__init__(coordinator)
        self._keyword = keyword
        slug = re.sub(r"[^a-z0-9]+", "_", keyword.lower()).strip("_")
        self._attr_name = f"{keyword} on sale"
        self._attr_unique_id = f"{entry.entry_id}_{slug}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Publix Sale Watch",
            manufacturer="Publix",
            entry_type="service",
        )

    @property
    def _result(self):
        for result in self.coordinator.data:
            if result.keyword == self._keyword:
                return result
        return None

    @property
    def is_on(self) -> bool:
        result = self._result
        return bool(result and result.on_sale)

    @property
    def extra_state_attributes(self) -> dict:
        result = self._result
        if not result:
            return {"deals": []}
        return {
            "deals": [
                {
                    "title": d.title,
                    "savings_text": d.savings_text,
                    "price": d.price,
                    "deal_type": d.deal_type,
                    "valid_to": d.valid_to,
                    "url": d.url,
                }
                for d in result.deals
            ]
        }
