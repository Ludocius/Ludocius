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


def get_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "profile-stats-card"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def codewars_katas(login, year):
    # Completed katas come newest first, so paging stops at the first page that reaches an older year.
    url = f"https://www.codewars.com/api/v1/users/{login}/code-challenges/completed?page="
    total, page, pages = 0, 0, 1
    while page < pages:
        body = get_json(f"{url}{page}")
        dates = [kata["completedAt"][:4] for kata in body["data"]]
        total += dates.count(str(year))
        if not dates or min(dates) < str(year):
            break
        page, pages = page + 1, body["totalPages"]
    return total


def hackerrank_challenges(login, year):
    # submission_histories lags by a day or more; recent_challenges lists each solve within seconds.
    url = f"https://www.hackerrank.com/rest/hackers/{login}/recent_challenges?limit=20&response_version=v2"
    total, cursor = 0, ""
    while True:
        page = get_json(url + (f"&cursor={cursor}" if cursor else ""))
        in_year = [c for c in page["models"] if c["created_at"].startswith(str(year))]
        total += len(in_year)
        if page["last_page"] or len(in_year) < len(page["models"]):
            return total
        cursor = page["cursor"]


def fetch_exercises(login, year):
    total = 0
    for source in (codewars_katas, hackerrank_challenges):
        try:
            total += source(login, year)
        except Exception as error:  # one failing site must not break the card
            print(f"::warning::{source.__name__} skipped: {error}")
    return total


def hexagon(cx, cy, r):
    points = [(cx + r * dx, cy + r * dy) for dx, dy in
              [(0, -1), (0.87, -0.5), (0.87, 0.5), (0, 1), (-0.87, 0.5), (-0.87, -0.5)]]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


# Wide fits one row on desktop; compact stacks the header over a 4+3 grid for phones.
LAYOUTS = {
    "": {"left": 180, "top": 0, "cell": 86, "columns": 7, "header_y": 0},
    "-compact": {"left": 12, "top": 64, "cell": 110, "columns": 4, "header_y": 4},
}
ROW_HEIGHT = 58


def metric_cells(items, theme, layout):
    cells, cell = [], layout["cell"]
    for i, (value, label) in enumerate(items):
        column, row = i % layout["columns"], i // layout["columns"]
        x, y = layout["left"] + column * cell, layout["top"] + row * ROW_HEIGHT
        cells.append(
            f'<text x="{x + cell / 2}" y="{y + 34}" class="value" fill="{theme["text"]}">{value:,}</text>'
            f'<text x="{x + cell / 2}" y="{y + 52}" class="label" fill="{theme["muted"]}">{label}</text>'
        )
        if column:
            cells.append(f'<line x1="{x}" y1="{y + 18}" x2="{x}" y2="{y + 56}" stroke="{theme["sep"]}"/>')
    return "".join(cells)


def header(login, year, theme, top):
    return (f'<polygon points="{hexagon(34, top + 36, 22)}" fill="{theme["chip"]}"/>'
            f'<text x="34" y="{top + 40}" class="year" fill="#ffffff">{year}</text>'
            f'<text x="64" y="{top + 33}" class="login" fill="{theme["text"]}">{login}</text>'
            f'<text x="64" y="{top + 51}" class="label" style="text-anchor:start" '
            f'fill="{theme["muted"]}">GitHub activity</text>')


def render(login, year, items, theme, layout):
    rows = -(-len(items) // layout["columns"])
    width = layout["left"] + layout["cell"] * layout["columns"] + 12
    height = max(72, layout["top"] + rows * ROW_HEIGHT + 14)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{login} GitHub activity in {year}">
<style>text{{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}}.value{{font-size:17px;font-weight:700;text-anchor:middle}}.label{{font-size:10.5px;text-anchor:middle}}.login{{font-size:14px;font-weight:700}}.year{{font-size:11px;font-weight:700;text-anchor:middle}}</style>
<rect width="{width}" height="{height}" rx="8" fill="{theme["bg"]}"/>
{header(login, year, theme, layout["header_y"])}
{metric_cells(items, theme, layout)}
</svg>
"""


def main():
    login, out_dir = sys.argv[1], sys.argv[2]
    year = datetime.date.today().year
    items = metrics(fetch_stats(login, os.environ["GITHUB_TOKEN"], year))
    items.append((fetch_exercises(login, year), "exercises"))
    os.makedirs(out_dir, exist_ok=True)
    for name, theme in THEMES.items():
        for suffix, layout in LAYOUTS.items():
            with open(os.path.join(out_dir, f"stats-{name}{suffix}.svg"), "w", encoding="utf-8") as card:
                card.write(render(login, year, items, theme, layout))


if __name__ == "__main__":
    main()
