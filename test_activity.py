from datetime import date
import unittest
from xml.etree import ElementTree as ET

from activity import active_days, render

START = date(2026, 12, 31)
END = date(2027, 1, 2)


def sample(level):
    return {"data": {"viewer": {"login": "Hverdagsblik", "contributionsCollection": {
        "contributionCalendar": {"weeks": [{"contributionDays": [
            {"date": "2026-12-31", "contributionLevel": level},
            {"date": "2027-01-01", "contributionLevel": "NONE"},
            {"date": "2027-01-02", "contributionLevel": "FIRST_QUARTILE"}
        ]}]}
    }}}}


class Activity(unittest.TestCase):
    def test_only_active_dates_and_relative_levels_cross_the_boundary(self):
        for level in ("FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"):
            self.assertEqual(set(active_days(sample(level), START, END)), {START, END})

    def test_never_replace_good_data_with_an_incomplete_calendar(self):
        for error in ("errors", "wrong user", "gap", "duplicate", "unknown", "lost history"):
            response = sample("FIRST_QUARTILE")
            viewer = response["data"]["viewer"]
            days = viewer["contributionsCollection"]["contributionCalendar"]["weeks"][0]["contributionDays"]
            if error == "errors":
                response["errors"] = [{"message": "partial"}]
            if error == "wrong user":
                viewer["login"] = "elsewhere"
            if error == "gap":
                days.pop(1)
            if error == "duplicate":
                days.append(days[0])
            if error == "unknown":
                days[0]["contributionLevel"] = "UNKNOWN"
            if error == "lost history":
                days[0]["contributionLevel"] = "NONE"
            with self.subTest(error=error), self.assertRaises(ValueError):
                active_days(response, START, END, {START})

    def test_relative_levels_change_both_themes(self):
        for theme in ("light", "dark"):
            def image(level):
                return render(active_days(sample(level), START, END), END, theme)
            svg = image("FIRST_QUARTILE")
            self.assertNotEqual(svg, image("FOURTH_QUARTILE"))
            self.assertNotIn("QUARTILE", svg)
            self.assertNotIn("contributionCount", svg)
            titles = [e.text for e in ET.fromstring(svg).findall(".//{*}rect/{*}title")]
            self.assertEqual(titles, ["2026-12-31 · Low", "2027-01-02 · Low"])

    def test_standalone_image_describes_dates_without_hover(self):
        for theme in ("light", "dark"):
            root = ET.fromstring(render({START: 1, END: 4}, END, theme))
            self.assertEqual(root.findtext("{*}desc"), "Relative activity by date: 2026-12-31 (Low), 2027-01-02 (Very high).")
            self.assertEqual(root.get("aria-labelledby"), "title dates")
            self.assertEqual(root.find("{*}desc").get("id"), "dates")
            self.assertEqual(root.find("{*}title").get("id"), "title")

    def test_leap_day_and_previous_year_are_preserved(self):
        leap = date(2028, 2, 29)
        old = date(2025, 1, 1)
        self.assertEqual(active_days(sample("FIRST_QUARTILE"), START, END, {old}), {START: 1, END: 1})
        svg = render({START: 1, leap: 2}, leap, "dark")
        self.assertIn("2028-02-29", svg)
        self.assertNotIn("2028-02-30", svg)
