"""The shops of OpenStreetMap, asked to an Overpass server: those around a place, and the hours of those followed."""

from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt
from typing import Any, NamedTuple
from unicodedata import combining, normalize

import aiohttp

from .const import VERSION

# The servers ask who is asking, and refuse the name of a library.
# A connection kept open may have been closed by the server in the meantime: each question has its own.
HEADERS = {
    "User-Agent": f"ha-shop-hours/{VERSION} (+https://github.com/juju35/ha-shop-hours)",
    "Connection": "close",
}
# For a question, asked again included
TIMEOUT = 60
# A search, someone waiting for it, is asked again: several machines may answer in turn at the same address, one that is
# busy or down does not say that the next one is. The weekly reading waits for its next turn instead.
PAUSES = (1, 4)
BUSY = {429, 500, 502, 503, 504}
MAX_JSON = 8 * 1024 * 1024
MAX_FOUND = 2000
# Two decimals are about a kilometre: the home itself is not told. The margin makes up for it, the distances are worked
# out here.
PLACE_DECIMALS = 2
PLACE_MARGIN = 800
ID = re.compile(r"(node|way|relation)/(\d{1,19})")

# What each kind of shop is in OpenStreetMap: a key and its values. The first kind that fits is the one.
KINDS: dict[str, dict[str, tuple[str, ...]]] = {
    "bakery": {"shop": ("bakery", "pastry", "confectionery", "chocolate")},
    "supermarket": {"shop": ("supermarket", "convenience", "general", "department_store", "mall", "wholesale")},
    "greengrocer": {
        "shop": ("greengrocer", "farm", "cheese", "deli", "wine", "alcohol", "beverages"),
        "amenity": ("marketplace",),
    },
    "butcher": {"shop": ("butcher", "seafood")},
    "pharmacy": {"amenity": ("pharmacy",), "shop": ("chemist", "medical_supply")},
    "health": {"amenity": ("doctors", "dentist", "clinic", "hospital", "veterinary"), "shop": ("optician",)},
    "restaurant": {"amenity": ("restaurant", "fast_food")},
    "cafe": {"amenity": ("cafe", "bar", "pub", "ice_cream")},
    "hairdresser": {"shop": ("hairdresser", "beauty", "cosmetics", "perfumery", "massage")},
    "clothes": {"shop": ("clothes", "shoes", "jewelry", "bag", "fashion_accessories", "tailor")},
    "books": {"shop": ("books", "newsagent", "stationery", "tobacco", "toys"), "amenity": ("library",)},
    "florist": {"shop": ("florist", "garden_centre", "pet")},
    "hardware": {"shop": ("doityourself", "hardware", "electronics", "car_repair", "bicycle", "furniture")},
    "post": {"amenity": ("post_office",)},
    "bank": {"amenity": ("bank",)},
    "recycling": {"amenity": ("recycling", "waste_transfer_station")},
    "office": {"amenity": ("townhall", "public_building"), "office": ("government",)},
}
OTHER = "other"
KIND_NAMES = (*KINDS, OTHER)


class OsmError(Exception):
    """The server could not be read."""


class OsmBusy(OsmError):
    """The server could not be read, but may be in a moment."""


@dataclass(frozen=True)
class Found:
    """A shop of OpenStreetMap."""

    id: str
    name: str
    kind: str
    hours: str
    street: str
    metres: int
    phone: str = ""
    position: tuple[float, float] | None = None


class Read(NamedTuple):
    """What is read again of a shop."""

    hours: str
    phone: str
    position: tuple[float, float] | None = None


def kind_of(tags: dict[str, Any]) -> str:
    """The kind of a shop."""
    for kind, keys in KINDS.items():
        if any(tags.get(key) in values for key, values in keys.items()):
            return kind
    return OTHER


