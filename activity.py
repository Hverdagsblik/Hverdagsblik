"""A public calendar of dates. No counts, project names or event data."""
import calendar
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

QUERY = """
query($from: DateTime!, $to: DateTime!) {
  viewer {
    login
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionLevel } } }
    }
  }
}
"""
ACTIVE = {"FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"}


class CalendarError(ValueError):
    """Only our fixed diagnostics may appear in public logs."""


def active_days(response, start, end, previous=()):
    if response.get("errors"):
        raise CalendarError("Incomplete response")
    viewer = response["data"]["viewer"]
    if viewer["login"] != "Hverdagsblik":
        raise CalendarError("Unexpected account")
    weeks = viewer["contributionsCollection"]["contributionCalendar"]["weeks"]
    seen, active = set(), set()
    for week in weeks:
        for cell in week["contributionDays"]:
            day = date.fromisoformat(cell["date"])
            level = cell["contributionLevel"]
            if day in seen or (level != "NONE" and level not in ACTIVE):
                raise CalendarError("Unrecognised calendar")
            seen.add(day)
            if start <= day <= end and level in ACTIVE:
                active.add(day)
    if any(start + timedelta(days=i) not in seen for i in range((end - start).days + 1)):
        raise CalendarError("Calendar gap")
    if any(day >= start and day not in active for day in previous):
        raise CalendarError("Previously observed activity is missing")
    return active.union(previous)


def fetch(start, now):
    body = {"query": QUERY, "variables": {
        "from": f"{start}T00:00:00Z", "to": now.strftime("%Y-%m-%dT%H:%M:%SZ")
    }}
    request = Request("https://api.github.com/graphql", json.dumps(body).encode(),
                      {"Authorization": "Bearer " + os.environ["PROFILE_READ"],
                       "Content-Type": "application/json"})
    with urlopen(request, timeout=25) as result:
        if result.headers.get("X-OAuth-Scopes", "").strip() != "read:user":
            raise CalendarError("Expected read:user only")
        return json.load(result)


def render(days, end, theme):
    # Reuse the banner's original gradients and line art in its 1600-unit grid.
    banner = Path(f"banner-{theme}.svg").read_text()
    defs = banner[banner.index("<defs>"):banner.index("</defs>") + 7]
    sun = banner[banner.index('<circle cx="238"'):banner.index('    <path d="M442')]
    sun = sun[:sun.rindex("<g ")]
    leaves = banner[banner.index('<g fill="none" stroke="url(#gold)" stroke-width="1.25"'):banner.index("</svg>")]
    ink, faint = ("#F0D39A", "#C0D6DF") if theme == "dark" else ("#765638", "#193442")
    first = min(days).replace(day=1)
    rows = (end.year - first.year) * 12 + end.month - first.month + 1
    height = 266 + rows * 47
    bottom = height - 36
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="{height}" viewBox="0 0 1600 {height}" role="img" aria-labelledby="title dates">
<title id="title">Active days through {end.isoformat()} · One golden sun per active date</title>
<desc id="dates">Active dates: {", ".join(map(str, sorted(days)))}.</desc>
{defs}
<rect width="1600" height="{height}" fill="url(#background)"/>
<rect x="1" y="1" width="1598" height="{height-2}" fill="none" stroke="{ink}" stroke-opacity=".10"/>
<g fill="none" stroke="url(#gold)" stroke-width="1.15" opacity=".78">
<rect x="36" y="36" width="1528" height="{height-72}" rx="22"/>
<path d="M36 76 Q55 76 55 57 M1564 76 Q1545 76 1545 57 M36 {bottom-40} q19 0 19 19 M1564 {bottom-40} q-19 0 -19 19"/>
</g>
<g fill="url(#background)">
<path d="M770 33h60v6h-60z M770 {bottom-3}h60v6h-60z"/>
</g>
<path d="M790 36l10 -10 10 10 -10 10Z M790 {bottom}l10 -10 10 10 -10 10Z" fill="none" stroke="url(#gold)" stroke-width="1.4"/>
<g transform="translate(113 99) scale(.29) translate(-238 -210)">{sun}</g>
<g transform="translate(1488 99) scale(.33) translate(-1490 -210)">{leaves}</g>
<g font-family="Georgia, DejaVu Serif, serif" fill="{ink}">
<text x="188" y="110" font-size="33" letter-spacing="6">ACTIVE DAYS</text>
<text x="1420" y="109" font-size="29" text-anchor="end" letter-spacing="1">Through {end.day} {calendar.month_abbr[end.month]} {end.year}</text>
</g>
<path d="M85 148H1515" stroke="url(#gold)" stroke-width="1.2" opacity=".56"/>
<g font-family="Arial, DejaVu Sans, sans-serif" fill="{faint}" font-size="22" text-anchor="middle">''']
    for number in range(1, 32):
        svg.append(f'<text x="{235+41*number}" y="182">{number}</text>')
    svg.append("</g>")
    for index in range(rows):
        year, month = divmod(first.year * 12 + first.month - 1 + index, 12)
        month += 1
        y = 215 + 47 * index
        label = f"{calendar.month_abbr[month].upper()} {year}"
        svg.append(f'<text x="87" y="{y+9}" font-family="Arial, DejaVu Sans, sans-serif" font-size="25" letter-spacing="2" fill="{ink}">{label}</text>')
        for number in range(1, calendar.monthrange(year, month)[1] + 1):
            day = date(year, month, number)
            x = 235 + number * 41
            if day in days:
                svg.append(f'<rect x="{x-15}" y="{y-15}" width="30" height="30" rx="15" fill="url(#sun)"><title>{day}</title></rect>')
            elif day <= end:
                svg.append(f'<circle cx="{x}" cy="{y}" r="14" fill="{faint}" opacity=".18"/>')
            else:
                svg.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{faint}" opacity=".4"/>')
    return "\n".join(svg + ["</svg>", ""])


def publish(days, end):
    images = {theme: render(days, end, theme) for theme in ("light", "dark")}
    for theme, svg in images.items():
        Path(f"activity-{theme}.svg").write_text(svg, encoding="utf-8")
    Path("active-days.txt").write_text("".join(f"{d}\n" for d in sorted(days)))


if __name__ == "__main__":
    now = datetime.now(timezone.utc)
    end = now.date()
    start = end - timedelta(days=364)
    previous = {date.fromisoformat(d) for d in Path("active-days.txt").read_text().splitlines()}
    try:
        dates = active_days(fetch(start, now), start, end, previous)
    except Exception as error:
        # Never print provider responses or request details to a public job log.
        message = str(error) if isinstance(error, CalendarError) else type(error).__name__
        raise SystemExit(f"Calendar refresh stopped: {message}") from None
    publish(dates, end)
