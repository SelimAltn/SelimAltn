"""Draws the GitHub stats card from GitHub's own API, with no outside service.

Usage: build_stats.py OUT_DIR            (needs GITHUB_TOKEN)
       build_stats.py OUT_DIR data.json  (draw from saved data)
"""
import base64
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.request
from collections import Counter
from xml.sax.saxutils import escape

LOGIN = os.environ.get("GITHUB_REPOSITORY_OWNER", "SelimAltn")
ROOT = pathlib.Path(__file__).resolve().parent.parent
# Markup, notebooks, database dumps and build files would drown out the real code.
SKIP = {"HTML", "CSS", "SCSS", "Jupyter Notebook", "Makefile", "Batchfile",
        "PowerShell", "Shell", "CMake", "Dockerfile", "TeX", "PLpgSQL", "TSQL"}
# Each language keeps its color even when the ranking changes: (light, dark).
COLORS = {"C#": ("#257de0", "#338ced"), "C++": ("#f47230", "#e76624"),
          "C": ("#00b894", "#00a888"), "Python": ("#f2a600", "#d28e05"),
          "Java": ("#ee7fac", "#e24d8b"), "Kotlin": ("#008a17", "#0aac23"),
          "JavaScript": ("#6a4ce2", "#9887ef")}
OTHER = ("#8c959f", "#6e7681")
THEMES = {"light": dict(ink="#1f2328", muted="#59636e", line="#d1d9e0", bg="#ffffff", i=0),
          "dark": dict(ink="#f0f6fc", muted="#9198a1", line="#3d444d", bg="#0d1117", i=1)}


def gql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": variables}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"],
         "Content-Type": "application/json", "User-Agent": LOGIN})
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]


def fetch():
    user = gql("""query($login:String!){user(login:$login){createdAt
      contributionsCollection{contributionCalendar{totalContributions}}
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{
        name languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}""",
               login=LOGIN)
    total = 0
    now = dt.datetime.now(dt.timezone.utc)
    start = int(user["createdAt"][:4])
    for year in range(start, now.year + 1):
        c = gql("""query($login:String!,$a:DateTime!,$b:DateTime!){user(login:$login){
          contributionsCollection(from:$a,to:$b){contributionCalendar{totalContributions}}}}""",
                login=LOGIN, a=f"{year}-01-01T00:00:00Z", b=f"{year}-12-31T23:59:59Z")
        total += c["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    langs = Counter()
    repos = [r for r in user["repositories"]["nodes"] if r["name"].lower() != LOGIN.lower()]
    for repo in repos:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]
    return {"total": total, "repos": len(repos), "since": start,
            "year": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
            "langs": dict(langs)}


def card(data, theme, font):
    t = THEMES[theme]
    tiles = [(f"{data['total']:,}", "contributions in total"),
             (f"{data['year']:,}", "in the last year"),
             (str(data["repos"]), "public projects"),
             (str(data["since"]), "on GitHub since")]
    out, x = [], 0
    for (value, label), width in zip(tiles, (230, 270, 200, 180)):
        out.append(f'<text x="{x}" y="38" font-size="36" font-weight="700" fill="{t["ink"]}">{value}</text>'
                   f'<text x="{x}" y="62" font-size="15" fill="{t["muted"]}">{label}</text>')
        x += width
    langs = Counter({k: v for k, v in data["langs"].items() if k not in SKIP})
    total = sum(langs.values()) or 1
    top = [(n, s) for n, s in langs.most_common(5) if s / total >= .01]
    rest = total - sum(s for _, s in top)
    if rest / total >= .005:
        top.append(("Other", rest))
    out.append(f'<text x="0" y="112" font-size="15" font-weight="600" fill="{t["ink"]}">'
               'Languages across public projects</text>')
    x, gap = 0.0, 2
    room = 880 - gap * max(len(top) - 1, 0)
    bars, legend, lx = [], [], 0
    for name, size in top:
        color = COLORS.get(name, OTHER)[t["i"]]
        w = room * size / total
        bars.append(f'<rect x="{x:.1f}" y="126" width="{w:.1f}" height="12" fill="{color}"/>')
        x += w + gap
        pct = f"{100 * size / total:.0f}%" if size / total >= .01 else "&lt;1%"
        legend.append(f'<circle cx="{lx + 5}" cy="163" r="5" fill="{color}"/>'
                      f'<text x="{lx + 17}" y="168" font-size="15" fill="{t["ink"]}">{escape(name)}'
                      f'<tspan dx="6" fill="{t["muted"]}">{pct}</tspan></text>')
        lx += 146
    alt = "GitHub stats: " + ", ".join(f"{v} {l}" for v, l in tiles)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 180" role="img" aria-label="{alt}">
<style>@font-face{{font-family:Archivo;src:url(data:font/woff2;base64,{font}) format("woff2");font-weight:400 700}}
text{{font-family:Archivo,Segoe UI,Helvetica,Arial,sans-serif}}</style>
<defs><clipPath id="r"><rect y="126" width="880" height="12" rx="4"/></clipPath></defs>
{"".join(out)}<g clip-path="url(#r)">{"".join(bars)}</g>{"".join(legend)}
</svg>
"""


def main():
    out = pathlib.Path(sys.argv[1])
    data = json.loads(pathlib.Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else fetch()
    font = base64.b64encode((ROOT / "assets/archivo-subset.woff2").read_bytes()).decode()
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        (out / f"stats-{theme}.svg").write_text(card(data, theme, font), encoding="utf-8")
    print(json.dumps(data))


if __name__ == "__main__":
    main()