def metres(a: tuple[float, float], b: tuple[float, float]) -> float:
    """The distance between two points of the Earth."""
    (lat1, lon1), (lat2, lon2) = ((radians(x), radians(y)) for x, y in (a, b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 12742000 * asin(sqrt(min(1, h)))


def search_query(home: tuple[float, float], radius: float, kind: str | None) -> str:
    """The question: the shops with their hours around a place."""
    around = f"(around:{radius * 1000 + PLACE_MARGIN:.0f},{home[0]:.{PLACE_DECIMALS}f},{home[1]:.{PLACE_DECIMALS}f})"
    wanted: dict[str, set[str]] = {}
    for keys in [KINDS[kind]] if kind in KINDS else KINDS.values():
        for key, values in keys.items():
            wanted.setdefault(key, set()).update(values)
    tags = [f'["{key}"~"^({"|".join(sorted(values))})$"]' for key, values in wanted.items()]
    if kind not in KINDS:
        tags = ['["shop"]', *(tag for tag in tags if not tag.startswith('["shop"'))]
    asked = "".join(f'nwr["opening_hours"]{tag}{around};' for tag in tags)
    return f"[out:json][timeout:25];({asked});out tags center {MAX_FOUND};"


def hours_query(ids: list[str]) -> str:
    """The question: the hours of these shops, and where they are."""
    asked: dict[str, list[str]] = {}
    for one in ids:
        if found := ID.fullmatch(one):
            asked.setdefault(found[1], []).append(found[2])
    return f"[out:json][timeout:25];({''.join(f'{t}(id:{",".join(n)});' for t, n in asked.items())});out tags center;"


def _text(tags: dict[str, Any], *keys: str) -> str:
    return next((str(tags[key]).strip()[:120] for key in keys if tags.get(key)), "")


def phone_of(tags: dict[str, Any]) -> str:
    """The phone number of a shop, the first one when it has several."""
    return _text(tags, "phone", "contact:phone", "mobile", "contact:mobile").split(";")[0].strip()


def position_of(item: dict[str, Any]) -> tuple[float, float] | None:
    """Where a shop is: its point, or the middle of its building."""
    point = item if "lat" in item else item.get("center")
    try:
        return round(float(point["lat"]), 6), round(float(point["lon"]), 6)
    except (KeyError, TypeError, ValueError):
        return None


def read_found(
    elements: list[dict[str, Any]], home: tuple[float, float], radius: float, kind: str | None, words: str = ""
) -> list[Found]:
    """The shops of an answer, the nearest first."""
    found = []
    for item in elements:
        tags = item.get("tags")
        position = position_of(item)
        if not isinstance(tags, dict) or position is None or not tags.get("opening_hours"):
            continue
        try:
            away = metres(home, position)
            one = f"{item['type']}/{int(item['id'])}"
        except (KeyError, TypeError, ValueError):
            continue
        name = _text(tags, "name", "brand", "operator")
        its_kind = kind_of(tags)
        if not name or away > radius * 1000 or not ID.fullmatch(one) or (kind and its_kind != kind):
            continue
        if words and not all(word in plain(f"{name} {tags.get('brand', '')}") for word in plain(words).split()):
            continue
        street = _text(tags, "addr:street", "contact:street")
        hours = str(tags["opening_hours"])
        found.append(Found(one, name, its_kind, hours, street, round(away), phone_of(tags), position))
    return sorted(found, key=lambda shop: shop.metres)


def plain(text: str) -> str:
    """Lower case, without accents."""
    return "".join(c for c in normalize("NFKD", text.casefold()) if not combining(c))


class Osm:
    """The questions the integration asks."""

    def __init__(self, session: aiohttp.ClientSession, server: str) -> None:
        self._session = session
        self._server = server

    async def _async_ask(self, query: str, pauses: tuple[float, ...] = ()) -> list[dict[str, Any]]:
        """Ask, and again after each of these pauses while the server is busy."""
        try:
            async with asyncio.timeout(TIMEOUT):
                for pause in pauses:
                    try:
                        return await self._async_ask_once(query)
                    except OsmBusy:
                        await asyncio.sleep(pause)
                return await self._async_ask_once(query)
        except TimeoutError:
            raise OsmError("no answer in time") from None

    async def _async_ask_once(self, query: str) -> list[dict[str, Any]]:
        # The address may hold a personal key, the question where the home is: neither goes into an error.
        try:
            async with self._session.post(self._server, data={"data": query}, headers=HEADERS) as answer:
                if answer.status in BUSY:
                    raise OsmBusy(f"HTTP {answer.status}")
                if answer.status != 200:
                    raise OsmError(f"HTTP {answer.status}")
                body = bytearray()
                async for chunk in answer.content.iter_chunked(65536):
                    body += chunk
                    if len(body) > MAX_JSON:
                        raise OsmError("the answer is too large")
        except (aiohttp.ClientConnectionError, aiohttp.ClientPayloadError) as err:
            raise OsmBusy(type(err).__name__) from None
        except (aiohttp.ClientError, ValueError) as err:
            raise OsmError(type(err).__name__) from None
        try:
            data = json.loads(body)
        except ValueError:
            raise OsmError("the answer is not JSON") from None
        if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
            raise OsmError("unexpected answer")
        # Cut short (time or memory), it answers 200 with a remark: the shops missing would seem not to exist
        if data.get("remark") and not data["elements"]:
            raise OsmError("the server gave up")
        return [item for item in data["elements"] if isinstance(item, dict)]

    async def async_around(self, home: tuple[float, float], radius: float, kind: str | None, words: str) -> list[Found]:
        """The shops around a place."""
        answer = await self._async_ask(search_query(home, radius, kind), PAUSES)
        return read_found(answer, home, radius, kind, words)

    async def async_hours(self, ids: list[str]) -> dict[str, Read]:
        """What is read again of these shops; one that is gone, or without hours any more, is missing."""
        answer = await self._async_ask(hours_query(ids))
        return {
            f"{item.get('type')}/{item.get('id')}": Read(
                str(item["tags"]["opening_hours"]), phone_of(item["tags"]), position_of(item)
            )
            for item in answer
            if isinstance(item.get("tags"), dict) and item["tags"].get("opening_hours")
        }
