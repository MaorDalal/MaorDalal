"""Draws the castle at the top of my profile.

Every lit window is one contribution from the past year. A GitHub Action runs
this once a day, so the castle always shows the current number.

    python castle.py OUT_FOLDER            count comes from GitHub (needs GITHUB_TOKEN)
    python castle.py OUT_FOLDER --lit 120  any count you like, for trying things out

Only the Python standard library is used.
"""
import argparse
import base64
import json
import os
import pathlib
import urllib.request

HERE = pathlib.Path(__file__).parent
LOGIN = "MaorDalal"

QUERY = """query($login: String!) {
  user(login: $login) { contributionsCollection { contributionCalendar { totalContributions } } }
}"""

STYLE = """
.w path{animation:on .9s ease-out backwards}
.w .candle{animation-name:on,flicker;animation-iteration-count:1,infinite;animation-timing-function:ease-out,step-end}
.near{animation:near 190s steps(760) infinite}
.far{animation:far 300s steps(1200) infinite}
@keyframes on{0%{opacity:0}35%{opacity:.85}55%{opacity:.55}100%{opacity:1}}
@keyframes flicker{0%,46%,100%{opacity:1}50%{opacity:.66}56%{opacity:.95}61%{opacity:.74}70%{opacity:1}}
@keyframes near{to{transform:translateX(-1672px)}}
@keyframes far{to{transform:translateX(2174px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def contributions():
    """Contributions in the past year, the same number the profile page shows."""
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    request = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": "bearer " + os.environ["GITHUB_TOKEN"],
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(request, timeout=30) as reply:
        answer = json.load(reply)
    return answer["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]


def embed(name):
    """An SVG shown in a README may not load other files, so pictures go inside it."""
    kind = "jpeg" if name.endswith(".jpg") else "webp"
    return f"data:image/{kind};base64," + base64.b64encode((HERE / name).read_bytes()).decode()


def light(windows, total):
    """The first `total` windows, as shapes that switch on one wave after another."""
    lit = windows[:total]
    candles = [w for w in lit if w["tall"]][5:45:10]      # a few that keep flickering
    waves = {}
    for window in lit:
        if window not in candles:
            waves.setdefault(window["at"], []).append(window["shape"])
    shapes = [f'<path style="animation-delay:{at}s" d="{"".join(waves[at])}"/>' for at in sorted(waves)]
    for i, window in enumerate(candles):
        shapes.append(f'<path class="candle" style="animation-delay:{1.2 + i * .4:.1f}s,{5 + i * 1.3:.1f}s;'
                      f'animation-duration:.9s,{3.1 + i * .9:.1f}s" d="{window["shape"]}"/>')
    return "".join(shapes), len(lit)


def draw(art, total, phone=False):
    width, height = art["canvas"]
    x, y, w, h = art["phone"] if phone else (0, 0, width, height)
    lx, ly, lw, lh = art["lights"]
    fog_w, fog_h = art["fog"]
    text = art["lettering"]["phone" if phone else "wide"]
    windows = [v for v in art["windows"] if v["phone"]] if phone else art["windows"]
    shapes, lit = light(windows, total)

    def fog(cls, name, scale, top, opacity, start):
        """Two copies side by side, so the drift never shows an edge."""
        size = f'width="{fog_w * scale:.0f}" height="{fog_h * scale:.0f}"'
        copies = "".join(f'<use href="#{cls}" x="{start + i * fog_w * scale:.0f}" y="{top}"/>' for i in (0, 1))
        return (f'<defs><image id="{cls}" {size} href="{embed(name)}"/></defs>'
                f'<g class="{cls}" opacity="{opacity}">{copies}</g>')

    return lit, f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w // 2}" height="{h // 2}">
<style>{STYLE}</style>
<clipPath id="frame"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20"/></clipPath>
<mask id="lit" maskUnits="userSpaceOnUse" x="{lx}" y="{ly}" width="{lw}" height="{lh}"><g class="w" fill="#fff">{shapes}</g></mask>
<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#fbfcfe"/><stop offset="1" stop-color="#b9c3d1"/></linearGradient>
<g clip-path="url(#frame)">
<image x="{x}" y="{y}" width="{w}" height="{h}" href="{embed("plate-phone.jpg" if phone else "plate.jpg")}"/>
<image x="{lx}" y="{ly}" width="{lw}" height="{lh}" mask="url(#lit)" href="{embed("lights.webp")}"/>
{fog("far", "fog-far.webp", 5.2, 318, .34, -2174)}
{fog("near", "fog-near.webp", 4, 452, .5, 0)}
<path d="{text["name"]}" fill="url(#silver)"/>
<path d="{text["line"]}" fill="#cfd7e3"/>
</g></svg>
'''


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("out")
    ask.add_argument("--lit", type=int)
    args = ask.parse_args()

    art = json.loads((HERE / "castle.json").read_text(encoding="utf-8"))
    total = contributions() if args.lit is None else args.lit
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, phone in (("castle.svg", False), ("castle-phone.svg", True)):
        lit, svg = draw(art, total, phone)
        (out / name).write_text(svg, encoding="utf-8", newline="\n")
        print(f"{name}: {total} contributions, {lit} windows lit, {len(svg) // 1024} KB")


if __name__ == "__main__":
    main()
