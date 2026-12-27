"""Checks for the solar return, timing, reminder and report tools."""
import contextlib
import io
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone

import planner
import reminders
import report
import timing
import varshphal
from vedic_chart import SIGNS, dasha_rows, day_number, kundli, sidereal

BIRTH = datetime(1947, 8, 15)
UTC = BIRTH - timedelta(hours=5.5)
CHART = kundli(BIRTH, 5.5, 28.6139, 77.2090)
MOON = CHART["planets"]["Moon"]["longitude"]
INDIA = timezone(timedelta(hours=5.5))


class Chart(unittest.TestCase):
    def test_true_and_mean_node_differ_a_little(self):
        mean = kundli(BIRTH, 5.5, 28.6139, 77.2090, "mean")
        gap = abs(mean["planets"]["Rahu"]["longitude"]
                  - CHART["planets"]["Rahu"]["longitude"])
        self.assertTrue(0 < gap < 2)

    def test_status(self):
        self.assertIn("own sign", CHART["planets"]["Moon"]["status"])
        self.assertIn("combust", CHART["planets"]["Venus"]["status"])

    def test_five_levels_fill_the_period_without_gaps(self):
        since, until = datetime(2027, 1, 1), datetime(2027, 3, 1)
        rows = list(dasha_rows(MOON, BIRTH, since, until, 5))
        self.assertTrue(all(len(r[0]) == 5 for r in rows))
        self.assertTrue(rows[0][1] <= since and rows[-1][2] >= until)
        for a, b in zip(rows, rows[1:]):
            self.assertLess(abs((a[2] - b[1]).total_seconds()), 1)


class SolarReturn(unittest.TestCase):
    def test_sun_is_back_at_its_birth_position(self):
        moment = varshphal.return_moment(UTC, 80)
        gap = (sidereal("Sun", day_number(moment))
               - CHART["planets"]["Sun"]["longitude"])
        self.assertLess(abs(gap), 0.001)
        self.assertEqual((moment.year, moment.month), (2027, 8))

    def test_muntha_and_mudda(self):
        r = varshphal.solar_return(UTC, CHART, 12, {"Delhi": (28.6, 77.2)})
        self.assertEqual(r["muntha"], CHART["lagna"]["sign"])
        self.assertEqual(r["charts"]["Delhi"]["muntha_house"],
                         (SIGNS.index(r["muntha"])
                          - SIGNS.index(r["charts"]["Delhi"]["lagna"]["sign"]))
                         % 12 + 1)
        days = (r["mudda"][-1]["end"] - r["mudda"][0]["start"]).days
        self.assertEqual(days, 365)

    def test_three_years_in_a_row(self):
        got = varshphal.next_returns(UTC, CHART, {"Delhi": (28.6, 77.2)}, 3,
                                     datetime(2026, 12, 28))
        self.assertEqual([r["age"] for r in got], [79, 80, 81])


class Timing(unittest.TestCase):
    def test_known_eclipses_and_retrogrades(self):
        found = [f"{t:%Y-%m-%d} {x}" for t, x in timing.transits(
            datetime(2026, 1, 1), datetime(2028, 1, 1), "Taurus")]
        eclipses = [x[:16] for x in found if "eclipse" in x]
        self.assertEqual(eclipses, [
            "2026-02-17 Solar", "2026-03-03 Lunar", "2026-08-12 Solar",
            "2026-08-28 Lunar", "2027-02-06 Solar", "2027-08-02 Solar"])
        self.assertIn("2027-02-09 Mercury turns retrograde", found)
        self.assertIn("2027-03-03 Mercury turns direct", found)

    def test_guru_pushya(self):
        day = timing.days(CHART, date(2027, 3, 18), 1, 28.61, 77.21, INDIA)[0]
        self.assertEqual(day["notes"], ["Guru Pushya"])

    def test_rahu_kaal_at_the_equinox(self):
        # Monday: second eighth of the day, about 7:30 to 9:00 solar time
        start, end = timing.rahu_kaal(date(2027, 3, 22), 28.61, 82.5)
        self.assertAlmostEqual((end - start).total_seconds() / 3600, 1.5,
                               delta=0.05)
        local = start + timedelta(hours=5.5)
        self.assertAlmostEqual(local.hour + local.minute / 60, 7.6, delta=0.2)

    def test_birth_time_check_finds_both_lagnas(self):
        got = timing.birth_time_check(
            BIRTH, 5.5, 28.6139, 77.2090,
            [(datetime(1991, 7, 24), "Economic reforms")])
        self.assertEqual([r["lagna"] for r in got], ["Aries", "Taurus"])
        self.assertEqual(len(got[1]["events"][0]["lords"]), 3)


class Reminders(unittest.TestCase):
    ITEM = {"label": "Travel", "title": "Ganesh upay, Friday",
            "start": "2027-03-19", "until": "2027-04-02", "time": "08:00",
            "what": "Say the mantra.", "alternate": "Use a phone picture."}

    def test_weekly_repeats_and_clock_change(self):
        text = reminders.to_ics([self.ITEM], "Europe/Dublin")
        self.assertEqual(text.count("BEGIN:VEVENT"), 3)
        self.assertIn("DTSTART:20270319T080000Z", text)
        self.assertIn("DTSTART:20270402T070000Z", text)

    def test_text_is_escaped_and_folded(self):
        text = reminders.to_ics([self.ITEM], "Europe/Dublin")
        self.assertIn("SUMMARY:[TRAVEL] Ganesh upay\\, Friday", text)
        self.assertTrue(all(len(x.encode()) <= 75
                            for x in text.split("\r\n")))
        self.assertIn("Use a phone picture.", text.replace("\r\n ", ""))

    def test_rejects_end_before_start(self):
        with self.assertRaises(ValueError):
            reminders.to_ics([dict(self.ITEM, until="2027-01-01")], "UTC")


class CommandLine(unittest.TestCase):
    def test_every_command_runs(self):
        person = os.path.join("examples", "person.json")
        with tempfile.TemporaryDirectory() as tmp:
            page = os.path.join(tmp, "r.html")
            for args in (
                    ["report", person, "--from", "2026-12-28", "--years",
                     "0.1", "--out", page],
                    ["dashas", person, "--years", "0.1"],
                    ["months", person, "--years", "0.2"],
                    ["days", person, "--count", "3"],
                    ["birthtime", person,
                     os.path.join("examples", "events.json")],
                    ["compare", person],
                    ["reminders", os.path.join("examples", "reminders.json"),
                     "--out", os.path.join(tmp, "r.ics")]):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    planner.main(args)
                self.assertTrue(out.getvalue().strip(), args[0])
            with open(page, encoding="utf-8") as f:
                html = f.read()
        self.assertEqual(html.count("<svg"), 8)
        self.assertIn("Prana", html)

    def test_names_are_escaped_in_the_report(self):
        html = report.build("<b>x</b>", BIRTH, 5.5, CHART, [],
                            datetime(2027, 1, 1), datetime(2027, 1, 5), 3)
        self.assertNotIn("<b>x</b>", html)

    def test_degree_text(self):
        self.assertAlmostEqual(planner.parse_degree("Cancer 3:30"), 93.5)
        with self.assertRaises(ValueError):
            planner.parse_degree("Cancer 31:00")


if __name__ == "__main__":
    unittest.main()
