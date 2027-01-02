"""The shops over time: their entities, the events, the holidays, the hours read again."""

from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, mock_restore_cache_with_extra_data

from custom_components.shop_hours.coordinator import store_of
from custom_components.shop_hours.diagnostics import async_get_config_entry_diagnostics

from .common import HOME, PHONE, WEEK, entry_of, setup, subentry


def pharmacy() -> ConfigSubentry:
    """A shop of OpenStreetMap, whose hours are followed."""
    return subentry(
        "a", "Pharmacie", WEEK, kind="pharmacy", osm="node/1", follow=True, distance=334, phone="0199005678"
    )


def bakery() -> ConfigSubentry:
    """A shop typed by hand."""
    return subentry("b", "Boulangerie", "Tu-Su 07:00-13:00,15:00-19:30", kind="bakery")


async def clock(hass: HomeAssistant, freezer: Any, when: str) -> None:
    freezer.move_to(when)
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_the_entities(hass: HomeAssistant) -> None:
    await setup(hass, entry_of(pharmacy(), bakery()))
    state = hass.states.get("binary_sensor.pharmacie")
    assert state.state == "on"
    assert "device_class" not in state.attributes, "a shop is not a door of the home"
    assert state.attributes["attribution"]
    shown = ("kind", "distance", "notice", "next_change")
    assert [state.attributes[key] for key in shown] == ["pharmacy", 334, 30, "2027-01-09T18:00:00+00:00"]
    week = state.attributes["week"]
    assert [day["date"][-2:] for day in week] == ["09", "10", "11", "12", "13", "14", "15"]
    assert week[0]["hours"] == [["09:00", "12:30"], ["14:00", "19:00"]]
    assert week[1]["hours"] == []
    assert hass.states.get("sensor.pharmacie_next_change").state == "2027-01-09T18:00:00+00:00"
    assert "attribution" not in hass.states.get("binary_sensor.boulangerie").attributes
    registry = er.async_get(hass)
    assert registry.async_get("binary_sensor.boulangerie").config_subentry_id == "b"


async def test_the_events(hass: HomeAssistant, freezer) -> None:
    await setup(hass, entry_of(pharmacy(), bakery()))

    def last(name: str) -> str | None:
        return hass.states.get(f"event.{name}_opening_hours").attributes["event_type"]

    # 18:35: the pharmacy closes in 25 minutes, the bakery in 55
    assert (last("pharmacie"), last("boulangerie")) == ("closing_soon", None)
    told = hass.states.get("event.pharmacie_opening_hours").state
    await clock(hass, freezer, "2027-01-09T18:59:00+01:00")
    assert hass.states.get("event.pharmacie_opening_hours").state == told, "told once"
    await clock(hass, freezer, "2027-01-09T19:00:00+01:00")
    assert (last("pharmacie"), last("boulangerie")) == ("closed", "closing_soon")
    assert hass.states.get("binary_sensor.pharmacie").state == "off"
    assert hass.states.get("sensor.pharmacie_next_change").state == "2027-01-11T08:00:00+00:00"
    await clock(hass, freezer, "2027-01-11T08:30:00+01:00")
    assert last("pharmacie") == "opening_soon"
    await clock(hass, freezer, "2027-01-11T09:00:00+01:00")
    assert last("pharmacie") == "opened"


async def test_soon_is_not_told_again_after_a_restart(hass: HomeAssistant) -> None:
    before = "2027-01-09T17:30:00.000+00:00"
    extra = {"last_event_type": "closing_soon", "last_event_attributes": {"at": "2027-01-09T18:00:00+00:00"}}
    mock_restore_cache_with_extra_data(hass, [(State("event.pharmacie_opening_hours", before), extra)])
    await setup(hass, entry_of(pharmacy()))
    assert hass.states.get("event.pharmacie_opening_hours").state == before


