# Vedic Life Planning

See the periods of a life through its Vedic birth chart: a full chart and dasha timeline from one plain Python file, with nothing to install.

Give it a birth date, time and place. It returns the lagna, the nine grahas with house, nakshatra, pada and Navamsa sign, and the Vimshottari dasha timeline. It can also draw the chart in the North Indian style.

![Chart of Indian independence](example.svg)

## Use it

Needs Python 3.8 or later.

```
python vedic_chart.py 1947-08-15 00:00 --lat 28.6139 --lon 77.2090 --svg chart.svg
```

Add `--json` for structured output, which includes the antardashas. For births outside India, set `--utc-offset`, including any daylight saving time in force.

## How it works

![Architecture: an interface, astronomy, Jyotish rules and output layer, all running on your computer](architecture.svg)

The calculation is fully deterministic: the same birth details always give the same chart, and no AI model is involved in working it out. An astrologer or AI assistant can interpret the result, but only if you choose to share it.

### One calculation, step by step

![The Moon in India's Independence chart, traced from local time to sign, nakshatra and life period](worked-example.svg)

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
