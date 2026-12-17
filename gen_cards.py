"""Generate the profile cards from live GitHub data.

  contributions.svg  real contribution calendar, wave reveal
  portrait.svg       dithered avatar in a terminal window
  neofetch.svg       neofetch-style info card

Run: GH_TOKEN=<token> python gen_cards.py [output_dir]   (needs Pillow)
"""
import base64
import html
import json
import os
import sys
from datetime import date
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

USER = "rrattan-shah"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

THEMES = {
    "dark": dict(BG="#0d1117", SURFACE="#161b22", LINE="#30363d", INK="#e6edf3", MUTED="#8b949e", ACCENT="#7ee2b8",
                 LEVELS=["#161b22", "#123b30", "#1c6650", "#35a37f", "#7ee2b8"],
                 TINT="0.70 0 0 0 0.05  0.76 0 0 0 0.07  0.78 0 0 0 0.09  0 0 0 1 0"),
    "light": dict(BG="#ffffff", SURFACE="#f6f8fa", LINE="#d0d7de", INK="#1f2328", MUTED="#59636e", ACCENT="#1a7f5a",
                  LEVELS=["#eff2f5", "#b5ead3", "#6fcfa6", "#2fa37a", "#1a7f5a"],
                  TINT="0.84 0 0 0 0.12  0.83 0 0 0 0.14  0.82 0 0 0 0.16  0 0 0 1 0"),
}
globals().update(THEMES["dark"])

CARD_W, CARD_H = 420, 460

NEOFETCH = [
    ("Role", "Full Stack Software Engineer"),
    ("Focus", "Multi-tenant SaaS · CRM · Sales"),
    None,
    ("Backend", "PHP, Laravel, Node.js"),
    ("Frontend", "React, TypeScript, Angular"),
    ("Mobile", "Flutter, Dart"),
    ("Data", "MySQL, MongoDB"),
    ("Testing", "PHPUnit, Jest, Vitest, Playwright"),
    None,
    ("Now", "Shipping across API, web & mobile"),
    ("Also", "AI agents for dev, review & QA"),
]

REVEAL_CSS = """
.r{animation:in .6s cubic-bezier(.22,1,.36,1) backwards}
@keyframes in{from{opacity:0;transform:translateY(4px)}}
.cur{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}
@media (prefers-reduced-motion:reduce){.r,.cur,.wipe,.scan{animation:none!important}.wipe,.scan{display:none}}
"""


