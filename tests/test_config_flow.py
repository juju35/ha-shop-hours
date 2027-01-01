"""Adding a place and its shops, and changing them."""

from typing import Any

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.shop_hours.const import DOMAIN

from .common import HOME, PHONE, WEEK, entry_of, setup, subentry


def place(name: str = "Chez nous", **more: float) -> dict:
    return {"name": name, "location": {**HOME, **more}}


def details(**more: Any) -> dict:
    return {
        "name": "Pharmacie",
        "kind": "pharmacy",
        "hours": WEEK,
        "closed_on_holidays": False,
        "exceptions": [],
        **more,
    }


async def begin(hass: HomeAssistant, step: str) -> dict:
    result = await hass.config_entries.subentries.async_init(("home", "shop"), context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.MENU
    return await hass.config_entries.subentries.async_configure(result["flow_id"], {"next_step_id": step})


async def go_on(hass: HomeAssistant, result: dict, answer: dict) -> dict:
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], answer)
    await hass.async_block_till_done()
    return result


def suggested(result: dict) -> dict:
    return {str(key): (key.description or {}).get("suggested_value") for key in result["data_schema"].schema}


async def test_a_place_is_added(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert suggested(result)["location"] == {"latitude": hass.config.latitude, "longitude": hass.config.longitude}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], place())
    await hass.async_block_till_done()
    assert (result["title"], result["data"]) == ("Chez nous", HOME)
    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER}, data=place())
    assert again["reason"] == "already_configured"


async def test_another_place(hass: HomeAssistant) -> None:
    entry = entry_of()
    await setup(hass, entry)
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], place("Vacances", latitude=48.0))
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert (entry.title, entry.runtime_data.home[0]) == ("Vacances", 48.0)


async def test_a_shop_found(hass: HomeAssistant, server) -> None:
    entry = entry_of()
    await setup(hass, entry)
    result = await go_on(hass, await begin(hass, "search"), {"name": "pharmacie", "radius": 3})
    assert result["step_id"] == "pick"
    (offered,) = result["data_schema"].schema.values()
    assert offered.config["options"] == [{"value": "node/1", "label": "Pharmacie Centrale · 334 m · Rue Haute"}]
    result = await go_on(hass, result, {"shop": "node/1"})
    known = suggested(result)
    assert (known["name"], known["kind"], known["hours"]) == ("Pharmacie Centrale", "pharmacy", f"{WEEK}; PH off")
    assert known["phone"] == PHONE
    result = await go_on(hass, result, details(hours=known["hours"], phone=PHONE, follow=True))
    assert result["type"] is FlowResultType.CREATE_ENTRY
    (shop,) = entry.subentries.values()
    assert (shop.unique_id, shop.data["follow"], shop.data["distance"]) == ("node/1", True, 334)
    assert hass.states.get("binary_sensor.pharmacie").state == "on"
    assert hass.states.get("binary_sensor.pharmacie").attributes["phone"] == PHONE
    # Already there: no longer offered
    result = await go_on(hass, await begin(hass, "search"), {"name": "pharmacie", "radius": 3})
    assert result["errors"] == {"base": "nothing_found"}


async def test_no_answer_is_told(hass: HomeAssistant, server, caplog) -> None:
    await setup(hass, entry_of())
    server.status = 504
    result = await go_on(hass, await begin(hass, "search"), {"kind": "bakery", "radius": 3})
    assert result["errors"] == {"base": "cannot_connect"}
    assert "HTTP 504" in caplog.text
    server.status = 200
    assert (await go_on(hass, result, {"kind": "bakery", "radius": 3}))["step_id"] == "pick"


async def test_hours_corrected_are_no_longer_followed(hass: HomeAssistant, server) -> None:
    entry = entry_of()
    await setup(hass, entry)
    result = await go_on(hass, await begin(hass, "search"), {"kind": "cafe", "radius": 3})
    result = await go_on(hass, result, {"shop": "node/3"})
    result = await go_on(hass, result, details(hours="sunrise-sunset", follow=True))
    assert result["errors"] == {"hours": "invalid_hours"}
    await go_on(hass, result, details(hours="08:00-20:00", follow=True))
    (shop,) = entry.subentries.values()
    assert shop.data["follow"] is False


async def test_a_phone_number_added_is_kept_one_corrected_is_no_longer_followed(hass: HomeAssistant, server) -> None:
    entry = entry_of()
    await setup(hass, entry)
    for kind, one, hours, followed in (
        ("bakery", "node/2", "Tu-Su 07:00-13:00,15:00-19:30", True),
        ("pharmacy", "node/1", f"{WEEK}; PH off", False),
    ):
        result = await go_on(hass, await begin(hass, "search"), {"kind": kind, "radius": 3})
        result = await go_on(hass, result, {"shop": one})
        await go_on(hass, result, details(name=kind, hours=hours, phone=" 0199005678 ", follow=True))
        (shop,) = [shop for shop in entry.subentries.values() if shop.unique_id == one]
        assert (shop.data["phone"], shop.data["follow"]) == ("0199005678", followed)


async def test_a_shop_typed_then_changed(hass: HomeAssistant) -> None:
    entry = entry_of()
    await setup(hass, entry)
    result = await begin(hass, "details")
    assert "follow" not in suggested(result)
    result = await go_on(hass, result, details(hours="9h-12h", exceptions=["demain"]))
    assert result["errors"] == {"hours": "invalid_hours", "exceptions": "invalid_exceptions"}
    await go_on(hass, result, details(exceptions=["2027-02-01", " 2027-01-12 "]))
    (shop,) = entry.subentries.values()
    assert shop.data["exceptions"] == ["2027-01-12", "2027-02-01"]
    result = await entry.start_subentry_reconfigure_flow(hass, shop.subentry_id)
    assert suggested(result)["hours"] == WEEK
    result = await go_on(hass, result, details(name="Officine", hours="Mo-Su 10:00-12:00"))
    assert result["reason"] == "reconfigure_successful"
    (shop,) = entry.subentries.values()
    assert (shop.title, shop.data["hours"]) == ("Officine", "Mo-Su 10:00-12:00")
    assert hass.states.get("binary_sensor.pharmacie").state == "off"


async def test_the_options(hass: HomeAssistant) -> None:
    entry = entry_of(subentry("a", "Boulangerie", WEEK))
    await setup(hass, entry)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    (provinces,) = [value for key, value in result["data_schema"].schema.items() if key == "province"]
    assert {"value": "57", "label": "Moselle"} in provinces.config["options"]
    chosen = {"notice": 45, "country": "FR", "province": "57", "server": "ftp://example.org"}
    result = await hass.config_entries.options.async_configure(result["flow_id"], chosen)
    assert result["errors"] == {"server": "invalid_server"}
    chosen["server"] = "https://example.org/key/interpreter"
    await hass.config_entries.options.async_configure(result["flow_id"], chosen)
    await hass.async_block_till_done()
    assert entry.runtime_data.notice.total_seconds() == 2700
    # Another country: the region of the one before goes
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(result["flow_id"], {**chosen, "country": "BE"})
    await hass.async_block_till_done()
    assert "province" not in entry.options
