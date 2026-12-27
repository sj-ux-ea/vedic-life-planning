"""Timing tools: month-by-month transits, day finder, birth-time check."""
from datetime import datetime, timedelta, timezone
from math import acos, asin, degrees

from vedic_chart import (LORDS, NAK, NAKSHATRAS, SIGNS, cosd, dasha_rows,
                         day_number, describe, kundli, lahiri_ayanamsa,
                         moon_latitude, node_longitude, sidereal, sind,
                         sun_longitude, tropical_longitude)

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
            "Saturday", "Sunday"]
# which eighth of the day is Rahu Kaal, Monday first
RAHU_KAAL = [2, 7, 5, 6, 4, 3, 8]
SLOW = ["Sun", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu"]


def signed(x):
    return (x + 180) % 360 - 180


def house_from(sign, lagna):
    return (SIGNS.index(sign) - SIGNS.index(lagna)) % 12 + 1


def bisect(test, low, high):
    """Moment between low and high when test() turns true."""
    for _ in range(30):
        mid = low + (high - low) / 2
        low, high = (low, mid) if test(mid) else (mid, high)
    return high


def speed(body, utc):
    d = day_number(utc)
    return signed(tropical_longitude(body, d + 0.05)
                  - tropical_longitude(body, d - 0.05))


def transits(since, until, lagna, node="true"):
    """Sign changes, retrograde stations and eclipses, in date order (UTC)."""
    out, day = [], timedelta(days=1)

    def sign(body, t):
        return int(sidereal(body, day_number(t), node) // 30)

    def phase(t):
        d = day_number(t)
        return (tropical_longitude("Moon", d) - sun_longitude(d)) % 360

    t = since
    while t < until:
        nxt = t + day
        for body in SLOW:
            # the true node wobbles, so follow the mean node for sign changes
            if body == "Rahu":
                def sg(x):
                    d = day_number(x)
                    return int(((node_longitude(d, "mean") - lahiri_ayanamsa(d))
                                % 360) // 30)
            else:
                def sg(x, b=body):
                    return sign(b, x)
            before, after = sg(t), sg(nxt)
            if before != after:
                when = bisect(lambda m: sg(m) != before, t, nxt)
                name = SIGNS[after]
                out.append((when, f"{body} enters {name}, house "
                                  f"{house_from(name, lagna)}"))
            if body in ("Sun", "Rahu"):
                continue
            back = speed(body, t) < 0
            if back != (speed(body, nxt) < 0):
                when = bisect(lambda m: (speed(body, m) < 0) != back, t, nxt)
                out.append((when, f"{body} turns "
                                  f"{'direct' if back else 'retrograde'}"))
        for angle, kind, limit in ((0, "Solar", 1.5), (180, "Lunar", 1.0)):
            a, b = signed(phase(t) - angle), signed(phase(nxt) - angle)
            if a < 0 <= b and b - a < 30:
                when = bisect(lambda m: signed(phase(m) - angle) >= 0, t, nxt)
                if abs(moon_latitude(day_number(when))) < limit:
                    body = "Sun" if kind == "Solar" else "Moon"
                    name = SIGNS[sign(body, when)]
                    out.append((when, f"{kind} eclipse in {name}, house "
                                      f"{house_from(name, lagna)}"))
        t = nxt
    return sorted(e for e in out if since <= e[0] < until)


def months(birth, natal, since, until, node="true"):
    """Transits and pratyantars grouped by month. Facts, not predictions."""
    moon = natal["planets"]["Moon"]["longitude"]
    found = [(t, text) for t, text in
             transits(since, until, natal["lagna"]["sign"], node)]
    for names, start, _ in dasha_rows(moon, birth, since, until, 3):
        if since <= start < until:
            found.append((start, " - ".join(names) + " begins"))
    out = {}
    for t, text in sorted(found):
        out.setdefault(t.strftime("%Y-%m"), []).append((t, text))
    return out


def sunrise_sunset(date, lat, lon):
    """UTC sunrise and sunset, good to a couple of minutes."""
    noon = datetime(date.year, date.month, date.day, 12) \
        - timedelta(hours=lon / 15)
    d = day_number(noon)
    s = sun_longitude(d)
    decl = degrees(asin(sind(s) * sind(23.4393)))
    b = 360 / 365 * (date.timetuple().tm_yday - 81)
    equation = 9.87 * sind(2 * b) - 7.53 * cosd(b) - 1.5 * sind(b)
    x = (sind(-0.833) - sind(lat) * sind(decl)) / (cosd(lat) * cosd(decl))
    if not -1 <= x <= 1:
        raise ValueError("the Sun does not rise and set on this date here")
    half = timedelta(hours=degrees(acos(x)) / 15)
    transit = noon - timedelta(minutes=equation)
    return transit - half, transit + half


def rahu_kaal(date, lat, lon):
    rise, sunset = sunrise_sunset(date, lat, lon)
    part = (sunset - rise) / 8
    start = rise + part * (RAHU_KAAL[date.weekday()] - 1)
    return start, start + part


def days(natal, first, count, lat, lon, zone):
    """Facts about each day at 9 am local time, with traditional cautions.

    zone is a tzinfo, such as zoneinfo.ZoneInfo("Asia/Kolkata").
    """
    lagna = natal["lagna"]["sign"]
    birth_nak = int(natal["planets"]["Moon"]["longitude"] // NAK)
    out = []
    for k in range(count):
        date = first + timedelta(days=k)
        local = datetime(date.year, date.month, date.day, 9, tzinfo=zone)
        utc = local.astimezone(timezone.utc).replace(tzinfo=None)
        d = day_number(utc)
        moon = describe(sidereal("Moon", d))
        tithi = int((sidereal("Moon", d) - sidereal("Sun", d)) % 360 // 12) + 1
        house = house_from(moon["sign"], lagna)
        tara = (NAKSHATRAS.index(moon["nakshatra"]) - birth_nak) % 9 + 1
        rk = [t.replace(tzinfo=timezone.utc).astimezone(zone)
              for t in rahu_kaal(date, lat, lon)]
        cautions = []
        if house in (6, 8, 12):
            cautions.append(f"Moon in house {house}")
        if tara in (3, 5, 7):
            cautions.append("difficult tara")
        if tithi == 30:
            cautions.append("Amavasya")
        elif (tithi - 1) % 15 + 1 in (4, 9, 14):
            cautions.append("Rikta tithi")
        if speed("Mercury", utc) < 0:
            cautions.append("Mercury retrograde")
        notes = []
        if date.weekday() == 3 and moon["nakshatra"] == "Pushya":
            notes.append("Guru Pushya")
        out.append({"date": date, "weekday": WEEKDAYS[date.weekday()],
                    "moon_sign": moon["sign"], "moon_house": house,
                    "nakshatra": moon["nakshatra"], "tara": tara,
                    "tithi": tithi, "rahu_kaal": rk, "notes": notes,
                    "cautions": cautions})
    return out


def birth_time_check(birth, utc_offset, lat, lon, events, window=30,
                     node="true"):
    """Compare the possible lagnas around a birth time using real events.

    events is a list of (datetime, text). For each lagna found within the
    window (in minutes) this gives the houses ruled and occupied by the
    dasha lords running at each event. Judging the fit is left to you.
    """
    ranges = []
    for step in range(-window, window + 1):
        t = birth + timedelta(minutes=step)
        sign = kundli(t, utc_offset, lat, lon, node)["lagna"]["sign"]
        if not ranges or ranges[-1]["lagna"] != sign:
            ranges.append({"lagna": sign, "from": t, "to": t})
        ranges[-1]["to"] = t
    for item in ranges:
        inside = min(max(birth, item["from"]), item["to"])
        chart = kundli(inside, utc_offset, lat, lon, node)
        moon = chart["planets"]["Moon"]["longitude"]
        item["events"] = []
        for when, text in events:
            names = next(dasha_rows(moon, inside, when,
                                    when + timedelta(seconds=1), 3))[0]
            item["events"].append({
                "event": text, "date": when,
                "lords": [{"lord": n,
                           "rules": [house_from(SIGNS[i], item["lagna"])
                                     for i in range(12) if LORDS[i] == n],
                           "sits_in": chart["planets"][n]["house"]}
                          for n in names]})
    return ranges
