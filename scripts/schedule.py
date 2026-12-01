#!/usr/bin/env python3
"""Decide what Milton should publish on a given Monday.

Usage: python3 scripts/schedule.py [YYYY-MM-DD]   (defaults to today, Europe/Berlin)

Prints one of: pre-meeting | post-meeting | regular | skip
followed by a short reason and the relevant meeting date.

Rules
- pre-meeting : the Monday of the week of a monetary policy meeting (decision on Thursday)
- post-meeting: the first Monday after a meeting decision
- regular     : every two weeks otherwise — runs when the last published edition is
                at least 14 days old, unless next Monday is a pre-meeting Monday
                (then we wait one week and publish the pre-meeting edition instead)
- skip        : anything else (including any non-Monday)
"""
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load():
    cal = json.loads((ROOT / "data/calendar.json").read_text())
    hist = json.loads((ROOT / "data/history.json").read_text())
    meetings = sorted(dt.date.fromisoformat(d) for d in cal["meetings"])
    editions = sorted(dt.date.fromisoformat(e["date"]) for e in hist["editions"])
    return meetings, editions


def monday_of(d):
    return d - dt.timedelta(days=d.weekday())


def decide(today, meetings, editions):
    if today.weekday() != 0:
        return "skip", "not a Monday", None
    for m in meetings:
        if monday_of(m) == today:
            return "pre-meeting", "Monday of meeting week", m
    for m in meetings:
        if m < today <= m + dt.timedelta(days=7):
            return "post-meeting", "first Monday after the decision", m
    upcoming = [m for m in meetings if m > today]
    nxt = upcoming[0] if upcoming else None
    last = max([e for e in editions if e < today], default=None)
    if nxt and monday_of(nxt) == today + dt.timedelta(days=7):
        return "skip", "pre-meeting edition is next Monday", nxt
    if last is None or (today - last).days >= 14:
        return "regular", f"last edition {last} is 14+ days old", nxt
    return "skip", f"last edition {last} is less than 14 days old", nxt


if __name__ == "__main__":
    if len(sys.argv) > 1:
        today = dt.date.fromisoformat(sys.argv[1])
    else:
        try:
            from zoneinfo import ZoneInfo
            today = dt.datetime.now(ZoneInfo("Europe/Berlin")).date()
        except Exception:
            today = dt.date.today()
    meetings, editions = load()
    kind, why, m = decide(today, meetings, editions)
    print(kind)
    print(f"reason: {why}")
    print(f"meeting: {m}")
