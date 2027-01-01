"""The public holidays of a country, by the library Home Assistant uses itself."""

from __future__ import annotations

from datetime import date

import holidays as library


def holidays_of(country: str | None, province: str | None, language: str, years: range) -> dict[date, str]:
    """The holidays of these years and their names, in a language when the country has them in it."""
    if not country:
        return {}
    try:
        found = library.country_holidays(country, subdiv=province or None, years=years)
        names = getattr(found, "supported_languages", ()) or ()
        spoken = next((name for name in names if name == language or name[:2] == language[:2]), None)
        if spoken:
            found = library.country_holidays(country, subdiv=province or None, years=years, language=spoken)
    except (NotImplementedError, KeyError):
        return {}
    return dict(found.items())


def provinces_of(country: str | None) -> dict[str, str]:
    """The regions of a country with their own holidays: their code and their name."""
    if not country or country not in (known := library.list_supported_countries(include_aliases=False)):
        return {}
    found = library.country_holidays(country)
    names = {code: name for name, code in (getattr(found, "subdivisions_aliases", None) or {}).items()}
    return {code: names.get(code, code) for code in known[country]}
