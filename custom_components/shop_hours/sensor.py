"""When the shop opens or closes next."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ShopHoursConfigEntry
from .entity import ShopEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ShopHoursConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the next changes."""
    for key in entry.runtime_data.shops:
        async_add_entities([ShopNextChange(entry.runtime_data, key, "next_change")], config_subentry_id=key)


class ShopNextChange(ShopEntity, SensorEntity):
    """The next opening while it is closed, the next closing while it is open."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self) -> datetime | None:
        """When; unknown for a shop that never closes, or that does not open again in sight."""
        return self.shop.change
