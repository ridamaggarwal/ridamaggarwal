"""Builds poster.svg from live GitHub stats and the project screenshots.

Run with GITHUB_TOKEN set:  python generator/poster.py

All text is converted to outlines, because GitHub blocks web fonts inside images.
"""
import base64
import collections
import json
import math
import os
import random
import sys
import urllib.request

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
LOGIN = "ridamaggarwal"
W, H = 1200, 1660
INK, COAL, NIGHT = "#0b0c10", "#171a20", "#242932"
BONE, DUST, STEEL, RED = "#e9e3d5", "#b9b2a2", "#8d99a1", "#c4281e"
R = random.Random(7)


# ---------- text as outlines ----------
def load(name):
    return TTFont(os.path.join(HERE, "fonts", name))


FONTS = {
    "title": load("Anton-Regular.ttf"),
    "bold": load("BarlowCondensed-SemiBold.ttf"),
    "text": load("BarlowSemiCondensed-Medium.ttf"),
}


def text(s, x, y, size, fill=BONE, font="bold", track=0.0, anchor="start", extra=""):
    f = FONTS[font]
    glyphs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    k = size / f["head"].unitsPerEm
    names = [cmap.get(ord(c), ".notdef") for c in s]
    width = sum(hmtx[n][0] * k + track for n in names) - track
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    out = []
    for n in names:
        pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}")
        glyphs[n].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        out.append(pen.getCommands())
        x += hmtx[n][0] * k + track
    return f'<path d="{"".join(out)}" fill="{fill}" {extra}/>', width


def t(*a, **k):
    return text(*a, **k)[0]