async def test_the_public_holidays(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2027-03-29T10:00:00+02:00")
    hass.config.language = "fr"
    closed = subentry("b", "Fermée", WEEK, closed_on_holidays=True)
    told = subentry("c", "Dite", f"{WEEK}; PH 10:00-12:00")
    await setup(hass, entry_of(subentry("a", "Muette", WEEK), closed, told))
    days = [hass.states.get(f"binary_sensor.{name}").attributes["week"][0] for name in ("muette", "fermee", "dite")]
    assert {day["holiday"] for day in days} == {"Lundi de Pâques"}
    assert [(len(day["hours"]), day["unsure"]) for day in days] == [(2, True), (0, False), (1, False)]


async def test_a_new_year(hass: HomeAssistant, freezer) -> None:
    await setup(hass, entry_of(subentry("a", "Muette", WEEK, closed_on_holidays=True)))
    await clock(hass, freezer, "2029-12-31T10:00:00+01:00")
    await clock(hass, freezer, "2030-01-01T00:00:00+01:00")
    await clock(hass, freezer, "2030-01-01T10:00:00+01:00")
    assert hass.states.get("binary_sensor.muette").state == "off"


async def test_the_hours_are_read_again_once_a_week(hass: HomeAssistant, server, freezer) -> None:
    entry = entry_of(pharmacy(), bakery())
    await setup(hass, entry)
    await clock(hass, freezer, "2027-01-10T18:35:00+01:00")
    assert server.asked == []
    await clock(hass, freezer, "2027-01-16T18:35:30+01:00")
    assert server.asked == ["[out:json][timeout:25];(node(id:1););out tags center;"]
    assert entry.subentries["a"].data["hours"] == f"{WEEK}; PH off"
    assert hass.states.get("binary_sensor.pharmacie").attributes["phone"] == PHONE
    attributes = hass.states.get("binary_sensor.pharmacie").attributes
    assert attributes["position"] == [47.515345, 1.543219]
    assert "latitude" not in attributes, "a shop has no place on the map of Home Assistant"
    assert await store_of(hass, "home").async_load()
    # Loaded again since: the week to wait goes on
    await clock(hass, freezer, "2027-01-20T18:35:30+01:00")
    assert len(server.asked) == 1


async def test_a_phone_number_never_asked_is_asked_once(hass: HomeAssistant, server, freezer) -> None:
    # Two shops added before 1.2.0, one of them gone from the map since
    old = {"follow": True, "kind": "pharmacy"}
    entry = entry_of(
        subentry("a", "Pharmacie", WEEK, osm="node/1", **old), subentry("b", "Partie", WEEK, osm="node/99", **old)
    )
    await setup(hass, entry)
    await clock(hass, freezer, "2027-01-09T18:36:30+01:00")
    assert server.asked == ["[out:json][timeout:25];(node(id:1,99););out tags center;"]
    assert [entry.subentries[key].data["phone"] for key in "ab"] == [PHONE, ""]
    # Not asked again before the next week, a restart included
    await hass.config_entries.async_reload(entry.entry_id)
    await clock(hass, freezer, "2027-01-15T18:35:00+01:00")
    assert len(server.asked) == 1
    await clock(hass, freezer, "2027-01-16T18:37:00+01:00")
    assert len(server.asked) == 2


@pytest.mark.parametrize("hours", ["sunrise-sunset", None])
async def test_hours_gone_or_not_understood_are_kept(hass: HomeAssistant, server, freezer, hours) -> None:
    server.elements = [{"type": "node", "id": 1, "tags": {"opening_hours": hours} if hours else {"phone": ""}}]
    entry = entry_of(pharmacy())
    await setup(hass, entry)
    await clock(hass, freezer, "2027-01-16T18:35:30+01:00")
    assert len(server.asked) == 1
    assert (entry.subentries["a"].data["hours"], entry.subentries["a"].data["phone"]) == (WEEK, "0199005678")


async def test_no_answer_is_asked_again_later(hass: HomeAssistant, server, freezer) -> None:
    server.status = 429
    entry = entry_of(pharmacy())
    await setup(hass, entry)
    await clock(hass, freezer, "2027-01-16T18:35:30+01:00")
    await clock(hass, freezer, "2027-01-16T20:00:00+01:00")
    assert (len(server.asked), entry.runtime_data.last_error) == (1, "HTTP 429")
    assert hass.states.get("binary_sensor.pharmacie").state == "off"
    server.status = 200
    await clock(hass, freezer, "2027-01-17T01:00:00+01:00")
    assert len(server.asked) == 2


async def test_unload_and_remove(hass: HomeAssistant, hass_storage) -> None:
    entry = entry_of(pharmacy())
    stored = {"read_at": "2027-01-08T10:00:00+00:00"}
    hass_storage["shop_hours.home"] = {"version": 1, "key": "shop_hours.home", "data": stored}
    hours = await setup(hass, entry)
    assert hours.read_at == dt_util.utcnow() - timedelta(days=1, hours=7, minutes=35)
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert "shop_hours.home" not in hass_storage


async def test_the_diagnostics_do_not_tell_where_the_home_is(hass: HomeAssistant) -> None:
    where = subentry("c", "Placée", WEEK, position=[47.515345, 1.543219])
    entry = entry_of(pharmacy(), where, server="https://example.org/secret/interpreter")
    await setup(hass, entry)
    told = await async_get_config_entry_diagnostics(hass, entry)
    assert (told["own_server"], told["shops"][0]["hours"]) == (True, WEEK)
    for secret in ("secret", "Pharmacie", "node/1", "334", "0199005678", str(HOME["latitude"])[:5]):
        assert secret not in str(told)


async def test_the_cards_are_served(hass: HomeAssistant) -> None:
    await setup(hass, entry_of())
    (resource,) = hass.data["lovelace"].resources.async_items()
    assert resource["url"].startswith("/shop_hours_static/shop-hours-card.js?v=")


async def test_the_cards_with_dashboards_in_yaml(hass: HomeAssistant, stub_frontend) -> None:
    with patch("custom_components.shop_hours._lovelace_resources", return_value=(None, "yaml")):
        await setup(hass, entry_of())
    assert stub_frontend.call_args.args[1].startswith("/shop_hours_static/shop-hours-card.js?v=")


async def test_a_weekly_reading_loads_the_place_again_once(hass: HomeAssistant, server, freezer) -> None:
    followed = [subentry(key, key, WEEK, osm=f"node/{n}", follow=True, phone="") for n, key in enumerate("xyz", 1)]
    server.elements = [{**server.elements[0], "id": n} for n in (1, 2, 3)]
    entry = entry_of(*followed)
    await setup(hass, entry)
    with patch.object(hass.config_entries, "async_reload", wraps=hass.config_entries.async_reload) as reload:
        await clock(hass, freezer, "2027-01-16T18:35:30+01:00")
    assert all(entry.subentries[key].data["position"] for key in "xyz")
    assert all(hass.states.get(f"binary_sensor.{key}").attributes["position"] for key in "xyz")
    assert reload.call_count == 1
