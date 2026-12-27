"""Vedic Life Planning: birth charts and dasha timelines in plain Python.

Sidereal zodiac (Lahiri ayanamsa), whole-sign houses, nakshatras, Navamsa (D9)
and Vimshottari dasha. The astronomy uses Paul Schlyter's low-precision orbital
elements, including the main Moon, Jupiter and Saturn perturbations.
"""
import argparse
import json
from datetime import datetime, timedelta
from math import atan2, cos, degrees, hypot, radians, sin, sqrt, tan

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra",
         "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
    "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
    "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
    "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada",
    "Revati"]
DASHA = [("Ketu", 7), ("Venus", 20), ("Sun", 6), ("Moon", 10), ("Mars", 7),
         ("Rahu", 18), ("Jupiter", 16), ("Saturn", 19), ("Mercury", 17)]
PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
YEAR = 365.25
NAK = 360 / 27

# value and daily change of: node N, inclination i, perihelion w,
# semi-major axis a, eccentricity e, mean anomaly M
ELEMENTS = {
    "Sun": ((0, 0), (0, 0), (282.9404, 4.70935e-5), 1.0,
            (0.016709, -1.151e-9), (356.0470, 0.9856002585)),
    "Moon": ((125.1228, -0.0529538083), (5.1454, 0), (318.0634, 0.1643573223),
             60.2666, (0.0549, 0), (115.3654, 13.0649929509)),
    "Mercury": ((48.3313, 3.24587e-5), (7.0047, 5e-8), (29.1241, 1.01444e-5),
                0.387098, (0.205635, 5.59e-10), (168.6562, 4.0923344368)),
    "Venus": ((76.6799, 2.4659e-5), (3.3946, 2.75e-8), (54.8910, 1.38374e-5),
              0.72333, (0.006773, -1.302e-9), (48.0052, 1.6021302244)),
    "Mars": ((49.5574, 2.11081e-5), (1.8497, -1.78e-8), (286.5016, 2.92961e-5),
             1.523688, (0.093405, 2.516e-9), (18.6021, 0.5240207766)),
    "Jupiter": ((100.4542, 2.76854e-5), (1.3030, -1.557e-7),
                (273.8777, 1.64505e-5), 5.20256, (0.048498, 4.469e-9),
                (19.8950, 0.0830853001)),
    "Saturn": ((113.6634, 2.3898e-5), (2.4886, -1.081e-7),
               (339.3939, 2.97661e-5), 9.55475, (0.055546, -9.499e-9),
               (316.9670, 0.0334442282)),
}


def sind(x):
    return sin(radians(x))


def cosd(x):
    return cos(radians(x))


def day_number(utc):
    """Days since 2000 Jan 0.0 UT, the epoch of the orbital elements."""
    return (utc - datetime(1999, 12, 31)).total_seconds() / 86400


def elements(body, d):
    n, i, w, a, e, m = ELEMENTS[body]
    at = [c[0] + c[1] * d for c in (n, i, w, e, m)]
    return at[0], at[1], at[2], a, at[3], at[4] % 360


def orbit_xyz(body, d):
    n, i, w, a, e, m = elements(body, d)
    ecc = m + degrees(e * sind(m) * (1 + e * cosd(m)))
    for _ in range(20):
        ecc -= (ecc - degrees(e * sind(ecc)) - m) / (1 - e * cosd(ecc))
    x, y = a * (cosd(ecc) - e), a * sqrt(1 - e * e) * sind(ecc)
    r, u = hypot(x, y), degrees(atan2(y, x)) + w
    return (r * (cosd(n) * cosd(u) - sind(n) * sind(u) * cosd(i)),
            r * (sind(n) * cosd(u) + cosd(n) * sind(u) * cosd(i)),
            r * sind(u) * sind(i))


def moon_correction(d):
    n, _, w, _, _, mm = elements("Moon", d)
    _, _, ws, _, _, ms = elements("Sun", d)
    elong = n + w + mm - ms - ws
    f = w + mm
    return (-1.274 * sind(mm - 2 * elong) + 0.658 * sind(2 * elong)
            - 0.186 * sind(ms) - 0.059 * sind(2 * mm - 2 * elong)
            - 0.057 * sind(mm - 2 * elong + ms) + 0.053 * sind(mm + 2 * elong)
            + 0.046 * sind(2 * elong - ms) + 0.041 * sind(mm - ms)
            - 0.035 * sind(elong) - 0.031 * sind(mm + ms)
            - 0.015 * sind(2 * f - 2 * elong) + 0.011 * sind(mm - 4 * elong))


