"""The opening hours: what is read, what is refused, when it opens next."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.shop_hours.hours import Hours, HoursError, Plan, Unusual

PARIS = ZoneInfo("Europe/Paris")
MON, TUE, SAT, SUN = date(2027, 1, 11), date(2027, 1, 12), date(2027, 1, 9), date(2027, 1, 10)


def spans(text: str, day: date = MON, holiday: bool = False) -> str:
    shown = [f"{a // 60}:{a % 60:02}-{b // 60}:{b % 60:02}" for a, b in Hours.parse(text).spans(day, holiday)]
    return ",".join(shown)


@pytest.mark.parametrize(
    ("text", "day", "expected"),
    [
        ("Mo-Fr 09:00-12:30,14:00-19:00; Sa 09:00-12:30", MON, "9:00-12:30,14:00-19:00"),
        ("Mo-Fr 09:00-12:30,14:00-19:00; Sa 09:00-12:30", SAT, "9:00-12:30"),
        ("Mo-Fr 09:00-12:30,14:00-19:00; Sa 09:00-12:30", SUN, ""),
        # A rule takes the place of those before, a comma adds to them
        ("Mo-Su 09:00-18:00; Mo 14:00-18:00", MON, "14:00-18:00"),
        ("Mo-Su 09:00-12:00, Mo 14:00-18:00", MON, "9:00-12:00,14:00-18:00"),
        ("Mo-Fr 09:00-12:00, Sa 10:00-12:00", SAT, "10:00-12:00"),
        ("Mo-Su 09:00-18:00; Mo off", MON, ""),
        ("Mo-Su 09:00-18:00; Mo 12:00-14:00 off", MON, "9:00-12:00,14:00-18:00"),
        ("24/7", SUN, "0:00-24:00"),
        ("24/7; Su off", SUN, ""),
        ("09:00-18:00", SUN, "9:00-18:00"),
        ("Fr-Mo 18:00-02:00", MON, "18:00-26:00"),
        ("Fr-Mo 18:00-02:00", TUE, ""),
        ("Mo,We,Fr 9:00-12:00", MON, "9:00-12:00"),
        ("mo-fr 09:00 – 12:00 , 14:00 – 18:00", MON, "9:00-12:00,14:00-18:00"),
        ("Mo[2] 09:00-12:00", MON, "9:00-12:00"),
        ("Mo[1,3] 09:00-12:00", MON, ""),
        ("Su[-1] 09:00-12:00", date(2027, 1, 31), "9:00-12:00"),
        ("Su[-1] 09:00-12:00", date(2027, 1, 24), ""),
        ("Su[-2] 09:00-12:00", date(2027, 1, 24), "9:00-12:00"),
        ("Apr-Oct: Mo-Su 10:00-19:00; Nov-Mar: Mo-Su 10:00-17:00", MON, "10:00-17:00"),
        ("Apr-Oct: Mo-Su 10:00-19:00; Nov-Mar: Mo-Su 10:00-17:00", date(2027, 10, 31), "10:00-19:00"),
        ("Mo-Su 10:00-17:00; Dec 24-26,Jan 11 off", MON, ""),
        ("Mo-Su 10:00-17:00; Dec 24-Jan 2 off", date(2027, 1, 2), ""),
        ("Mo-Su 10:00-17:00; Dec 24-Jan 2 off", date(2027, 1, 3), "10:00-17:00"),
        ("Mo-Su 10:00-17:00; 2027 Jan 11 off", MON, ""),
        ("Mo-Su 10:00-17:00; 2027 Jan 11 off", date(2028, 1, 11), "10:00-17:00"),
        ("Mo-Su 10:00-17:00; 2026 Dec 24-2027 Jan 20 off", MON, ""),
        ("2026 Mo-Su 10:00-17:00", MON, ""),
        ("week 2-52/2 Mo 10:00-17:00", MON, "10:00-17:00"),
        ("week 1-53/2 Mo 10:00-17:00", MON, ""),
        ('Mo-Fr 09:00-12:00 "ring the bell"', MON, "9:00-12:00"),
        ('Tu 09:00-12:00; Mo "by appointment"', MON, ""),
        ('Mo 09:00-12:00 || "call us"', MON, "9:00-12:00"),
        ("Mo open; Tu 09:00-10:00", MON, "0:00-24:00"),
    ],
)
def test_the_hours_of_a_day(text: str, day: date, expected: str) -> None:
    assert spans(text, day) == expected


def test_public_holidays() -> None:
    usual = "Mo-Sa 09:00-19:00"
    assert spans(f"{usual}; PH off", holiday=True) == ""
    # Written first it counts too: nobody means that the holidays are open after all
    assert spans(f"PH off; {usual}", holiday=True) == ""
    assert spans(f"{usual}; PH 10:00-12:00", holiday=True) == "10:00-12:00"
    assert spans(f"{usual}; PH 10:00-12:00") == "9:00-19:00"
    assert spans("Mo-Su,PH 09:00-18:00", holiday=True) == "9:00-18:00"
    assert spans("Su,PH 09:00-12:00; Mo-Sa 08:00-20:00", holiday=True) == "9:00-12:00"
    assert spans("24/7", holiday=True) == "0:00-24:00"
    assert [Hours.parse(t).tells_holiday(MON) for t in (usual, f"{usual}; PH off", "24/7")] == [False, True, True]


@pytest.mark.parametrize(
    "text",
    [
        "",
        "off",
        "Mo-Fr",
        "9h-12h",
        "Mo-Fr 09:00",
        "Mo-Fr 09:00-",
        "sunrise-sunset",
        "Mo-Fr 09:00-18:00+",
        "SH 09:00-12:00",
        "Mo-Fr 09:00-12:00; SH off",
        "Mo-Fr 25:00-26:00",
        "Mo-Fr 09:75-12:00",
        "Mo[9] 09:00-12:00",
        "Feb 31 09:00-12:00",
        "week 60 09:00-12:00",
        "week 1-9/0 09:00-12:00",
        "Mo-Fr 09:00-12:00 blah",
        "lundi 09:00-12:00",
        "PH Mo 09:00-12:00",
        "Mo 09:00-12:00 " * 100,
    ],
)
def test_what_is_not_understood_is_refused(text: str) -> None:
    with pytest.raises(HoursError):
        Hours.parse(text)


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=PARIS)


def state(plan: Plan, now: str) -> tuple[bool, str | None]:
    is_open, change = plan.state(at(now), PARIS)
    return is_open, change and f"{change.astimezone(PARIS):%Y-%m-%d %H:%M}"


def test_the_next_change() -> None:
    plan = Plan(Hours.parse("Mo-Sa 09:00-12:30,14:00-19:00"))
    assert state(plan, "2027-01-09 08:59") == (False, "2027-01-09 09:00")
    assert state(plan, "2027-01-09 09:00") == (True, "2027-01-09 12:30")
    assert state(plan, "2027-01-09 12:30") == (False, "2027-01-09 14:00")
    assert state(plan, "2027-01-09 19:00") == (False, "2027-01-11 09:00")


def test_after_midnight_and_without_a_break() -> None:
    bar = Plan(Hours.parse("Fr,Sa 18:00-02:00"))
    assert state(bar, "2027-01-10 01:30") == (True, "2027-01-10 02:00")
    assert state(bar, "2027-01-10 02:00") == (False, "2027-01-15 18:00")
    weekend = Plan(Hours.parse("Sa,Su 00:00-24:00"))
    assert state(weekend, "2027-01-09 12:00") == (True, "2027-01-11 00:00")
    assert state(Plan(Hours.parse("24/7")), "2027-01-09 12:00") == (True, None)


def test_far_away_or_never_again() -> None:
    assert state(Plan(Hours.parse("Jul-Aug 10:00-19:00")), "2027-01-09 12:00") == (False, "2027-07-01 10:00")
    assert state(Plan(Hours.parse("2026 10:00-19:00")), "2027-01-09 12:00") == (False, None)


def test_the_days_the_clocks_change() -> None:
    plan = Plan(Hours.parse("Su 01:00-09:00"))
    for day, hours in (("2027-03-28", 7), ("2027-10-31", 9)):
        _, change = plan.state(at(f"{day} 01:00"), PARIS)
        assert change is not None
        assert (change - at(f"{day} 01:00").astimezone(ZoneInfo("UTC"))).total_seconds() == hours * 3600


def test_unusual_days_and_holidays() -> None:
    usual = Hours.parse("Mo-Sa 09:00-19:00")
    told = (Unusual.parse("2027-01-12"), Unusual.parse("2027-01-13/2027-01-14 10:00-12:00"))
    plan = Plan(usual, told, holiday=lambda day: "Fête" if day == date(2027, 1, 15) else None)
    days = [plan.day(date(2027, 1, n)) for n in (11, 12, 13, 15)]
    assert [(d.spans, d.exceptional, d.unsure) for d in days] == [
        (((540, 1140),), False, False),
        ((), True, False),
        (((600, 720),), True, False),
        # A holiday the hours do not speak of
        (((540, 1140),), False, True),
    ]
    assert Plan(usual, closed_on_holidays=True, holiday=plan.holiday).day(date(2027, 1, 15)).spans == ()
    assert state(plan, "2027-01-11 19:00") == (False, "2027-01-13 10:00")


@pytest.mark.parametrize(
    "text",
    [
        "",
        "tomorrow",
        "2027-02-30",
        "2027-01-12/2027-01-10",
        "2027-01-12 9h",
        "2027-01-12 off",
    ],
)
def test_an_unusual_day_not_understood(text: str) -> None:
    with pytest.raises(HoursError):
        Unusual.parse(text)
