"""Unit tests for edge cases and rules worked out by hand."""
import unittest
from datetime import date, datetime, timedelta, timezone

import timing
import varshphal
from vedic_chart import SIGNS, dasha_rows, day_number, kundli, sidereal

BIRTH = datetime(1947, 8, 15)
CHART = kundli(BIRTH, 5.5, 28.6139, 77.2090)
INDIA = timezone(timedelta(hours=5.5))


def lagna_sign(moment):
    return varshphal.positions(moment, 28.6139, 77.2090)["lagna"]["sign"]


class LagnaWarning(unittest.TestCase):
    def moment_of_change(self):
        """A minute when the lagna moves to the next sign in New Delhi."""
        t = datetime(2027, 3, 1)
        while lagna_sign(t) == lagna_sign(t + timedelta(minutes=1)):
            t += timedelta(minutes=1)
        return t

    def warning(self, moment):
        chart = varshphal.positions(moment, 28.6139, 77.2090)
        return varshphal.edge_warning(moment, 28.6139, 77.2090, chart)

    def test_warns_on_both_sides_of_a_sign_change(self):
        change = self.moment_of_change()
        self.assertIn("later", self.warning(change - timedelta(minutes=2)))
        self.assertIn("earlier", self.warning(change + timedelta(minutes=3)))

    def test_quiet_in_the_middle_of_a_sign(self):
        change = self.moment_of_change()
        self.assertIsNone(self.warning(change + timedelta(minutes=40)))


class MuddaDasha(unittest.TestCase):
    START = datetime(2026, 8, 15)

    def test_worked_example(self):
        # Pushya is the 8th nakshatra. At age 79: 8 + 79 - 2 = 85, and
        # 85 / 9 leaves 4. Counting from the Sun, the 4th lord is Rahu.
        moon = CHART["planets"]["Moon"]["longitude"]
        rows = varshphal.mudda_dasha(moon, 79, self.START)
        self.assertEqual([r["lord"] for r in rows],
                         ["Rahu", "Jupiter", "Saturn", "Mercury", "Ketu",
                          "Venus", "Sun", "Moon", "Mars"])
        # Rahu runs 18/120 of the year, 54.8 days
        self.assertEqual(rows[0]["end"].date(), date(2026, 10, 8))

    def test_remainder_zero_starts_with_the_ninth_lord(self):
        # Ashwini is 1st. At age 10: 1 + 10 - 2 = 9, which leaves 0.
        rows = varshphal.mudda_dasha(5, 10, self.START)
        self.assertEqual(rows[0]["lord"], "Venus")

    def test_periods_join_up(self):
        rows = varshphal.mudda_dasha(100, 30, self.START)
        for a, b in zip(rows, rows[1:]):
            self.assertEqual(a["end"], b["start"])


class DayFinder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.days = timing.days(CHART, date(2027, 1, 1), 90, 28.61, 77.21,
                               INDIA)

    def test_moon_house_and_tithi_cautions(self):
        for d in self.days:
            text = d["cautions"]
            self.assertEqual(any(c.startswith("Moon in house") for c in text),
                             d["moon_house"] in (6, 8, 12))
            self.assertEqual("Rikta tithi" in text,
                             d["tithi"] in (4, 9, 14, 19, 24, 29))
            self.assertEqual("Amavasya" in text, d["tithi"] == 30)
            self.assertEqual("difficult tara" in text, d["tara"] in (3, 5, 7))

    def test_mercury_retrograde_dates(self):
        back = [d["date"] for d in self.days
                if "Mercury retrograde" in d["cautions"]]
        self.assertLessEqual(abs((back[0] - date(2027, 2, 9)).days), 1)
        self.assertLessEqual(abs((back[-1] - date(2027, 3, 3)).days), 1)

    def test_no_sunrise_is_reported(self):
        with self.assertRaises(ValueError):
            timing.sunrise_sunset(date(2027, 12, 21), 70, 25)


class Engine(unittest.TestCase):
    def test_sun_enters_aries_in_mid_april(self):
        self.assertGreater(sidereal("Sun", day_number(datetime(2027, 4, 13))),
                           350)
        self.assertLess(sidereal("Sun", day_number(datetime(2027, 4, 15))), 5)

    def test_levels_must_be_one_to_five(self):
        for levels in (0, 6):
            with self.assertRaises(ValueError):
                list(dasha_rows(0, BIRTH, BIRTH, datetime(1950, 1, 1),
                                levels))

    def test_longitude_out_of_range(self):
        with self.assertRaises(ValueError):
            kundli(BIRTH, 5.5, 0, 181)

    def test_ketu_is_opposite_rahu_for_both_nodes(self):
        for node in ("true", "mean"):
            p = kundli(BIRTH, 5.5, 28.6, 77.2, node)["planets"]
            gap = SIGNS.index(p["Rahu"]["sign"]) - SIGNS.index(
                p["Ketu"]["sign"])
            self.assertEqual(gap % 12, 6)


if __name__ == "__main__":
    unittest.main()