def picture(name):
    with open(os.path.join(HERE, "shots", name + ".jpg"), "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()


def poly(pts, **attrs):
    a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {a}/>'


# The name fills the width. The swordsman stands on its letters, and the cut
# runs from his hand down through the name.
NAME_X, BASELINE = 58, 728
NAME_SIZE = 100 * 1084 / text(LOGIN, 0, 0, 100, font="title", track=1)[1]
LETTER_TOP = BASELINE - NAME_SIZE * FONTS["title"]["OS/2"].sxHeight / FONTS["title"]["head"].unitsPerEm
MAN_X = 900
SLOPE = -0.336


def cut_y(x):
    return LETTER_TOP - 135 + (x - (MAN_X - 95)) * SLOPE


svg, defs = [], []
add = svg.append


# ---------- top scene ----------
def scene():
    defs.append(f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{INK}"/>'
                f'<stop offset=".75" stop-color="{NIGHT}"/><stop offset="1" stop-color="{COAL}"/></linearGradient>')
    add(f'<rect width="{W}" height="800" fill="url(#sky)"/>')

    # Moon, shaded with print dots that grow towards the lower right.
    mx, my, mr = 876, 292, 252
    add(f'<circle cx="{mx}" cy="{my}" r="{mr}" fill="{BONE}"/>')
    dots = []
    step = 11
    for i in range(-24, 25):
        for j in range(-24, 25):
            x, y = i * step + (step / 2 if j % 2 else 0), j * step
            if math.hypot(x, y) > mr - 5:
                continue
            shade = (x * 0.55 + y * 0.83) / mr
            r = (shade + 0.12) * 5.4
            if r > 0.7:
                dots.append(f'<circle cx="{mx + x:.1f}" cy="{my + y:.1f}" r="{min(r, 5.2):.1f}"/>')
    add(f'<g fill="{STEEL}" opacity=".62">{"".join(dots)}</g>')

    # Long flat clouds crossing the moon.
    for cx, cy, cw, ch, col in [(690, 196, 330, 15, INK), (1080, 238, 300, 12, INK), (1010, 118, 260, 9, INK),
                                (250, 150, 420, 10, NIGHT), (120, 262, 360, 13, NIGHT)]:
        for dx, dy, k in [(0, 0, 1), (cw * .22, ch * .95, .62), (-cw * .2, -ch * .9, .5)]:
            a, b, y, hh = cx + dx - cw * k / 2, cx + dx + cw * k / 2, cy + dy, ch * k
            add(f'<path d="M{a:.0f} {y:.1f}C{a + cw * k * .25:.0f} {y - hh:.1f} {b - cw * k * .3:.0f} {y - hh * 1.1:.1f} {b:.0f} {y:.1f}'
                f'C{b - cw * k * .3:.0f} {y + hh * .55:.1f} {a + cw * k * .25:.0f} {y + hh * .5:.1f} {a:.0f} {y:.1f}Z" fill="{col}"/>')

    # City, back row then front row.
    for base, col, lit, lo, hi in [(800, "#1c2027", .10, 270, 400), (800, "#111318", .16, 150, 285)]:
        x = -20
        while x < W + 20:
            w, h = R.randint(46, 104), R.randint(lo, hi)
            if 730 < x + w / 2 < 1110:
                h = min(h, lo)
            add(f'<rect x="{x}" y="{base - h}" width="{w}" height="{h}" fill="{col}"/>')
            if R.random() < .45:
                add(f'<rect x="{x + w * .5:.0f}" y="{base - h - 30}" width="2.5" height="30" fill="{col}"/>')
            for wy in range(base - h + 14, base - 20, 17):
                for wx in range(x + 9, x + w - 9, 13):
                    if R.random() < lit:
                        add(f'<rect x="{wx}" y="{wy}" width="5" height="8" fill="{DUST}" opacity="{R.uniform(.25, .8):.2f}"/>')
            x += w + R.randint(-4, 8)

    # He stands on the letters of the name.
    swordsman(MAN_X, LETTER_TOP)

    rain = []
    for _ in range(120):
        x, y, n = R.uniform(-20, W), R.uniform(-20, 740), R.uniform(14, 46)
        rain.append(f"M{x:.0f} {y:.0f}l{-n * .24:.1f} {n:.1f}")
    add(f'<path d="{"".join(rain)}" stroke="{STEEL}" stroke-width="1.1" opacity=".38" fill="none"/>')


def swordsman(ox, oy):
    """An original character: straw hat, torn cloak, one long plain blade."""
    add(f'<g transform="translate({ox} {oy})">')
    # scarf tail
    add(f'<path d="M20 -286C70 -316 112 -270 160 -296C190 -312 214 -300 236 -318C226 -284 196 -268 164 -266'
        f'C120 -262 90 -246 34 -262Z" fill="{RED}"/>')
    add('<path d="M40 -276C84 -290 116 -262 168 -282" stroke="#7d1510" stroke-width="3" fill="none"/>')
    # legs
    add(f'<path d="M-44 -70L-50 -4L-66 2H-18L-12 -70ZM8 -70L20 -4L14 2H66L46 -8L44 -72Z" fill="{INK}"/>')
    add(f'<path d="M-44 -50L-50 -4L-66 1M8 -46L20 -4L15 1" stroke="{STEEL}" stroke-width="2" fill="none"/>')
    # cloak
    add(f'<path d="M-34 -282C-66 -266 -72 -226 -74 -180C-76 -130 -68 -92 -72 -48L-56 -62L-50 -28L-34 -54L-22 -22L-4 -52'
        f'L10 -24L26 -56L44 -30C76 -44 112 -46 150 -34L132 -58C162 -62 188 -78 210 -102L172 -100C166 -146 138 -186 104 -222'
        f'C84 -250 66 -276 34 -284Z" fill="{INK}"/>')
    # folds and rim light
    add(f'<path d="M-6 -250C-12 -190 -10 -120 -20 -40M28 -250C40 -190 38 -120 28 -70M56 -236C84 -180 96 -120 122 -70" '
        f'stroke="{NIGHT}" stroke-width="3.2" fill="none" stroke-linecap="round"/>')
    add(f'<path d="M-36 -280C-64 -264 -71 -226 -73 -180C-75 -140 -70 -100 -71 -62" stroke="{STEEL}" stroke-width="2.4" fill="none"/>')
    # sword arm
    add(f'<path d="M-52 -238C-84 -214 -104 -182 -106 -150L-84 -134C-70 -156 -54 -172 -30 -184Z" fill="{INK}"/>')
    add(f'<path d="M-54 -237C-85 -213 -104 -182 -106 -151" stroke="{STEEL}" stroke-width="2.2" fill="none"/>')
    # neck wrap, face in shadow, hat
    add(f'<path d="M-32 -312L-36 -284C-18 -262 22 -260 42 -282L32 -314Z" fill="{RED}"/>')
    add('<path d="M-34 -290C-14 -272 18 -270 40 -288" stroke="#7d1510" stroke-width="3" fill="none"/>')
    add(f'<path d="M-28 -326L-30 -304C-12 -292 18 -292 32 -306L30 -326Z" fill="{INK}"/>')
    add(f'<path d="M-98 -306C-54 -336 -20 -366 4 -386C28 -364 66 -334 108 -302C60 -314 -40 -320 -98 -306Z" fill="{INK}"/>')
    add(f'<path d="M4 -384L-60 -318M4 -384L-22 -318M4 -384L18 -316M4 -384L58 -312" stroke="{NIGHT}" stroke-width="2.2"/>')
    add(f'<path d="M-97 -307C-54 -336 -20 -366 4 -386" stroke="{STEEL}" stroke-width="2.6" fill="none"/>')
    add("</g>")

    # Blade: lies exactly on the cut.
    hx = ox - 95
    ang = math.atan(SLOPE)
    ux, uy = -math.cos(ang), -math.sin(ang)
    nx, ny = -uy, ux
    p = lambda d, o: (hx + ux * d + nx * o, cut_y(hx) + uy * d + ny * o)
    add(poly([p(-66, -4), p(18, -4), p(18, 5), p(-66, 5)], fill="#5a1410"))
    add("".join(poly([p(d, -4), p(d + 5, -4), p(d + 9, 5), p(d + 4, 5)], fill=INK) for d in range(-60, 14, 13)))
    add(poly([p(17, -13), p(23, -13), p(23, 14), p(17, 14)], fill=STEEL))
    add(poly([p(23, -5), p(395, -4), p(424, 5), p(23, 6)], fill="#d7dde0"))
    add(poly([p(23, 1), p(410, 1.5), p(424, 5), p(23, 6)], fill=STEEL))


def title():
    word = lambda fill: t(LOGIN, NAME_X, BASELINE, NAME_SIZE, fill=fill, font="title", track=NAME_SIZE / 100)
    far = 3000
    y0, y1 = cut_y(-100), cut_y(W + 100)
    defs.append(f'<clipPath id="above"><path d="M-100 {y0}L{W + 100} {y1}V-{far}H-100Z"/></clipPath>'
                f'<clipPath id="below"><path d="M-100 {y0}L{W + 100} {y1}V{far}H-100Z"/></clipPath>')
    dx, dy = 24, 24 * SLOPE
    for side, s in (("above", 1), ("below", 0)):
        add(f'<g transform="translate({dx * s:.1f} {dy * s:.1f})"><g clip-path="url(#{side})">'
            f'<g transform="translate(6 7)">{word(INK)}</g>{word(BONE)}</g></g>')
    # The cut itself, thin at both ends, continuing from the blade tip.
    x0, x1 = -10, 440
    n = 14
    up, down = [], []
    for i in range(n + 1):
        f = i / n
        x = x0 + (x1 - x0) * f
        thick = 1.2 + 7.5 * math.sin(math.pi * min(1, f * .9 + .1)) ** .8
        up.append((x, cut_y(x) - thick * .7))
        down.append((x, cut_y(x) + thick * .5))
    add(poly(up + down[::-1], fill=RED))
    drops = [(70, 742, 6), (92, 757, 3.4), (150, 720, 3), (206, 744, 4.6), (330, 662, 2.8), (38, 762, 3)]
    add("".join(f'<ellipse cx="{x}" cy="{y}" rx="{r * 1.5}" ry="{r}" transform="rotate(-19 {x} {y})" fill="{RED}"/>' for x, y, r in drops))


# ---------- project panels ----------
def panels():
    add(poly([(0, 800), (W, 770), (W, 1330), (0, 1330)], fill=BONE))
    grain = "".join(f'<circle cx="{R.uniform(0, W):.0f}" cy="{R.uniform(850, 1330):.0f}" r="{R.uniform(.5, 1.3):.1f}"/>' for _ in range(420))
    add(f'<g fill="{INK}" opacity=".16">{grain}</g>')
    add(poly([(0, 786), (W, 756), (W, 822), (0, 852)], fill=RED))
    add(f'<g transform="rotate(-1.432 600 804)">{t("RIDAM AGGARWAL", 58, 815, 34, track=2.2)}'
        f'{t("GAMES  /  TOOLS  /  THINGS THAT WATCH YOU BACK", 1142, 813, 21, track=2.6, anchor="end")}</g>')

    shots = [
        ("lantern", [(50, 886), (694, 886), (650, 1290), (50, 1290)],
         picture("lantern"), (50, 886, 644, 404), "LANTERN", "Twenty minutes. One light. Everything wants it out."),
        ("bloom", [(716, 886), (1150, 886), (1150, 1078), (695, 1078)],
         picture("bloom"), (695, 886, 455, 192), "BLOOM", "Two alike become one bigger."),
        ("gw", [(693, 1098), (922, 1098), (901, 1290), (672, 1290)],
         picture("gravity-well"), (672, 1098, 250, 192), "GRAVITY WELL", "Aim wide."),
        ("waste", [(944, 1098), (1150, 1098), (1150, 1290), (923, 1290)],
         picture("waste"), (923, 1098, 227, 192), "WASTE SORTER", "97% right bin."),
    ]
    for name, pts, href, (x, y, w, h), label, line in shots:
        defs.append(f'<clipPath id="p-{name}">{poly(pts)}</clipPath>')
        big = name == "lantern"
        s1, s2 = (46, 19) if big else (25, 15)
        lab, lw = text(label, 0, 0, s1, track=1)
        lx, ly = pts[3][0] + (24 if big else 14), pts[3][1] - (54 if big else 34)
        if name in ("bloom", "gw", "waste"):
            lx += 6
        add(f'<g clip-path="url(#p-{name})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{INK}"/>'
            f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" href="{href}"/>'
            f'<rect x="{x}" y="{y + h * .55:.0f}" width="{w}" height="{h * .45 + 1:.0f}" fill="url(#fade)"/>'
            f'<g transform="translate({lx} {ly})">{lab}</g>{t(line, lx, ly + (28 if big else 20), s2, fill=BONE, font="text", track=.3)}</g>')
        add(poly(pts, fill="none", stroke=INK, stroke_width=5, stroke_linejoin="miter"))
        if big:
            add(poly([(50, 886), (196, 886), (184, 918), (50, 918)], fill=RED))
            add(t("PLAY IT NOW", 64, 910, 22, track=1.4))
    defs.append(f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{INK}" stop-opacity="0"/>'
                f'<stop offset=".75" stop-color="{INK}" stop-opacity=".9"/></linearGradient>')


# ---------- live numbers ----------
def numbers(user):
    add(poly([(0, 1330), (W, 1312), (W, H), (0, H)], fill=INK))
    everything = [r for r in user["repositories"]["nodes"] if r["name"] != LOGIN]
    repos = sorted(everything, key=lambda r: r["pushedAt"], reverse=True)[:8]

    # Repos as paper tags on a cord.
    add(f'<path d="M0 1366Q340 1392 716 1356" stroke="{STEEL}" stroke-width="2.4" fill="none"/>')
    pitch, w, h = 82, 66, 226
    for i, r in enumerate(repos):
        x = 50 + i * pitch
        cord = 1366 + 24 * math.sin(math.pi * (x + 33) / 716) * .85
        rot = [-1.6, 1.1, -.6, 1.8, -1.2, .7, -1.8, 1.2][i % 8]
        lang = (r["primaryLanguage"] or {"name": "Code"})["name"]
        name = r["name"].replace("-", " ").upper()
        size = 27
        _, nw = text(name, 0, 0, size, track=.8)
        size = min(size, size * 158 / nw)
        add(f'<g transform="translate({x} {cord:.1f}) rotate({rot} 33 0)">'
            f'<path d="M0 0H{w}V{h - 9}L{w - 13} {h}L{w - 26} {h - 7}L{w - 40} {h}L{w - 53} {h - 6}L0 {h}Z" fill="{BONE}"/>'
            f'<rect width="{w}" height="13" fill="{RED}"/><circle cx="33" cy="6.5" r="3" fill="{INK}"/>'
            f'<g transform="translate({33 + size * .36:.1f} 184) rotate(-90)">{t(name, 0, 0, size, fill=INK, track=.8)}</g>'
            f'<path d="M9 191H57" stroke="{INK}" stroke-width="1.4"/>'
            f'{t(lang.upper()[:10], 33, 206, 12.5, fill=RED, anchor="middle", track=.3)}</g>')

    # Right column.
    x0, x1 = 760, 1150
    games = 3
    stats = [(str(len(everything)), "PUBLIC REPOS"), (str(games), "GAMES LIVE"), ("0", "CURSED ENERGY")]
    for i, (n, label) in enumerate(stats):
        x = x0 + i * 136
        add(t(n, x, 1422, 66, fill=RED if i == 2 else BONE, font="title"))
        add(t(label, x + 1, 1445, 15, fill=DUST, track=1))

    langs = collections.Counter()
    for r in everything:
        if r["name"] == "molecular-digital-twin":  # one generated page, would drown out everything written by hand
            continue
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]
    total = sum(langs.values()) or 1
    cols = [BONE, RED, STEEL, "#5d6a73", "#7d1510", DUST]
    x = x0
    top = langs.most_common(5)
    key = x0
    labels = [f"{name.upper()} {round(100 * n / total)}%" for name, n in top]
    room = x1 - x0 - 23 * len(top) + 10
    label_size = min(12.6, 12.6 * room / (sum(text(s, 0, 0, 12.6)[1] for s in labels) or 1))
    for (_, n), col, s in zip(top, cols, labels):
        ww = (x1 - x0) * n / sum(v for _, v in top)
        add(poly([(x, 1478), (x + ww - 3, 1478), (x + ww - 8, 1500), (x - 5, 1500)], fill=col))
        x += ww
        add(f'<rect x="{key}" y="1514" width="9" height="9" fill="{col}"/>')
        g, tw = text(s, key + 13, 1523, label_size, fill=DUST)
        add(g)
        key += 13 + tw + 10

    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [sum(d["contributionCount"] for d in wk["contributionDays"]) for wk in cal["weeks"]]
    peak = max(weeks + [1])
    step = (x1 - x0) / len(weeks)
    for i, n in enumerate(weeks):
        hh = 3 if not n else 8 + 34 * math.sqrt(n / peak)
        add(f'<rect x="{x0 + i * step:.1f}" y="{1590 - hh:.1f}" width="{step - 2.6:.1f}" height="{hh:.1f}" fill="{RED if n else "#39404a"}"/>')
    add(t(f'{cal["totalContributions"]} CONTRIBUTIONS THIS YEAR', x0, 1612, 15, fill=DUST, track=1))
    add(t("GITHUB.COM/RIDAMAGGARWAL", 50, 1634, 15, fill=STEEL, track=2))


QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } } }
  repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false) { nodes {
    name pushedAt primaryLanguage { name } languages(first: 10) { edges { size node { name } } } } } } }"""


def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Set GITHUB_TOKEN first.")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-poster"})
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    user = (reply.get("data") or {}).get("user")
    if reply.get("errors") or not user or not user["repositories"]["nodes"]:
        sys.exit(f"GitHub did not return usable stats, so the poster was left alone: {reply.get('errors')}")
    return user


def main():
    user = fetch()
    scene()
    title()
    panels()
    numbers(user)
    out = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
           f'aria-label="Ridam Aggarwal: games, tools and computer vision projects"><defs>{"".join(defs)}</defs>{"".join(svg)}</svg>\n')
    with open(os.path.join(HERE, "..", "poster.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print("poster.svg", len(out) // 1024, "KB")


if __name__ == "__main__":
    main()
