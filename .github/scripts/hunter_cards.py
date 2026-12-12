#!/usr/bin/env python3
"""Generate themed profile cards (stats, languages, streak, activity) as SVG.

Runs in GitHub Actions with GITHUB_TOKEN. Pass --mock to render sample data.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from html import escape

USER = os.environ.get("GH_USER", "ananya15082002")
OUT = os.environ.get("OUT_DIR", "assets")

BG, CARD, EDGE = "#0b0b0b", "#111111", "#2a2a2a"
TXT, SUB, DIM, ACC = "#e6e6e6", "#aaaaaa", "#5c5c5c", "#cccccc"
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif"
MONO = "'JetBrains Mono', 'Fira Code', Consolas, monospace"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch():
    token = os.environ["GITHUB_TOKEN"]
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def mock():
    today = dt.date.today()
    days = []
    for i in range(364, -1, -1):
        d = today - dt.timedelta(days=i)
        days.append({"date": d.isoformat(), "contributionCount": (i * 7) % 5 if i % 6 else 0})
    weeks = [{"contributionDays": days[i:i + 7]} for i in range(0, len(days), 7)]
    langs = [("Python", "#3572A5", 900), ("Jupyter Notebook", "#DA5B0B", 700),
             ("JavaScript", "#f1e05a", 300), ("HTML", "#e34c26", 200), ("CSS", "#563d7c", 90)]
    return {
        "followers": {"totalCount": 42}, "pullRequests": {"totalCount": 12}, "issues": {"totalCount": 3},
        "repositories": {"totalCount": 30, "nodes": [
            {"stargazerCount": 2, "languages": {"edges": [{"size": s, "node": {"name": n, "color": c}} for n, c, s in langs]}}]},
        "contributionsCollection": {"totalCommitContributions": 210, "restrictedContributionsCount": 40,
                                    "contributionCalendar": {"totalContributions": 380, "weeks": weeks}},
    }


def frame(w, h, title, inner, subtitle=""):
    sub = f'<text x="{w - 24}" y="34" text-anchor="end" class="sub">{escape(subtitle)}</text>' if subtitle else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">
<style>
  .t {{ font: 700 15px {FONT}; fill: {ACC}; letter-spacing: 3px; }}
  .sub {{ font: 600 10px {MONO}; fill: {DIM}; letter-spacing: 2px; }}
  .lbl {{ font: 600 12px {FONT}; fill: {SUB}; }}
  .val {{ font: 700 13px {MONO}; fill: {TXT}; }}
  .big {{ font: 800 34px {FONT}; fill: {TXT}; }}
  .tiny {{ font: 500 10px {MONO}; fill: {DIM}; }}
  .fade {{ opacity: 0; animation: fade .6s ease forwards; }}
  .grow {{ transform-box: fill-box; transform-origin: left; transform: scaleX(0); animation: grow 1s ease-out forwards; }}
  .rise {{ transform-box: fill-box; transform-origin: bottom; transform: scaleY(0); animation: rise .8s ease-out forwards; }}
  .glow {{ animation: glow 2.4s ease-in-out infinite; }}
  @keyframes fade {{ to {{ opacity: 1; }} }}
  @keyframes grow {{ to {{ transform: scaleX(1); }} }}
  @keyframes rise {{ to {{ transform: scaleY(1); }} }}
  @keyframes glow {{ 0%,100% {{ opacity: .55; }} 50% {{ opacity: 1; }} }}
</style>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{CARD}"/><stop offset="1" stop-color="{BG}"/></linearGradient>
  <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#555"/><stop offset="1" stop-color="{ACC}"/></linearGradient>
  <linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ACC}" stop-opacity=".35"/><stop offset="1" stop-color="{ACC}" stop-opacity="0"/></linearGradient>
</defs>
<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="url(#bg)" stroke="{EDGE}"/>
<path d="M14 14 h18 M14 14 v18 M{w - 14} {h - 14} h-18 M{w - 14} {h - 14} v-18" stroke="{DIM}" stroke-width="1.5" fill="none"/>
<text x="24" y="38" class="t">{escape(title)}</text>{sub}
<line x1="24" y1="50" x2="{w - 24}" y2="50" stroke="{EDGE}"/>
{inner}
</svg>
"""


