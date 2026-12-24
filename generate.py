"""Draws the profile SVGs. Uses GITHUB_TOKEN for live data; without it, draws placeholders."""
import json, math, os, random, textwrap, urllib.request
from datetime import date, datetime, timedelta, timezone
from html import escape

USER = "Arllvllx"
TAGLINE = ""  # add one here whenever you like
FEATURED = ["x-mas-ascii-art"]  # add more repo names here
FALLBACK = {"x-mas-ascii-art": "A cozy Christmas desk companion with a rotating ASCII tree, falling snow and a focus timer."}
TOKEN = os.environ.get("GITHUB_TOKEN")
ICE, BLUE, WHITE, MUTED = "#bfe6ff", "#5aa9e6", "#f4fbff", "#8fabc8"

def gql(query, **variables):
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": query, "variables": variables}).encode(),
        {"Authorization": f"bearer {TOKEN}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if out.get("errors"):
        raise SystemExit(out["errors"])
    return out["data"]

def swarm(w, h, n, seed, reach=95):
    """Stars in slowly drifting clusters, so the linking lines never stretch."""
    rnd, out = random.Random(seed), []
    cols = max(2, w // 140)
    for c in range(cols):
        cx = (c + .5) * w / cols
        pts = [(cx + rnd.uniform(-75, 75), rnd.uniform(8, h - 8)) for _ in range(n // cols)]
        g = [f'<line x1="{a:.0f}" y1="{b:.0f}" x2="{x:.0f}" y2="{y:.0f}" stroke="{BLUE}" opacity=".22"/>'
             for i, (a, b) in enumerate(pts) for x, y in pts[i+1:] if math.dist((a, b), (x, y)) < reach]
        for i, (x, y) in enumerate(pts):
            cls = ' class="tw"' if i % 5 == 0 else ""
            g.append(f'<circle{cls} cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(.8, 2.2):.1f}" fill="{ICE}" style="animation-delay:-{rnd.uniform(0, 6):.1f}s"/>')
        out.append(f'<g class="dr" style="animation-duration:{rnd.randint(16, 28)}s;animation-delay:-{rnd.randint(0, 15)}s">{"".join(g)}</g>')
    return "".join(out)

def text(x, y, s, size=14, fill=WHITE, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(str(s))}</text>'

def card(name, w, h, body, stars=24, seed=1):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif">
<style>.dr{{animation:d 20s ease-in-out infinite alternate}}.tw{{animation:t 6s ease-in-out infinite}}
@keyframes d{{from{{transform:translate(-10px,-5px)}}to{{transform:translate(10px,6px)}}}}@keyframes t{{50%{{opacity:.2}}}}
@media (prefers-reduced-motion:reduce){{.dr,.tw{{animation:none}}}}</style>
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#0a1830"/><stop offset="1" stop-color="#04091a"/></linearGradient><clipPath id="c"><rect width="{w}" height="{h}" rx="14"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="url(#bg)"/><g opacity="{1 if name == "hero" else .45}">{swarm(w, h, stars, seed)}</g></g>
<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="14" fill="none" stroke="{BLUE}" stroke-opacity=".45"/>{body}</svg>'''
    os.makedirs("assets", exist_ok=True)
    with open(f"assets/{name}.svg", "w") as f:
        f.write(svg)

def fetch():
    d = gql('''query($u:String!){user(login:$u){createdAt
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount
        nodes{name description stargazerCount primaryLanguage{name}
          languages(first:10){edges{size node{name}}}}}}}''', u=USER)["user"]
    days, now = {}, datetime.now(timezone.utc)
    for year in range(int(d["createdAt"][:4]), now.year + 1):
        end = min(now, datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc))
        cal = gql('''query($u:String!,$a:DateTime!,$b:DateTime!){user(login:$u){contributionsCollection(from:$a,to:$b){
          contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}''',
          u=USER, a=f"{year}-01-01T00:00:00Z", b=end.strftime("%Y-%m-%dT%H:%M:%SZ"))
        for week in cal["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for x in week["contributionDays"]:
                days[x["date"]] = x["contributionCount"]
    return d["repositories"], days

def streaks(days, today):
    longest = run = 0
    for k in sorted(days):
        run = run + 1 if days[k] else 0
        longest = max(longest, run)
    d = today if days.get(today.isoformat()) else today - timedelta(1)  # today isn't over yet
    current = 0
    while days.get(d.isoformat()):
        current, d = current + 1, d - timedelta(1)
    return current, longest

def main():
    repos, days = fetch() if TOKEN else (None, {})
    nodes = repos["nodes"] if repos else []
    card("hero", 850, 240, text(425, 135 if not TAGLINE else 122, USER, 52, WHITE, 300, "middle")
         + (text(425, 160, TAGLINE, 17, ICE, anchor="middle") if TAGLINE else ""), 90, 7)

    cur, best = streaks(days, datetime.now(timezone.utc).date())
    v = lambda x: x if repos else "–"
    rows = [("Contributions", v(sum(days.values()))), ("Stars earned", v(sum(r["stargazerCount"] for r in nodes))),
            ("Public repos", v(repos["totalCount"] if repos else 0))]
    card("stats", 420, 180, text(24, 34, "GitHub stats", 17, ICE, 600) + "".join(
        text(24, 74 + i * 34, k, 14, MUTED) + text(396, 74 + i * 34, n, 20, WHITE, 600, "end") for i, (k, n) in enumerate(rows)), seed=2)
    card("streak", 420, 180, text(24, 34, "Streak", 17, ICE, 600)
         + text(120, 112, v(cur), 46, WHITE, 300, "middle") + text(120, 142, "current days", 13, MUTED, anchor="middle")
         + text(300, 112, v(best), 46, ICE, 300, "middle") + text(300, 142, "longest days", 13, MUTED, anchor="middle"), seed=3)

    sizes = {}
    for r in nodes:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values())
    body, x = text(24, 34, "Top languages", 17, ICE, 600), 24.0
    for i, (lang, size) in enumerate(sorted(sizes.items(), key=lambda p: -p[1])[:5]):
        color, width = [WHITE, ICE, "#86c5f4", BLUE, "#35699c"][i], 802 * size / total
        body += f'<rect x="{x:.1f}" y="52" width="{width:.1f}" height="10" fill="{color}"/><circle cx="{30+i*164}" cy="87" r="5" fill="{color}"/>'
        body += text(42 + i * 164, 92, f"{lang} {100*size/total:.0f}%", 13)
        x += width
    if not total:
        body += text(24, 76, "Appears after the first update", 14, MUTED)
    card("languages", 850, 115, body, seed=4)

    for i, name in enumerate(FEATURED):
        r = next((r for r in nodes if r["name"].lower() == name.lower()), {})
        desc = r.get("description") or FALLBACK.get(name, "")
        if name in FALLBACK:
            desc = FALLBACK[name]
        lang = (r.get("primaryLanguage") or {}).get("name", "Python" if name == "x-mas-ascii-art" else "")
        body = text(24, 38, name, 19, ICE, 600) + "".join(
            text(24, 68 + j * 21, line, 14) for j, line in enumerate(textwrap.wrap(desc, 95)[:2]))
        body += text(24, 122, lang, 13, MUTED) + (text(826, 122, f"★ {r['stargazerCount']}", 13, MUTED, anchor="end") if r else "")
        card(f"project-{name}", 850, 140, body, seed=5 + i)

    links = "\n".join(f'<a href="https://github.com/{USER}/{n}"><img src="./assets/project-{n}.svg" width="100%" alt="{n}"></a>' for n in FEATURED)
    with open("README.md", "w") as f:
        f.write(f'''<img src="./assets/hero.svg" width="100%" alt="{USER}">

<p>
<img src="./assets/stats.svg" width="49%" alt="GitHub stats">
<img src="./assets/streak.svg" width="49%" alt="Contribution streak">
</p>

<img src="./assets/languages.svg" width="100%" alt="Top languages">

{links}
''')

main()
