"""Vedic Life Planning: birth charts and dasha timelines in plain Python.

Sidereal zodiac (Lahiri ayanamsa), whole-sign houses, nakshatras, Navamsa (D9)
and Vimshottari dasha. The planets use Paul Schlyter's low-precision orbital
elements. The Sun and Moon use longer series from Jean Meeus, because solar
returns and dasha dates are very sensitive to them.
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
LORDS = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus",
         "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
EXALTED = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3,
           "Venus": 11, "Saturn": 6}
COMBUST = {"Moon": 12, "Mars": 17, "Mercury": 14, "Jupiter": 11,
           "Venus": 10, "Saturn": 15}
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


# Moon longitude terms (Meeus, Astronomical Algorithms, chapter 47):
# multiples of D, M, M', F and the size in millionths of a degree
MOON_TERMS = [
    (0, 0, 1, 0, 6288774), (2, 0, -1, 0, 1274027), (2, 0, 0, 0, 658314),
    (0, 0, 2, 0, 213618), (0, 1, 0, 0, -185116), (0, 0, 0, 2, -114332),
    (2, 0, -2, 0, 58793), (2, -1, -1, 0, 57066), (2, 0, 1, 0, 53322),
    (2, -1, 0, 0, 45758), (0, 1, -1, 0, -40923), (1, 0, 0, 0, -34720),
    (0, 1, 1, 0, -30383), (2, 0, 0, -2, 15327), (0, 0, 1, 2, -12528),
    (0, 0, 1, -2, 10980), (4, 0, -1, 0, 10675), (0, 0, 3, 0, 10034),
    (4, 0, -2, 0, 8548), (2, 1, -1, 0, -7888), (2, 1, 0, 0, -6766),
    (1, 0, -1, 0, -5163), (1, 1, 0, 0, 4987), (2, -1, 1, 0, 4036),
    (2, 0, 2, 0, 3994), (4, 0, 0, 0, 3861), (2, 0, -3, 0, 3665),
    (0, 1, -2, 0, -2689), (2, 0, -1, 2, -2602), (2, -1, -2, 0, 2390),
    (1, 0, 1, 0, -2348), (2, -2, 0, 0, 2236), (0, 1, 2, 0, -2120),
    (0, 2, 0, 0, -2069), (2, -2, -1, 0, 2048), (2, 0, 1, -2, -1773),
    (2, 0, 0, 2, -1595), (4, -1, -1, 0, 1215), (0, 0, 2, 2, -1110)]
# seconds by which dynamical time leads UT
DELTA_T = [(1900, -3), (1920, 21), (1940, 24), (1950, 29), (1960, 33),
           (1970, 40), (1980, 50.5), (1990, 57), (2000, 64), (2010, 66),
           (2020, 69.4), (2050, 75)]


def centuries(d):
    """Julian centuries from J2000 in dynamical time."""
    year = 2000 + (d - 1.5) / YEAR
    lag = DELTA_T[0][1] if year < 1900 else DELTA_T[-1][1]
    for (y0, t0), (y1, t1) in zip(DELTA_T, DELTA_T[1:]):
        if y0 <= year < y1:
            lag = t0 + (t1 - t0) * (year - y0) / (y1 - y0)
    return (d - 1.5 + lag / 86400) / 36525


def sun_longitude(d):
    t = centuries(d) + 1  # from 1900, the epoch of this series
    m = 358.47583 + 35999.04975 * t - 0.00015 * t * t
    lon = (279.69668 + 36000.76892 * t + 0.0003025 * t * t
           + (1.91946 - 0.004789 * t) * sind(m)
           + (0.020094 - 0.0001 * t) * sind(2 * m) + 0.000293 * sind(3 * m)
           + 0.00134 * cosd(153.23 + 22518.7541 * t)
           + 0.00154 * cosd(216.57 + 45037.5082 * t)
           + 0.00200 * cosd(312.69 + 32964.3577 * t)
           + 0.00179 * sind(350.74 + 445267.1142 * t)
           + 0.00178 * sind(231.19 + 20.20 * t))
    return (lon - 0.00569) % 360


def moon_arguments(d):
    t = centuries(d)
    return (218.3164477 + 481267.88123421 * t,   # mean longitude
            297.8501921 + 445267.1114034 * t,    # D, distance from the Sun
            357.5291092 + 35999.0502909 * t,     # M, Sun's anomaly
            134.9633964 + 477198.8675055 * t,    # M', Moon's anomaly
            93.2720950 + 483202.0175233 * t)     # F, distance from the node


def moon_longitude(d):
    mean, dd, m, mm, f = moon_arguments(d)
    t = centuries(d)
    ecc = 1 - 0.002516 * t
    total = 3958 * sind(119.75 + 131.849 * t) + 1962 * sind(mean - f) \
        + 318 * sind(53.09 + 479264.290 * t)
    for a, b, c, e, size in MOON_TERMS:
        total += size * ecc ** abs(b) * sind(a * dd + b * m + c * mm + e * f)
    return (mean + total / 1e6) % 360


def moon_latitude(d):
    """Good to about 0.05 degrees, enough to spot eclipses."""
    _, dd, _, mm, f = moon_arguments(d)
    return (5.128 * sind(f) + 0.281 * sind(mm + f) + 0.278 * sind(mm - f)
            + 0.173 * sind(2 * dd - f) + 0.055 * sind(2 * dd - mm + f)
            + 0.046 * sind(2 * dd - mm - f))


def node_longitude(d, node="true"):
    _, dd, m, mm, f = moon_arguments(d)
    lon = 125.0445479 - 1934.1362891 * centuries(d)
    if node == "true":
        lon += (-1.4979 * sind(2 * (dd - f)) - 0.1500 * sind(m)
                - 0.1226 * sind(2 * dd) + 0.1176 * sind(2 * f)
                - 0.0801 * sind(2 * (mm - f)))
    return lon % 360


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


def tropical_longitude(body, d, node="true"):
    """Geocentric ecliptic longitude, equinox of date, in degrees."""
    if body == "Rahu":
        return node_longitude(d, node)
    if body == "Ketu":
        return (node_longitude(d, node) + 180) % 360
    if body == "Sun":
        return sun_longitude(d)
    if body == "Moon":
        return moon_longitude(d)
    x, y, _ = orbit_xyz(body, d)
    lon = degrees(atan2(y, x))
    if body in ("Jupiter", "Saturn"):
        r, lon = hypot(x, y), lon + giant_correction(body, d)
        x, y = r * cosd(lon), r * sind(lon)
    xs, ys, _ = orbit_xyz("Sun", d)
    return degrees(atan2(y + ys, x + xs)) % 360


def lahiri_ayanamsa(d):
    t = (d - 1.5) / 36525
    return 23.857092 + (5028.796 * t + 1.105 * t * t) / 3600


def sidereal(body, d, node="true"):
    return (tropical_longitude(body, d, node) - lahiri_ayanamsa(d)) % 360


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
            "nakshatra_lord": DASHA[int(lon // NAK) % 9][0],
            "pada": int(lon % NAK // (NAK / 4)) + 1,
            "navamsa": SIGNS[int(lon // (30 / 9)) % 12]}


def status(body, info, sun_lon):
    """Exalted, debilitated, own sign, vargottama, retrograde, combust."""
    sign, out = SIGNS.index(info["sign"]), []
    if body in EXALTED:
        if sign == EXALTED[body]:
            out.append("exalted")
        elif sign == (EXALTED[body] + 6) % 12:
            out.append("debilitated")
        elif LORDS[sign] == body:
            out.append("own sign")
    if info["navamsa"] == info["sign"]:
        out.append("vargottama")
    if info["retrograde"] and body not in ("Rahu", "Ketu"):
        out.append("retrograde")
    gap = abs((info["longitude"] - sun_lon + 180) % 360 - 180)
    if gap < COMBUST.get(body, 0):
        out.append("combust")
    return out


def mahadashas(moon_lon, birth):
    lord = int(moon_lon // NAK) % 9
    start = birth - timedelta(
        days=moon_lon % NAK / NAK * DASHA[lord][1] * YEAR)
    for k in range(9):
        index = (lord + k) % 9
        end = start + timedelta(days=DASHA[index][1] * YEAR)
        yield index, start, end
        start = end


def split(index, start, end):
    """The nine sub-periods of a dasha of any level."""
    total, at = end - start, start
    for j in range(9):
        sub = (index + j) % 9
        stop = end if j == 8 else at + total * (DASHA[sub][1] / 120)
        yield sub, at, stop
        at = stop


def vimshottari(moon_lon, birth):
    """Mahadashas from birth, each with its antardashas."""
    out = []
    for index, start, end in mahadashas(moon_lon, birth):
        subs = [{"lord": DASHA[i][0], "start": max(a, birth).date().isoformat(),
                 "end": b.date().isoformat()}
                for i, a, b in split(index, start, end) if b > birth]
        out.append({"lord": DASHA[index][0],
                    "start": max(start, birth).date().isoformat(),
                    "end": end.date().isoformat(), "antardashas": subs})
    return out


def dasha_rows(moon_lon, birth, since, until, levels=5):
    """Rows of ([lords], start, end) at the chosen level, 1 to 5.

    The levels are mahadasha, antardasha, pratyantar, sookshma and prana.
    """
    def walk(index, start, end, names):
        if end <= max(since, birth) or start >= until:
            return
        names = names + [DASHA[index][0]]
        if len(names) == levels:
            yield names, start, end
            return
        for part in split(index, start, end):
            yield from walk(*part, names)

    if not 1 <= levels <= 5:
        raise ValueError("levels must be between 1 and 5")
    for part in mahadashas(moon_lon, birth):
        yield from walk(*part, [])


def positions(utc, lat, lon, node="true"):
    """Lagna and grahas for a moment in UTC, with houses and status."""
    if not -66 <= lat <= 66:
        raise ValueError("latitude must be between -66 and 66 degrees")
    if not -180 <= lon <= 180:
        raise ValueError("longitude must be between -180 and 180 degrees")
    d = day_number(utc)
    ayanamsa = lahiri_ayanamsa(d)
    lagna = describe((ascendant(d, lat, lon) - ayanamsa) % 360)
    first = SIGNS.index(lagna["sign"])
    planets = {}
    for body in PLANETS + ["Rahu", "Ketu"]:
        info = describe(sidereal(body, d, node))
        info["house"] = (SIGNS.index(info["sign"]) - first) % 12 + 1
        move = (tropical_longitude(body, d + 0.5, node)
                - tropical_longitude(body, d - 0.5, node) + 180) % 360 - 180
        info["retrograde"] = move < 0
        planets[body] = info
    for body, info in planets.items():
        info["status"] = status(body, info, planets["Sun"]["longitude"])
    return {"ayanamsa": round(ayanamsa, 4), "lagna": lagna, "planets": planets}


def kundli(birth, utc_offset, lat, lon, node="true"):
    """Chart for a naive local datetime; east and north are positive."""
    chart = positions(birth - timedelta(hours=utc_offset), lat, lon, node)
    chart["dashas"] = vimshottari(chart["planets"]["Moon"]["longitude"], birth)
    return chart


def dms(x):
    minutes = int(x * 60)
    return f"{minutes // 60:02d}\u00b0{minutes % 60:02d}'"


def to_text(chart):
    row = "{:<8} {:<12} {:<7} {:>5}  {:<18} {:>4}  {:<12} {}"
    lines = [row.format("", "Sign", "Degree", "House", "Nakshatra", "Pada",
                        "Navamsa", "").rstrip()]
    for name, p in [("Lagna", chart["lagna"]), *chart["planets"].items()]:
        lines.append(row.format(
            name, p["sign"], dms(p["degree"]), p.get("house", 1),
            p["nakshatra"], p["pada"], p["navamsa"],
            ", ".join(p.get("status", []))).rstrip())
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
    ap.add_argument("--node", choices=("true", "mean"), default="true",
                    help="which lunar node to use for Rahu and Ketu")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--svg", metavar="FILE", help="also save a chart drawing")
    a = ap.parse_args()
    try:
        birth = datetime.strptime(f"{a.date} {a.time}", "%Y-%m-%d %H:%M")
        chart = kundli(birth, a.utc_offset, a.lat, a.lon, a.node)
    except ValueError as err:
        ap.error(str(err))
    print(json.dumps(chart, indent=2) if a.json else to_text(chart))
    if a.svg:
        with open(a.svg, "w", encoding="utf-8") as f:
            f.write(to_svg(chart))


if __name__ == "__main__":
    main()
