# Vedic Life Planning

This program works out a Vedic birth chart (kundli) from a birth date, time and place. It lists the lagna and the nine grahas with their house, nakshatra, pada and Navamsa sign, then gives the Vimshottari dasha dates. It can also draw the chart in the North Indian style.

It is one Python file and there is nothing to install.

![Chart of Indian independence](example.svg)

## Use it

Needs Python 3.8 or later.

```
python vedic_chart.py 1947-08-15 00:00 --lat 28.6139 --lon 77.2090 --svg chart.svg
```

Add `--json` for structured output, which includes the antardashas. For births outside India, set `--utc-offset`, including any daylight saving time in force.

## How it works

![Architecture: input, astronomy, Jyotish rules and output, all running on your computer](architecture.svg)

The chart comes from fixed formulas, so the same birth details always give the same chart. No AI is used to calculate it. You can give the result to an astrologer or an AI assistant to explain.

### From birth time to chart: one example

![The Moon in India's Independence chart, from local time to sign, nakshatra and dasha](worked-example.svg)

## Conventions and accuracy

- Lahiri ayanamsa, whole-sign houses, mean lunar nodes, 365.25-day dasha years.
- Positions use Paul Schlyter's simplified orbital formulas, which are typically good to a few arcminutes for recent dates. Cross-check any planet or lagna sitting on a sign or nakshatra boundary.
- Software using the true node will show Rahu and Ketu up to about 1.7 degrees away.
- A small error in the Moon's position can shift dasha dates by several weeks.
- Latitudes beyond 66 degrees are not supported.

## Test

```
python -m unittest
```

The tests use the published chart of Indian independence (15 August 1947, 00:00, New Delhi).

## Licence

MIT
