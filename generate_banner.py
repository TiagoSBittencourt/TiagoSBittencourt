"""Generates the hand-drawn README images: assets/banner.svg, the three memory
phials and the crown. Text becomes outlines, because GitHub does not load web
fonts inside SVG images.

Run it only when the wording or the drawing changes:
    pip install fonttools brotli
    python generate_banner.py
"""
import random
import re

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

NIGHT, BLUE, FAR, WATER = "#0e1c3a", "#1d3a78", "#35568f", "#22365a"
INK, BRONZE, SILVER = "#eaf4fa", "#e0a573", "#cfe9f7"
# The bear from the portfolio (src/scripts/bear.js), in a 400x260 box.
BEAR = "M40 130C40 90 70 62 115 60C150 58 170 66 195 62C215 58 228 44 250 42C268 40 278 46 290 50C290 36 302 29 311 36C317 41 317 48 315 53C328 56 338 66 344 76C352 79 364 83 367 90C370 99 364 106 354 107C340 110 326 111 316 114C302 124 292 138 286 152C284 175 292 196 296 214C305 216 311 222 309 230L268 230C262 205 256 188 250 172C246 192 236 206 232 214C240 217 243 224 241 230L202 230C202 208 208 190 208 175C186 179 168 178 150 173C146 190 150 205 156 214C164 216 169 224 167 230L128 230C124 210 114 198 102 190C94 202 90 210 92 216C100 218 105 224 103 230L62 230C56 200 40 175 40 130Z"
CALM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"

FONTS = {
    "display": TTFont("assets/fonts/im-fell-double-pica-400.woff2"),
    "body": TTFont("assets/fonts/alegreya-sans-400.woff2"),
}


def text(s, x, y, size, color, font="display", anchor="start"):
    """Text as one outlined path."""
    f = FONTS[font]
    glyphs, cmap, k = f.getGlyphSet(), f.getBestCmap(), size / f["head"].unitsPerEm
    names = [cmap[ord(c)] for c in s]
    width = sum(glyphs[n].width for n in names) * k
    x -= {"start": 0, "middle": width / 2}[anchor]
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for n in names:
        glyphs[n].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += glyphs[n].width * k
    return f'<path fill="{color}" d="{pen.getCommands()}"/>'


def bear_polygon():
    """The outline as short straight segments."""
    tokens = re.findall(r"[MCLZ]|-?\d+", BEAR)
    points, i, cmd = [], 0, None
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd, i = tokens[i], i + 1
            continue
        n = 6 if cmd == "C" else 2
        v = [int(t) for t in tokens[i:i + n]]
        i += n
        if cmd == "C":
            (x0, y0), (x1, y1, x2, y2, x3, y3) = points[-1], v
            for j in range(1, 13):
                t = j / 12
                a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
                points.append((a * x0 + b * x1 + c * x2 + d * x3, a * y0 + b * y1 + c * y2 + d * y3))
        else:
            points.append(tuple(v))
    return points


