# Shop Hours Integration — Agent Context

## Purpose
Which shops are open, until when, and when they open again. The hours are typed or found on OpenStreetMap (Overpass API,
no key), worked out locally. Ships its own Lovelace cards, served by the integration.

## Architecture

```
custom_components/shop_hours/
├── __init__.py        # Setup; serves the cards; loads a place again when a shop or an option changes
├── hours.py           # Pure functions: the `opening_hours` syntax, the unusual days, the next change
├── osm.py             # The Overpass client, its two questions, the kinds of shops
├── holidays.py        # The public holidays, by the `holidays` library Home Assistant uses too
├── coordinator.py     # ShopHours (entry.runtime_data): the shops every minute, their hours once a week
├── entity.py          # The device of a shop
├── binary_sensor.py   # Open or not; its attributes (not recorded) are what the cards show. No device class: a shop is not a door of the home
├── sensor.py          # The next change
├── event.py           # opened, closed, opening_soon, closing_soon
├── config_flow.py     # The place, its options, and a subentry for each shop
├── diagnostics.py     # Settings and hours, no place, no name
├── const.py           # Constants, VERSION
└── frontend/shop-hours-card.js   # Assembled from src/shop-hours-card/, not committed
```

## Rules
- A place is a config entry, a shop a **subentry**: its hours, its unusual days, its identifier on OpenStreetMap.
- `hours.py` refuses what it does not read (`HoursError`): sunrise, `SH`, an open end. Wrong hours are worse than none.
- `PH` rules win on a public holiday wherever they are written; without one, `Day.unsure` tells it to the cards.
- Times past midnight go beyond 24 hours ("26:00") and belong to the day they start on.
- The next change is worked out again only when it is reached or when the day changes.
- `requirements` takes a range for `holidays`: Home Assistant pins an exact version of it itself.
- The weekly reading takes the phone number with the hours, in the same question; it never erases one. The
  shops added before 1.2.0 (no `phone` in their data) make it come at once, a single time: it then leaves one, even empty.
- The position of a shop comes with the same reading. Its attribute is `position`, never `latitude` and `longitude`: with
  these, Home Assistant would put the shop on its map.
- A weekly reading can change every shop at once: the place is loaded again once (`writing`).
- The favourite is kept in the browser (`store.js`), by the `shops` option: the cards of the same shops share it.
- A new kind needs its tags in `KINDS` of `osm.py`, its name in every translation (integration and cards), its icon in
  `core.js` and its front in `scene-art.js` (tests check them).
- The errors of aiohttp hold the address asked, which may hold a key: `osm.py` replaces them (`from None`).
- A search that meets a busy server (429, 5xx, a connection cut) is asked again twice at most (`PAUSES`), within
  `TIMEOUT` overall; any other answer is final. The weekly reading is not: it comes back after
  `READ_AGAIN`.
- The drawings of the cards are images of their own (`picture`): the ids of their patterns never meet.

## Release
The version is in `manifest.json`, `const.py` and `SHOP_HOURS_CARD_VERSION`; see `CLAUDE.md`.
