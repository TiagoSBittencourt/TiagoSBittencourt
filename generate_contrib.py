"""Generates dist/contrib-bear.svg: a little bear Patronus that walks across the
contribution graph lighting up the days, until Nox puts them out again.

Usage:
    GH_USERNAME=... GITHUB_TOKEN=... python generate_contrib.py
    python generate_contrib.py --demo    # synthetic data, for local preview
"""
import datetime
import os
import random
import sys

from generate_stats import BG, BORDER, TITLE, TEXT, MUTED, gh_graphql

# ---------- Cell palette (empty -> more contributions) ----------
EMPTY = "#182a50"
LEVEL_COLORS = [EMPTY, "#4a74b8", "#7fb0dc", "#b5dcf3", "#ffffff"]
# Before the bear arrives: dim, but still readable as data.
DIM_COLORS = [EMPTY, "#22396a", "#2c4a80", "#385c96", "#476fad"]
LEVELS = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

# ---------- Bear ----------
LIGHT = "#e2f5ff"
# Same outline as the portfolio (src/scripts/bear.js), in a 400x260 box.
BEAR = "M40 130C40 90 70 62 115 60C150 58 170 66 195 62C215 58 228 44 250 42C268 40 278 46 290 50C290 36 302 29 311 36C317 41 317 48 315 53C328 56 338 66 344 76C352 79 364 83 367 90C370 99 364 106 354 107C340 110 326 111 316 114C302 124 292 138 286 152C284 175 292 196 296 214C305 216 311 222 309 230L268 230C262 205 256 188 250 172C246 192 236 206 232 214C240 217 243 224 241 230L202 230C202 208 208 190 208 175C186 179 168 178 150 173C146 190 150 205 156 214C164 216 169 224 167 230L128 230C124 210 114 198 102 190C94 202 90 210 92 216C100 218 105 224 103 230L62 230C56 200 40 175 40 130Z"

# ---------- Layout ----------
CELL, GAP = 11, 3
PITCH = CELL + GAP
PAD_X = 25
GRID_TOP = 62
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
FONT = "Segoe UI, Helvetica, Arial, sans-serif"

# ---------- Timing (seconds) ----------
STEP = 0.06          # time to walk one cell
INTRO = 0.8          # bear fades in
HOLD = 6.0           # pause with the whole year lit
FADE_OUT = 0.5
REFILL = 2.4         # Nox: a wave puts the lights out
IDLE = 0.8
GLOW = 0.35          # how long a cell takes to light up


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


def plan_route(cells: dict, start: tuple):
    """Nearest neighbor (Manhattan), walking in L-shapes from cell to cell.

    Returns the list of visited positions and the step at which each cell was lit.
    """
    remaining = {pos for pos, lvl in cells.items() if lvl > 0}
    pos, path, lit_at = start, [start], {}
    while remaining:
        target = min(
            remaining,
            key=lambda c: (abs(c[0] - pos[0]) + abs(c[1] - pos[1]), -cells[c], c[0], c[1]),
        )
        x, y = pos
        while (x, y) != target:
            if x != target[0]:
                x += 1 if target[0] > x else -1
            else:
                y += 1 if target[1] > y else -1
            path.append((x, y))
            if (x, y) in remaining:
                remaining.discard((x, y))
                lit_at[(x, y)] = len(path) - 1
        pos = target
    return path, lit_at


def cell_center(x, y):
    return PAD_X + x * PITCH + CELL / 2, GRID_TOP + y * PITCH + CELL / 2


def pct(t, total):
    return f"{100 * t / total:.3f}%"


def bear_svg() -> str:
    return (
        f'<circle r="17" fill="url(#halo)"/>'
        f'<path d="{BEAR}" transform="scale(.068) translate(-205 -140)" fill="{LIGHT}" stroke="{BG}" stroke-width="14" paint-order="stroke"/>'
    )


