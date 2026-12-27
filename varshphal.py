"""Solar return (Varshphal) charts with Muntha and Mudda dasha."""
from datetime import datetime, timedelta, timezone

from vedic_chart import (DASHA, NAK, SIGNS, day_number, positions, sidereal)

# Mudda dasha counts from the Sun
MUDDA = [DASHA[(2 + i) % 9] for i in range(9)]
SOLAR_YEAR = 365.256


def return_moment(birth_utc, age):
    """UTC moment when the Sun is back at its birth position."""
    natal = sidereal("Sun", day_number(birth_utc))
    low = birth_utc + timedelta(days=age * SOLAR_YEAR - 3)
    high = low + timedelta(days=6)
    for _ in range(45):
        mid = low + (high - low) / 2
        gap = (sidereal("Sun", day_number(mid)) - natal + 180) % 360 - 180
        low, high = (mid, high) if gap < 0 else (low, mid)
    return low


def mudda_dasha(moon_lon, age, start):
    first = (int(moon_lon // NAK) + 1 + age - 2) % 9 - 1
    out = []
    for k in range(9):
        name, years = MUDDA[(first + k) % 9]
        end = start + timedelta(days=SOLAR_YEAR * years / 120)
        out.append({"lord": name, "start": start, "end": end})
        start = end
    return out


def solar_return(birth_utc, natal, age, places, node="true"):
    """One year's chart for each place, given as {name: (lat, lon)}.

    natal is the birth chart from vedic_chart.kundli.
    """
    moment = return_moment(birth_utc, age)
    muntha = (SIGNS.index(natal["lagna"]["sign"]) + age) % 12
    charts = {}
    for name, (lat, lon) in places.items():
        chart = positions(moment, lat, lon, node)
        first = SIGNS.index(chart["lagna"]["sign"])
        chart["muntha_house"] = (muntha - first) % 12 + 1
        chart["warning"] = edge_warning(moment, lat, lon, chart)
        charts[name] = chart
    return {"moment_utc": moment, "age": age, "muntha": SIGNS[muntha],
            "charts": charts,
            "mudda": mudda_dasha(natal["planets"]["Moon"]["longitude"], age,
                                 moment)}


def edge_warning(moment, lat, lon, chart, minutes=4):
    """Say so if a birth time a few minutes out would change the lagna."""
    here = chart["lagna"]["sign"]
    for step in (-minutes, minutes):
        other = positions(moment + timedelta(minutes=step), lat, lon)
        sign = other["lagna"]["sign"]
        if sign != here:
            when = "earlier" if step < 0 else "later"
            return (f"The lagna is close to a sign change. A birth time "
                    f"{minutes} minutes {when} makes it {sign} instead of "
                    f"{here}, which moves every house.")
    return None


def next_returns(birth_utc, natal, places, count=3, today=None, node="true"):
    """The year running now, or the next one if it starts within 6 months."""
    today = today or datetime.now(timezone.utc).replace(tzinfo=None)
    age = max(0, int((today - birth_utc).days / SOLAR_YEAR) - 1)
    while return_moment(birth_utc, age + 1) <= today:
        age += 1
    if (return_moment(birth_utc, age + 1) - today).days < 183:
        age += 1
    return [solar_return(birth_utc, natal, age + k, places, node)
            for k in range(count)]
