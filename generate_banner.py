"""Draws the README images that do not change by themselves: the banner, the landmark of each
stop and the city seen from above. Run it only when the wording or the drawing changes:

    python generate_banner.py
"""
import random

from paper import CALM, DATA, INK, IPE, LOOKS, PAPER, along, curve, flight, n, paper_plane, path_of, place, text, text_width, tidy, tiles

# The skyline, west to east as in the real city: (landmark, left edge of its drawing, width, scale).
SKYLINE = [("torre", 27, 42, 2.7), ("rodoviaria", 6, 84, 1.25), ("biblioteca", 8, 80, 1.35), ("museu", 3, 90, 1.4), ("catedral", 17, 62, 1.6), ("esplanada", 5, 82, 1.7), ("congresso", 4, 88, 2.0), ("ponte", 2, 92, 1.8)]
STOPS = {"congresso": "National Congress", "catedral": "Cathedral", "aeroporto": "Airport", "asas-alerta": "South Wing", "rodoviaria": "Bus Station", "biblioteca": "National Library"}


def sky(look, w, h, seed=3):
    a, b, c = look["sky"]
    out = [f'<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="{a}"/><stop offset=".45" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient></defs><path fill="url(#sky)" d="M0 0h{w}v{h}H0z"/>']
    rng = random.Random(seed)
    if look is LOOKS["night"]:
        spots = [(rng.uniform(0, w), rng.uniform(0, h * .6)) for _ in range(w // 11)]
        for i, (x, y) in enumerate(p for p in spots if p[1] > 140 or p[0] > w * .63):
            out.append(f'<circle class="s{i % 3}" cx="{n(x)}" cy="{n(y)}" r="{n(rng.uniform(.6, 1.7))}" fill="#fff" opacity="{n(rng.uniform(.4, .9))}"/>')
    return "".join(out)


def cloud(x, y, k, look, cls):
    d = "M0 30C-4 14 14 6 26 14C32 -4 62 -6 70 12C86 4 104 14 100 30Z"
    color = "#ffffff" if look is LOOKS["day"] else "#24396a"
    return f'<g class="{cls}"><g transform="translate({x} {y}) scale({k})"><path fill="{look["shade"]}" opacity=".16" transform="translate(3 4)" d="{d}"/><path fill="{color}" d="{d}"/></g></g>'


def lit(x, y, scale, spots):
    """Lights left on, on the grid of a landmark's drawing."""
    return "".join(f'<path fill="{IPE}" d="M{n(x + a * scale)} {n(y - (56 - b) * scale)}h{n(w * scale)}v{n(h * scale)}h{n(-w * scale)}z"/>' for a, b, w, h in spots)


def dusk(look, x, y, w, h):
    """Tiles after dark: the same panel, with the night over it."""
    return f'<path fill="#0b1736" opacity=".5" d="M{x} {y}h{w}v{h}h{-w}z"/>' if look is LOOKS["night"] else ""


WINDOWS = {
    "rodoviaria": [(27, 37, 5, 6), (43, 37, 5, 6), (59, 37, 5, 6)],
    "biblioteca": [(23, 17, 8, 5), (50, 24, 8, 5), (68, 31, 8, 6)],
    "esplanada": [(10.8, 16, 3.6, 3), (16, 26, 3.6, 3), (21.2, 38, 3.6, 3), (42.2, 28, 3.2, 3), (46.8, 42, 3, 3), (65, 34, 3, 3), (83, 40, 3, 3)],
    "congresso": [(43.5, 14, 2, 3), (50.5, 20, 2, 3), (43.5, 31, 2, 3), (50.5, 36, 2, 3), (23, 50, 3, 3), (72, 50, 3, 3)],
    "torre": [(46.8, 1, 2.4, 2.4)],
}


def banner(look):
    w, h, floor = 1200, 420, 352
    out = [sky(look, w, floor + 20)]
    if look is LOOKS["day"]:
        out.append('<circle cx="1010" cy="74" r="70" fill="#fff0cf" opacity=".25"/><circle cx="1010" cy="74" r="38" fill="#fff6df"/>')
        out += [cloud(760, 60, 1.1, look, "c0"), cloud(1060, 118, .8, look, "c1")]
    else:
        out.append('<path fill="#f3efe4" d="M1010 44A30 30 0 1 0 1039 82A25 25 0 0 1 1010 44Z"/>')
        out += [cloud(790, 92, .9, look, "c0"), cloud(1070, 128, .7, look, "c1")]
    # The far side of the lake, and the ground: two sheets of paper.
    out.append(f'<path fill="{look["far"]}" d="M0 {floor - 34}C160 {floor - 62} 330 {floor - 30} 520 {floor - 44}S860 {floor - 66} 1200 {floor - 36}V{floor + 10}H0Z"/>')
    points = [(-90, 262), (130, 176), (380, 196), (640, 214), (850, 128), (1010, 122), (1300, 196)]
    line, run = curve(points)
    trail = path_of(line)
    out.append(f'<mask id="m" maskUnits="userSpaceOnUse" x="-100" y="0" width="1420" height="420"><path class="reveal" pathLength="1" fill="none" stroke="#fff" stroke-width="12" stroke-dasharray="1 1" d="{trail}"/></mask>')
    out.append(f'<g mask="url(#m)"><path class="trail" fill="none" stroke="{IPE}" stroke-width="4" stroke-linecap="round" stroke-dasharray=".1 11" d="{trail}"/></g>')
    out.append(f'<path fill="{look["edge"]}" d="M0 {floor - 8}H1010L992 {h}H0Z"/><path fill="{look["ground"]}" d="M0 {floor - 3}H1003L984 {h}H0Z"/><path fill="{look["lake"]}" d="M1010 {floor - 4}H1200V{h}H984Z"/>')
    total = sum(width * k for _, _, width, k in SKYLINE)
    gap, x = (w - 2 * 34 - total) / (len(SKYLINE) - 1), 34
    for name, left, width, k in SKYLINE:
        out.append(place(name, x - left * k, floor + 8, k, look))
        if look is LOOKS["night"]:
            out.append(lit(x - left * k, floor + 8, k, WINDOWS.get(name, [])))
        x += width * k + gap
    out.append(tiles("catedral", 0, h - 40, 20, 60, 2, seed=8) + dusk(look, 0, h - 40, w, 40))
    (px, py), turn = along(line, run, .62)
    out.append(f'<g class="plane" style="transform:translate({n(px)}px,{n(py)}px) rotate({n(turn)}deg)">{paper_plane(.95)}</g>')
    out.append(text("Tiago Santos Bittencourt", 40, 84, 58, look["text"], "bold"))
    out.append(text("Tech lead and data engineer at GovHub-br", 42, 126, 27, look["text"]))
    # 16 s a lap: 10 s in the air, then the trail fades. It opens mid-flight, never on an empty sky.
    css = (
        flight("fly", line, run, 0, .62) + "@keyframes draw{0%{stroke-dashoffset:1}62%,100%{stroke-dashoffset:0}}@keyframes gone{0%,70%{opacity:1}84%,100%{opacity:0}}"
        "@keyframes drift{to{transform:translateX(26px)}}@keyframes blink{to{opacity:.2}}"
        ".plane{animation:fly 16s -5.5s linear infinite}.reveal{stroke-dashoffset:0;animation:draw 16s -5.5s linear infinite}.trail{animation:gone 16s -5.5s linear infinite}"
        ".c0{animation:drift 13s ease-in-out infinite alternate}.c1{animation:drift 19s ease-in-out infinite alternate-reverse}.s0{animation:blink 4s ease-in-out infinite alternate}" + CALM
    )
    return svg(w, h, css, "".join(out), "Tiago Santos Bittencourt, tech lead and data engineer at GovHub-br. A paper plane flies over the landmarks of Brasília.")


def stop(name, label, look):
    w, h, floor = 420, 170, 132
    k = {"congresso": 1.9, "catedral": 1.85, "aeroporto": 1.8, "asas-alerta": 1.6}.get(name, 1.75)
    x = w - 96 * k - 18
    body = [sky(look, w, floor, seed=len(name))]
    if look is LOOKS["day"]:
        body.append(cloud(34, 74, .55, look, "c0"))
    body.append(f'<path fill="{look["edge"]}" d="M0 {floor - 10}H{w}V{h}H0Z"/><path fill="{look["ground"]}" d="M0 {floor - 6}H{w}V{h}H0Z"/>')
    body.append(place(name, x, floor + 2, k, look))
    if look is LOOKS["night"]:
        body.append(lit(x, floor + 2, k, WINDOWS.get(name, [])))
    body.append(tiles(name, 0, h - 28, 28, 15, seed=len(label)) + dusk(look, 0, h - 28, w, 28))
    body.append(text(label, 20, 42, 25, look["text"], "bold"))
    return svg(w, h, "", "".join(body), label)


def city():
    """The plane city from above, at night, nose up, with a light on for every stop."""
    m, look, w, h = DATA["map"], LOOKS["night"], 1200, 560
    stops = {k: v for k, v in m["stops"].items() if k not in ("abertura", "final", "medalhao", "esplanada", "asas-pressao")}
    lights = "".join(f'<circle class="l{i % 3}" cx="{n(p["x"])}" cy="{n(p["z"])}" r="9" fill="{IPE}" opacity=".35"/><circle cx="{n(p["x"])}" cy="{n(p["z"])}" r="3.2" fill="#fff3c9"/>' for i, p in enumerate(stops.values()))
    body = (
        f'<path fill="#101d36" d="M0 0h{w}v{h}H0z"/><g transform="translate(765 330) scale(.88) rotate(-106.7)" fill="none" stroke-linecap="round" stroke-linejoin="round">'
        f'<path fill="#0a1838" stroke="#2a4273" stroke-width="2" d="{m["lake"]}"/><path stroke="#8c7440" stroke-width=".9" d="{m["thin"]}"/><path stroke="#e3b04b" stroke-width="2.4" d="{m["wide"]}"/>{lights}</g>'
        '<defs><linearGradient id="v"><stop stop-color="#101d36"/><stop offset="1" stop-color="#101d36" stop-opacity="0"/></linearGradient></defs>'
        f'<path fill="url(#v)" d="M250 0h270v{h}H250z"/><path fill="#101d36" d="M0 0h251v{h}H0z"/>'
        + text("Up close,", 56, 214, 46, PAPER, "bold") + text("they're projects.", 56, 268, 46, PAPER, "bold")
        + text("From above,", 56, 340, 46, IPE, "bold") + text("they're me.", 56, 394, 46, IPE, "bold")
    )
    css = "@keyframes glow{to{opacity:.7}}.l0{animation:glow 3s ease-in-out infinite alternate}.l1{animation:glow 4s 1s ease-in-out infinite alternate}.l2{animation:glow 5s 2s ease-in-out infinite alternate}" + CALM
    return svg(w, h, css, body, "Up close, they're projects. From above, they're me. Brasília at night, shaped like a plane, with a light on for every stop.")


def button():
    """The way to the portfolio: an ipê yellow button, with the plane about to leave."""
    label, size, h = "Fly to my portfolio", 27, 76
    w = round(116 + text_width(label, size, "bold") + 34)
    plane = paper_plane(.62).replace(f'fill="{IPE}"', f'fill="{INK}"')
    body = (
        f'<rect y="5" width="{w}" height="{h - 5}" rx="16" fill="#a87b00"/><rect width="{w}" height="{h - 6}" rx="16" fill="{IPE}"/>'
        f'<path fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round" stroke-dasharray=".1 7" d="M18 49C26 47 31 45 37 42"/>'
        f'<g transform="translate(68 36) rotate(-12)"><g class="go">{plane}</g></g>'
        + text(label, 112, 45, size, INK, "bold")
    )
    css = "@keyframes go{0%,55%,100%{transform:none}75%{transform:translate(7px,-1px)}}.go{animation:go 3.6s ease-in-out infinite}" + CALM
    return svg(w, h, css, body, label)


def svg(w, h, css, body, label):
    return tidy(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}"><style>{css}</style><defs><clipPath id="r"><rect width="{w}" height="{h}" rx="14"/></clipPath></defs><g clip-path="url(#r)">{body}</g></svg>')


def main():
    files = {"city": city(), "button-flight": button()}
    for hour, look in LOOKS.items():
        files[f"banner-{hour}"] = banner(look)
        files.update({f"stop-{name}-{hour}": stop(name, label, look) for name, label in STOPS.items()})
    for name, drawing in files.items():
        with open(f"assets/{name}.svg", "w", encoding="utf-8") as f:
            f.write(drawing)
        print(f"assets/{name}.svg", f"{len(drawing) // 1024} KB")


if __name__ == "__main__":
    main()