def days_of(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    return [d for w in cal["weeks"] for d in w["contributionDays"]]


def streaks(days):
    today = dt.date.today().isoformat()
    counts = [(d["date"], d["contributionCount"]) for d in days if d["date"] <= today]
    longest = cur = 0
    for _, c in counts:
        cur = cur + 1 if c > 0 else 0
        longest = max(longest, cur)
    current = 0
    rev = counts[::-1]
    if rev and rev[0][1] == 0:  # today not counted yet is fine
        rev = rev[1:]
    for _, c in rev:
        if c > 0:
            current += 1
        else:
            break
    return current, longest


def stats_card(u):
    cc = u["contributionsCollection"]
    stars = sum(n["stargazerCount"] for n in u["repositories"]["nodes"])
    rows = [
        ("Contributions (last year)", cc["contributionCalendar"]["totalContributions"]),
        ("Commits (last year)", cc["totalCommitContributions"]),
        ("Public repositories", u["repositories"]["totalCount"]),
        ("Pull requests", u["pullRequests"]["totalCount"]),
        ("Issues", u["issues"]["totalCount"]),
        ("Stars earned", stars),
        ("Companions (followers)", u["followers"]["totalCount"]),
    ]
    out = []
    for i, (k, v) in enumerate(rows):
        y = 80 + i * 27
        out.append(f'<g class="fade" style="animation-delay:{i * 0.12:.2f}s">'
                   f'<rect x="24" y="{y - 12}" width="4" height="14" rx="2" fill="{ACC}"/>'
                   f'<text x="38" y="{y}" class="lbl">{escape(k)}</text>'
                   f'<text x="300" y="{y}" text-anchor="end" class="val">{v:,}</text></g>')
    total = cc["contributionCalendar"]["totalContributions"]
    level = min(99, 1 + total // 10)
    ring = 2 * 3.14159 * 52
    frac = (total % 10) / 10 if level < 99 else 1
    out.append(f'''<g transform="translate(400 150)" class="fade" style="animation-delay:.3s">
<circle r="52" fill="none" stroke="{EDGE}" stroke-width="8"/>
<circle r="52" fill="none" stroke="{ACC}" stroke-width="8" stroke-linecap="round" stroke-dasharray="{ring * max(frac, .08):.1f} {ring:.1f}" transform="rotate(-90)" class="glow"/>
<text y="4" text-anchor="middle" class="big">{level}</text>
<text y="26" text-anchor="middle" class="tiny">NEN LEVEL</text></g>''')
    return frame(495, 285, "HUNTER STATS", "\n".join(out), "@" + USER)


def langs_card(u):
    agg = {}
    for n in u["repositories"]["nodes"]:
        for e in n["languages"]["edges"]:
            name = e["node"]["name"]
            agg.setdefault(name, [0, e["node"]["color"] or "#888"])
            agg[name][0] += e["size"]
    top = sorted(agg.items(), key=lambda kv: -kv[1][0])[:6]
    total = sum(v[0] for _, v in top) or 1
    out = []
    for i, (name, (size, color)) in enumerate(top):
        y = 82 + i * 32
        pct = size / total * 100
        wbar = max(4, 220 * pct / 100)
        out.append(f'<g class="fade" style="animation-delay:{i * 0.12:.2f}s">'
                   f'<circle cx="30" cy="{y - 4}" r="5" fill="{color}"/>'
                   f'<text x="44" y="{y}" class="lbl">{escape(name)}</text>'
                   f'<text x="471" y="{y}" text-anchor="end" class="val">{pct:.1f}%</text>'
                   f'<rect x="185" y="{y - 9}" width="220" height="8" rx="4" fill="{EDGE}"/>'
                   f'<rect x="185" y="{y - 9}" width="{wbar:.1f}" height="8" rx="4" fill="url(#bar)" class="grow" style="animation-delay:{0.2 + i * 0.12:.2f}s"/></g>')
    if not top:
        out.append(f'<text x="24" y="90" class="lbl">No public language data yet</text>')
    return frame(495, 285, "NEN AFFINITY", "\n".join(out), "TOP LANGUAGES")


def streak_card(u, days):
    current, longest = streaks(days)
    total = u["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    cols = [("TOTAL TRAINING", f"{total:,}", "contributions this year"),
            ("CURRENT STREAK", f"{current}", "days in a row"),
            ("LONGEST STREAK", f"{longest}", "days in the last year")]
    out = []
    for i, (k, v, s) in enumerate(cols):
        x = 140 + i * 270
        out.append(f'<g class="fade" style="animation-delay:{i * 0.15:.2f}s">'
                   f'<text x="{x}" y="112" text-anchor="middle" class="big">{v}</text>'
                   f'<text x="{x}" y="140" text-anchor="middle" class="t" style="font-size:11px">{k}</text>'
                   f'<text x="{x}" y="158" text-anchor="middle" class="tiny">{s}</text></g>')
        if i:
            out.append(f'<line x1="{x - 135}" y1="80" x2="{x - 135}" y2="160" stroke="{EDGE}"/>')
    return frame(820, 190, "TRAINING STREAK", "\n".join(out), "UPDATED DAILY")


def activity_card(days):
    last = days[-30:]
    w, h, x0, y0, pw, ph = 820, 260, 50, 70, 740, 150
    mx = max([d["contributionCount"] for d in last] + [1])
    step = pw / max(len(last) - 1, 1)
    pts = [(x0 + i * step, y0 + ph - d["contributionCount"] / mx * ph) for i, d in enumerate(last)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"M{x0},{y0 + ph} L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f" L{x0 + pw},{y0 + ph} Z"
    grid = "".join(f'<line x1="{x0}" y1="{y0 + ph * k / 4:.1f}" x2="{x0 + pw}" y2="{y0 + ph * k / 4:.1f}" stroke="{EDGE}" stroke-dasharray="3 5"/>'
                   f'<text x="{x0 - 10}" y="{y0 + ph * k / 4 + 4:.1f}" text-anchor="end" class="tiny">{round(mx * (4 - k) / 4)}</text>' for k in range(5))
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{ACC}" class="fade" style="animation-delay:{0.6 + i * 0.03:.2f}s"/>' for i, (x, y) in enumerate(pts))
    labels = "".join(f'<text x="{x0 + i * step:.1f}" y="{y0 + ph + 22}" text-anchor="middle" class="tiny">{d["date"][8:]}</text>'
                     for i, d in enumerate(last) if i % 3 == 0)
    plen = sum(((pts[i][0] - pts[i - 1][0]) ** 2 + (pts[i][1] - pts[i - 1][1]) ** 2) ** .5 for i in range(1, len(pts))) + 10
    inner = (grid + f'<path d="{area}" fill="url(#area)" class="fade" style="animation-delay:.4s"/>'
             f'<polyline points="{line}" fill="none" stroke="{ACC}" stroke-width="2.2" stroke-linejoin="round" '
             f'stroke-dasharray="{plen:.0f}" stroke-dashoffset="{plen:.0f}" style="animation: draw 1.8s ease forwards"/>'
             f'<style>@keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}</style>' + dots + labels)
    return frame(w, h, "TRAINING LOG", inner, "LAST 30 DAYS")


def main():
    u = mock() if "--mock" in sys.argv else fetch()
    days = days_of(u)
    os.makedirs(OUT, exist_ok=True)
    cards = {"stats.svg": stats_card(u), "langs.svg": langs_card(u),
             "streak.svg": streak_card(u, days), "activity.svg": activity_card(days)}
    for name, svg in cards.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(svg)
        print("wrote", name)


if __name__ == "__main__":
    main()
