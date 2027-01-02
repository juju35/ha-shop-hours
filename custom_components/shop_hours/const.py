"""Constants for the Shop Hours integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "shop_hours"
VERSION: Final = "1.3.0"

SUBENTRY_SHOP: Final = "shop"

# Of a place: how long before a change it is "soon" (minutes), whose public holidays, which server is asked.
CONF_NOTICE: Final = "notice"
DEFAULT_NOTICE: Final = 30
MAX_NOTICE: Final = 120
CONF_PROVINCE: Final = "province"
CONF_SERVER: Final = "server"
# An instance open to applications; the main one (overpass-api.de) asks them to go elsewhere.
DEFAULT_SERVER: Final = "https://overpass.private.coffee/api/interpreter"

# Of a shop.
CONF_KIND: Final = "kind"
CONF_HOURS: Final = "hours"
CONF_PHONE: Final = "phone"
CONF_EXCEPTIONS: Final = "exceptions"
CONF_HOLIDAYS_CLOSED: Final = "closed_on_holidays"
CONF_OSM: Final = "osm"
CONF_FOLLOW: Final = "follow"
CONF_DISTANCE: Final = "distance"
# Where it is: latitude and longitude. Not under these names: Home Assistant would put the shop on its map.
CONF_POSITION: Final = "position"
# Of a search.
CONF_RADIUS: Final = "radius"
DEFAULT_RADIUS: Final = 3
MAX_RADIUS: Final = 20
CONF_SHOP: Final = "shop"

# The hours of a shop seldom change, and the server is shared by everyone: read once a week, all the shops at once.
READ_EVERY: Final = timedelta(days=7)
READ_AGAIN: Final = timedelta(hours=6)

FRONTEND_URL: Final = "/shop_hours_static"
CARD_FILENAME: Final = "shop-hours-card.js"
