# ha-shop-hours

<!-- ha-marketplace:exclude-start -->
[![Marketplace](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![HACS Validation](https://github.com/juju35/ha-shop-hours/actions/workflows/hacs.yml/badge.svg)](https://github.com/juju35/ha-shop-hours/actions/workflows/hacs.yml)
[![Validate](https://github.com/juju35/ha-shop-hours/actions/workflows/validate.yml/badge.svg)](https://github.com/juju35/ha-shop-hours/actions/workflows/validate.yml)
[![Lint](https://github.com/juju35/ha-shop-hours/actions/workflows/lint.yml/badge.svg)](https://github.com/juju35/ha-shop-hours/actions/workflows/lint.yml)
[![Release](https://img.shields.io/github/v/release/juju35/ha-shop-hours)](https://github.com/juju35/ha-shop-hours/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/juju35/ha-shop-hours/blob/main/LICENSE)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/julienstep9)
<!-- ha-marketplace:exclude-end -->

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/custom_components/shop_hours/brand/icon.png" alt="Shop Hours" width="120"></p>

<p align="center">💛 <b>Free and open source.</b> Support my work with a coffee or a <a href="https://github.com/juju35/ha-shop-hours">star on GitHub ⭐</a><br>
<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="36"></a></p>

Home Assistant integration that answers **"is it still open?"**: the opening hours of your shops, found on [OpenStreetMap](https://www.openstreetmap.org) or typed by hand, with Lovelace cards included. Open or closed, until when, the public holidays, and an event before a shop closes.

[![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-shop-hours&category=integration)

| Card | Type | What it shows |
|---|---|---|
| [Shop Hours](#full-card) | `custom:shop-hours-card` | The hours of the day of every shop on a bar, and the week of each at a tap |
| [Shop Hours mini](#mini-card) | `custom:shop-hours-mini-card` | The street of your shops, or the front of a single one, with a detail button to the full card |

| Your shops today | The week of one |
|---|---|
| <picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-dark.png"><img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card.png" alt="The shops of the day" width="400"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-week-dark.png"><img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-week.png" alt="The week of a shop" width="400"></picture> |

## Features

- **Your shops, found around your home**: pick them from OpenStreetMap by kind or by name, with their hours; or type the hours yourself
- **Open or closed, and until when**: a sensor for each shop, with the time of its next change
- **Its phone number**, called at a tap, when OpenStreetMap has it or when you type it
- **The way there**: a button opens the route in Google Maps, for the shops found on OpenStreetMap
- **Distance** from your home, beside the name of each shop found on the map
- **Favourite**: a star puts a shop first in the list, in this browser
- **Before it is too late**: an event when a shop opens or closes, and some time before (30 minutes, or as you choose)
- **Public holidays** of your country and region. When the hours of a shop say nothing about them, the card warns that they may differ, unless you tell that it closes
- **Unusual days**: two weeks of holidays, a day closed, other hours on Christmas Eve
- **The hours of the day on a bar**, lunch break included, with the time it is; the seven days to come at a tap
- **Illustrated header**: a street with a house for each of your first four shops, or a large front when there is only one. Its shutter starts to go down when it closes soon, its lights are on at night with a dark theme
- **18 kinds of shops**, each with its front and its goods: bakery, supermarket, greengrocer, butcher, pharmacy, health, restaurant, café, hairdresser, clothes, books, florist, hardware, post office, bank, recycling, town hall and others
- `custom:shop-hours-card` and `custom:shop-hours-mini-card`, **shipped with the integration** and loaded automatically, with a visual editor
- **No account, no key**. Several places can be followed
- English, French, German, Spanish, Serbian (Cyrillic and Latin), Italian, Dutch, Portuguese, Polish, Romanian, Danish, Swedish, Bulgarian, Russian, Ukrainian, Hungarian, Slovak, Czech, Slovenian, Latvian and Greek

> [!NOTE]
> The hours on OpenStreetMap are written by volunteers: some are out of date. When you find a mistake, correct it [on the map](https://www.openstreetmap.org), for everyone, or in the shop's settings, for you.

## Prerequisites

- Home Assistant 2025.8 or later
- An Internet connection to look for shops, and to read their hours again once a week. Hours typed by hand need none

<!-- ha-marketplace:exclude-start -->
## Installation

### Via the Marketplace (recommended)

Click the button below to add the repository directly:

[![Add to the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-shop-hours&category=integration)

Then click **Install** and restart Home Assistant.

Or manually:

1. Open **Settings → Marketplace → Add from link** (top right; this needs a GitHub account connected)
2. Add `https://github.com/juju35/ha-shop-hours` — Type: **Integration**
3. Open **Shop Hours** and click **Install**
4. Restart Home Assistant

The cards are **part of the integration**: at startup they are added to the dashboard resources (`/shop_hours_static/shop-hours-card.js`, module). After an install or an update, restart Home Assistant and refresh the browser (clear the companion app cache if needed).

If your dashboards are in YAML mode, the cards are loaded on every page without going through the resources.

### Manual

1. Download `shop_hours.zip` from the [latest release](https://github.com/juju35/ha-shop-hours/releases/latest) (the repository alone does not hold the built cards)
2. Unzip it into `/config/custom_components/shop_hours/`
3. Restart Home Assistant
<!-- ha-marketplace:exclude-end -->

## Configuration

### Integration

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=shop_hours)

1. **Settings → Devices & services → Add integration → Shop Hours**: a name and a place, your home by default.
2. On the page of the integration, **Add a shop**, once for each:
   - **Find it on OpenStreetMap**: a kind, a part of its name, how far to look (3 km by default, up to 20). Pick it in the list, check its hours and its phone number.
   - **Type its opening hours**: for a shop that is not on the map.
3. **Configure**: how long before a change the event is sent (30 minutes by default), the country and region of the public holidays, and the OpenStreetMap server.

The hours, the phone number and the position of a shop found on the map are read again once a week. Correct one of them, and the shop is no longer followed: what you typed stays. A number added where the map has none changes nothing to that.

A shop is changed or removed from its menu (⋮), on the same page.

#### Opening hours

They are written as on OpenStreetMap, days in English:

| Hours | What they mean |
|---|---|
| `Mo-Fr 09:00-12:30,14:00-19:00; Sa 09:00-12:30` | With a lunch break, Saturday morning, closed on Sunday |
| `Mo-Sa 08:30-20:30; PH off` | Closed on public holidays (`PH`) |
| `Mo-Su,PH 07:00-13:00` | Every day, public holidays too |
| `Fr,Sa 18:00-02:00` | Until two in the morning |
| `Apr-Oct: Mo-Su 10:00-19:00; Nov-Mar: Sa,Su 10:00-17:00` | By season |
| `Mo-Fr 09:00-18:00; Dec 24-26 off` | Closed on some dates |
| `Sa[1] 10:00-12:00` | The first Saturday of the month; `[-1]` for the last |
| `24/7` | Always open |

Sunrise, school holidays (`SH`) and hours without an end (`18:00+`) are not understood: the form tells it, and you can type others.

#### Unusual days

One by one, in the settings of a shop; they come before everything else:

| Day | What it means |
|---|---|
| `2027-01-12` | Closed that day |
| `2027-08-01/2027-08-21` | Closed from one day to the other, both included |
| `2027-12-24 09:00-17:00` | Other hours that day |

#### OpenStreetMap server

The shops are asked to a public [Overpass](https://wiki.openstreetmap.org/wiki/Overpass_API) server, `overpass.private.coffee`, run by volunteers: once for each search, then **once a week for all your shops together**. Another server, yours or one with a key, can be set in the options. Your place is sent **rounded to about a kilometre**, over HTTPS, and only for a search.

### Cards

Add the **Shop Hours** card from the card picker: every option is in the visual editor. In YAML:

```yaml
type: custom:shop-hours-card
```

```yaml
type: custom:shop-hours-mini-card
```

Every option, at its default:

```yaml
type: custom:shop-hours-card
title: Shops
shops: []
show_title: true
show_subtitle: true
illustration: true
illustration_theme: auto
animations: true
```

| Option | Type | Default | Description |
|---|---|---|---|
| `shops` | list | all of them | Both: the sensors of the shops to show, in this order. Without it, the open ones come first, the first to close on top. The favourite comes before them all |
| `title` | string | Shops (translated), or the name of a single shop | Both: title of the card |
| `show_title` | boolean | `true` | Both: show the title |
| `show_subtitle` | boolean | `true` | Both: the lines under the title |
| `illustration` | boolean | `true` | Both: the illustrated header |
| `illustration_theme` | string | `auto` | Both: `auto` (Home Assistant's theme), `day` or `night` |
| `animations` | boolean | `true` | Both: `false` keeps this card still |
| `zoom` | boolean | `true` | Mini card: the detail button |
| `language` | string | Home Assistant's | Both: force a language of the card |

A single shop, by its front:

```yaml
type: custom:shop-hours-mini-card
shops:
  - binary_sensor.market_bakery
```

### Entities

The names below are for a shop called *Market Bakery*, in English; the ids follow the language of Home Assistant.

| Entity | What it gives |
|---|---|
| `binary_sensor.market_bakery` | On while it is open; its attributes `phone`, `distance` (in metres) and `position` (latitude, longitude) come from OpenStreetMap when the shop was found there |
| `sensor.market_bakery_next_change` | When it closes, or opens again |
| `event.market_bakery_opening_hours` | `opened`, `closed`, `opening_soon` or `closing_soon`; its attribute `at` is the time of the change |

```yaml
automation:
  - alias: The bakery closes soon and there is no bread
    triggers:
      - trigger: state
        entity_id: event.market_bakery_opening_hours
        not_from: unavailable
    conditions:
      - condition: state
        entity_id: event.market_bakery_opening_hours
        attribute: event_type
        state: closing_soon
      - condition: state
        entity_id: input_boolean.bread_needed
        state: "on"
    actions:
      - action: notify.mobile_app_phone
        data:
          message: The bakery closes at {{ as_timestamp(state_attr('event.market_bakery_opening_hours', 'at')) | timestamp_custom('%H:%M') }}
```

### Diagnostics

**Settings → Devices & services → Shop Hours → ⋮ → Download diagnostics** gives the settings and the hours. The place, the names of the shops, their phone numbers, their distances, their positions and the address of the server are left out: the file can be attached to an issue.

## Screenshots

### Animations

6-second loops. With `prefers-reduced-motion`, or `animations: false`, everything stays still.

The street: the cloud drifts, the lamp of the shop that closes soon blinks.

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/street.gif" alt="the street" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/street-dark.gif" alt="the street, dark theme" width="400"> |

A single shop: the sign on its door sways.

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/shop.gif" alt="the front of a shop" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/shop-dark.gif" alt="the front of a shop, dark theme" width="400"> |

### Full card

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card.png" alt="the card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-dark.png" alt="the card, dark theme" width="400"> |

The week of a shop:

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-week.png" alt="the week of a shop" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-week-dark.png" alt="the week of a shop, dark theme" width="400"> |

A public holiday the hours do not speak of:

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-unsure.png" alt="a public holiday" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-unsure-dark.png" alt="a public holiday, dark theme" width="400"> |

A single shop:

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-one.png" alt="a single shop" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-one-dark.png" alt="a single shop, dark theme" width="400"> |

Classic header (`illustration: false`):

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-classic.png" alt="classic header" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/card-classic-dark.png" alt="classic header, dark theme" width="400"> |

### Mini card

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card.png" alt="mini card" width="380"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-dark.png" alt="mini card, dark theme" width="380"> |

The open shops close soon:

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-soon.png" alt="shops closing soon" width="380"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-soon-dark.png" alt="shops closing soon, dark theme" width="380"> |

All closed:

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-closed.png" alt="all closed" width="380"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-closed-dark.png" alt="all closed, dark theme" width="380"> |

On a public holiday:

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-holiday.png" alt="public holiday" width="380"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-holiday-dark.png" alt="public holiday, dark theme" width="380"> |

Without any shop yet, a button leads to the integration to add one:

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-empty.png" alt="no shop yet" width="380"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-empty-dark.png" alt="no shop yet, dark theme" width="380"> |

A single shop: open, closing soon, closed, on a public holiday:

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-one.png" alt="a shop open" width="380"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-one-dark.png" alt="a shop open, dark theme" width="380"> |

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-one-soon.png" alt="a shop closing soon" width="380"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-one-soon-dark.png" alt="a shop closing soon, dark theme" width="380"> |

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-one-closed.png" alt="a shop closed" width="380"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-one-closed-dark.png" alt="a shop closed, dark theme" width="380"> |

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-one-holiday.png" alt="a shop on a public holiday" width="380"> | <img src="https://raw.githubusercontent.com/juju35/ha-shop-hours/main/screenshots/mini-card-one-holiday-dark.png" alt="a shop on a public holiday, dark theme" width="380"> |

## How it works

- The hours are worked out in Home Assistant, every minute: nothing is asked to the Internet to know whether a shop is open.
- **On a public holiday**, what the hours say about them (`PH`) counts first. When they say nothing, a shop follows its usual hours and the card tells that they may differ; with *Closed on public holidays* in its settings, it is closed.
- **Once a week**, the hours of the shops found on OpenStreetMap are read again. Hours that are gone, or no longer understood, leave those known in place. Hours you corrected are not replaced, until you turn *Keep up with OpenStreetMap* on again.
- **Directions** open Google Maps, which then knows the shop you go to. Nothing is sent to it before you tap the button. A shop typed by hand has no position, so no button.
- When the server does not answer, it is asked again six hours later.
- "Soon" is not sent again after a restart.

To debug:

```yaml
logger:
  logs:
    custom_components.shop_hours: debug
```

## Development

```bash
npm ci
node scripts/build-frontend.mjs   # src/shop-hours-card/ → custom_components/shop_hours/frontend/
node --test test/*.test.mjs
pip install -r requirements_test.txt
pytest
pre-commit run -a
```

The source of the cards is split into ES modules in `src/shop-hours-card/`, assembled into a single script that is not committed. The captures are rendered by the **Screenshots** workflow on the branch of a pull request: never edit them by hand.

### Releasing

1. Set the same version in `custom_components/shop_hours/manifest.json`, `custom_components/shop_hours/const.py` (`VERSION`) and `src/shop-hours-card/core.js` (`SHOP_HOURS_CARD_VERSION`), and add its section to `CHANGELOG.md`
2. Merge the pull request
3. Run the **Release** workflow by hand: it publishes the version of `main` with `shop_hours.zip`

## Translations

The integration and its cards follow the language of Home Assistant:

| Language | Code |
|---|---|
| French | `fr` |
| English | `en` |
| German | `de` |
| Spanish | `es` |
| Italian | `it` |
| Dutch | `nl` |
| Portuguese | `pt` |
| Polish | `pl` |
| Serbian (Cyrillic) | `sr` |
| Serbian (Latin) | `sr-Latn` |
| Romanian | `ro` |
| Danish | `da` |
| Swedish | `sv` |
| Bulgarian | `bg` |
| Russian | `ru` |
| Ukrainian | `uk` |
| Hungarian | `hu` |
| Slovak | `sk` |
| Czech | `cs` |
| Slovenian | `sl` |
| Latvian | `lv` |
| Greek | `el` |

Brazilian Portuguese (`pt-BR`): the integration has its own texts; the cards use the European Portuguese ones.

Contributions for additional languages are welcome!

## License

[MIT](https://github.com/juju35/ha-shop-hours/blob/main/LICENSE)

The opening hours come from [OpenStreetMap](https://www.openstreetmap.org/copyright), © OpenStreetMap contributors, under the [ODbL](https://opendatacommons.org/licenses/odbl/) licence.

## Support

If you find this project useful, you can support its development:

<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="50"></a>