def bear_dots(rng, edge=620, fill=420):
    poly = bear_polygon()
    sides = list(zip(poly, poly[1:] + poly[:1]))
    lengths = [((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 for a, b in sides]
    rim = []
    for (a, b) in rng.choices(sides, lengths, k=edge):
        t = rng.random()
        rim.append((a[0] + (b[0] - a[0]) * t + rng.gauss(0, 1.1), a[1] + (b[1] - a[1]) * t + rng.gauss(0, 1.1)))
    body = []
    while len(body) < fill:
        x, y = rng.uniform(35, 370), rng.uniform(28, 232)
        if sum((a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0] for a, b in sides) % 2:
            body.append((x, y))
    return rim, body


def dots(points):
    return "".join(f"M{x:.1f} {y:.1f}h0" for x, y in points)


def banner():
    rng = random.Random(7)
    stars = "".join(f'<circle cx="{rng.randrange(1200)}" cy="{rng.randrange(230)}" r="{rng.uniform(.5, 1.7):.1f}" opacity="{rng.uniform(.25, .85):.2f}"/>' for _ in range(90))
    rim, body = bear_dots(rng)
    groups = 6
    light = "".join(f'<g class="p p{i}"><path stroke-width="1.9" stroke="#e2f5ff" d="{dots(rim[i::groups])}"/><path stroke-width="1.3" stroke="#96d2f0" d="{dots(body[i::groups])}"/></g>' for i in range(groups))
    css = "".join(
        f".p{i}{{animation:g{i} 1.8s {i * .12:.2f}s cubic-bezier(.2,.7,.2,1) both,tw {2.6 + i * .4:.1f}s {2 + i * .3:.1f}s ease-in-out infinite alternate}}"
        f"@keyframes g{i}{{from{{opacity:0;transform:translate({rng.randint(-150, 150)}px,{rng.randint(90, 170)}px) scale(.3)}}}}" for i in range(groups))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 420" role="img" aria-label="Tiago Bittencourt, tech lead and data engineer at GovHub-br. A bear Patronus made of light walks on a lake.">
<style>{css}.p{{transform-origin:200px 230px}}@keyframes tw{{to{{opacity:.6}}}}.halo{{animation:h 5s ease-in-out infinite alternate}}@keyframes h{{to{{opacity:.7}}}}{CALM}</style>
<defs><clipPath id="r"><rect width="1200" height="420" rx="16"/></clipPath><linearGradient id="s" x2="0" y2="1"><stop stop-color="{NIGHT}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient><radialGradient id="h"><stop stop-color="#96d7f5" stop-opacity=".38"/><stop offset="1" stop-color="#96d7f5" stop-opacity="0"/></radialGradient></defs>
<g clip-path="url(#r)"><path fill="url(#s)" d="M0 0h1200v420H0z"/><g fill="#fff">{stars}</g>
<path fill="{FAR}" d="M0 262Q150 196 300 236T590 206T850 226T1060 150T1200 210V330H0z"/>
<path fill="#162e63" d="M0 300Q220 250 430 280T810 262T1200 240V330H0zM585 300v-54l5-15 5 15v10h12v-31l7-24 7 24v20h9v-7h4v7h5v-7h4v7h6v-45l8-28 8 28v49h12v-16l5-17 5 17v25h14v-9l4-14 4 14v52z"/>
<path fill="#e8b27f" d="M613 232h3v6h-3zM656 212h3v6h-3zM656 226h3v6h-3zM637 266h3v5h-3zM687 262h3v5h-3zM588 262h3v5h-3z"/>
<path fill="{WATER}" d="M0 322h1200v98H0z"/><path stroke="{SILVER}" stroke-width="1.5" opacity=".28" d="M0 340h190M560 348h120M900 396h260"/>
<ellipse class="halo" cx="930" cy="215" rx="330" ry="240" fill="url(#h)"/>
<g fill="none" stroke-linecap="round" transform="translate(712 82) scale(1.16)"><g id="b">{light}</g><use href="#b" transform="matrix(1 0 0 -.4 0 322)" opacity=".28"/></g>
{text("Tiago Bittencourt", 60, 128, 90, INK)}{text("Tech lead and data engineer, GovHub-br", 63, 184, 35, INK, "body")}{text("Raw data in. Clear decisions out.", 62, 388, 38, BRONZE)}</g></svg>
'''


def phial(name, strand, seconds):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" role="img" aria-label="A phial holding the memory of {name}">
<style>.f{{stroke-dasharray:46 200;animation:f {seconds}s linear infinite}}@keyframes f{{to{{stroke-dashoffset:-246}}}}{CALM}.g{{animation:g {seconds / 2}s ease-in-out infinite alternate}}@keyframes g{{to{{opacity:.45}}}}</style>
<defs><radialGradient id="h"><stop stop-color="#96d7f5" stop-opacity=".5"/><stop offset="1" stop-color="#96d7f5" stop-opacity="0"/></radialGradient></defs>
<rect width="400" height="300" rx="16" fill="{NIGHT}"/><ellipse class="g" cx="200" cy="130" rx="170" ry="120" fill="url(#h)"/>
<path fill="{BRONZE}" d="M180 26h40v22h-40z"/><path fill="#b9783f" d="M174 20h52v11h-52z"/>
<path fill="#2b4f94" fill-opacity=".55" stroke="{SILVER}" stroke-width="3" d="M182 48h36v32c0 12 44 30 44 74 0 38-26 58-62 58s-62-20-62-58c0-44 44-62 44-74z"/>
<path fill="#96d2f0" fill-opacity=".28" d="M141 146q30-12 60 0t59 0c4 46-22 63-60 63s-63-18-59-63z"/>
<g fill="none" stroke="{SILVER}" stroke-linecap="round" stroke-width="4"><path opacity=".55" d="{strand}"/><path class="f" stroke="#fff" d="{strand}"/></g>
<path stroke="#fff" stroke-opacity=".6" stroke-width="4" stroke-linecap="round" fill="none" d="M152 160q0-22 16-40"/>
{text(name, 200, 270, 50, INK, anchor="middle")}</svg>
'''


CROWN = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 34" role="img" aria-label="Crown"><path fill="{BRONZE}" stroke="#81430f" stroke-width="1.5" stroke-linejoin="round" d="M6 28 3 9l11 8L24 3l10 14 11-8-3 19z"/><path fill="#81430f" d="M6 29h36v3H6z"/><g fill="#fff" stroke="#81430f"><circle cx="3.500" cy="8" r="2.500"/><circle cx="24" cy="3.500" r="2.500"/><circle cx="44.500" cy="8" r="2.500"/></g></svg>
'''.replace(".500", ".5")

if __name__ == "__main__":
    images = {
        "banner": banner(),
        "memory-govhub": phial("GovHub-br", "M168 188c10-30 60-10 58-36s-50-10-50 10 40 34 62 12", 5),
        "memory-nexo": phial("Nexo", "M160 178c24 22 70 14 74-10s-34-32-44-12 22 34 36 18", 6),
        "memory-florence": phial("Florence", "M162 160c12 40 40 40 44 12s26-30 32-4-30 34-52 30", 7),
        "crown": CROWN,
    }
    for name, svg in images.items():
        with open(f"assets/{name}.svg", "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"assets/{name}.svg", len(svg) // 1024, "kB")
