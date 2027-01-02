"""The questions asked to OpenStreetMap, and what is made of the answers."""

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.shop_hours import config_flow, osm
from custom_components.shop_hours.osm import (
    KINDS,
    Osm,
    OsmError,
    hours_query,
    kind_of,
    phone_of,
    position_of,
    read_found,
    search_query,
)

from .common import HOME, PHONE, shops

PLACE = (HOME["latitude"], HOME["longitude"])


def test_the_home_is_rounded() -> None:
    query = search_query(PLACE, 3, None)
    assert "(around:3800,47.51,1.54)" in query
    assert "47.512" not in query
    assert '["shop"]' in query
    assert 'nwr["opening_hours"]["shop"~"^(bakery|chocolate|confectionery|pastry)$"]' in search_query(
        PLACE, 1, "bakery"
    )


def test_the_nearest_first() -> None:
    found = read_found(shops(), PLACE, 3, None)
    assert [(s.id, s.kind, s.metres) for s in found] == [
        ("node/3", "cafe", 111),
        ("node/2", "bakery", 222),
        ("node/1", "pharmacy", 334),
        ("way/5", "supermarket", 1112),
    ]
    assert (found[2].street, found[2].phone, found[1].phone) == ("Rue Haute", PHONE, "")
    # A point, and the middle of a building
    assert (found[2].position, found[3].position) == ((47.515345, 1.543219), (47.522345, 1.543219))
    assert [s.id for s in read_found(shops(), PLACE, 3, None, "marche BOULANGERIE")] == ["node/2"]
    assert [s.id for s in read_found(shops(), PLACE, 3, "pharmacy")] == ["node/1"]
    assert [s.id for s in read_found(shops(), PLACE, 1, None)] == ["node/3", "node/2", "node/1"]


def test_the_kinds() -> None:
    for kind, keys in KINDS.items():
        for key, values in keys.items():
            assert all(kind_of({key: value}) == kind for value in values)
    assert kind_of({"shop": "sewing"}) == "other"


def test_the_phone_number() -> None:
    assert phone_of({"contact:phone": f"{PHONE}; +33 1 99 00 56 78"}) == PHONE
    assert phone_of({"contact:mobile": PHONE}) == PHONE
    assert phone_of({}) == ""


def test_only_ids_are_asked() -> None:
    assert "node(id:1,2);way(id:5);" in hours_query(["node/1", "way/5", "node/2", "node/1);out;"])


def test_a_place_that_is_not() -> None:
    for item in ({}, {"lat": 1}, {"center": None}, {"lat": "x", "lon": 2}):
        assert position_of(item) is None


async def test_answers_that_are_not(hass: HomeAssistant, server) -> None:
    asked = Osm(async_get_clientsession(hass), f"{config_flow.DEFAULT_SERVER}?key=secret")
    assert await asked.async_hours(["node/2"])
    assert server.agents[0].startswith("ha-shop-hours/")
    for status, body in ((429, b""), (200, b"<html>"), (200, b"[]"), (200, b'{"remark": "timed out", "elements": []}')):
        server.status, server.body = status, body
        with pytest.raises(OsmError) as raised:
            await asked.async_hours(["node/2"])
        assert "secret" not in str(raised.value)
    server.body = b" " * 200
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(osm, "MAX_JSON", 100)
        with pytest.raises(OsmError, match="too large"):
            await asked.async_hours(["node/2"])
    with pytest.raises(OsmError):
        await Osm(async_get_clientsession(hass), "http://127.0.0.1:1/?key=secret").async_hours(["node/2"])


async def test_a_busy_server_is_asked_again(hass: HomeAssistant, server) -> None:
    asked = Osm(async_get_clientsession(hass), config_flow.DEFAULT_SERVER)
    for trouble in ([504], [None], [429, None]):
        server.trouble, server.asked = list(trouble), []
        assert await asked.async_around(PLACE, 3, None, "")
        assert len(server.asked) == len(trouble) + 1
    # Three questions at most, and one alone when asking again would change nothing
    for status, questions in ((503, 3), (400, 1)):
        server.status, server.asked = status, []
        with pytest.raises(OsmError, match=f"HTTP {status}"):
            await asked.async_around(PLACE, 3, None, "")
        assert len(server.asked) == questions


async def test_a_question_has_an_end(hass: HomeAssistant, server) -> None:
    server.status = 503
    with pytest.MonkeyPatch.context() as patch:
        # The clock of the tests stands still: only a time already over ends
        patch.setattr(osm, "TIMEOUT", 0)
        with pytest.raises(OsmError, match="in time"):
            await Osm(async_get_clientsession(hass), config_flow.DEFAULT_SERVER).async_around(PLACE, 3, None, "")
