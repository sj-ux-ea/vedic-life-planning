"""Unit tests for the birth file and the options that read it."""
import contextlib
import io
import json
import os
import tempfile
import unittest

import planner

PERSON = {"name": "Test", "birth": "1947-08-15T00:00", "utc_offset": 5.5,
          "lat": 28.6139, "lon": 77.2090}


def run(args, person=None):
    """Run a planner command and return what it prints."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "person.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(person if isinstance(person, str)
                    else json.dumps(person or PERSON))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            planner.main([args[0], path, *args[1:]])
        return out.getvalue()


def error(args, person):
    """The message shown when a command refuses the birth file."""
    with contextlib.redirect_stderr(io.StringIO()) as err:
        try:
            run(args, person)
        except SystemExit as stop:
            return stop.code, err.getvalue()
    return 0, ""


class AstrologersMoon(unittest.TestCase):
    ARGS = ["dashas", "--from", "2027-01-01", "--years", "1", "--levels", "2"]

    def test_moon_degree_sets_the_dasha_dates(self):
        # At 0 Aries the 7 years of Ketu start at birth, then 20 of Venus
        person = dict(PERSON, reference={"Moon": "Aries 0:00"})
        text = run(["dashas", "--from", "1947-08-16", "--years", "8",
                    "--levels", "1"], person).splitlines()
        self.assertTrue(text[1].startswith("Ketu,15 Aug 1947"))
        self.assertTrue(text[2].startswith("Venus,14 Aug 1954")
                        or text[2].startswith("Venus,15 Aug 1954"))

    def test_other_degrees_do_not_change_the_dashas(self):
        person = dict(PERSON, reference={"Sun": "Leo 1:00"})
        self.assertEqual(run(self.ARGS, person), run(self.ARGS))


class ClearDays(unittest.TestCase):
    def test_clear_leaves_out_days_with_cautions(self):
        args = ["days", "--from", "2027-01-01", "--count", "30"]
        everything = run(args).splitlines()
        clear = run(args + ["--clear"]).splitlines()
        self.assertEqual(len(everything), 30)
        self.assertEqual(clear, [x for x in everything if "avoid" not in x])
        self.assertTrue(0 < len(clear) < 30)


class BirthFile(unittest.TestCase):
    ARGS = ["dashas", "--years", "0.1"]

    def test_missing_latitude(self):
        person = {k: v for k, v in PERSON.items() if k != "lat"}
        code, text = error(self.ARGS, person)
        self.assertEqual(code, 2)
        self.assertIn("missing 'lat'", text)

    def test_bad_values_are_refused(self):
        for change in ({"birth": "15 Aug 1947"}, {"lat": 95}, {"lon": 200},
                       {"node": "average"},
                       {"reference": {"Moon": "Cancr 3:59"}}):
            code, _ = error(self.ARGS, dict(PERSON, **change))
            self.assertEqual(code, 2, change)

    def test_file_that_is_not_json(self):
        self.assertEqual(error(self.ARGS, "birth: 1947")[0], 2)

    def test_compare_needs_degrees(self):
        code, text = error(["compare"], PERSON)
        self.assertEqual(code, 2)
        self.assertIn("reference", text)


if __name__ == "__main__":
    unittest.main()
