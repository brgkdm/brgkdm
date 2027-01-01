"""Draws assets/hands-dark.svg and hands-light.svg: the live GitHub contribution graph streaming through two hands.

Standard library only. Usage: python scripts/build_hands.py <github-username>
"""
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
PITCH, SIZE = 5, 4              # cell spacing and cell size, in px
STEP_SECONDS = 0.35             # time the graph takes to move by one week
# Tones in hands.txt: 1 is deep shadow, 9 is full light. They shape the hands.
# "page" is GitHub's own background in that theme; the image itself is transparent.
THEMES = {
    "dark": {
        "page": "#0d1117",
        "tones": ["#0e2a1b", "#0f3520", "#104426", "#12552d", "#166835",
                  "#1a7d3f", "#20934a", "#27a957", "#31bf65"],
        "levels": {1: "#5df27f", 2: "#8dffa6", 3: "#c0ffce", 4: "#ffffff"},
    },
    "light": {
        "page": "#ffffff",
        "tones": ["#e3f5e7", "#d0eed7", "#b9e6c3", "#9fddae", "#84d398",
                  "#69c882", "#50bc6d", "#3aae5a", "#2a9f4b"],
        "levels": {1: "#1a7f37", 2: "#116329", 3: "#0a4a1e", 4: "#032d11"},
    },
}
# Active days skip the darkest tones and fade in the shadows, so the outline stays clean.
SHADOW = {"3": 0.62, "4": 0.48, "5": 0.32, "6": 0.16}


def fetch_days(user):
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "profile-readme-art"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        html = res.read().decode("utf-8")
    days = {}
    for tag in re.findall(r"<td\b[^>]*ContributionCalendar-day[^>]*>", html):
        day = re.search(r'data-date="([\d-]+)"', tag)
        level = re.search(r'data-level="([0-4])"', tag)
        if day and level:
            days[date.fromisoformat(day[1])] = int(level[1])
    if len(days) < 300:         # page layout changed: fail, keep the last good image
        sys.exit(f"Only {len(days)} days found in the contribution graph, not updating.")
    return days


def cell(col, row):
    return f"M{col * PITCH} {row * PITCH}h{SIZE}v{SIZE}h-{SIZE}z"


def build(user, days, theme):
    base = dict(zip("123456789", theme["tones"]))
    levels = theme["levels"]
    rows = (ASSETS / "hands.txt").read_text().split()
    cols = len(rows[0])
    width, height = cols * PITCH, len(rows) * PITCH

    shades = {k: "" for k in base}
    for y, line in enumerate(rows):
        for x, c in enumerate(line):
            if c in shades:
                shades[c] += cell(x, y)
    hands = "".join(f'<path fill="{base[k]}" d="{d}"/>' for k, d in shades.items())
    clip = "".join(d for k, d in shades.items() if k > "2")
    shadow = "".join(
        f'<path fill="{theme["page"]}" opacity="{o}" d="{shades[k]}"/>' for k, o in SHADOW.items()
    )

    first = min(days)
    weeks = (max(days) - first).days // 7 + 1
    graph = {k: "" for k in levels}
    for day, level in sorted(days.items()):
        if level:
            n = (day - first).days
            for top in range(0, len(rows), 7):      # Sunday-first rows, like GitHub
                graph[level] += cell(n // 7, top + n % 7)
    year = "".join(f'<path fill="{levels[k]}" d="{d}"/>' for k, d in graph.items() if d)
    span = weeks * PITCH
    copies = "".join(
        f'<use href="#year" x="{i * span}"/>' for i in range(-1, -(-width // span))
    )
    active = sum(1 for v in days.values() if v)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="t">
<title id="t">Two reaching hands lit by {user}'s GitHub contributions: {active} active days in the last year</title>
<style>
.flow{{animation:flow {weeks * STEP_SECONDS:.2f}s steps({weeks}) infinite}}
@keyframes flow{{to{{transform:translateX({span}px)}}}}
@media (prefers-reduced-motion:reduce){{.flow{{animation:none}}}}
</style>
<defs><clipPath id="hands"><path d="{clip}"/></clipPath><g id="year">{year}</g></defs>
{hands}
<g clip-path="url(#hands)"><g class="flow">{copies}</g></g>
{shadow}
</svg>
'''


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    days = fetch_days(sys.argv[1])
    for name, theme in THEMES.items():
        svg = build(sys.argv[1], days, theme)
        (ASSETS / f"hands-{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
    print(f"{len(days)} days, {sum(1 for v in days.values() if v)} active, latest {max(days)}")
