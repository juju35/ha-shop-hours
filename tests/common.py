"""A small OpenStreetMap server, served over HTTP, shared by the tests. Everything in it is invented."""

from __future__ import annotations

from types import MappingProxyType
from typing import Any

from aiohttp import web
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.shop_hours.const import DOMAIN

HOME = {"latitude": 47.512345, "longitude": 1.543219}
# A Saturday, in Paris.
NOW = "2027-01-09T18:35:00+01:00"
# A number kept for fiction in France
PHONE = "+33 1 99 00 12 34"
WEEK = "Mo-Sa 09:00-12:30,14:00-19:00"


def shop(number: int, name: str, hours: str | None, north: float = 0.003, **tags: str) -> dict[str, Any]:
    """A shop as the server gives it."""
    tags = {"name": name, **tags}
    if hours:
        tags["opening_hours"] = hours
    place = {"lat": HOME["latitude"] + north, "lon": HOME["longitude"]}
    return {"type": "node", "id": number, **place, "tags": tags}


def shops() -> list[dict[str, Any]]:
    """What is around the home."""
    area = shop(5, "Supermarché", "Mo-Sa 08:30-20:30", 0.01, shop="supermarket")
    return [
        shop(
            1,
            "Pharmacie Centrale",
            f"{WEEK}; PH off",
            amenity="pharmacy",
            **{"addr:street": "Rue Haute", "phone": PHONE},
        ),
        shop(2, "Boulangerie du Marché", "Tu-Su 07:00-13:00,15:00-19:30", 0.002, shop="bakery"),
        shop(3, "Café du Port", "sunrise-sunset", 0.001, amenity="cafe"),
        shop(4, "Trop loin", WEEK, 0.5, shop="bakery"),
        # A building: its middle
        {"type": "way", "id": 5, "center": {"lat": area["lat"], "lon": area["lon"]}, "tags": area["tags"]},
        shop(6, "Sans horaires", None, shop="bakery"),
        {"type": "node", "id": 7},
    ]


class Server:
    """What the server answers, and what it was asked."""

    def __init__(self) -> None:
        self.elements = shops()
        self.status = 200
        self.body: bytes | None = None
        self.more: dict[str, Any] = {}
        self.asked: list[str] = []
        self.agents: list[str] = []
        # What the next questions meet, before any answer: an HTTP status, or None for a connection cut
        self.trouble: list[int | None] = []

    def app(self) -> web.Application:
        app = web.Application()
        app.router.add_post("/", self.handle)
        return app

    async def handle(self, request: web.Request) -> web.Response:
        self.asked.append((await request.post())["data"])
        self.agents.append(request.headers["User-Agent"])
        if self.trouble:
            if (status := self.trouble.pop(0)) is None:
                request.transport.close()
            return web.Response(status=status or 500)
        if self.status != 200 or self.body is not None:
            return web.Response(status=self.status, body=self.body)
        return web.json_response({"elements": self.elements, **self.more})


def subentry(key: str, title: str, hours: str, **more: Any) -> ConfigSubentry:
    """A shop."""
    data = {"kind": "other", "hours": hours, "exceptions": [], "closed_on_holidays": False, **more}
    return ConfigSubentry(
        data=MappingProxyType(data), subentry_id=key, subentry_type="shop", title=title, unique_id=more.get("osm")
    )


def entry_of(*followed: ConfigSubentry, **options: Any) -> MockConfigEntry:
    """A place's entry, in France."""
    entry = MockConfigEntry(
        domain=DOMAIN, title="Home", entry_id="home", data=dict(HOME), options={"country": "FR", **options}
    )
    for one in followed:
        object.__setattr__(entry, "subentries", MappingProxyType({**entry.subentries, one.subentry_id: one}))
    return entry


async def setup(hass: HomeAssistant, entry: MockConfigEntry) -> Any:
    """Add the entry and load it; returns what follows its shops."""
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry.runtime_data
