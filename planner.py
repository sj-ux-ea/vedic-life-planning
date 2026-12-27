"""Vedic Life Planning: reports and timing tools on the command line.

Birth details are read from a JSON file, so they stay out of the code.
"""
import argparse
import csv
import json
import re
import sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import reminders
import report
import timing
import varshphal
from vedic_chart import SIGNS, dasha_rows, kundli


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def parse_degree(text):
    """"Cancer 3:59:10" or "Cancer 3 59 10" to a longitude."""
    m = re.fullmatch(r"\s*([A-Za-z]+)\s+(\d+)(?:[:\s](\d+))?(?:[:\s](\d+))?\s*",
                     text)
    if not m or m[1].title() not in SIGNS:
        raise ValueError(f"cannot read the degree {text!r}, "
                         'write it like "Cancer 3:59:10"')
    deg, minute, sec = (int(x or 0) for x in m.groups()[1:])
    if deg > 29 or minute > 59 or sec > 59:
        raise ValueError(f"{text!r} is outside the sign")
    return SIGNS.index(m[1].title()) * 30 + deg + minute / 60 + sec / 3600


class Person:
    def __init__(self, path):
        p = read_json(path)
        self.name = p.get("name", "Birth chart")
        self.birth = datetime.fromisoformat(p["birth"])
        self.offset = p.get("utc_offset", 5.5)
        self.lat, self.lon = p["lat"], p["lon"]
        self.node = p.get("node", "true")
        if self.node not in ("true", "mean"):
            raise ValueError('node must be "true" or "mean"')
        self.places = {p.get("birthplace", "Birthplace"): (self.lat, self.lon)}
        home = p.get("home")
        if home:
            self.places[home["name"]] = (home["lat"], home["lon"])
        self.home = home
        self.chart = kundli(self.birth, self.offset, self.lat, self.lon,
                            self.node)
        self.reference = {k: parse_degree(v)
                          for k, v in p.get("reference", {}).items()}
        # an astrologer's Moon degree, when given, sets the dasha dates
        self.moon = self.reference.get(
            "Moon", self.chart["planets"]["Moon"]["longitude"])

    @property
    def utc(self):
        return self.birth - timedelta(hours=self.offset)


def span(a):
    since = datetime.fromisoformat(a.since)
    return since, since + timedelta(days=365.25 * a.years)


def cmd_report(a):
    p = Person(a.person)
    since, until = span(a)
    returns = varshphal.next_returns(p.utc, p.chart, p.places, 3, since,
                                     p.node)
    html = report.build(p.name, p.birth, p.offset, p.chart, returns, since,
                        until, a.levels, p.moon)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Saved {a.out}")


def cmd_dashas(a):
    p = Person(a.person)
    since, until = span(a)
    out = csv.writer(sys.stdout)
    out.writerow(["Mahadasha", "Antardasha", "Pratyantar", "Sookshma",
                  "Prana"][:a.levels] + ["Start", "End"])
    for lords, start, end in dasha_rows(p.moon, p.birth, since, until,
                                        a.levels):
        out.writerow(lords + [f"{start:%d %b %Y %H:%M}",
                              f"{end:%d %b %Y %H:%M}"])


def cmd_months(a):
    p = Person(a.person)
    since, until = span(a)
    if "Moon" in p.reference:
        p.chart["planets"]["Moon"]["longitude"] = p.moon
    for month, items in timing.months(p.birth, p.chart, since, until,
                                      p.node).items():
        print(f"\n{datetime.strptime(month, '%Y-%m'):%B %Y}")
        for when, text in items:
            print(f"  {when:%d %b}  {text}")


def cmd_days(a):
    p = Person(a.person)
    place = p.home or {"lat": p.lat, "lon": p.lon}
    zone = ZoneInfo(place.get("timezone", "Asia/Kolkata"))
    for d in timing.days(p.chart, date.fromisoformat(a.since), a.count,
                         place["lat"], place["lon"], zone):
        if a.clear and d["cautions"]:
            continue
        start, end = d["rahu_kaal"]
        print(f"{d['date']:%a %d %b %Y}  Moon {d['moon_sign']} "
              f"(house {d['moon_house']}), {d['nakshatra']}, tithi "
              f"{d['tithi']}, Rahu Kaal {start:%H:%M}-{end:%H:%M}  "
              + "; ".join(d["notes"] + ["avoid: " + c for c in d["cautions"]]))


def cmd_birthtime(a):
    p = Person(a.person)
    events = [(datetime.fromisoformat(e["date"]), e["event"])
              for e in read_json(a.events)]
    for r in timing.birth_time_check(p.birth, p.offset, p.lat, p.lon, events,
                                     a.window, p.node):
        print(f"\n{r['lagna']} lagna, born {r['from']:%H:%M} to "
              f"{r['to']:%H:%M}")
        for e in r["events"]:
            print(f"  {e['date']:%b %Y}  {e['event']}")
            for x in e["lords"]:
                rules = ", ".join(map(str, x["rules"])) or "none"
                print(f"    {x['lord']:<8} rules house {rules}; "
                      f"sits in {x['sits_in']}")


def cmd_compare(a):
    p = Person(a.person)
    if not p.reference:
        raise ValueError('add a "reference" list of degrees to the file')
    print(f"{'':<8} {'Difference':>12}")
    for name, ref in p.reference.items():
        here = (p.chart["lagna"] if name == "Lagna"
                else p.chart["planets"][name])["longitude"]
        gap = ((here - ref + 180) % 360 - 180) * 60
        note = "  check this one" if abs(gap) > 5 else ""
        print(f"{name:<8} {gap:>+8.1f} min{note}")


def cmd_reminders(a):
    text = reminders.to_ics(read_json(a.list), a.timezone)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"Saved {text.count('BEGIN:VEVENT')} reminders to {a.out}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)

    def add(name, func, text, person=True):
        s = sub.add_parser(name, help=text)
        s.set_defaults(func=func)
        if person:
            s.add_argument("person", help="JSON file with birth details")
        return s

    today = date.today().isoformat()
    for name, func, text, years in (
            ("report", cmd_report, "printable page: chart, solar returns, "
             "dashas", 1),
            ("dashas", cmd_dashas, "dasha dates as CSV", 5),
            ("months", cmd_months, "transits and dashas month by month", 1)):
        s = add(name, func, text)
        s.add_argument("--from", dest="since", default=today)
        s.add_argument("--years", type=float, default=years)
        if name != "months":
            s.add_argument("--levels", type=int, default=5,
                           choices=range(1, 6))
        if name == "report":
            s.add_argument("--out", default="report.html")
    s = add("days", cmd_days, "Moon, tithi and Rahu Kaal for each day")
    s.add_argument("--from", dest="since", default=today)
    s.add_argument("--count", type=int, default=30)
    s.add_argument("--clear", action="store_true",
                   help="show only days without a caution")
    s = add("birthtime", cmd_birthtime, "compare lagnas using life events")
    s.add_argument("events", help='JSON list of {"date", "event"}')
    s.add_argument("--window", type=int, default=30, help="minutes each way")
    add("compare", cmd_compare, "compare with another program's degrees")
    s = add("reminders", cmd_reminders, "make a calendar file", person=False)
    s.add_argument("list", help="JSON list of reminders")
    s.add_argument("--timezone", default="Asia/Kolkata")
    s.add_argument("--out", default="reminders.ics")
    a = ap.parse_args(argv)
    try:
        a.func(a)
    except (KeyError, ValueError, OSError) as err:
        ap.error(f"missing {err}" if isinstance(err, KeyError) else str(err))


if __name__ == "__main__":
    main()
