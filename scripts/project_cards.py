"""Render one card per project the owner committed to in the last year, with its activity status."""
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

from cards import WIDTHS, esc, frame, hexagon, picture, pill, text_width, wrap, write_variants

# Repos left out on purpose: the profile repo itself and work the owner chose not to list.
EXCLUDED = {"Ludocius/Ludocius", "JuanOlaya/juanolaya.github.io"}
ACTIVE_DAYS, SLOWING_DAYS = 14, 60
STATUS_COLORS = {"Active": "#2da44e", "Slowing down": "#bf8700", "Inactive": "#8c959f", "Concluded": "#0969da"}
START, END = "<!-- projects:start -->", "<!-- projects:end -->"
PAD, LINE = 20, 17
RECENT_DAYS, MAX_RECENT_PRS, MAX_TITLE = 30, 2, 90
CONVENTIONAL_PREFIX = re.compile(r"^\w+(\([^)]*\))?!?:\s*")
RETRIES = 3
# Build files and templates count as languages on GitHub but say nothing about a project's stack.
NOT_STACK = {"Makefile", "Dockerfile", "Go Template", "Tape", "HTML", "CSS"}
MAX_STACK, MIN_STACK_SHARE = 3, 0.0025
PILL_STEP = 28

REPO_FIELDS = "name nameWithOwner url description isArchived isFork owner{login}"
# Live fields feed the generated bullets and stack pills; they are optional, so a query without them is the fallback.
RELEASE_FIELDS = "releases(first:1,orderBy:{field:CREATED_AT,direction:DESC}){totalCount nodes{tagName publishedAt}}"
LANGUAGE_FIELDS = "languages(first:10,orderBy:{field:SIZE,direction:DESC}){totalSize edges{size node{name}}}"
PR_CONTRIBUTIONS = """pullRequestContributionsByRepository(maxRepositories:50){repository{nameWithOwner}
contributions(first:20,orderBy:{direction:DESC}){nodes{pullRequest{title merged mergedAt}}}}"""


def build_query(live):
    repo_fields = f"{REPO_FIELDS} {RELEASE_FIELDS} {LANGUAGE_FIELDS}" if live else REPO_FIELDS
    return f"""query($login:String!,$from:DateTime!){{user(login:$login){{contributionsCollection(from:$from){{
commitContributionsByRepository(maxRepositories:50){{repository{{{repo_fields}}}
contributions(first:100,orderBy:{{field:OCCURRED_AT,direction:DESC}}){{nodes{{occurredAt commitCount}}}}}}
{PR_CONTRIBUTIONS if live else ""}}}}}}}"""


def is_transient(error):
    # 429 and 5xx clear up on their own; any other 4xx means the request itself is wrong.
    if isinstance(error, urllib.error.HTTPError):
        return error.code == 429 or error.code >= 500
    return isinstance(error, (urllib.error.URLError, TimeoutError))


