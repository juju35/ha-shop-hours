"""Opening hours, in the syntax of the `opening_hours` tag of OpenStreetMap. Pure functions, without Home Assistant.

What is read is the part shops use: months, dates, weeks, weekdays, public holidays, times, `off` and `24/7`. What is
not (sunrise, school holidays, an end left open) is refused rather than guessed: wrong hours are worse than none.
"""

from __future__ import annotations

import re
from calendar import monthrange
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta, tzinfo

DAY = 24 * 60
# How far the next opening is looked for: a shop of the seaside sleeps for months.
HORIZON = 400
MAX_LENGTH = 1000

WEEKDAYS = ("mo", "tu", "we", "th", "fr", "sa", "su")
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")

TOKEN = re.compile(
    r"\s*(?:(?P<always>24/7)|(?P<time>\d{1,2}:\d{2})|(?P<year>\d{4})(?!\d)|(?P<number>\d{1,2})(?!\d)"
    r"|(?P<comment>\"[^\"]*\")|(?P<word>[a-z]+)|(?P<mark>[-,:/\[\]]))",
    re.IGNORECASE,
)

# Minutes from the midnight its day starts with; the end goes past 24 hours when the shop closes after midnight.
type Span = tuple[int, int]


class HoursError(ValueError):
    """Hours that are not understood."""


@dataclass(frozen=True)
class Dates:
    """From a day of the year to another, of any year unless told."""

    first: tuple[int, int]
    last: tuple[int, int]
    first_year: int | None = None
    last_year: int | None = None

    def has(self, day: date) -> bool:
        """Is this day one of them?"""
        here = (day.month, day.day)
        if self.first_year is not None and self.last_year is not None:
            return (self.first_year, *self.first) <= (day.year, *here) <= (self.last_year, *self.last)
        if self.first <= self.last:
            return self.first <= here <= self.last
        return here >= self.first or here <= self.last