def render_svg(username: str, total: int, weeks) -> str:
    n_weeks = len(weeks)
    width = PAD_X * 2 + n_weeks * PITCH - GAP
    height = GRID_TOP + 7 * PITCH - GAP + 42

    cells = {}
    for x, week in enumerate(weeks):
        for weekday, _, level in week:
            cells[(x, weekday)] = level

    start = (-1, 3)
    path, lit_at = plan_route(cells, start)
    steps = len(path) - 1

    t_travel0 = INTRO
    t_travel1 = t_travel0 + steps * STEP
    t_fade = t_travel1 + HOLD
    t_refill0 = t_fade + FADE_OUT
    t_refill1 = t_refill0 + REFILL
    T = t_refill1 + IDLE

    css, rects = [], []

    # Cells: light up when the bear passes and go out in a left-to-right wave.
    for (x, y), level in sorted(cells.items()):
        cx, cy = PAD_X + x * PITCH, GRID_TOP + y * PITCH
        color = LEVEL_COLORS[level]
        if (x, y) not in lit_at:
            rects.append(f'<rect x="{cx}" y="{cy}" width="{CELL}" height="{CELL}" rx="2.5" fill="{color}"/>')
            continue
        dim = DIM_COLORS[level]
        t_lit = t_travel0 + lit_at[(x, y)] * STEP
        t_out = t_refill0 + REFILL * 0.75 * x / max(1, n_weeks - 1)
        name = f"c{x}_{y}"
        css.append(
            f"@keyframes {name}{{0%,{pct(t_lit, T)}{{fill:{dim}}}"
            f"{pct(t_lit + GLOW, T)},{pct(t_out, T)}{{fill:{color}}}"
            f"{pct(t_out + REFILL * 0.25, T)},100%{{fill:{dim}}}}}"
            f".{name}{{animation:{name} {T:.2f}s linear infinite}}"
        )
        rects.append(f'<rect class="{name}" x="{cx}" y="{cy}" width="{CELL}" height="{CELL}" rx="2.5" fill="{color}"/>')

    # Bear: keyframes only at turns (linear motion between them is uniform).
    corners = [0] + [
        i for i in range(1, steps)
        if (path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1])
        != (path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1])
    ] + [steps]
    sx, sy = cell_center(*path[0])
    frames = [f"0%{{transform:translate({sx:.1f}px,{sy:.1f}px)}}"]
    for i in corners:
        px, py = cell_center(*path[i])
        frames.append(f"{pct(t_travel0 + i * STEP, T)}{{transform:translate({px:.1f}px,{py:.1f}px)}}")
    frames.append(f"{pct(t_refill0, T)}{{transform:translate({px:.1f}px,{py:.1f}px)}}")
    frames.append(f"{pct(t_refill0 + 0.01, T)},100%{{transform:translate({sx:.1f}px,{sy:.1f}px)}}")
    css.append(f"@keyframes walk{{{''.join(frames)}}}.walk{{animation:walk {T:.2f}s linear infinite}}")
    css.append(
        f"@keyframes fade{{0%{{opacity:0}}{pct(INTRO * 0.8, T)},{pct(t_fade, T)}{{opacity:1}}"
        f"{pct(t_refill0, T)},100%{{opacity:0}}}}.fade{{animation:fade {T:.2f}s linear infinite}}"
    )
    css.append(
        f"@keyframes bob{{0%,100%{{transform:translateY(0) rotate(-3deg)}}50%{{transform:translateY(-1.2px) rotate(3deg)}}}}"
        f".bob{{animation:bob {STEP * 4:.2f}s ease-in-out infinite}}"
    )

    # Month labels (first week of each month).
    labels, last_month = [], None
    for x, week in enumerate(weeks):
        month = int(week[0][1][5:7])
        if month != last_month and x < n_weeks - 2:
            if last_month is not None or week[0][1][8:10] <= "07":
                labels.append(
                    f'<text x="{PAD_X + x * PITCH}" y="{GRID_TOP - 7}" fill="{MUTED}" font-size="9" font-family="{FONT}">{MONTHS[month - 1]}</text>'
                )
            last_month = month

    legend_y = GRID_TOP + 7 * PITCH - GAP + 18
    legend_x = width - PAD_X - 5 * PITCH - 28
    legend = [f'<text x="{legend_x - 6}" y="{legend_y + 9}" fill="{MUTED}" font-size="10" font-family="{FONT}" text-anchor="end">Less</text>']
    for i, color in enumerate(LEVEL_COLORS):
        legend.append(f'<rect x="{legend_x + i * PITCH}" y="{legend_y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{color}"/>')
    legend.append(f'<text x="{legend_x + 5 * PITCH + 3}" y="{legend_y + 9}" fill="{MUTED}" font-size="10" font-family="{FONT}">More</text>')

    return f'''<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{username}'s contribution graph">
  <style>{"".join(css)}.bob{{transform-box:fill-box;transform-origin:center}}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.walk{{display:none}}}}</style>
  <defs><radialGradient id="halo"><stop stop-color="#96d7f5" stop-opacity=".6"/><stop offset="1" stop-color="#96d7f5" stop-opacity="0"/></radialGradient></defs>
  <rect x="0.5" y="0.5" rx="12" width="{width - 1}" height="{height - 1}" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>
  <text x="{PAD_X}" y="30" fill="{TITLE}" font-size="17" font-weight="700" font-family="{FONT}">Contributions</text>
  <text x="{width - PAD_X}" y="30" fill="{TEXT}" font-size="12" font-family="{FONT}" text-anchor="end">{total:,} in the last year</text>
  {"".join(labels)}
  {"".join(rects)}
  {"".join(legend)}
  <g class="walk"><g class="fade" transform="scale(1.2)"><g class="bob">{bear_svg()}
  </g></g></g>
</svg>'''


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
    with open("dist/contrib-bear.svg", "w", encoding="utf-8") as f:
        f.write(render_svg(username, total, weeks))
    print("Generated: dist/contrib-bear.svg")


if __name__ == "__main__":
    main()
