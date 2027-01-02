"""Config flow: a place, then its shops, found on OpenStreetMap or typed by hand."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_COUNTRY, CONF_LATITUDE, CONF_LOCATION, CONF_LONGITUDE, CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    CountrySelector,
    LocationSelector,
    LocationSelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CONF_DISTANCE,
    CONF_EXCEPTIONS,
    CONF_FOLLOW,
    CONF_HOLIDAYS_CLOSED,
    CONF_HOURS,
    CONF_KIND,
    CONF_NOTICE,
    CONF_OSM,
    CONF_PHONE,
    CONF_POSITION,
    CONF_PROVINCE,
    CONF_RADIUS,
    CONF_SERVER,
    CONF_SHOP,
    DEFAULT_NOTICE,
    DEFAULT_RADIUS,
    DEFAULT_SERVER,
    DOMAIN,
    MAX_NOTICE,
    MAX_RADIUS,
    SUBENTRY_SHOP,
)
from .coordinator import understood
from .holidays import provinces_of
from .hours import HoursError, Unusual
from .osm import KIND_NAMES, OTHER, Found, Osm, OsmError

_LOGGER = logging.getLogger(__name__)

# How many of the shops found are offered: the nearest ones.
MAX_OFFERED = 100

PLACE_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME): TextSelector(),
        vol.Required(CONF_LOCATION): LocationSelector(LocationSelectorConfig(radius=False)),
    }
)
KIND_SELECTOR = SelectSelector(
    SelectSelectorConfig(options=list(KIND_NAMES), mode=SelectSelectorMode.DROPDOWN, translation_key="kinds")
)


def _number(low: int, high: int, unit: str) -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(min=low, max=high, step=1, mode=NumberSelectorMode.SLIDER, unit_of_measurement=unit)
    )


SEARCH_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_KIND): KIND_SELECTOR,
        vol.Optional(CONF_NAME): TextSelector(),
        vol.Required(CONF_RADIUS, default=DEFAULT_RADIUS): _number(1, MAX_RADIUS, "km"),
    }
)


class ShopHoursConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a place."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """The notice, the public holidays and the server."""
        return ShopHoursOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        """A place has shops."""
        return {SUBENTRY_SHOP: ShopFlow}

    def _form(self, step: str, name: str, place: dict[str, float]) -> ConfigFlowResult:
        suggested = {CONF_NAME: name, CONF_LOCATION: place}
        return self.async_show_form(
            step_id=step, data_schema=self.add_suggested_values_to_schema(PLACE_SCHEMA, suggested)
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The place: the home, unless another one is chosen."""
        config = self.hass.config
        place = {CONF_LATITUDE: config.latitude, CONF_LONGITUDE: config.longitude}
        name = config.location_name or "Home"
        if user_input is None:
            return self._form("user", name, place)
        place = {key: user_input[CONF_LOCATION][key] for key in place}
        self._async_abort_entries_match(place)
        return self.async_create_entry(title=user_input[CONF_NAME].strip() or name, data=place)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Another name, or another place for the searches to come."""
        entry = self._get_reconfigure_entry()
        if user_input is None:
            return self._form("reconfigure", entry.title, dict(entry.data))
        place = {key: user_input[CONF_LOCATION][key] for key in (CONF_LATITUDE, CONF_LONGITUDE)}
        # Loaded again by the update listener
        self.hass.config_entries.async_update_entry(
            entry, title=user_input[CONF_NAME].strip() or entry.title, data=place
        )
        return self.async_abort(reason="reconfigure_successful")


class ShopHoursOptionsFlow(OptionsFlow):
    """The notice, the public holidays and the server."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """What the shops of the place share."""
        options = self.config_entry.options
        country = options.get(CONF_COUNTRY) or self.hass.config.country
        errors: dict[str, str] = {}
        if user_input is not None:
            server = user_input.get(CONF_SERVER, "").strip()
            if server and not server.startswith(("https://", "http://")):
                errors[CONF_SERVER] = "invalid_server"
            else:
                # The regions offered were those of the country before
                if user_input.get(CONF_COUNTRY) != country:
                    user_input.pop(CONF_PROVINCE, None)
                user_input[CONF_NOTICE] = int(user_input[CONF_NOTICE])
                user_input[CONF_SERVER] = server or DEFAULT_SERVER
                return self.async_create_entry(data=user_input)
        fields: dict[vol.Marker, Any] = {
            vol.Required(CONF_NOTICE, default=DEFAULT_NOTICE): _number(5, MAX_NOTICE, "min"),
            vol.Optional(CONF_COUNTRY): CountrySelector(),
        }
        provinces = await self.hass.async_add_import_executor_job(provinces_of, country)
        if provinces:
            fields[vol.Optional(CONF_PROVINCE)] = SelectSelector(
                SelectSelectorConfig(
                    options=[SelectOptionDict(value=code, label=name) for code, name in provinces.items()],
                    mode=SelectSelectorMode.DROPDOWN,
                    sort=True,
                )
            )
        fields[vol.Optional(CONF_SERVER)] = TextSelector(TextSelectorConfig(type=TextSelectorType.URL))
        suggested = {CONF_COUNTRY: country, CONF_SERVER: DEFAULT_SERVER, **options, **(user_input or {})}
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), suggested),
            errors=errors,
        )


class ShopFlow(ConfigSubentryFlow):
    """Add a shop, or change it."""

    def __init__(self) -> None:
        self._found: dict[str, Found] = {}
        self._picked: Found | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Look for it, or type its hours."""
        return self.async_show_menu(step_id="user", menu_options=["search", "details"])

    async def async_step_search(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """What is looked for around the place."""
        errors: dict[str, str] = {}
        if user_input is not None:
            entry = self._get_entry()
            osm = Osm(async_get_clientsession(self.hass), entry.options.get(CONF_SERVER) or DEFAULT_SERVER)
            home = (entry.data[CONF_LATITUDE], entry.data[CONF_LONGITUDE])
            try:
                found = await osm.async_around(
                    home, user_input[CONF_RADIUS], user_input.get(CONF_KIND), user_input.get(CONF_NAME, "")
                )
            except OsmError as err:
                _LOGGER.warning("The search on OpenStreetMap failed: %s", err)
                errors["base"] = "cannot_connect"
            else:
                known = {shop.data.get(CONF_OSM) for shop in entry.subentries.values()}
                self._found = {shop.id: shop for shop in found if shop.id not in known}
                if self._found:
                    return await self.async_step_pick()
                errors["base"] = "nothing_found"
        return self.async_show_form(
            step_id="search",
            data_schema=self.add_suggested_values_to_schema(SEARCH_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_pick(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Which one of those found."""
        if user_input is not None:
            self._picked = self._found[user_input[CONF_SHOP]]
            return await self.async_step_details()
        offered = [
            SelectOptionDict(
                value=shop.id, label=" · ".join(filter(None, (shop.name, _away(shop.metres), shop.street)))
            )
            for shop in list(self._found.values())[:MAX_OFFERED]
        ]
        return self.async_show_form(
            step_id="pick",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SHOP): SelectSelector(
                        SelectSelectorConfig(options=offered, mode=SelectSelectorMode.DROPDOWN)
                    )
                }
            ),
        )

    async def async_step_details(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Its name, its kind and its hours."""
        known: dict[str, Any] = {CONF_KIND: OTHER}
        if shop := self._picked:
            known = {
                CONF_NAME: shop.name,
                CONF_KIND: shop.kind,
                CONF_HOURS: shop.hours,
                CONF_PHONE: shop.phone,
                CONF_OSM: shop.id,
                CONF_DISTANCE: shop.metres,
                CONF_POSITION: list(shop.position) if shop.position else None,
                CONF_FOLLOW: True,
            }
        if user_input is not None and not _check(user_input):
            title, data = _data(user_input, known)
            return self.async_create_entry(title=title, data=data, unique_id=known.get(CONF_OSM))
        return self._details("details", known, user_input)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Other hours, other days closed."""
        subentry = self._get_reconfigure_subentry()
        known = {**subentry.data, CONF_NAME: subentry.title}
        if user_input is not None and not _check(user_input):
            title, data = _data(user_input, known)
            return self.async_update_and_abort(self._get_entry(), subentry, title=title, data=data)
        return self._details("reconfigure", known, user_input)

    def _details(self, step: str, known: dict[str, Any], user_input: dict[str, Any] | None) -> SubentryFlowResult:
        fields: dict[vol.Marker, Any] = {
            vol.Required(CONF_NAME): TextSelector(),
            vol.Required(CONF_KIND): KIND_SELECTOR,
            vol.Required(CONF_HOURS): TextSelector(TextSelectorConfig(multiline=True)),
            vol.Optional(CONF_PHONE): TextSelector(TextSelectorConfig(type=TextSelectorType.TEL)),
        }
        if known.get(CONF_OSM):
            fields[vol.Required(CONF_FOLLOW)] = BooleanSelector()
        fields[vol.Required(CONF_HOLIDAYS_CLOSED, default=False)] = BooleanSelector()
        fields[vol.Optional(CONF_EXCEPTIONS, default=[])] = TextSelector(TextSelectorConfig(multiple=True))
        return self.async_show_form(
            step_id=step,
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), user_input or known),
            errors=_check(user_input) if user_input else {},
        )


def _away(metres: int) -> str:
    return f"{metres} m" if metres < 1000 else f"{metres / 1000:.1f} km"


def _check(shop: dict[str, Any]) -> dict[str, str]:
    """What is not understood in the form."""
    errors = {}
    if not understood(shop[CONF_HOURS]):
        errors[CONF_HOURS] = "invalid_hours"
    try:
        for line in shop.get(CONF_EXCEPTIONS, ()):
            Unusual.parse(line)
    except HoursError:
        errors[CONF_EXCEPTIONS] = "invalid_exceptions"
    return errors


def _data(shop: dict[str, Any], known: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """The title and the data of a shop."""
    data = {key: value for key, value in known.items() if key in (CONF_OSM, CONF_DISTANCE, CONF_POSITION)}
    data |= {
        CONF_KIND: shop[CONF_KIND],
        CONF_HOURS: " ".join(shop[CONF_HOURS].split()),
        CONF_PHONE: shop.get(CONF_PHONE, "").strip(),
        CONF_HOLIDAYS_CLOSED: shop[CONF_HOLIDAYS_CLOSED],
        CONF_EXCEPTIONS: sorted(line.strip() for line in shop.get(CONF_EXCEPTIONS, ()) if line.strip()),
    }
    if known.get(CONF_OSM):
        # Hours or a phone number corrected by hand would be lost at the next reading; a number the map has not is kept
        same = data[CONF_HOURS] == " ".join(known[CONF_HOURS].split())
        same = same and (known.get(CONF_PHONE) or data[CONF_PHONE]) == data[CONF_PHONE]
        turned_on = shop[CONF_FOLLOW] and not known.get(CONF_FOLLOW)
        data[CONF_FOLLOW] = shop[CONF_FOLLOW] and (same or turned_on)
    return shop[CONF_NAME].strip() or known.get(CONF_NAME, "?"), data
