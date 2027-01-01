"""What automations wait for: a shop opens or closes, or is about to."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import ShopHours, ShopHoursConfigEntry
from .entity import ShopEntity

OPENED, CLOSED, OPENING_SOON, CLOSING_SOON = "opened", "closed", "opening_soon", "closing_soon"
ATTR_AT = "at"


async def async_setup_entry(
    hass: HomeAssistant, entry: ShopHoursConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the events."""
    for key in entry.runtime_data.shops:
        async_add_entities([ShopEvent(entry.runtime_data, key, "opening")], config_subentry_id=key)


class ShopEvent(ShopEntity, EventEntity):
    """The last thing that happened, kept over a restart."""

    _attr_event_types = [OPENED, CLOSED, OPENING_SOON, CLOSING_SOON]  # noqa: RUF012

    def __init__(self, hours: ShopHours, key: str, name: str) -> None:
        super().__init__(hours, key, name)
        self._was_open = self.shop.open

    async def async_added_to_hass(self) -> None:
        """Said before the restart, "soon" is not said again after it."""
        await super().async_added_to_hass()
        self._tell_soon()

    @callback
    def async_shop_updated(self) -> None:
        """Tell what has changed in the minute."""
        if self.shop.open != self._was_open:
            self._was_open = self.shop.open
            self._tell(OPENED if self.shop.open else CLOSED, dt_util.utcnow().isoformat())
        self._tell_soon()

    @callback
    def _tell_soon(self) -> None:
        if self.shop.change is None or not self.shop_hours.soon(self.shop, dt_util.utcnow()):
            return
        kind = CLOSING_SOON if self.shop.open else OPENING_SOON
        at = dt_util.as_utc(self.shop.change).isoformat()
        said = self.state_attributes
        if (said.get("event_type"), said.get(ATTR_AT)) != (kind, at):
            self._tell(kind, at)

    def _tell(self, kind: str, at: str) -> None:
        self._trigger_event(kind, {ATTR_AT: at})
        self.async_write_ha_state()