def giant_correction(body, d):
    mj, ms = elements("Jupiter", d)[5], elements("Saturn", d)[5]
    if body == "Jupiter":
        return (-0.332 * sind(2 * mj - 5 * ms - 67.6)
                - 0.056 * sind(2 * mj - 2 * ms + 21)
                + 0.042 * sind(3 * mj - 5 * ms + 21)
                - 0.036 * sind(mj - 2 * ms) + 0.022 * cosd(mj - ms)
                + 0.023 * sind(2 * mj - 3 * ms + 52)
                - 0.016 * sind(mj - 5 * ms - 69))
    return (0.812 * sind(2 * mj - 5 * ms - 67.6)
            - 0.229 * cosd(2 * mj - 4 * ms - 2)
            + 0.119 * sind(mj - 2 * ms - 3)
            + 0.046 * sind(2 * mj - 6 * ms - 69)
            + 0.014 * sind(mj - 3 * ms + 32))


def tropical_longitude(body, d):
    """Geocentric ecliptic longitude, equinox of date, in degrees."""
    if body == "Rahu":
        return elements("Moon", d)[0] % 360
    if body == "Ketu":
        return (elements("Moon", d)[0] + 180) % 360
    x, y, _ = orbit_xyz(body, d)
    lon = degrees(atan2(y, x))
    if body == "Sun":
        return lon % 360
    if body == "Moon":
        return (lon + moon_correction(d)) % 360
    if body in ("Jupiter", "Saturn"):
        r, lon = hypot(x, y), lon + giant_correction(body, d)
        x, y = r * cosd(lon), r * sind(lon)
    xs, ys, _ = orbit_xyz("Sun", d)
    return degrees(atan2(y + ys, x + xs)) % 360


def lahiri_ayanamsa(d):
    return 23.85306 + 50.2888 / 3600 * (d - 1.5) / YEAR


def ascendant(d, lat, lon):
    """Tropical longitude of the rising degree."""
    ramc = (280.46062 + 360.98564737 * (d - 1.5) + lon) % 360
    obliquity = 23.4393 - 3.563e-7 * d
    return degrees(atan2(cosd(ramc), -(sind(ramc) * cosd(obliquity)
                   + tan(radians(lat)) * sind(obliquity)))) % 360


