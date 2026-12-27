"""Checks against the widely published chart of Indian independence."""
import unittest
from datetime import datetime

from vedic_chart import kundli, to_svg

CHART = kundli(datetime(1947, 8, 15, 0, 0), 5.5, 28.6139, 77.2090)


class IndependenceChart(unittest.TestCase):
    def test_lagna(self):
        self.assertEqual(CHART["lagna"]["sign"], "Taurus")

    def test_signs(self):
        expected = {"Sun": "Cancer", "Moon": "Cancer", "Mars": "Gemini",
                    "Mercury": "Cancer", "Jupiter": "Libra",
                    "Venus": "Cancer", "Saturn": "Cancer",
                    "Rahu": "Taurus", "Ketu": "Scorpio"}
        self.assertEqual(
            {k: v["sign"] for k, v in CHART["planets"].items()}, expected)

    def test_moon_nakshatra_and_dasha(self):
        self.assertEqual(CHART["planets"]["Moon"]["nakshatra"], "Pushya")
        self.assertEqual(CHART["dashas"][0]["lord"], "Saturn")

    def test_dashas_are_continuous(self):
        for a, b in zip(CHART["dashas"], CHART["dashas"][1:]):
            self.assertEqual(a["end"], b["start"])

    def test_nodes_are_opposite(self):
        p = CHART["planets"]
        gap = (p["Rahu"]["longitude"] - p["Ketu"]["longitude"]) % 360
        self.assertAlmostEqual(gap, 180, places=3)

    def test_svg_shows_every_planet(self):
        svg = to_svg(CHART)
        for name in CHART["planets"]:
            self.assertIn(name[:2], svg)

    def test_rejects_polar_latitude(self):
        with self.assertRaises(ValueError):
            kundli(datetime(2000, 1, 1), 0, 80, 0)


if __name__ == "__main__":
    unittest.main()
