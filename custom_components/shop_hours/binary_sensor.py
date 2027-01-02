"""Is the shop open? With what the cards show of it."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_DISTANCE, CONF_KIND, CONF_PHONE, CONF_POSITION
from .coordinator import ShopHoursConfigEntry
from .entity import ShopEntity
from .hours import Day, Span
from .osm import OTHER


async def async_setup_entry(
    hass: HomeAssistant, entry: ShopHoursConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the shops."""
    for key in entry.runtime_data.shops:
        async_add_entities([ShopOpen(entry.runtime_data, key, "open")], config_subentry_id=key)


def _clock(minutes: int) -> str:
    return f"{minutes // 60:02}:{minutes % 60:02}"


def _shown(day: Day) -> dict[str, Any]:
    """A day for the cards; past midnight, the hours go on: 26:00."""
    spans: tuple[Span, ...] = day.spans
    return {
        "date": day.date.isoformat(),
        "hours": [[_clock(start), _clock(end)] for start, end in spans],
        "holiday": day.holiday,
        "exceptional": day.exceptional,
        "unsure": day.unsure,
    }


class ShopOpen(ShopEntity, BinarySensorEntity):
    """On while the shop is open.

    No device class: `opening` is for the doors and windows of the home, and security panels would watch the shop.
    """

    _attr_name = None
    # For the cards: the history has no use for them.
    _unrecorded_attributes = frozenset({MATCH_ALL})

    @property
    def is_on(self) -> bool:
        """Open?"""
        return self.shop.open

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The kind of shop, where it is, its phone number, the next change and the week to come."""
        data = self.shop.subentry.data
        return {
            "kind": data.get(CONF_KIND, OTHER),
            "distance": data.get(CONF_DISTANCE),
            "position": data.get(CONF_POSITION),
            "phone": data.get(CONF_PHONE) or None,
            "notice": int(self.shop_hours.notice.total_seconds() // 60),
            "next_change": self.shop.change.isoformat() if self.shop.change else None,
            "week": [_shown(day) for day in self.shop.week],
        }
