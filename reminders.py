"""Turn a list of upay or other reminders into a calendar (.ics) file."""
import hashlib
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def escape(text):
    for a, b in (("\\", "\\\\"), (";", "\\;"), (",", "\\,"), ("\n", "\\n")):
        text = text.replace(a, b)
    return text


def fold(line):
    """Calendar lines may be at most 75 bytes long."""
    out, part = [], ""
    for ch in line:
        if len((part + ch).encode()) > 74:
            out.append(part)
            part = " "
        part += ch
    return out + [part]


def utc(t):
    return t.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def event(item, zone):
    """One reminder, or one per week when "until" is given.

    Repeats are written out one by one in UTC, so clock changes are handled
    without needing a timezone block in the file.
    """
    hour, minute = map(int, item.get("time", "08:00").split(":"))
    first = date.fromisoformat(item["start"])
    last = date.fromisoformat(item.get("until", item["start"]))
    if last < first:
        raise ValueError(f"{item['title']}: until is before start")
    every = timedelta(weeks=int(item.get("every_weeks", 1)))
    if every <= timedelta(0):
        raise ValueError(f"{item['title']}: every_weeks must be 1 or more")
    title = item["title"]
    if item.get("label"):
        title = f"[{item['label'].upper()}] {title}"
    text = item.get("what", "")
    if item.get("alternate"):
        text += ("\n\nIf you have no mandir, idol or photo: "
                 + item["alternate"])
    if last > first:
        text += f"\n\nRuns {first:%d %b %Y} to {last:%d %b %Y}."
    day = first
    while day <= last:
        start = datetime(day.year, day.month, day.day, hour, minute,
                         tzinfo=zone)
        end = start + timedelta(minutes=int(item.get("minutes", 15)))
        uid = hashlib.sha1(f"{title}{day}".encode()).hexdigest()[:20]
        yield ["BEGIN:VEVENT", f"UID:{uid}@vedic-life-planning",
               f"DTSTAMP:{utc(datetime.now(timezone.utc))}",
               f"DTSTART:{utc(start)}", f"DTEND:{utc(end)}",
               "SUMMARY:" + escape(title),
               "DESCRIPTION:" + escape(text.strip()),
               "TRANSP:TRANSPARENT", "CLASS:PRIVATE", "BEGIN:VALARM",
               "ACTION:DISPLAY", "DESCRIPTION:Reminder",
               "TRIGGER:-PT10M", "END:VALARM", "END:VEVENT"]
        day += every


def to_ics(items, timezone_name):
    zone = ZoneInfo(timezone_name)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
             "PRODID:-//Vedic Life Planning//EN", "CALSCALE:GREGORIAN"]
    for item in items:
        for block in event(item, zone):
            lines += block
    lines.append("END:VCALENDAR")
    return "\r\n".join(p for line in lines for p in fold(line)) + "\r\n"
