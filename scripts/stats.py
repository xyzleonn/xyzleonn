"""Render the profile's stats cards from the GitHub API. Standard library only."""
import datetime as dt
import html, json, os, pathlib, urllib.request

USER = os.environ.get("PROFILE_USER", "xyzleonn")
SKIP = {USER, "portfolio-site"}  # profile repo and the legacy portfolio copy
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets/stats"
GLYPHS = json.loads((pathlib.Path(__file__).resolve().parent / "glyphs.json").read_text())  # Bricolage and Geist outlines

# Colors follow sovair.xyz; the README picks the file matching the visitor's GitHub theme.
THEMES = {
    "light": dict(card="#FFFFFF", border="#E7E5E0", ink="#19191D", soft="#5F5E67", accent="#6943D8", empty="#ECE8F8",
                  tiles=("#E5DDFF", "#FFE3CC", "#D6F2E3", "#DCEBFF"), other="#B5B0C4"),
    "dark": dict(card="#191B24", border="#30323F", ink="#F3F1F8", soft="#B5B0C4", accent="#BBA9FA", empty="#2C2E3B",
                 tiles=("#392C58", "#4D3025", "#1C4138", "#203B5D"), other="#6C6880"),
}

QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { contributionCalendar {
    totalContributions weeks { contributionDays { date contributionCount } } } }
  repositories(first: 40, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER) { nodes {
    name
    languages(first: 20) { edges { size node { name color } } }
    releases(first: 100) { totalCount nodes { releaseAssets(first: 20) { nodes { downloadCount } } } }
  } } } }"""

def fetch():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-stats"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if "errors" in payload:
        raise SystemExit(payload["errors"])
    return payload["data"]["user"]

def text(x, y, s, size, fill, font="text", anchor="start", spacing=0):
    """Draw text as outlines: GitHub blocks web fonts inside SVG images."""
    face = GLYPHS[font]
    scale = size / face["units"]
    body, width = "", 0
    for char in str(s):
        advance, path = face["glyphs"].get(char, face["glyphs"]["?"])
        if path:
            body += f'<path transform="translate({width:.0f})" d="{path}"/>'
        width += advance + spacing * face["units"]
    width -= spacing * face["units"]
    x -= width * scale * {"start": 0, "middle": .5, "end": 1}[anchor]
    return f'<g fill="{fill}" transform="translate({x:.1f} {y}) scale({scale:.5f} {-scale:.5f})">{body}</g>'

def save(name, theme, height, label, body):
    (OUT / f"{name}-{theme}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" role="img" aria-label="{html.escape(label)}">'
        f'{body}</svg>\n')

def panel(height, c, title, note):
    return (f'<rect x="1" y="1" width="1198" height="{height - 2}" rx="27" fill="{c["card"]}" stroke="{c["border"]}" stroke-width="2"/>'
            + text(48, 66, title, 30, c["ink"], "display", spacing=-.035) + text(1152, 64, note, 18, c["soft"], anchor="end"))

def overview(total, repos):
    releases = sum(r["releases"]["totalCount"] for r in repos)
    downloads = sum(a["downloadCount"] for r in repos for n in r["releases"]["nodes"]
                    for a in n["releaseAssets"]["nodes"])
    tiles = [(total, "contributions, past year"), (len(repos), "public projects"),
             (releases, "releases shipped"), (downloads, "release downloads")]
    for theme, c in THEMES.items():
        body = "".join(
            f'<rect x="{305 * i}" width="285" height="180" rx="28" fill="{c["tiles"][i]}"/>'
            + text(305 * i + 28, 98, f"{value:,}", 68, c["ink"], "display", spacing=-.045)
            + text(305 * i + 30, 142, label, 19, c["soft"])
            for i, (value, label) in enumerate(tiles))
        save("overview", theme, 180, ", ".join(f"{v} {l}" for v, l in tiles), body)

def activity(days):
    days = days[-30:]
    counts = [d["contributionCount"] for d in days]
    peak = max(max(counts), 1)
    step = 1104 / len(days)
    def label(d):
        return dt.date.fromisoformat(d["date"]).strftime("%b %-d")
    for theme, c in THEMES.items():
        body = panel(300, c, "Last 30 days", f"{sum(counts)} contributions · peak {peak} per day")
        for i, count in enumerate(counts):
            h = max(8, round(130 * count / peak))
            body += (f'<rect x="{48 + i * step + 4:.1f}" y="{236 - h}" width="{step - 8:.1f}" height="{h}" rx="{min(8, h / 2)}" '
                     f'fill="{c["accent"] if count else c["empty"]}"/>')
        body += text(52, 270, label(days[0]), 17, c["soft"]) + text(1148, 270, label(days[-1]), 17, c["soft"], anchor="end")
        save("activity", theme, 300, "Contributions per day over the last 30 days", body)

def languages(repos):
    sizes, colors = {}, {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"]
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda item: -item[1])[:5]
    rest = total - sum(size for _, size in top)
    if rest:
        top.append(("Other", rest))
    for theme, c in THEMES.items():
        body = panel(196, c, "Languages", "by code size across public projects")
        body += '<clipPath id="bar"><rect x="48" y="94" width="1104" height="20" rx="10"/></clipPath><g clip-path="url(#bar)">'
        x = 48.0
        for name, size in top:
            width = 1104 * size / total
            body += f'<rect x="{x:.1f}" y="94" width="{width + .5:.1f}" height="20" fill="{colors.get(name) or c["other"]}"/>'
            x += width
        body += "</g>"
        for i, (name, size) in enumerate(top):
            cx = 55 + i * (1104 / len(top))
            body += (f'<circle cx="{cx:.1f}" cy="151" r="7" fill="{colors.get(name) or c["other"]}"/>'
                     + text(cx + 16, 157, f"{name} {100 * size / total:.0f}%", 18, c["ink"]))
        save("languages", theme, 196, ", ".join(f"{n} {100 * s / total:.0f}%" for n, s in top), body)

def main():
    user = fetch()
    calendar = user["contributionsCollection"]["contributionCalendar"]
    repos = [r for r in user["repositories"]["nodes"] if r["name"] not in SKIP]
    days = [d for week in calendar["weeks"] for d in week["contributionDays"]]
    OUT.mkdir(parents=True, exist_ok=True)
    overview(calendar["totalContributions"], repos)
    activity(days)
    languages(repos)

if __name__ == "__main__":
    main()