def describe(lon):
    sign = int(lon // 30)
    return {"longitude": round(lon, 4), "sign": SIGNS[sign],
            "degree": round(lon - 30 * sign, 4),
            "nakshatra": NAKSHATRAS[int(lon // NAK)],
            "pada": int(lon % NAK // (NAK / 4)) + 1,
            "navamsa": SIGNS[int(lon // (30 / 9)) % 12]}


def vimshottari(moon_lon, birth):
    """Mahadashas from birth, each with its antardashas."""
    lord = int(moon_lon // NAK) % 9
    start = birth - timedelta(
        days=moon_lon % NAK / NAK * DASHA[lord][1] * YEAR)
    out = []
    for k in range(9):
        name, years = DASHA[(lord + k) % 9]
        end, sub_start, subs = start + timedelta(days=years * YEAR), start, []
        for j in range(9):
            sub, sub_years = DASHA[(lord + k + j) % 9]
            sub_end = sub_start + timedelta(
                days=years * sub_years / 120 * YEAR)
            if sub_end > birth:
                subs.append({"lord": sub,
                             "start": max(sub_start, birth).date().isoformat(),
                             "end": sub_end.date().isoformat()})
            sub_start = sub_end
        out.append({"lord": name, "start": max(start, birth).date().isoformat(),
                    "end": end.date().isoformat(), "antardashas": subs})
        start = end
    return out


def kundli(birth, utc_offset, lat, lon):
    """Chart for a naive local datetime; east and north are positive."""
    if not -66 <= lat <= 66:
        raise ValueError("latitude must be between -66 and 66 degrees")
    if not -180 <= lon <= 180:
        raise ValueError("longitude must be between -180 and 180 degrees")
    d = day_number(birth - timedelta(hours=utc_offset))
    ayanamsa = lahiri_ayanamsa(d)
    lagna = describe((ascendant(d, lat, lon) - ayanamsa) % 360)
    first = SIGNS.index(lagna["sign"])
    planets = {}
    for body in PLANETS + ["Rahu", "Ketu"]:
        info = describe((tropical_longitude(body, d) - ayanamsa) % 360)
        info["house"] = (SIGNS.index(info["sign"]) - first) % 12 + 1
        move = (tropical_longitude(body, d + 0.5)
                - tropical_longitude(body, d - 0.5) + 180) % 360 - 180
        info["retrograde"] = move < 0
        planets[body] = info
    return {"ayanamsa": round(ayanamsa, 4), "lagna": lagna, "planets": planets,
            "dashas": vimshottari(planets["Moon"]["longitude"], birth)}


def dms(x):
    minutes = int(x * 60)
    return f"{minutes // 60:02d}\u00b0{minutes % 60:02d}'"


def to_text(chart):
    row = "{:<8} {:<12} {:<7} {:>5}  {:<18} {:>4}  {:<12} {}"
    lines = [row.format("", "Sign", "Degree", "House", "Nakshatra", "Pada",
                        "Navamsa", "").rstrip()]
    for name, p in [("Lagna", chart["lagna"]), *chart["planets"].items()]:
        retro = p.get("retrograde") and name not in ("Rahu", "Ketu")
        lines.append(row.format(
            name, p["sign"], dms(p["degree"]), p.get("house", 1),
            p["nakshatra"], p["pada"], p["navamsa"],
            "R" if retro else "").rstrip())
    lines += ["", "Vimshottari mahadashas"]
    lines += [f"{m['lord']:<8} {m['start']} to {m['end']}"
              for m in chart["dashas"]]
    return "\n".join(lines)


def to_svg(chart):
    """North Indian chart: houses are fixed, numbers show the signs."""
    centres = [(200, 100), (100, 45), (45, 100), (100, 200), (45, 300),
               (100, 355), (200, 300), (300, 355), (355, 300), (300, 200),
               (355, 100), (300, 45)]
    first = SIGNS.index(chart["lagna"]["sign"])
    houses = {h: [] for h in range(1, 13)}
    houses[1].append("La")
    for name, p in chart["planets"].items():
        houses[p["house"]].append(name[:2])
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" '
           'font-family="sans-serif" text-anchor="middle">',
           '<rect width="400" height="400" fill="#fffdf7"/>',
           '<path d="M2 2H398V398H2ZM2 2L398 398M398 2L2 398'
           'M200 2L398 200L200 398L2 200Z" fill="none" stroke="#7a2e1d" '
           'stroke-width="2"/>']
    for h, (x, y) in enumerate(centres, 1):
        names = houses[h]
        rows = [names[i:i + 2] for i in range(0, len(names), 2)]
        top = y - 8 * len(rows)
        out.append(f'<text x="{x}" y="{top}" font-size="11" fill="#7a2e1d">'
                   f'{(first + h - 1) % 12 + 1}</text>')
        for i, r in enumerate(rows):
            out.append(f'<text x="{x}" y="{top + 17 * (i + 1)}" '
                       f'font-size="15" fill="#222">{" ".join(r)}</text>')
    return "\n".join(out + ["</svg>", ""])


def main():
    ap = argparse.ArgumentParser(description="Vedic Life Planning: birth chart and dasha timeline")
    ap.add_argument("date", help="birth date, YYYY-MM-DD")
    ap.add_argument("time", help="local birth time, HH:MM (24-hour)")
    ap.add_argument("--lat", type=float, required=True, help="north positive")
    ap.add_argument("--lon", type=float, required=True, help="east positive")
    ap.add_argument("--utc-offset", type=float, default=5.5,
                    help="hours ahead of UTC (default 5.5, India)")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--svg", metavar="FILE", help="also save a chart drawing")
    a = ap.parse_args()
    try:
        birth = datetime.strptime(f"{a.date} {a.time}", "%Y-%m-%d %H:%M")
        chart = kundli(birth, a.utc_offset, a.lat, a.lon)
    except ValueError as err:
        ap.error(str(err))
    print(json.dumps(chart, indent=2) if a.json else to_text(chart))
    if a.svg:
        with open(a.svg, "w", encoding="utf-8") as f:
            f.write(to_svg(chart))


if __name__ == "__main__":
    main()
