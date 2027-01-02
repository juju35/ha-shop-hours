# Changelog

## 1.3.1 - 2027-01-02

### Fixes

- A click under a card that folds no longer moves the page
- Opened from the last shops of a long list, the week of a shop shows whole

## 1.3.0 - 2027-01-02

### Features

- **The way to a shop**: a *Directions* button on its week opens the route in Google Maps. The shops already added from OpenStreetMap, and still followed, get theirs at the next weekly reading; a shop typed by hand has none
- **A favourite**: a star on the week of a shop puts it first in the list, in this browser
- The distance of each shop, beside its name and on its week
- The sensor of a shop tells where it is in a new attribute, `position` (latitude, longitude)

### Fixes

- Opened from the end of a long list, the week of a shop shows on the screen instead of at the top of the card
- A weekly reading that changes several shops loads them again once, not once for each

## 1.2.1 - 2027-01-01

### Fixes

- The shops added before 1.2.0 get their phone number a minute after the update, in a single question, instead of waiting for their next weekly reading

## 1.2.0 - 2027-01-01

### Features

- **The phone number of a shop**, called at a tap on its week: taken from OpenStreetMap when it is there, or typed in the settings of the shop. It is an attribute of the sensor too (`phone`). The shops already added get theirs at the next weekly reading

## 1.1.0 - 2027-01-01

### Features

- Without any shop yet, the cards keep their illustrated header and offer a button to add one, instead of a line of text that looked like an error
- The mini card takes the whole width of a section by default, instead of half of it; a width already set on the dashboard is kept

## 1.0.1 - 2027-01-01

### Fixes

- The search for a shop no longer fails now and then with "OpenStreetMap does not answer": when the server is busy or cuts the connection, the question is asked again, twice at most
- A search that fails writes its reason to the log
- A shop is no longer taken for a door or a window of the home: its sensor has no `opening` device class any more, so security panels, alarms and cards that look for openings leave it alone. It still reads *Open* or *Closed*

## 1.0.0 - 2027-01-01

### Features

- First version: which of your shops are open, until when, and when they open again
- **Shops found around your home** on OpenStreetMap, by kind and by name, or typed by hand; the hours of those found are read again once a week
- Public holidays of your country and region, and **unusual days** of your own: closed for the holidays, other hours on Christmas Eve
- For each shop: open or closed, the next change, and an event for automations when it opens, closes, or is about to
- `custom:shop-hours-card`: the hours of the day of every shop on a bar, with the time it is, and the week of each at a tap
- `custom:shop-hours-mini-card`: the header alone, with a detail button to the full card
- Illustrated header: a street with a house for each shop, or the front of a single one; 18 kinds of shops, shutters that go down when they close, by day and by night
- `animations: false` keeps a card still
