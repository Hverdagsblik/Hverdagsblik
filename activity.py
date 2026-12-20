"""Calendar of relative contribution levels. No counts, projects or event data."""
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
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
         "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
LABELS = ("No activity", "Low", "Moderate", "High", "Very high")
PALETTES = {
    "dark": ("#223746", "#155B9D", "#188BDF", "#69BCFF", "#C6ECFF"),
    "light": ("#D3DBDF", "#89C5F4", "#428ED6", "#175EA8", "#0B3166"),
}


class CalendarError(ValueError):
    """Only our fixed diagnostics may appear in public logs."""


def active_days(response, start, end, previous=()):
    if response.get("errors"):
        raise CalendarError("Incomplete response")
    viewer = response["data"]["viewer"]
    if viewer["login"] != "Hverdagsblik":
        raise CalendarError("Unexpected account")
    weeks = viewer["contributionsCollection"]["contributionCalendar"]["weeks"]
    seen, active = set(), {}
    for week in weeks:
        for cell in week["contributionDays"]:
            day = date.fromisoformat(cell["date"])
            level = cell["contributionLevel"]
            if day in seen or level not in LEVEL:
                raise CalendarError("Unrecognised calendar")
            seen.add(day)
            if start <= day <= end and LEVEL[level]:
                active[day] = LEVEL[level]
    if any(start + timedelta(days=i) not in seen for i in range((end - start).days + 1)):
        raise CalendarError("Calendar gap")
    if any(day >= start and day not in active for day in previous):
        raise CalendarError("Previously observed activity is missing")
    return active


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


def month_offset(first, offset):
    year, month = divmod(first.month - 1 + offset, 12)
    return date(first.year + year, month + 1, 1)


def short_date(day):
    return f"{day.day} {calendar.month_abbr[day.month]} {day.year}"


def week_grid(first, stop, active, end, top, width, colors):
    """Align partial weeks to real weekdays, leaving slots outside the period blank."""
    monday = first - timedelta(days=first.weekday())
    columns = ((stop - monday).days + 6) // 7
    left = 139
    pitch = (width - left - 72) / columns
    size = 20
    marks = []
    for row in (0, 2, 4, 6):
        marks.append(f'<text x="69" y="{top + row * 26 + 18}">{calendar.day_abbr[row]}</text>')
    for i in range((stop - first).days):
        day = first + timedelta(days=i)
        column, row = divmod((day - monday).days, 7)
        x = left + column * pitch
        y = top + row * 26
        if day.day == 1:
            marks.append(f'<text x="{x:.1f}" y="{top-19}">{calendar.month_abbr[day.month]}</text>')
        level = active.get(day, 0)
        if day > end:
            paint = 'fill="none" stroke="currentColor" stroke-opacity=".38" stroke-width="1.5"'
        else:
            paint = f'fill="{colors[level]}"'
        title = f'<title>{day} · {LABELS[level]}</title>' if level else ""
        marks.append(f'<rect data-date="{day}" x="{x:.1f}" y="{y}" width="{size}" height="{size}" rx="5" {paint}>{title}</rect>')
    return "\n".join(marks)


