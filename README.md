# Vedic Life Planning

This program works out a Vedic birth chart (kundli) from a birth date, time and place. It lists the lagna and the nine grahas with their house, nakshatra, pada and Navamsa sign, then gives the Vimshottari dasha dates. It can also draw the chart in the North Indian style.

A second program, `planner.py`, adds solar returns, all five dasha levels, month-by-month transits, a day finder and calendar reminders. It is plain Python and there is nothing to install.

![Chart of Indian independence](example.svg)

## Use it

Needs Python 3.9 or later. On Windows, also run `pip install tzdata` for the day finder and reminders.

```
python vedic_chart.py 1947-08-15 00:00 --lat 28.6139 --lon 77.2090 --svg chart.svg
```

Add `--json` for structured output, which includes the antardashas. For births outside India, set `--utc-offset`, including any daylight saving time in force.

## Planner

Copy `examples/person.json`, put in your own birth details and save it in a folder called `people`. Git ignores that folder, so your details stay on your computer.

| Command | What you get |
|---|---|
| `python planner.py report people/me.json` | One page to print or save as PDF: birth chart, Navamsa, the next three solar returns and the dasha dates |
| `python planner.py dashas people/me.json` | Dasha dates as CSV: mahadasha, antardasha, pratyantar, sookshma, prana, start, end |
| `python planner.py months people/me.json` | Sign changes, retrogrades, eclipses and new pratyantars, month by month |
| `python planner.py days people/me.json --clear` | Days without a traditional caution, with the Moon, tithi and Rahu Kaal in local time |
| `python planner.py birthtime people/me.json examples/events.json` | Each possible lagna near the birth time, with the dasha lords running at real events |
| `python planner.py compare people/me.json` | The difference from another program's degrees |
| `python planner.py reminders examples/reminders.json` | A calendar file, with an alternate for people who have no mandir or idol at home |

- **Two places:** add a `home` to the JSON file and each solar return is drawn for the birthplace and for where you live now.
- **Your astrologer's degrees:** put them under `reference`. The Moon degree given there sets the dasha dates.
- **Dates:** add `--from 2027-01-01` to start on another day. `report`, `dashas` and `months` also take `--years`.
- **Months** shows dates in UTC. It lists what happens in the sky, not predictions.

## How it works

![Architecture: input, astronomy, Jyotish rules and output, all running on your computer](architecture.svg)

The chart comes from fixed formulas, so the same birth details always give the same chart. No AI is used to calculate it. You can give the result to an astrologer or an AI assistant to explain.

### From birth time to chart: one example

![The Moon in India's Independence chart, from local time to sign, nakshatra and dasha](worked-example.svg)

## Conventions and accuracy

- Lahiri ayanamsa, whole-sign houses, true lunar nodes, 365.25-day dasha years. Use `--node mean` (or `"node": "mean"` in the JSON file) for the mean node.
- Compared with an independent astronomy library on 1,500 dates between 1930 and 2039, the Sun and Moon were within 1 arcminute and the other planets within 4. Cross-check anything sitting on a sign or nakshatra boundary.
- Dasha dates can still differ from other software by a day or two, which matters for sookshma and prana.
- Solar returns warn you when a birth time 4 minutes out would change the lagna.
- Eclipses are picked by the Moon's distance from the ecliptic. Penumbral lunar eclipses are left out.
- Latitudes beyond 66 degrees are not supported.

## Test

```
python -m unittest
```

The tests and examples use the published chart of Indian independence (15 August 1947, 00:00, New Delhi). No personal birth details are in this repo.

## Licence

MIT