@dataclass(frozen=True)
class Rule:
    """One rule: which days, and the hours of those days (none: closed)."""

    spans: tuple[Span, ...]
    off: bool = False
    dates: tuple[Dates, ...] = ()
    weeks: frozenset[int] | None = None
    # A weekday, and which one of the month (0: every one; -1: the last).
    weekdays: frozenset[tuple[int, int]] | None = None
    holidays: bool = False
    # Written after a comma: its hours join those of the rules before.
    joins: bool = False

    def _dated(self, day: date) -> bool:
        if self.dates and not any(dates.has(day) for dates in self.dates):
            return False
        return self.weeks is None or day.isocalendar().week in self.weeks

    def tells_holiday(self, day: date) -> bool:
        """Is this rule about the public holidays, and about this day were it one?"""
        return self.holidays and self._dated(day)

    def has(self, day: date, holiday: bool) -> bool:
        """Is this rule about this day?"""
        if not self._dated(day):
            return False
        if holiday and self.holidays:
            return True
        if self.weekdays is None:
            return not self.holidays
        nth = (day.day - 1) // 7 + 1
        from_end = -((monthrange(day.year, day.month)[1] - day.day) // 7 + 1)
        return any((day.weekday(), which) in self.weekdays for which in (0, nth, from_end))


class _Reader:
    """Reads the tokens of a text one after the other."""

    def __init__(self, text: str) -> None:
        self.tokens: list[tuple[str, str]] = []
        at = 0
        text = text.strip()
        while at < len(text):
            found = TOKEN.match(text, at)
            if not found or not found.lastgroup:
                raise HoursError(f"not understood: {text[at : at + 20]}")
            self.tokens.append((found.lastgroup, found.group(found.lastgroup).lower()))
            at = found.end()
        self.at = 0

    def peek(self, ahead: int = 0) -> tuple[str, str]:
        """The token to come."""
        at = self.at + ahead
        return self.tokens[at] if at < len(self.tokens) else ("", "")

    def take(self, kind: str, *values: str) -> str | None:
        """The next token if it is one of these, None otherwise."""
        found, value = self.peek()
        if found != kind or (values and value not in values):
            return None
        self.at += 1
        return value

    def need(self, kind: str, *values: str) -> str:
        """The next token, which has to be one of these."""
        if (value := self.take(kind, *values)) is None:
            raise HoursError(f"not understood: {self.peek()[1] or 'the end'}")
        return value


def _time(text: str) -> int:
    hours, minutes = (int(part) for part in text.split(":"))
    if minutes > 59 or hours * 60 + minutes > 2 * DAY:
        raise HoursError(f"not a time: {text}")
    return hours * 60 + minutes


def _times(read: _Reader) -> tuple[Span, ...]:
    """Times between two hours: `09:00-12:30,14:00-19:00`."""
    spans: list[Span] = []
    while (first := read.take("time")) is not None:
        start = _time(first)
        read.need("mark", "-")
        end = _time(read.need("time"))
        if start >= DAY:
            raise HoursError(f"not a time: {first}")
        spans.append((start, end if end > start else end + DAY))
        if read.peek() != ("mark", ",") or read.peek(1)[0] != "time":
            break
        read.take("mark")
    return tuple(spans)


def _day_of(month: int, number: str | None, last: bool) -> tuple[int, int]:
    longest = monthrange(2024, month)[1]
    day = int(number) if number else longest if last else 1
    if not 1 <= day <= longest:
        raise HoursError(f"not a day: {number}")
    return month, day


def _dates(read: _Reader) -> tuple[Dates, ...]:
    """Months and dates: `Jul-Aug`, `Dec 24-26`, `2027 Jan 12`."""
    found: list[Dates] = []
    month: int | None = None
    while True:
        year = read.take("year")
        if (name := read.take("word", *MONTHS)) is not None:
            month = MONTHS.index(name) + 1
        elif year:
            # A year alone, or several
            until = read.take("mark", "-") and read.need("year")
            found.append(Dates((1, 1), (12, 31), int(year), int(until or year)))
            if not read.take("mark", ","):
                break
            continue
        elif month is None or read.peek()[0] != "number":
            break
        number = read.take("number")
        first = _day_of(month, number, last=False)
        last, last_year = _day_of(month, number, last=True), year
        if read.take("mark", "-"):
            last_year = read.take("year") or year
            if (name := read.take("word", *MONTHS)) is not None:
                month = MONTHS.index(name) + 1
                last = _day_of(month, read.take("number"), last=True)
            else:
                last = _day_of(month, read.need("number"), last=True)
        first_year = int(year) if year else None
        until_year = int(last_year) if last_year else None
        if (first_year is None) != (until_year is None):
            raise HoursError("a year is missing")
        if first_year is not None and first_year == until_year and last < first:
            until_year += 1
        found.append(Dates(first, last, first_year, until_year))
        if read.peek() != ("mark", ",") or (read.peek(1)[0] == "word" and read.peek(1)[1] not in MONTHS):
            break
        read.take("mark")
    return tuple(found)


def _weeks(read: _Reader) -> frozenset[int] | None:
    """Weeks of the year: `week 1-53/2`."""
    if not read.take("word", "week"):
        return None
    weeks: set[int] = set()
    while True:
        first = int(read.need("number"))
        last = int(read.need("number")) if read.take("mark", "-") else first
        step = int(read.need("number")) if read.take("mark", "/") else 1
        if not (1 <= first <= last <= 53 and step):
            raise HoursError("not a week")
        weeks.update(range(first, last + 1, step))
        if read.peek() != ("mark", ",") or read.peek(1)[0] != "number":
            return frozenset(weeks)
        read.take("mark")


def _nths(read: _Reader) -> list[int]:
    """Which ones of the month: `[1,3]`, `[-1]`."""
    nths: list[int] = []
    while True:
        sign = -1 if read.take("mark", "-") else 1
        nth = sign * int(read.need("number"))
        if not 1 <= abs(nth) <= 5:
            raise HoursError("not a week of the month")
        nths.append(nth)
        if not read.take("mark", ","):
            read.need("mark", "]")
            return nths


def _weekdays(read: _Reader) -> tuple[frozenset[tuple[int, int]] | None, bool]:
    """Weekdays and public holidays: `Mo-Fr,PH`, `Sa[1]`."""
    days: set[tuple[int, int]] = set()
    holidays = False
    while (name := read.take("word", *WEEKDAYS, "ph")) is not None:
        if name == "ph":
            holidays = True
        else:
            first = WEEKDAYS.index(name)
            if read.take("mark", "-"):
                last = WEEKDAYS.index(read.need("word", *WEEKDAYS))
                days.update(((first + n) % 7, 0) for n in range((last - first) % 7 + 1))
            elif read.take("mark", "["):
                days.update((first, nth) for nth in _nths(read))
            else:
                days.add((first, 0))
        if read.peek() != ("mark", ",") or read.peek(1)[1] not in (*WEEKDAYS, "ph"):
            break
        read.take("mark")
    return (frozenset(days) if days else None), holidays


def _rules(text: str) -> Iterator[Rule]:
    """What is between two semicolons: a rule, and those that join it after a comma."""
    read = _Reader(text)
    joins = False
    while read.peek()[0]:
        start = read.at
        if read.take("always"):
            weeks, days, holidays, dates = None, None, False, ()
            spans, off = ((0, DAY),), False
        else:
            dates = _dates(read)
            read.take("mark", ":")
            weeks = _weeks(read)
            read.take("mark", ":")
            days, holidays = _weekdays(read)
            if start != read.at:
                read.take("mark", ":")
            spans = _times(read)
            off = read.take("word", "off", "closed") is not None
            if not off and read.take("word", "open") and not spans:
                spans = ((0, DAY),)
            # Hours on appointment only ("by appointment"): nobody can just walk in
            if read.take("comment") and not spans:
                off = True
            if not spans and not off:
                raise HoursError(f"not understood: {read.peek()[1] or 'no hours'}")
        yield Rule(spans, off, dates, weeks, days, holidays, joins)
        if not read.peek()[0]:
            return
        read.need("mark", ",")
        joins = True


def _without(spans: list[Span], out: tuple[Span, ...]) -> list[Span]:
    for start, end in out:
        spans = [part for a, b in spans for part in ((a, min(b, start)), (max(a, end), b)) if part[0] < part[1]]
    return spans


def _joined(spans: list[Span]) -> tuple[Span, ...]:
    """In order, those that touch made one."""
    joined: list[Span] = []
    for start, end in sorted(spans):
        if joined and start <= joined[-1][1]:
            joined[-1] = (joined[-1][0], max(end, joined[-1][1]))
        else:
            joined.append((start, end))
    return tuple(joined)


@dataclass(frozen=True)
class Hours:
    """The opening hours of a shop."""

    rules: tuple[Rule, ...]

    @classmethod
    def parse(cls, text: str) -> Hours:
        """Read them; raises HoursError when a part is not understood."""
        if len(text) > MAX_LENGTH:
            raise HoursError("too long")
        # After "||", what to say when the rest does not tell: nothing to open by.
        text = re.sub(r"[‐-―−]", "-", text).split("||")[0]
        rules = [rule for part in text.split(";") if part.strip() for rule in _rules(part)]
        if not any(rule.spans and not rule.off for rule in rules):
            raise HoursError("never open")
        return cls(tuple(rules))

    @property
    def always(self) -> bool:
        """Open day and night, holidays included."""
        return all(rule == Rule(((0, DAY),)) for rule in self.rules)

    def tells_holiday(self, day: date) -> bool:
        """Do the hours say what happens on a public holiday?"""
        return self.always or any(rule.tells_holiday(day) for rule in self.rules)

    def spans(self, day: date, holiday: bool = False) -> tuple[Span, ...]:
        """When it opens on a day: a rule takes the place of those before it, unless it joins them."""
        rules = self.rules
        if holiday and any(rule.tells_holiday(day) for rule in rules):
            # Wherever it is written, "PH off" is about the holidays: the weekdays no longer count
            rules = tuple(rule for rule in rules if rule.holidays or (rule.dates and rule.weekdays is None))
        spans: list[Span] = []
        for rule in rules:
            if not rule.has(day, holiday):
                continue
            if rule.off:
                spans = _without(spans, rule.spans) if rule.spans else []
            else:
                spans = [*(spans if rule.joins else ()), *rule.spans]
        return _joined(spans)


@dataclass(frozen=True)
class Unusual:
    """Days with other hours than usual: none, or some."""

    first: date
    last: date
    spans: tuple[Span, ...] = ()

    @classmethod
    def parse(cls, text: str) -> Unusual:
        """`2027-01-12`, `2027-08-01/2027-08-21`, `2027-12-24 09:00-17:00`."""
        days, _, times = text.strip().partition(" ")
        try:
            first, last = (date.fromisoformat(day) for day in (days.split("/") * 2)[:2])
        except ValueError as err:
            raise HoursError(f"not a date: {days}") from err
        read = _Reader(times)
        spans = _times(read)
        if last < first or read.peek()[0]:
            raise HoursError(f"not understood: {text}")
        return cls(first, last, _joined(list(spans)))


@dataclass(frozen=True)
class Day:
    """What a day is made of."""

    date: date
    spans: tuple[Span, ...]
    holiday: str | None = None
    exceptional: bool = False
    # A public holiday the hours say nothing about: they may not be right.
    unsure: bool = False


@dataclass(frozen=True)
class Plan:
    """The hours of a shop with what changes them: the days told apart and the public holidays."""

    hours: Hours
    exceptions: tuple[Unusual, ...] = ()
    closed_on_holidays: bool = False
    holiday: Callable[[date], str | None] = field(default=lambda _: None)

    def day(self, day: date) -> Day:
        """The hours of a day."""
        name = self.holiday(day)
        for told in self.exceptions:
            if told.first <= day <= told.last:
                return Day(day, told.spans, name, exceptional=True)
        spans = self.hours.spans(day, name is not None)
        if name is None or self.hours.tells_holiday(day):
            return Day(day, spans, name)
        if self.closed_on_holidays:
            return Day(day, (), name)
        return Day(day, spans, name, unsure=bool(spans))

    def _openings(self, now: datetime, zone: tzinfo) -> Iterator[tuple[datetime, datetime | None]]:
        """The times it is open, from yesterday on (a bar closes after midnight), those that touch made one."""
        start = end = None
        today = now.astimezone(zone).date()
        for n in range(-1, HORIZON):
            midnight = datetime.combine(today + timedelta(days=n), datetime.min.time())
            for span in self.day(midnight.date()).spans:
                opens, closes = (_at(midnight, minutes, zone) for minutes in span)
                if start and end and opens <= end:
                    end = max(closes, end)
                    continue
                if start and end:
                    yield start, end
                start, end = opens, closes
        if start and end:
            # Open until the last day looked at: no end in sight
            yield start, None if end.astimezone(zone).date() >= today + timedelta(days=HORIZON) else end

    def state(self, now: datetime, zone: tzinfo) -> tuple[bool, datetime | None]:
        """Is it open, and when does that change? None: not in sight."""
        for start, end in self._openings(now, zone):
            if now < start:
                return False, start
            if end is None or now < end:
                return True, end
        return False, None


def _at(midnight: datetime, minutes: int, zone: tzinfo) -> datetime:
    """An hour of the clock on the wall, the days the clocks change too."""
    return (midnight + timedelta(minutes=minutes)).replace(tzinfo=zone).astimezone(UTC)
