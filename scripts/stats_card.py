"""Render year-to-date GitHub activity as Codewars-style badge SVGs (dark and light)."""
import datetime
import json
import os
import sys
import urllib.request

QUERY = """query($login:String!,$from:DateTime!){user(login:$login){contributionsCollection(from:$from){
totalCommitContributions totalPullRequestContributions totalIssueContributions
totalPullRequestReviewContributions totalRepositoriesWithContributedCommits
contributionCalendar{totalContributions}}}}"""

THEMES = {
    "dark": {"bg": "#262729", "text": "#e6e6e6", "muted": "#9a9a9a", "chip": "#b1361e", "sep": "#3d3f42"},
    "light": {"bg": "#f6f8fa", "text": "#1f2328", "muted": "#59636e", "chip": "#b1361e", "sep": "#d1d9e0"},
}


def fetch_stats(login, token, year):
    body = json.dumps({"query": QUERY, "variables": {"login": login, "from": f"{year}-01-01T00:00:00Z"}})
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body.encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-stats-card"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if "errors" in payload:
        sys.exit(f"graphql: {payload['errors']}")
    return payload["data"]["user"]["contributionsCollection"]


def metrics(stats):
    return [
        (stats["contributionCalendar"]["totalContributions"], "contributions"),
        (stats["totalCommitContributions"], "commits"),
        (stats["totalPullRequestContributions"], "pull requests"),
        (stats["totalIssueContributions"], "issues"),
        (stats["totalPullRequestReviewContributions"], "reviews"),
        (stats["totalRepositoriesWithContributedCommits"], "repos"),
    ]


def hexagon(cx, cy, r):
    points = [(cx + r * dx, cy + r * dy) for dx, dy in
              [(0, -1), (0.87, -0.5), (0.87, 0.5), (0, 1), (-0.87, 0.5), (-0.87, -0.5)]]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def metric_cells(items, theme, x0, width):
    cells = []
    for i, (value, label) in enumerate(items):
        x = x0 + i * width
        cells.append(
            f'<text x="{x + width / 2}" y="34" class="value" fill="{theme["text"]}">{value:,}</text>'
            f'<text x="{x + width / 2}" y="52" class="label" fill="{theme["muted"]}">{label}</text>'
        )
        if i:
            cells.append(f'<line x1="{x}" y1="18" x2="{x}" y2="56" stroke="{theme["sep"]}"/>')
    return "".join(cells)


def render(login, year, items, theme):
    cell, left = 86, 180
    width = left + cell * len(items) + 12
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="72" viewBox="0 0 {width} 72" role="img" aria-label="{login} GitHub activity in {year}">
<style>text{{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}}.value{{font-size:17px;font-weight:700;text-anchor:middle}}.label{{font-size:10.5px;text-anchor:middle}}.login{{font-size:14px;font-weight:700}}.year{{font-size:11px;font-weight:700;text-anchor:middle}}</style>
<rect width="{width}" height="72" rx="8" fill="{theme["bg"]}"/>
<polygon points="{hexagon(34, 36, 22)}" fill="{theme["chip"]}"/>
<text x="34" y="40" class="year" fill="#ffffff">{year}</text>
<text x="64" y="33" class="login" fill="{theme["text"]}">{login}</text>
<text x="64" y="51" class="label" style="text-anchor:start" fill="{theme["muted"]}">GitHub activity</text>
{metric_cells(items, theme, left, cell)}
</svg>
"""


def main():
    login, out_dir = sys.argv[1], sys.argv[2]
    year = datetime.date.today().year
    items = metrics(fetch_stats(login, os.environ["GITHUB_TOKEN"], year))
    os.makedirs(out_dir, exist_ok=True)
    for name, theme in THEMES.items():
        with open(os.path.join(out_dir, f"stats-{name}.svg"), "w", encoding="utf-8") as card:
            card.write(render(login, year, items, theme))


if __name__ == "__main__":
    main()
