"""Acceptance tests for the rendered calendar, independent of GitHub and the clock."""
from datetime import date, timedelta
from xml.etree import ElementTree as ET
import unittest
import tempfile
from pathlib import Path

from activity import render, publish


def cells(svg):
    return [rect for rect in ET.fromstring(svg).findall(".//{*}rect") if "data-date" in rect.attrib]


class YearView(unittest.TestCase):
    def test_every_day_exactly_once_even_without_any_activity(self):
        for end, first, last, length in [
            (date(2026, 12, 20), date(2026, 1, 1), date(2026, 12, 31), 365),
            (date(2027, 1, 1), date(2026, 2, 1), date(2027, 1, 31), 365),
            (date(2028, 2, 1), date(2027, 3, 1), date(2028, 2, 29), 366),
            (date(2012, 12, 31), date(2012, 1, 1), date(2012, 12, 31), 366),
        ]:
            with self.subTest(end=end):
                squares = cells(render({}, end, "dark"))
                expected = {str(first + timedelta(days=n)) for n in range(length)}
                self.assertEqual(len(squares), length)
                self.assertEqual({s.get("data-date") for s in squares}, expected)
                self.assertIn(str(last), expected)
                self.assertEqual(len({(s.get("x"), s.get("y")) for s in squares}), length)

    def test_monday_first_and_two_full_weeks(self):
        end = date(2026, 12, 20)
        days = {end - timedelta(days=i): 2 for i in range(14)}
        for theme in ("light", "dark"):
            squares = {s.get("data-date"): s for s in cells(render(days, end, theme))}
            active = [s for s in squares.values() if s.find("{*}title") is not None]
            self.assertEqual({s.get("data-date") for s in active}, set(map(str, days)))
            self.assertEqual(len({s.get("x") for s in active}), 2)
            self.assertEqual(len({s.get("y") for s in active}), 7)
            self.assertEqual(len({s.get("fill") for s in active}), 1)
            self.assertEqual(float(squares["2026-12-07"].get("y")), min(float(s.get("y")) for s in active))
            self.assertNotEqual(squares["2026-12-21"].get("fill"), active[0].get("fill"))

    def test_midnight_and_history(self):
        days = {date(2024, 12, 31): 2, date(2026, 12, 31): 1}
        svg = render(days, date(2027, 1, 1), "dark")
        self.assertIn("2026-12-31", svg)
        self.assertNotIn("2024-12-31", svg)
        self.assertIn("2027-01-31", svg)

    def test_mobile_and_desktop_show_identical_dates_and_privacy(self):
        for theme in ("light", "dark"):
            end = date(2027, 1, 1)
            days = {date(2026, 7, 31): 1, date(2026, 8, 1): 3, end: 4}
            desktop = cells(render(days, end, theme))
            mobile = cells(render(days, end, theme, compact=True))
            self.assertEqual(len({s.get("y") for s in mobile}), 14)
            self.assertEqual(len({s.get("y") for s in desktop}), 7)
            self.assertEqual([(r.get("data-date"), r.get("fill")) for r in mobile],
                             [(r.get("data-date"), r.get("fill")) for r in desktop])

    def test_publication_refreshes_all_variants_and_preserves_history(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)
            days = {date(2026, 12, 31): 4}
            publish(days, date(2027, 1, 1), dest, history={date(2024, 1, 1)})
            before = {p.name: p.read_bytes() for p in dest.iterdir()}
            self.assertEqual(set(before), {
                "active-days.txt", "activity-dark.svg", "activity-light.svg",
                "activity-mobile-dark.svg", "activity-mobile-light.svg"})
            self.assertEqual(before["active-days.txt"], b"2024-01-01\n2026-12-31\n")
            publish(days, date(2027, 1, 1), dest, history={date(2024, 1, 1)})
            self.assertEqual(before, {p.name: p.read_bytes() for p in dest.iterdir()})

    def test_request_includes_january_first_on_last_day_of_leap_year(self):
        from datetime import datetime, timezone
        from unittest.mock import patch
        from activity import refresh
        now = datetime(2028, 12, 31, 12, tzinfo=timezone.utc)
        with patch("activity.fetch", side_effect=TimeoutError) as fetch:
            with self.assertRaises(TimeoutError):
                refresh(now)
        fetch.assert_called_once_with(date(2028, 1, 1), now)

    def test_quiet_today_is_not_a_future_day(self):
        day = date(2026, 12, 21)
        squares = {s.get("data-date"): s for s in cells(render({day - timedelta(days=1): 2}, day, "dark"))}
        self.assertNotEqual(squares["2026-12-21"].get("fill"), "none")
        self.assertEqual(squares["2026-12-22"].get("fill"), "none")
        self.assertNotEqual(squares["2026-12-20"].get("fill"), squares["2026-12-21"].get("fill"))
