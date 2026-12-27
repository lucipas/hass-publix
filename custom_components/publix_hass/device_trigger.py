"""Device triggers: one 'sale started' trigger per watched product.

In the automation editor, pick the Publix Sale Watch device and you
get a separate trigger for each watched item, e.g.
"chicken tender sub goes on sale" vs "ground beef goes on sale".
"""

from __future__ import annotations

import voluptuous as vol
from homeassistant.components.device_automation import DEVICE_TRIGGER_BASE_SCHEMA
from homeassistant.components.homeassistant.triggers import event as event_trigger
from homeassistant.const import CONF_DEVICE_ID, CONF_DOMAIN, CONF_PLATFORM, CONF_TYPE
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.trigger import TriggerActionType, TriggerInfo
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, EVENT_SALE_STARTED

CONF_PRODUCT = "product"

TRIGGER_SCHEMA = DEVICE_TRIGGER_BASE_SCHEMA.extend(
    {
        vol.Required(CONF_TYPE): "sale_started",
        vol.Required(CONF_PRODUCT): str,
    }
)


async def async_get_triggers(
    hass: HomeAssistant, device_id: str
) -> list[dict]:
    """One trigger per watched product on this device."""
    registry = er.async_get(hass)
    triggers = []
    for entity in er.async_entries_for_device(registry, device_id):
        if entity.domain != "binary_sensor" or entity.platform != DOMAIN:
            continue
        # unique_id is "<entry_id>_<slug>"; product name lives in the
        # entity's original name: "<keyword> on sale"
        name = entity.original_name or entity.entity_id
        product = name.removesuffix(" on sale")
        triggers.append(
            {
                CONF_PLATFORM: "device",
                CONF_DEVICE_ID: device_id,
                CONF_DOMAIN: DOMAIN,
                CONF_TYPE: "sale_started",
                CONF_PRODUCT: product,
                "metadata": {"secondary": False},
            }
        )
    return triggers


async def async_attach_trigger(
    hass: HomeAssistant,
    config: ConfigType,
    action: TriggerActionType,
    trigger_info: TriggerInfo,
) -> CALLBACK_TYPE:
    """Attach to the sale event, filtered to this product."""
    event_config = event_trigger.TRIGGER_SCHEMA(
        {
            event_trigger.CONF_PLATFORM: "event",
            event_trigger.CONF_EVENT_TYPE: EVENT_SALE_STARTED,
            event_trigger.CONF_EVENT_DATA: {CONF_PRODUCT: config[CONF_PRODUCT]},
        }
    )
    return await event_trigger.async_attach_trigger(
        hass, event_config, action, trigger_info, platform_type="device"
    )
