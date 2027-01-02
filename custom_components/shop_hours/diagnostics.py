"""Diagnostics: what is known, without the place nor the shops."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .const import (
    CONF_EXCEPTIONS,
    CONF_FOLLOW,
    CONF_HOLIDAYS_CLOSED,
    CONF_HOURS,
    CONF_KIND,
    CONF_OSM,
    CONF_SERVER,
    DEFAULT_SERVER,
    VERSION,
)
from .coordinator import ShopHoursConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ShopHoursConfigEntry) -> dict[str, Any]:
    """The settings and the hours. No place, name, phone, distance, position or server: they tell the home, or a key."""
    hours = entry.runtime_data
    return {
        "version": VERSION,
        "notice": int(hours.notice.total_seconds() // 60),
        "country": hours.country,
        "own_server": (entry.options.get(CONF_SERVER) or DEFAULT_SERVER) != DEFAULT_SERVER,
        "read_at": hours.read_at.isoformat() if hours.read_at else None,
        "last_error": hours.last_error,
        "shops": [
            {
                "kind": shop.subentry.data.get(CONF_KIND),
                "hours": shop.subentry.data[CONF_HOURS],
                "exceptions": len(shop.subentry.data.get(CONF_EXCEPTIONS, ())),
                "closed_on_holidays": shop.subentry.data.get(CONF_HOLIDAYS_CLOSED, False),
                "from_osm": bool(shop.subentry.data.get(CONF_OSM)),
                "followed": bool(shop.subentry.data.get(CONF_FOLLOW)),
                "open": shop.open,
                "next_change": shop.change.isoformat() if shop.change else None,
            }
            for shop in hours.shops.values()
        ],
    }