def render(days, end, theme, compact=False):
    first = month_offset(end, -11)
    stop = month_offset(end, 1)
    active = {day: level for day, level in days.items() if first <= day <= end}
    colors = PALETTES[theme]
    scale = "".join(f'<rect x="{i*29}" y="-10" width="21" height="21" rx="5" fill="{color}"/>'
                    for i, color in enumerate(colors))
    description = ", ".join(f"{d} ({LABELS[active[d]]})" for d in sorted(active))
    span = str(end.year) if first.year == end.year else (
        f"{calendar.month_abbr[first.month]} {first.year} – {calendar.month_abbr[end.month]} {end.year}")
    note = f"Updated {short_date(end)}"
    if days and first <= min(days) <= end:
        note = f"First active {short_date(min(days))}"

    # The original banner defines the shared navy, ivory and solar gradients.
    banner = Path(f"banner-{theme}.svg").read_text()
    defs = banner[banner.index("<defs>"):banner.index("</defs>") + 7]
    ink, text = ("#F0D39A", "#C0D6DF") if theme == "dark" else ("#765638", "#193442")
    width, height = (900, 774) if compact else (1600, 504)
    months = 6 if compact else 12
    grids = [week_grid(month_offset(first, i), month_offset(first, i + months),
                       active, end, 193 + 270 * row, width, colors)
             for row, i in enumerate(range(0, 12, months))]
    mid = width // 2
    footer = height - 79
    divider = f"M70 398H{width-70}" if compact else ""
    rays = "".join(f'<path d="M0 -16V-24" transform="rotate({a})"/>' for a in range(0, 360, 20))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title dates">
<title id="title">GitHub activity · {span} · Through {short_date(end)}</title>
<desc id="dates">Relative activity by date: {description or "none"}.</desc>
{defs}
<rect width="{width}" height="{height}" fill="url(#background)"/>
<rect x="36" y="36" width="{width-72}" height="{height-72}" rx="22" fill="none" stroke="url(#gold)" stroke-width="1.25" opacity=".8"/>
<path d="M{mid-30} 36h60 M{mid-30} {height-36}h60" stroke="url(#background)" stroke-width="5"/>
<path d="M{mid-10} 36l10 -10 10 10 -10 10Z M{mid-10} {height-36}l10 -10 10 10 -10 10Z" fill="none" stroke="url(#gold)" stroke-width="1.6"/>
<g transform="translate(95 93)" stroke="{ink}" stroke-width="1.5">
<circle r="11" fill="url(#sun)"/>{rays}
</g>
<g fill="{ink}" font-family="Georgia, DejaVu Serif, serif">
<text x="144" y="106" font-size="40">{"Activity" if compact else "GitHub activity"}</text>
<text x="{width-73}" y="104" text-anchor="end" font-size="30" letter-spacing="1.5">{span}</text>
</g>
<path d="M70 133H{width-70} {divider} M70 {footer-27}H{width-70}" stroke="{ink}" opacity=".28" stroke-width="1.3"/>
<g color="{text}" fill="{text}" font-family="Arial, DejaVu Sans, sans-serif" font-size="24">
{''.join(grids)}
<text x="70" y="{footer+8}">{note}</text>
<g transform="translate({width-451} {footer})">
<text x="-15" y="8" text-anchor="end">Less</text>
<g id="scale">{scale}</g>
<text x="153" y="8">More</text>
<rect x="235" y="-10" width="20" height="20" rx="5" fill="none" stroke="{text}" stroke-opacity=".38" stroke-width="1.5"/>
<text x="267" y="8">Upcoming</text>
</g>
</g>
</svg>
'''


def publish(days, end, destination=Path("."), history=()):
    images = {
        f"{prefix}{theme}": render(days, end, theme, compact=bool(prefix))
        for theme in ("light", "dark") for prefix in ("", "mobile-")
    }
    for theme, svg in images.items():
        (destination / f"activity-{theme}.svg").write_text(svg, encoding="utf-8")
    (destination / "active-days.txt").write_text("".join(f"{d}\n" for d in sorted(set(history).union(days))))


def refresh(now):
    end = now.date()
    start = min(month_offset(end, -11), end - timedelta(days=364))
    previous = {date.fromisoformat(d) for d in Path("active-days.txt").read_text().splitlines()}
    levels = active_days(fetch(start, now), start, end, previous)
    publish(levels, end, history=previous)


if __name__ == "__main__":
    try:
        refresh(datetime.now(timezone.utc))
    except Exception as error:
        # Never print provider responses or request details to a public job log.
        message = str(error) if isinstance(error, CalendarError) else type(error).__name__
        raise SystemExit(f"Calendar refresh stopped: {message}") from None
