"""Public images should reflect real variation without revealing exact activity."""
from datetime import date, timedelta
from xml.etree import ElementTree as ET
import unittest

from activity import QUERY, active_days, render

FIRST = date(2026, 12, 7)
LAST = FIRST + timedelta(days=5)


def calendar_response():
    levels = ["SECOND_QUARTILE", "NONE", "FOURTH_QUARTILE", "FIRST_QUARTILE",
              "THIRD_QUARTILE", "SECOND_QUARTILE"]
    days = [{"date": str(FIRST + timedelta(days=i)), "contributionLevel": level}
            for i, level in enumerate(levels)]
    return {"data": {"viewer": {"login": "Hverdagsblik", "contributionsCollection": {
        "contributionCalendar": {"weeks": [{"contributionDays": days}]}
    }}}}


class Intensity(unittest.TestCase):
    def test_cells_match_the_legend_and_equal_days_have_equal_weight(self):
        levels = active_days(calendar_response(), FIRST, LAST)
        for theme in ("light", "dark"):
            for compact in (True, False):
                svg = render(levels, LAST, theme, compact)
                root = ET.fromstring(svg)
                fills = {e.get("data-date"): e.get("fill")
                         for e in root.findall(".//{*}rect[@data-date]")}
                colors = [fills[str(FIRST + timedelta(days=i))] for i in range(6)]
                self.assertEqual(len(set(colors)), 5)
                legend = [e.get("fill") for e in root.findall(".//{*}g[@id='scale']/{*}rect")]
                self.assertEqual([legend[i] for i in [2, 0, 4, 1, 3, 2]], colors)
                lightness = [sum(w*int(c[i:i+2],16) for i,w in [(1,.213),(3,.715),(5,.072)])
                             for c in legend]
                for a, b in zip(lightness,lightness[1:]):
                    self.assertGreater((b-a) if theme == "dark" else (a-b), 20)

    def test_no_exact_counts_or_project_details_even_if_provider_sends_them(self):
        self.assertNotIn("contributionCount", QUERY)
        response = calendar_response()
        prior = active_days(response, FIRST, LAST)
        cells = response["data"]["viewer"]["contributionsCollection"]["contributionCalendar"]["weeks"][0]["contributionDays"]
        cells[0].update(contributionCount=987654321, repository="confidential-example")
        changed = active_days(response, FIRST, LAST)
        for theme in ("dark","light"):
            for compact in (True, False):
                svg = render(changed, LAST, theme, compact)
                self.assertEqual(svg, render(prior, LAST, theme, compact))
                for forbidden in ("987654321", "confidential-example", "contributionCount", "QUARTILE"):
                    self.assertNotIn(forbidden, svg)
