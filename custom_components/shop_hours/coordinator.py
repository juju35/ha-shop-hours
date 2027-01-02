"""Follows the shops of a place: whether they are open, what comes next, and their hours once a week."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import CONF_COUNTRY, CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_point_in_utc_time, async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_EXCEPTIONS,
    CONF_FOLLOW,
    CONF_HOLIDAYS_CLOSED,
    CONF_HOURS,
    CONF_NOTICE,
    CONF_OSM,
    CONF_PHONE,
    CONF_POSITION,
    CONF_PROVINCE,
    CONF_SERVER,
    DEFAULT_NOTICE,
    DEFAULT_SERVER,
    DOMAIN,
    READ_AGAIN,
    READ_EVERY,
    SUBENTRY_SHOP,
)
from .holidays import holidays_of
from .hours import Day, Hours, HoursError, Plan, Unusual
from .osm import Osm, OsmError

_LOGGER = logging.getLogger(__name__)

WEEK = 7

type ShopHoursConfigEntry = ConfigEntry[ShopHours]


def store_of(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """When the hours were last read."""
    return Store(hass, 1, f"{DOMAIN}.{entry_id}")


@dataclass
class Shop:
    """A shop, and how it is now."""

    subentry: ConfigSubentry
    plan: Plan
    open: bool = False
    change: datetime | None = None
    week: tuple[Day, ...] = ()


class ShopHours:
    """The shops of a place."""

    def __init__(self, hass: HomeAssistant, entry: ShopHoursConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.home: tuple[float, float] = (entry.data[CONF_LATITUDE], entry.data[CONF_LONGITUDE])
        self.notice = timedelta(minutes=entry.options.get(CONF_NOTICE, DEFAULT_NOTICE))
        self.country: str | None = entry.options.get(CONF_COUNTRY) or hass.config.country
        self.osm = Osm(async_get_clientsession(hass), entry.options.get(CONF_SERVER) or DEFAULT_SERVER)
        self.shops: dict[str, Shop] = {}
        self.read_at: datetime | None = None
        self.last_error: str | None = None
        self.writing = False
        self._holidays: dict[date, str] = {}
        self._year: int | None = None
        self._store = store_of(hass, entry.entry_id)
        self._listeners: dict[CALLBACK_TYPE, str] = {}
        self._reading: CALLBACK_TYPE | None = None

    async def async_start(self) -> None:
        """Work out how the shops are, then follow the clock."""
        now = dt_util.now()
        await self._async_read_holidays(now.year)
        for key, subentry in self.entry.subentries.items():
            if subentry.subentry_type != SUBENTRY_SHOP:
                continue
            try:
                plan = self._plan(subentry)
            except HoursError as err:
                _LOGGER.warning("The hours of a shop are not understood (%s): change them in its settings", err)
                continue
            self.shops[key] = Shop(subentry, plan)
        self._update(now, everything=True)
        self.entry.async_on_unload(async_track_time_change(self.hass, self._async_minute, second=0))
        self.entry.async_on_unload(self._async_stop_reading)
        if followed := self._followed():
            stored = await self._store.async_load() or {}
            self.read_at = dt_util.parse_datetime(stored.get("read_at", ""))
            wait = (self.read_at or now) + READ_EVERY - now
            # Added before 1.2.0, their phone number was never asked: once, without waiting for the week to end
            if any(CONF_PHONE not in subentry.data for subentry in followed.values()):
                wait = timedelta()
            self._read_later(max(timedelta(minutes=1), wait))

    def _plan(self, subentry: ConfigSubentry) -> Plan:
        data = subentry.data
        return Plan(
            Hours.parse(data[CONF_HOURS]),
            tuple(Unusual.parse(line) for line in data.get(CONF_EXCEPTIONS, ())),
            data.get(CONF_HOLIDAYS_CLOSED, False),
            self._holiday,
        )

    def _holiday(self, day: date) -> str | None:
        return self._holidays.get(day)

    async def _async_read_holidays(self, year: int) -> None:
        self._year = year
        self._holidays = await self.hass.async_add_import_executor_job(
            holidays_of,
            self.country,
            self.entry.options.get(CONF_PROVINCE),
            self.hass.config.language,
            range(year - 1, year + 3),
        )

    async def _async_minute(self, now: datetime) -> None:
        now = dt_util.as_local(now)
        if now.year != self._year:
            await self._async_read_holidays(now.year)
        self._update(now)

    @callback
    def _update(self, now: datetime, everything: bool = False) -> None:
        """Work out again the shops whose day or state has changed, and tell those who listen."""
        zone = dt_util.get_default_time_zone()
        today = now.astimezone(zone).date()
        for key, shop in self.shops.items():
            new_day = not shop.week or shop.week[0].date != today
            if everything or new_day or (shop.change is not None and now >= shop.change):
                shop.open, shop.change = shop.plan.state(now, zone)
                shop.week = tuple(shop.plan.day(today + timedelta(days=n)) for n in range(WEEK))
            self._tell(key)

    @callback
    def async_listen(self, key: str, listener: CALLBACK_TYPE) -> CALLBACK_TYPE:
        """Be told every minute how a shop is."""
        self._listeners[listener] = key

        @callback
        def _stop() -> None:
            self._listeners.pop(listener, None)

        return _stop

    def _tell(self, key: str) -> None:
        for listener, its_key in list(self._listeners.items()):
            if its_key == key:
                listener()

    def soon(self, shop: Shop, now: datetime) -> bool:
        """Does it open or close shortly?"""
        return shop.change is not None and shop.change - now <= self.notice

    # ── The hours, read again once a week ──

    def _followed(self) -> dict[str, ConfigSubentry]:
        return {
            shop.subentry.data[CONF_OSM]: shop.subentry
            for shop in self.shops.values()
            if shop.subentry.data.get(CONF_OSM) and shop.subentry.data.get(CONF_FOLLOW)
        }

    @callback
    def _read_later(self, wait: timedelta) -> None:
        self._async_stop_reading()
        self._reading = async_track_point_in_utc_time(self.hass, self._async_read, dt_util.utcnow() + wait)

    @callback
    def _async_stop_reading(self) -> None:
        if self._reading:
            self._reading()
            self._reading = None

    async def _async_read(self, _now: datetime) -> None:
        self._reading = None
        followed = self._followed()
        try:
            read = await self.osm.async_hours(list(followed))
        except OsmError as err:
            self.last_error = str(err)
            _LOGGER.debug("OpenStreetMap (%s): the hours known are kept", err)
            self._read_later(READ_AGAIN)
            return
        self.last_error = None
        self.read_at = dt_util.utcnow()
        await self._store.async_save({"read_at": self.read_at.isoformat()})
        self._read_later(READ_EVERY)
        # Each change would load the place again (the update listener of the entry): once for all of them
        self.writing, changed = True, False
        for one, subentry in followed.items():
            # Asked now, even when the map has none
            data = {CONF_PHONE: "", **subentry.data}
            if found := read.get(one):
                if understood(found.hours):
                    data[CONF_HOURS] = found.hours
                # One typed by hand stays until the map has one
                if found.phone:
                    data[CONF_PHONE] = found.phone
                if found.position:
                    data[CONF_POSITION] = list(found.position)
            changed |= self.hass.config_entries.async_update_subentry(self.entry, subentry, data=data)
        self.writing = False
        if changed:
            self.hass.config_entries.async_schedule_reload(self.entry.entry_id)


def understood(hours: str) -> bool:
    """Can these hours be read?"""
    try:
        Hours.parse(hours)
    except HoursError:
        return False
    return True
