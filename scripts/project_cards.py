"""Render one card per project the owner committed to in the last year, with its activity status."""
import datetime
import json
import os
import re
import sys
import urllib.request

from cards import esc, frame, hexagon, picture, pill, text_width, wrap, write_variants

# Repos left out on purpose: the profile repo itself and work the owner chose not to list.
EXCLUDED = {"Ludocius/Ludocius", "JuanOlaya/juanolaya.github.io"}
ACTIVE_DAYS, SLOWING_DAYS = 14, 60
STATUS_COLORS = {"Active": "#2da44e", "Slowing down": "#bf8700", "Inactive": "#8c959f", "Concluded": "#0969da"}
START, END = "<!-- projects:start -->", "<!-- projects:end -->"
PAD, LINE = 20, 17

QUERY = """query($login:String!,$from:DateTime!){user(login:$login){contributionsCollection(from:$from){
commitContributionsByRepository(maxRepositories:50){
repository{name nameWithOwner url description isArchived isFork owner{login}}
contributions(first:100,orderBy:{field:OCCURRED_AT,direction:DESC}){nodes{occurredAt commitCount}}}}}}"""


def fetch_repositories(login, token, since):
    body = json.dumps({"query": QUERY, "variables": {"login": login, "from": since.isoformat()}})
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body.encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-project-cards"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if "errors" in payload:
        sys.exit(f"graphql: {payload['errors']}")
    return payload["data"]["user"]["contributionsCollection"]["commitContributionsByRepository"]


def status(repo, days_idle):
    if repo["isArchived"]:
        return 3, "Concluded"
    if days_idle <= ACTIVE_DAYS:
        return 0, "Active"
    if days_idle <= SLOWING_DAYS:
        return 1, "Slowing down"
    return 2, "Inactive"


def summarize(entry, login, today, highlights):
    repo, nodes = entry["repository"], entry["contributions"]["nodes"]
    last = datetime.date.fromisoformat(nodes[0]["occurredAt"][:10])
    recent = sum(n["commitCount"] for n in nodes
                 if (today - datetime.date.fromisoformat(n["occurredAt"][:10])).days <= 30)
    rank, label = status(repo, (today - last).days)
    return {"rank": rank, "recent": recent, "status": label, "last": last.isoformat(),
            "name": repo["name"], "full": repo["nameWithOwner"], "url": repo["url"],
            "role": "Creator" if repo["owner"]["login"] == login else "Contributor",
            "about": repo["description"] or "", "highlights": highlights.get(repo["nameWithOwner"], [])}


def text_lines(project, theme, width, y):
    parts = []
    for line in wrap(project["about"], width - 2 * PAD, 12):
        parts.append(f'<text x="{PAD}" y="{y}" class="body" fill="{theme["muted"]}">{esc(line)}</text>')
        y += LINE
    for point in project["highlights"]:
        for i, line in enumerate(wrap(point, width - 2 * PAD - 14, 12)):
            bullet = f'<tspan x="{PAD}">•</tspan>' if i == 0 else ""
            parts.append(f'<text y="{y}" class="body" fill="{theme["text"]}">{bullet}'
                         f'<tspan x="{PAD + 14}">{esc(line)}</tspan></text>')
            y += LINE
    return "".join(parts), y


def metrics(project, theme, y):
    cells = [(f'{project["recent"]:,}', "commits · 30 days"), (project["last"], "last activity")]
    parts = []
    for i, (value, label) in enumerate(cells):
        x = PAD + i * 150
        parts.append(f'<text x="{x}" y="{y + 18}" class="value" style="text-anchor:start" '
                     f'fill="{theme["text"]}">{esc(value)}</text>'
                     f'<text x="{x}" y="{y + 34}" class="label" style="text-anchor:start" '
                     f'fill="{theme["muted"]}">{label}</text>')
    return "".join(parts), y + 44


def card(project, theme, width):
    color = STATUS_COLORS[project["status"]]
    title = (hexagon(38, 38, 20, color, project["name"][:2].upper(), 11) +
             f'<text x="68" y="34" class="name" fill="{theme["text"]}">{esc(project["name"])}</text>'
             f'<text x="68" y="52" class="small" fill="{theme["muted"]}">{project["role"]} · '
             f'{esc(project["full"])}</text>')
    pill_x = width - PAD - (text_width(project["status"], 11) + 18)
    _, badge = pill(pill_x, 16, project["status"], theme, fill=color, color="#ffffff")
    body, y = text_lines(project, theme, width, 84)
    figures, y = metrics(project, theme, y + 4)
    return frame(width, y + 6, theme, title + badge + body + figures, f'{project["name"]}: {project["status"]}')


def readme_block(projects):
    note = (f"<sub>Updated hourly. Active: commits in the last {ACTIVE_DAYS} days; slowing down: last "
            f"{SLOWING_DAYS} days; inactive: older; concluded: archived repository.</sub>")
    cards = [picture(f'assets/projects/{p["name"]}', f'{p["name"]}: {p["status"]}, {p["about"]}',
                     link=p["url"]) for p in projects]
    return "\n".join([START] + cards + ["", note, END])


def main():
    login, readme, profile_path = sys.argv[1], sys.argv[2], sys.argv[3]
    highlights = json.load(open(profile_path, encoding="utf-8")).get("highlights", {})
    today = datetime.datetime.now(datetime.timezone.utc).date()
    since = datetime.datetime.combine(today - datetime.timedelta(days=365), datetime.time(), datetime.timezone.utc)
    entries = [e for e in fetch_repositories(login, os.environ["GITHUB_TOKEN"], since)
               if e["repository"]["nameWithOwner"] not in EXCLUDED and not e["repository"]["isFork"]]
    projects = sorted((summarize(e, login, today, highlights) for e in entries),
                      key=lambda p: (p["rank"], -p["recent"], p["full"]))
    for project in projects:
        write_variants("assets/projects", project["name"], lambda theme, width, p=project: card(p, theme, width))
    text = open(readme, encoding="utf-8").read()
    block = readme_block(projects)
    updated = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    with open(readme, "w", encoding="utf-8", newline="\n") as out:
        out.write(updated)


if __name__ == "__main__":
    main()