def post_graphql(query, variables, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-project-cards"},
    )
    for attempt in range(1, RETRIES + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except Exception as error:
            if attempt == RETRIES or not is_transient(error):
                raise
            time.sleep(2 ** attempt)


def collection(payload):
    # GraphQL can answer with partial data plus errors; use the data when the core list is there.
    user = (payload.get("data") or {}).get("user")
    if not user:
        raise RuntimeError(f"graphql: {payload.get('errors')}")
    if payload.get("errors"):
        print(f"::warning::graphql partial errors: {payload['errors']}")
    return user["contributionsCollection"]


def fetch_collection(login, token, since):
    variables = {"login": login, "from": since.isoformat()}
    for live in (True, False):
        try:
            return collection(post_graphql(build_query(live), variables, token))
        except Exception as error:
            print(f"::warning::project cards {'live' if live else 'basic'} query failed: {error}")
    return None


def headline(title):
    # "fix(redact): mask a secret" reads as "Mask a secret" on a card; cut long titles at a word.
    text = CONVENTIONAL_PREFIX.sub("", title.strip())
    text = text[:1].upper() + text[1:]
    if len(text) <= MAX_TITLE:
        return text
    return text[:MAX_TITLE].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def release_line(repo):
    releases = repo.get("releases") or {}
    count, nodes = releases.get("totalCount", 0), releases.get("nodes") or []
    if not count or not nodes:
        return None
    published = nodes[0].get("publishedAt")
    when = f" ({published[:10]})" if published else ""
    return f"{count} release{'s' * (count != 1)}, latest {nodes[0]['tagName']}{when}"


def recent_prs(collection_data, today):
    titles = {}
    for entry in collection_data.get("pullRequestContributionsByRepository") or []:
        merged = [n["pullRequest"] for n in entry["contributions"]["nodes"]
                  if n.get("pullRequest") and n["pullRequest"]["merged"] and n["pullRequest"]["mergedAt"]
                  and (today - datetime.date.fromisoformat(n["pullRequest"]["mergedAt"][:10])).days <= RECENT_DAYS]
        merged.sort(key=lambda pr: pr["mergedAt"], reverse=True)
        titles[entry["repository"]["nameWithOwner"]] = [headline(pr["title"]) for pr in merged[:MAX_RECENT_PRS]]
    return titles


def stack(repo):
    languages = repo.get("languages") or {}
    smallest = languages.get("totalSize", 0) * MIN_STACK_SHARE
    names = [edge["node"]["name"] for edge in languages.get("edges") or [] if edge["size"] >= smallest]
    return [name for name in names if name not in NOT_STACK][:MAX_STACK]


def live_highlights(repo, pr_titles):
    release = release_line(repo)
    return ([release] if release else []) + [f"Merged: {title}" for title in pr_titles]


def status(repo, days_idle):
    if repo["isArchived"]:
        return 3, "Concluded"
    if days_idle <= ACTIVE_DAYS:
        return 0, "Active"
    if days_idle <= SLOWING_DAYS:
        return 1, "Slowing down"
    return 2, "Inactive"


def summarize(entry, login, today, highlights, pr_titles):
    repo, nodes = entry["repository"], entry["contributions"]["nodes"]
    last = datetime.date.fromisoformat(nodes[0]["occurredAt"][:10])
    recent = sum(n["commitCount"] for n in nodes
                 if (today - datetime.date.fromisoformat(n["occurredAt"][:10])).days <= 30)
    rank, label = status(repo, (today - last).days)
    return {"rank": rank, "recent": recent, "status": label, "last": last.isoformat(),
            "name": repo["name"], "full": repo["nameWithOwner"], "url": repo["url"], "stack": stack(repo),
            "role": "Creator" if repo["owner"]["login"] == login else "Contributor",
            "about": repo["description"] or "", "highlights": highlights.get(repo["nameWithOwner"], []) +
                          live_highlights(repo, pr_titles.get(repo["nameWithOwner"], []))}


def text_lines(project, theme, width, y):
    """width is the space the text may use, without the card's padding."""
    parts = []
    for line in wrap(project["about"], width, 12):
        parts.append(f'<text x="{PAD}" y="{y}" class="body" fill="{theme["muted"]}">{esc(line)}</text>')
        y += LINE
    for point in project["highlights"]:
        for i, line in enumerate(wrap(point, width - 14, 12)):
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


def pill_width(label):
    return text_width(label, 11) + 18


def stack_column(project, theme, width, color):
    parts, y = [], 16 + PILL_STEP
    for name in project["stack"]:
        parts.append(pill(width - PAD - pill_width(name), y, name, theme, fill=color, color="#ffffff")[1])
        y += PILL_STEP
    return "".join(parts), y


def stack_row(project, theme, y, color):
    parts, x = [], PAD
    for name in project["stack"]:
        used, shape = pill(x, y, name, theme, fill=color, color="#ffffff")
        parts.append(shape)
        x += used + 6
    return "".join(parts), y + (PILL_STEP if parts else 0)


def card(project, theme, width):
    color = STATUS_COLORS[project["status"]]
    title = (hexagon(38, 38, 20, color, project["name"][:2].upper(), 11) +
             f'<text x="68" y="34" class="name" fill="{theme["text"]}">{esc(project["name"])}</text>'
             f'<text x="68" y="52" class="small" fill="{theme["muted"]}">{project["role"]} · '
             f'{esc(project["full"])}</text>')
    pill_x = width - PAD - pill_width(project["status"])
    _, badge = pill(pill_x, 16, project["status"], theme, fill=color, color="#ffffff")
    # Phones have no room for a right column, so there the stack goes in a row under the text.
    if width == WIDTHS["-compact"]:
        body, y = text_lines(project, theme, width - 2 * PAD, 84)
        pills, y = stack_row(project, theme, y - 6, color)
        bottom = 0
    else:
        column = max(map(pill_width, project["stack"])) + PAD if project["stack"] else 0
        body, y = text_lines(project, theme, width - 2 * PAD - column, 84)
        pills, bottom = stack_column(project, theme, width, color)
    figures, y = metrics(project, theme, y + 4)
    return frame(width, max(y, bottom) + 6, theme, title + badge + body + pills + figures, f'{project["name"]}: {project["status"]}')


def readme_block(projects):
    note = (f"<sub>Updated several times a day. Active: commits in the last {ACTIVE_DAYS} days; slowing down: last "
            f"{SLOWING_DAYS} days; inactive: older; concluded: archived repository.</sub>")
    cards = [picture(f'assets/projects/{p["name"]}', f'{p["name"]}: {p["status"]}, {p["about"]}',
                     link=p["url"]) for p in projects]
    return "\n".join([START] + cards + ["", note, END])


def main():
    login, readme, profile_path = sys.argv[1], sys.argv[2], sys.argv[3]
    highlights = json.load(open(profile_path, encoding="utf-8")).get("highlights", {})
    today = datetime.datetime.now(datetime.timezone.utc).date()
    since = datetime.datetime.combine(today - datetime.timedelta(days=365), datetime.time(), datetime.timezone.utc)
    data = fetch_collection(login, os.environ["GITHUB_TOKEN"], since)
    if data is None:
        print("::warning::project cards kept from the previous run")
        return
    pr_titles = recent_prs(data, today)
    entries = [e for e in data["commitContributionsByRepository"]
               if e["repository"]["nameWithOwner"] not in EXCLUDED and not e["repository"]["isFork"]]
    projects = sorted((summarize(e, login, today, highlights, pr_titles) for e in entries),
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
