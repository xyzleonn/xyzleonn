"""Render the profile's stats cards from the GitHub API. Standard library only."""
import datetime as dt
import json, os, pathlib, urllib.request

USER = os.environ.get("PROFILE_USER", "xyzleonn")
SKIP = {USER, "portfolio-site"}  # profile repo and the legacy portfolio copy
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets/stats"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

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

def text(x, y, s, size, fill="#F0F3F4", weight=400, anchor="start", spacing=0):
    return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" letter-spacing="{spacing}" fill="{fill}">{s}</text>')

def card(name, height, label, body):
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" role="img" aria-label="{label}">'
        f'<rect x=".5" y=".5" width="1199" height="{height - 1}" rx="23.5" fill="#0D1215" stroke="#E3EEF4" stroke-opacity=".13"/>'
        f'{body}</svg>\n')

def heading(title, note):
    return text(48, 54, title, 15, "#A9C6DA", 600, spacing=2.2) + text(1152, 54, note, 15, "#89979E", anchor="end")

def overview(total, repos):
    releases = sum(r["releases"]["totalCount"] for r in repos)
    downloads = sum(a["downloadCount"] for r in repos for n in r["releases"]["nodes"]
                    for a in n["releaseAssets"]["nodes"])
    tiles = [(total, "contributions, past year"), (len(repos), "public projects"),
             (releases, "releases shipped"), (downloads, "release downloads")]
    body = "".join(
        text(150 + 300 * i, 92, f"{value:,}", 56, weight=700, anchor="middle", spacing=-1.5)
        + text(150 + 300 * i, 128, label, 17, "#9AA9B2", anchor="middle")
        for i, (value, label) in enumerate(tiles))
    body += "".join(f'<path d="M{300 * i} 44v92" stroke="#E3EEF4" stroke-opacity=".12"/>' for i in (1, 2, 3))
    card("overview", 180, ", ".join(f"{v} {l}" for v, l in tiles), body)

def activity(days):
    days = days[-30:]
    peak = max(max(d["contributionCount"] for d in days), 1)
    step = 1104 / len(days)
    body = heading("LAST 30 DAYS", f'{sum(d["contributionCount"] for d in days)} contributions · peak {peak} per day')
    for i, day in enumerate(days):
        count = day["contributionCount"]
        h = max(4, round(130 * count / peak))
        body += (f'<rect x="{48 + i * step + 4:.1f}" y="{220 - h}" width="{step - 8:.1f}" height="{h}" rx="{min(5, h / 2)}" '
                 f'fill="{"#A9C6DA" if count else "#243038"}"/>')
    def label(d):
        return dt.date.fromisoformat(d["date"]).strftime("%b %-d")
    body += text(52, 250, label(days[0]), 14, "#89979E") + text(1148, 250, label(days[-1]), 14, "#89979E", anchor="end")
    card("activity", 276, "Contributions per day over the last 30 days", body)

def languages(repos):
    sizes, colors = {}, {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or "#89979E"
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda item: -item[1])[:5]
    rest = total - sum(size for _, size in top)
    if rest:
        top.append(("Other", rest))
        colors["Other"] = "#526D81"
    body = heading("LANGUAGES", "by code size across public projects")
    body += '<clipPath id="bar"><rect x="48" y="82" width="1104" height="16" rx="8"/></clipPath><g clip-path="url(#bar)">'
    x = 48.0
    for name, size in top:
        width = 1104 * size / total
        body += f'<rect x="{x:.1f}" y="82" width="{width + .5:.1f}" height="16" fill="{colors[name]}"/>'
        x += width
    body += "</g>"
    for i, (name, size) in enumerate(top):
        cx = 54 + i * (1104 / len(top))
        body += (f'<circle cx="{cx:.1f}" cy="134" r="6" fill="{colors[name]}"/>'
                 + text(f"{cx + 14:.1f}", 139, f"{name} {100 * size / total:.0f}%", 16, "#D1DADD"))
    card("languages", 172, ", ".join(f"{n} {100 * s / total:.0f}%" for n, s in top), body)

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
