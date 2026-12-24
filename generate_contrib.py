"""Generates dist/contributions-day.svg and dist/contributions-night.svg: a paper plane flies
over the last year and each day lights up as it goes by, like a city at dusk.

Usage:
    GH_USERNAME=... GITHUB_TOKEN=... python generate_contrib.py
    python generate_contrib.py --demo    # synthetic data, for local preview
"""
import datetime
import os
import random
import sys

from generate_stats import gh_graphql
from paper import CALM, LOOKS, curve, flight, mix, paper_plane, text, tidy

# Empty day, then the four levels: tile blue by day, ipê yellow city lights by night.
LEVEL_COLORS = {
    "day": ["#ebe4d5", "#b9d0ea", "#7fa8d8", "#3f74bb", "#1f4f9d"],
    "night": ["#1d2a44", "#6e5c26", "#a88119", "#f0b000", "#ffe08a"],
}
LEVELS = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

CELL, GAP = 11, 3
PITCH = CELL + GAP
PAD_X, GRID_TOP = 25, 74
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# One lap, in seconds: the flight, the year fully lit, and the lights going out.
FLY, LAP, GLOW, OUT = 9.0, 20.0, 0.5, 17.0


def fetch_calendar(username: str, token: str):
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date weekday contributionLevel } }
          }
        }
      }
    }
    """
    cal = gh_graphql(query, {"login": username}, token)["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [
        [(d["weekday"], d["date"], LEVELS[d["contributionLevel"]]) for d in w["contributionDays"]]
        for w in cal["weeks"]
    ]
    return cal["totalContributions"], weeks


def demo_calendar(seed: int = 7):
    """Synthetic year with more/less active weeks, for testing the visual."""
    rng = random.Random(seed)
    today = datetime.date.today()
    start = today - datetime.timedelta(days=364)
    start -= datetime.timedelta(days=(start.weekday() + 1) % 7)  # Sunday
    weeks, total, day = [], 0, start
    while day <= today:
        week = []
        intensity = rng.random()
        for _ in range(7):
            if day > today:
                break
            weekday = (day.weekday() + 1) % 7
            p = 0.25 + 0.6 * intensity - (0.25 if weekday in (0, 6) else 0)
            level = 0
            if rng.random() < p:
                level = rng.choices([1, 2, 3, 4], weights=[4, 3, 2, 1])[0]
                total += level * rng.randint(1, 4)
            week.append((weekday, day.isoformat(), level))
            day += datetime.timedelta(days=1)
        weeks.append(week)
    return total, weeks


def month_labels(weeks, color):
    out, last = [], None
    for x, week in enumerate(weeks):
        month, day = int(week[0][1][5:7]), week[0][1][8:10]
        if month != last and x < len(weeks) - 2:
            if last is not None or day <= "07":
                out.append(text(MONTHS[month - 1], PAD_X + x * PITCH, GRID_TOP - 9, 10.5, color))
            last = month
    return "".join(out)


def render_svg(username: str, total: int, weeks, hour: str) -> str:
    look, colors = LOOKS[hour], LEVEL_COLORS[hour]
    grid = len(weeks) * PITCH - GAP
    width, height, bottom = PAD_X * 2 + grid, GRID_TOP + 7 * PITCH + 38, GRID_TOP + 7 * PITCH - GAP

    # The way across: long, low waves over the seven rows, from edge to edge.
    y = [GRID_TOP + 7 * PITCH * share for share in (.75, .7, .2, .72, .24, .6, .2, .1)]
    x = [-50, PAD_X, PAD_X + grid * .2, PAD_X + grid * .4, PAD_X + grid * .6, PAD_X + grid * .8, PAD_X + grid, width + 50]
    line, run = curve(list(zip(x, y)))
    when = {}
    for (px, _), r in zip(line, run):
        when.setdefault(round(px), FLY * r / run[-1])

    css = [flight("fly", line, run, 0, FLY / LAP), f".fly{{animation:fly {LAP:g}s linear infinite}}"]
    for level in range(1, 5):
        dim = mix(colors[0], colors[level], .4)
        css.append(
            f"@keyframes on{level}{{0%{{fill:{dim}}}{100 * GLOW / LAP:g}%,{100 * (OUT - FLY) / LAP:g}%{{fill:{colors[level]}}}{100 * (OUT - FLY + 1) / LAP:g}%,100%{{fill:{dim}}}}}"
            f".d{level}{{fill:{colors[level]};animation:on{level} {LAP:g}s linear infinite backwards}}"
        )
    cells = []
    for col, week in enumerate(weeks):
        for row, _, level in week:
            cx, cy = PAD_X + col * PITCH, GRID_TOP + row * PITCH
            look_of = f'class="d{level}" style="animation-delay:{when[round(cx + CELL / 2)]:.2f}s"' if level else f'fill="{colors[0]}"'
            cells.append(f'<rect x="{cx}" y="{cy}" width="{CELL}" height="{CELL}" rx="2" {look_of}/>')

    legend_x, legend_y = width - PAD_X - 5 * PITCH - 32, bottom + 14
    legend = text("Less", legend_x - 7, legend_y + 9, 10.5, look["muted"], anchor="end") + text("More", legend_x + 5 * PITCH + 4, legend_y + 9, 10.5, look["muted"])
    legend += "".join(f'<rect x="{legend_x + i * PITCH}" y="{legend_y}" width="{CELL}" height="{CELL}" rx="2" fill="{c}"/>' for i, c in enumerate(colors))

    return tidy(f'''<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{username}: {total:,} contributions in the last year">
  <style>{"".join(css)}{CALM[:-1]}.fly{{display:none}}}}</style>
  <defs><clipPath id="r"><rect width="{width}" height="{height}" rx="12"/></clipPath></defs>
  <rect x=".5" y=".5" rx="12" width="{width - 1}" height="{height - 1}" fill="{look["panel"]}" stroke="{look["border"]}"/>
  {text(f"{total:,} contributions in the last year", PAD_X, 36, 18, look["body"], "bold")}
  {month_labels(weeks, look["muted"])}{"".join(cells)}{legend}
  <g clip-path="url(#r)"><g class="fly" style="transform:translate(-90px,0)">{paper_plane(.5)}</g></g>
</svg>''')


def main():
    username = os.environ.get("GH_USERNAME", "TiagoSBittencourt")
    if "--demo" in sys.argv:
        total, weeks = demo_calendar()
    else:
        token = os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN")
        if not token:
            print("Set GH_PAT (or GITHUB_TOKEN), or run with --demo.", file=sys.stderr)
            sys.exit(1)
        total, weeks = fetch_calendar(username, token)

    os.makedirs("dist", exist_ok=True)
    for hour in LOOKS:
        with open(f"dist/contributions-{hour}.svg", "w", encoding="utf-8") as f:
            f.write(render_svg(username, total, weeks, hour))
        print(f"Generated: dist/contributions-{hour}.svg")


if __name__ == "__main__":
    main()
