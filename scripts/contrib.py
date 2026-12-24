"""Builds assets/calendar.svg (all years) and assets/snake.svg (last 12 months) from GitHub contributions."""
import datetime as dt, json, os, sys, urllib.request

USER = os.environ.get("GH_USER", "loul0une")
OUT = os.environ.get("OUT_DIR", "assets")
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
COLORS = ["#21262d", "#0e4429", "#006d32", "#26a641", "#39d353"]
STEP, SIZE = 14, 11

def gql(query, **variables):
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": query, "variables": variables}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    body = json.load(urllib.request.urlopen(req, timeout=30))
    if body.get("errors"):
        sys.exit(str(body["errors"]))
    return body["data"]["user"]

Q = """query($u:String!,$f:DateTime,$t:DateTime){user(login:$u){contributionsCollection(from:$f,to:$t){
contributionYears contributionCalendar{totalContributions weeks{contributionDays{weekday contributionLevel}}}}}}"""

def fetch(year=None):
    v = {"u": USER}
    if year:
        v.update(f=f"{year}-01-01T00:00:00Z", t=f"{year}-12-31T23:59:59Z")
    return gql(Q, **v)["contributionsCollection"]

def cells(cal, dy):
    for x, week in enumerate(cal["weeks"]):
        for d in week["contributionDays"]:
            yield x, d["weekday"], 20 + x * STEP, dy + d["weekday"] * STEP, LEVELS[d["contributionLevel"]]

def rect(px, py, level, cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<rect{c} x="{px}" y="{py}" width="{SIZE}" height="{SIZE}" rx="2" fill="{COLORS[level]}"/>'

def svg(w, h, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<style>text{{font:600 12px -apple-system,Segoe UI,sans-serif;fill:#c9d1d9}}{style}</style>'
            f'<rect width="{w}" height="{h}" rx="10" fill="#0d1117"/>{body}</svg>')

def calendar(years):
    """years: list of (year, contributionCalendar), newest first."""
    body, y = "", 0
    for year, cal in years:
        body += f'<text x="20" y="{y + 24}">{year} · {cal["totalContributions"]} contributions</text>'
        body += "".join(rect(px, py, l) for _, _, px, py, l in cells(cal, y + 34))
        y += 34 + 7 * STEP
    return svg(40 + 53 * STEP, y + 14, body)

def snake(cal):
    # Zigzag through every column so that no cell, even empty, is skipped.
    path = sorted(cells(cal, 24), key=lambda c: (c[0], c[1] if c[0] % 2 == 0 else -c[1]))
    n, pause, step = len(path), 90, 0.05
    total = n + pause
    dur = total * step
    pct = lambda i: f"{100 * i / total:.3f}%"
    style, body = "", ""
    for i, (_, _, px, py, level) in enumerate(path):
        style += f"@keyframes e{i}{{0%,{pct(i)}{{opacity:1}}{pct(i + 1)},{pct(n + 10)}{{opacity:0}}{pct(n + 25)},100%{{opacity:1}}}}"
        body += rect(px, py, 0) + (f'<g style="animation:e{i} {dur}s linear infinite">{rect(px, py, level)}'
                                  f'<rect x="{px + 4}" y="{py + 4}" width="3" height="3" fill="#8b949e"/></g>')
    moves = "".join(f"{pct(i)}{{transform:translate({c[2]}px,{c[3]}px)}}" for i, c in enumerate(path))
    end = path[-1]
    moves += f"{pct(n + 10)},100%{{transform:translate({end[2]}px,{end[3]}px)}}"
    style += f"@keyframes m{{{moves}}}"
    style += f"@keyframes s{{0%,{pct(n)}{{opacity:1}}{pct(n + 10)},100%{{opacity:0}}}}"
    for k in range(7, -1, -1):  # tail first, head drawn on top
        delay = -(dur - k * step)
        color = "#f0883e" if k == 0 else "#d29922"
        body += (f'<g style="animation:s {dur}s linear {delay}s infinite">'
                 f'<rect width="{SIZE}" height="{SIZE}" rx="4" fill="{color}" '
                 f'style="animation:m {dur}s linear {delay}s infinite"/></g>')
    return svg(40 + 53 * STEP, 24 + 7 * STEP + 12, body, style)

def demo():
    import random
    random.seed(1)
    names = list(LEVELS)
    weeks = [{"contributionDays": [{"weekday": d, "contributionLevel": random.choices(names, [6, 3, 2, 1, 1])[0]}
              for d in range(7)]} for _ in range(53)]
    return {"totalContributions": 0, "weeks": weeks}

def main():
    if "--demo" in sys.argv:  # fake data, only to preview the rendering
        last, years = demo(), [("DEMO DATA", demo())]
    else:
        current = fetch()
        last = current["contributionCalendar"]
        years = [(y, fetch(y)["contributionCalendar"]) for y in current["contributionYears"]]
    os.makedirs(OUT, exist_ok=True)
    for name, content in (("calendar", calendar(years)), ("snake", snake(last))):
        with open(f"{OUT}/{name}.svg", "w") as f:
            f.write(content)

if __name__ == "__main__":
    main()
