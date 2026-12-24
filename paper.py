"""Paper Brasília: the palette, letters, landmarks and tiles that every README image shares.

The shapes in assets/brasilia.json come from the portfolio (landmarks, tiles, city map) and from
Overpass, already as outlines, because GitHub does not load web fonts inside SVG images.
City map: Overture Maps Foundation, (c) OpenStreetMap contributors (ODbL). Overpass: SIL OFL 1.1.
"""
import json
import math
import random
import re
from pathlib import Path

DATA = json.loads((Path(__file__).parent / "assets" / "brasilia.json").read_text(encoding="utf-8"))

INK, PAPER, NIGHT, IPE = "#1b2430", "#fbf8f1", "#101a2c", "#f0b000"
CALM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
DAY_LOOK = {
    "sky": ["#1f67b0", "#3a86c8", "#d3e6ee"], "far": "#9fb98f", "ground": "#71914b", "edge": "#5d7c3d", "lake": "#7ba7b3",
    "wall": "#fdfaf3", "shade": "#7d6f52", "line": "#6d6352", "text": PAPER, "panel": PAPER, "border": "#dcd3c0", "body": INK, "muted": "#666b71",
}
NIGHT_LOOK = {
    "sky": ["#040a1c", "#0b1736", "#2b4274"], "far": "#1a2b52", "ground": "#182844", "edge": "#22365a", "lake": "#2c3f4f",
    "wall": "#33477a", "shade": "#0a1226", "line": "#b9c6e4", "text": PAPER, "panel": NIGHT, "border": "#2d3c5c", "body": PAPER, "muted": "#a6b0c4",
}
LOOKS = {"day": DAY_LOOK, "night": NIGHT_LOOK}


def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def mix(a, b, amount):
    one, two = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * amount):02x}" for x, y in zip(one, two))


def text_width(s, size, font="text"):
    f = DATA["letters"][font]
    return sum(f["glyphs"][c][0] + f["kern"].get(s[i:i + 2], 0) for i, c in enumerate(s)) * size / f["em"]


def text(s, x, y, size, color, font="text", anchor="start"):
    """A line of text as outlines, with the font's own kerning."""
    f, k = DATA["letters"][font], size / DATA["letters"][font]["em"]
    x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * text_width(s, size, font)
    out, at = [], 0
    for i, c in enumerate(s):
        width, d = f["glyphs"][c]
        if d:
            out.append(f'<path transform="translate({at})" d="{d}"/>')
        at += width + f["kern"].get(s[i:i + 2], 0)
    return f'<g fill="{color}" transform="translate({n(x)} {n(y)}) scale({k:.4f} {-k:.4f})">{"".join(out)}</g>'


def place(name, x, y, scale, look, width=1.1):
    """A landmark cut out of paper, standing on y. x is the left of its 96 by 56 frame."""
    p = DATA["places"][name]
    return (
        f'<g transform="translate({n(x)} {n(y - 56 * scale)}) scale({n(scale)})" stroke-linejoin="round" stroke-linecap="round">'
        f'<path transform="translate(1.6 0)" fill="{look["shade"]}" opacity=".35" d="{p["body"]}"/>'
        f'<path fill="{look["wall"]}" stroke="{look["wall"]}" stroke-width="2" d="{p["body"]}"/>'
        f'<path fill="none" stroke="{look["line"]}" stroke-width="{width}" d="{p["lines"]}"/></g>'
    )


def tiles(name, x, y, size, across, down=1, seed=1):
    """A panel of blue and white tiles, each one turned as the seed says."""
    t, rng, out = DATA["tiles"][name], random.Random(seed), []
    for i in range(across * down):
        turn = rng.choice(t["turns"]) * 90
        out.append(f'<use href="#t-{name}" transform="translate({n(x + i % across * size)} {n(y + i // across * size)}) scale({n(size / 24)}) rotate({turn} 12 12)"/>')
    return (
        f'<defs><g id="t-{name}">{t["art"]}</g></defs>'
        f'<path fill="#fff" d="M{n(x)} {n(y)}h{n(across * size)}v{n(down * size)}h{n(-across * size)}z"/>{"".join(out)}'
    )


def paper_plane(scale=1.0):
    """The plane from the side, nose to the right, its keel in ipê yellow."""
    return (
        f'<g transform="scale({n(scale)})" stroke="{INK}" stroke-width="1.6" stroke-linejoin="round">'
        '<path fill="#dfe3e8" d="M46 -4 -34 -24 -18 2Z"/>'
        f'<path fill="{IPE}" d="M46 -4 -18 2 -16 24Z"/>'
        '<path fill="#fff" d="M46 -4 -8 8 -30 30 -40 12Z"/></g>'
    )


def curve(points, samples=400):
    """A smooth line through the points: positions spaced evenly along its length, and its path."""
    ends = [points[0], *points, points[-1]]
    line = []
    for i in range(1, len(ends) - 2):
        a, b, c, d = ends[i - 1:i + 3]
        for j in range(samples):
            t = j / samples
            line.append(tuple(
                0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3)
                for k in (0, 1)))
    line.append(points[-1])
    run = [0]
    for p, q in zip(line, line[1:]):
        run.append(run[-1] + math.dist(p, q))
    return line, run


def along(line, run, share):
    """Position and heading, in degrees, at a share of the line."""
    want = share * run[-1]
    i = min(max(1, next((k for k, r in enumerate(run) if r >= want), len(run) - 1)), len(run) - 1)
    a, b = line[max(0, i - 12)], line[min(len(line) - 1, i + 12)]
    return line[i], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def flight(name, line, run, start, end, steps=36):
    """Keyframes that carry the plane down the line between two shares of the cycle."""
    out = []
    for i in range(steps + 1):
        (x, y), turn = along(line, run, i / steps)
        out.append(f"{100 * (start + (end - start) * i / steps):.2f}%{{transform:translate({n(x)}px,{n(y)}px) rotate({n(turn)}deg)}}")
    return f"@keyframes {name}{{{''.join(out)}}}"


def path_of(line, every=20):
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in [*line[::every], line[-1]])


def tidy(svg):
    return re.sub(r">\s+<", "><", svg.strip()) + "\n"
