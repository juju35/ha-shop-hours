"""What the entities of a shop share."""

from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import CONF_OSM, DOMAIN
from .coordinator import Shop, ShopHours

ATTRIBUTION = "Data from OpenStreetMap contributors"


class ShopEntity(Entity):
    """An entity of a shop."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hours: ShopHours, key: str, name: str) -> None:
        self.shop_hours = hours
        self.shop: Shop = hours.shops[key]
        self._key = key
        self._attr_translation_key = name
        self._attr_unique_id = f"{key}_{name}"
        osm = self.shop.subentry.data.get(CONF_OSM)
        if osm:
            self._attr_attribution = ATTRIBUTION
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, key)},
            name=self.shop.subentry.title,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=f"https://www.openstreetmap.org/{osm}" if osm else None,
        )

    async def async_added_to_hass(self) -> None:
        """Follow the shop."""
        self.async_on_remove(self.shop_hours.async_listen(self._key, self.async_shop_updated))

    @callback
    def async_shop_updated(self) -> None:
        """A minute has gone by."""
        self.async_write_ha_state()
