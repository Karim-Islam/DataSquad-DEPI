"""Generate config/us_market_holidays.csv (NYSE full-day closures).

Rules: fixed-date holidays falling on Sunday move to Monday, on Saturday move to
Friday - except New Year's Day on a Saturday, which NYSE does not observe.
Support C: compare the output once with the official NYSE holiday page.
Usage: python tools/make_holidays.py 2024 2027
"""
import csv, sys
from datetime import date, timedelta
from pathlib import Path


def easter(y):  # Anonymous Gregorian algorithm
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(y, month, day)


def nth_weekday(y, m, weekday, n):  # weekday: Mon=0
    d = date(y, m, 1)
    d += timedelta(days=(weekday - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def last_weekday(y, m, weekday):
    d = date(y, m + 1, 1) - timedelta(days=1) if m < 12 else date(y, 12, 31)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def observed(d, allow_friday=True):
    if d.weekday() == 6:
        return d + timedelta(days=1)
    if d.weekday() == 5:
        return d - timedelta(days=1) if allow_friday else None
    return d


def holidays(y):
    out = [
        (observed(date(y, 1, 1), allow_friday=False), "New Year's Day"),
        (nth_weekday(y, 1, 0, 3), "Martin Luther King Jr. Day"),
        (nth_weekday(y, 2, 0, 3), "Presidents' Day"),
        (easter(y) - timedelta(days=2), "Good Friday"),
        (last_weekday(y, 5, 0), "Memorial Day"),
        (observed(date(y, 6, 19)), "Juneteenth"),
        (observed(date(y, 7, 4)), "Independence Day"),
        (nth_weekday(y, 9, 0, 1), "Labor Day"),
        (nth_weekday(y, 11, 3, 4), "Thanksgiving Day"),
        (observed(date(y, 12, 25)), "Christmas Day"),
    ]
    return [(d, n) for d, n in out if d is not None]


SPECIAL = [(date(2025, 1, 9), "National Day of Mourning (President Carter)")]

if __name__ == "__main__":
    y1, y2 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) == 3 else (2024, 2027)
    rows = sorted([r for y in range(y1, y2 + 1) for r in holidays(y)] +
                  [s for s in SPECIAL if y1 <= s[0].year <= y2])
    path = Path(__file__).resolve().parents[1] / "config" / "us_market_holidays.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["holiday_date", "holiday_name"])
        for d, n in rows:
            w.writerow([d.isoformat(), n])
    print(f"Wrote {len(rows)} holidays to {path}")