def graphql(query, **variables):
    token = os.environ["GH_TOKEN"]
    req = Request("https://api.github.com/graphql", json.dumps({"query": query, "variables": variables}).encode(),
                  {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    body = json.load(urlopen(req))
    if "errors" in body:
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]


def window(title, body, w=CARD_W, h=CARD_H, extra_defs=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">
<style>{REVEAL_CSS}</style>
<defs><clipPath id="win"><rect width="{w}" height="{h}" rx="12"/></clipPath>{extra_defs}</defs>
<g clip-path="url(#win)">
<rect width="{w}" height="{h}" fill="{BG}"/>
<rect width="{w}" height="34" fill="{SURFACE}"/><rect y="34" width="{w}" height="1" fill="{LINE}"/>
<circle cx="20" cy="17" r="5.5" fill="#ff5f57"/><circle cx="38" cy="17" r="5.5" fill="#febc2e"/><circle cx="56" cy="17" r="5.5" fill="#28c840"/>
<text x="{w / 2}" y="21.5" text-anchor="middle" fill="{MUTED}" font-size="11">{html.escape(title)}</text>
{body}
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="11.5" fill="none" stroke="{LINE}"/>
</svg>
"""


def contributions(cal):
    weeks = cal["weeks"]
    sq, gap, x0, y0 = 11, 3, 44, 46
    step = sq + gap
    w = x0 + len(weeks) * step + 20
    h = y0 + 7 * step + 30
    cells, months, last_month, last_label = [], [], None, -9
    for wi, week in enumerate(weeks):
        for day in week["contributionDays"]:
            d = day["weekday"]
            level = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}[day["contributionLevel"]]
            delay = (wi + d * 2) * 0.018
            cells.append(f'<rect class="c" style="animation-delay:{delay:.2f}s" x="{x0 + wi * step}" y="{y0 + d * step}" '
                         f'width="{sq}" height="{sq}" rx="2.5" fill="{LEVELS[level]}"><title>{day["contributionCount"]} on {day["date"]}</title></rect>')
        first = date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month:
            if wi - last_label >= 3 and wi < len(weeks) - 2:
                months.append(f'<text x="{x0 + wi * step}" y="{y0 - 10}" fill="{MUTED}" font-size="10">{first.strftime("%b")}</text>')
                last_label = wi
            last_month = first.month
    days = "".join(f'<text x="{x0 - 10}" y="{y0 + i * step + 9}" text-anchor="end" fill="{MUTED}" font-size="10">{n}</text>'
                   for i, n in ((1, "Mon"), (3, "Wed"), (5, "Fri")))
    total = cal["totalContributions"]
    legend_x = w - 54 - 5 * step
    legend = "".join(f'<rect x="{legend_x + i * step}" y="{h - 22}" width="{sq}" height="{sq}" rx="2.5" fill="{c}"/>' for i, c in enumerate(LEVELS))
    css = REVEAL_CSS + ".c{animation:pop .5s cubic-bezier(.22,1,.36,1) backwards}@keyframes pop{from{opacity:0}}@media (prefers-reduced-motion:reduce){.c{animation:none}}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">
<style>{css}</style>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="11.5" fill="{BG}" stroke="{LINE}"/>
<text x="20" y="24" fill="{INK}" font-size="12"><tspan fill="{ACCENT}">{total:,}</tspan> contributions in the last year</text>
{"".join(months)}{days}{"".join(cells)}
<text x="{legend_x - 8}" y="{h - 13}" text-anchor="end" fill="{MUTED}" font-size="10">Less</text>{legend}
<text x="{legend_x + 5 * step + 4}" y="{h - 13}" fill="{MUTED}" font-size="10">More</text>
</svg>
"""


def portrait(avatar_url, name):
    av = Image.open(BytesIO(urlopen(f"{avatar_url}&s=460" if "?" in avatar_url else f"{avatar_url}?s=460").read())).convert("RGB")
    w, h = av.size
    c = int(w * 0.75)
    left, top = (w - c) // 2, int((h - c) * 0.3)
    g = ImageOps.autocontrast(av.crop((left, top, left + c, top + c)).convert("L"), cutoff=1)
    g = ImageEnhance.Contrast(g).enhance(1.5).filter(ImageFilter.SHARPEN).resize((180, 180), Image.LANCZOS).convert("1")
    buf = BytesIO()
    g.save(buf, "PNG", optimize=True)
    data = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    size, ix, iy = 372, 24, 50
    tint = ('<filter id="tint" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" '
            f'values="{TINT}"/></filter>'
            f'<clipPath id="img"><rect x="{ix}" y="{iy}" width="{size}" height="{size}"/></clipPath>')
    body = f"""<image x="{ix}" y="{iy}" width="{size}" height="{size}" image-rendering="pixelated" filter="url(#tint)" href="{data}" xlink:href="{data}"><title>Dithered portrait of {html.escape(name)}</title></image>
<style>.wipe{{animation:wipe 1.8s cubic-bezier(.65,0,.35,1) backwards}}@keyframes wipe{{from{{transform:translateY(0)}}to{{transform:translateY({size}px)}}}}
.scan{{animation:scan 1.8s cubic-bezier(.65,0,.35,1) backwards}}@keyframes scan{{from{{transform:translateY(0);opacity:1}}to{{transform:translateY({size}px);opacity:1}}}}</style>
<g clip-path="url(#img)"><rect class="wipe" x="{ix}" y="{iy}" width="{size}" height="{size}" fill="{BG}" transform="translate(0 {size})"/>
<rect class="scan" x="{ix}" y="{iy}" width="{size}" height="2" fill="{ACCENT}" opacity="0" transform="translate(0 {size})"/></g>
<text class="r" style="animation-delay:1.7s" x="{ix}" y="{CARD_H - 16}" font-size="12"><tspan fill="{ACCENT}">{USER}</tspan><tspan fill="{MUTED}">:~$ whoami </tspan><tspan fill="{INK}">{html.escape(name)}</tspan><tspan class="cur" fill="{INK}"> ▍</tspan></text>"""
    return window(f"{USER}@github: ~$ ./portrait.sh", body, extra_defs=tint)


def neofetch(login):
    rows, y, i = [], 66, 0
    head = f"{login}@github"
    rows.append(f'<text x="24" y="{y}" font-size="14" font-weight="700" fill="{ACCENT}">{head}</text>')
    rows.append(f'<rect x="24" y="{y + 10}" width="{len(head) * 8.4:.0f}" height="1" fill="{LINE}"/>')
    y += 22
    for item in NEOFETCH:
        if item is None:
            y += 12
            continue
        y += 24
        k, v = item
        rows.append(f'<text class="r" style="animation-delay:{0.15 + i * 0.07:.2f}s" y="{y}" font-size="12.5">'
                    f'<tspan x="24" fill="{ACCENT}" font-weight="700">{html.escape(k)}</tspan>'
                    f'<tspan x="112" fill="{INK}">{html.escape(v)}</tspan></text>')
        i += 1
    y += 30
    blocks = "".join(f'<rect x="{24 + n * 30}" y="{y}" width="24" height="12" rx="2" fill="{c}"/>' for n, c in enumerate(LEVELS))
    rows.append(f'<g class="r" style="animation-delay:{0.15 + i * 0.07:.2f}s">{blocks}</g>')
    return window(f"{login}@github: ~$ neofetch", "".join(rows))


def main():
    data = graphql("""query($login:String!){user(login:$login){login name avatarUrl
      contributionsCollection{contributionCalendar{totalContributions
        weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}""", login=USER)["user"]
    name = data["name"] or data["login"]
    OUT.mkdir(parents=True, exist_ok=True)
    for theme, suffix in (("dark", ""), ("light", "-light")):
        globals().update(THEMES[theme])
        (OUT / f"portrait{suffix}.svg").write_text(portrait(data["avatarUrl"], name), encoding="utf-8")
        (OUT / f"neofetch{suffix}.svg").write_text(neofetch(data["login"]), encoding="utf-8")
    print("wrote", *sorted(p.name for p in OUT.glob("*.svg")))


if __name__ == "__main__":
    main()
