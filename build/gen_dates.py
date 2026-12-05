"""Snapshot calendar for the demo: every US business day from 30 April to 24 November 2026."""
import datetime as dt

START, END = dt.date(2026, 4, 30), dt.date(2026, 11, 24)
# US market holidays that fall inside the window (Independence Day 2026 is observed on Friday 3 July)
HOLIDAYS = {dt.date(2026, 5, 25), dt.date(2026, 6, 19), dt.date(2026, 7, 3), dt.date(2026, 9, 7)}


def business_days(start=START, end=END):
    """All weekdays between start and end (inclusive) that are not market holidays."""
    d, out = start, []
    while d <= end:
        if d.weekday() < 5 and d not in HOLIDAYS:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


DATES = business_days()
KEYS = [d.strftime('%Y%m%d') for d in DATES]
