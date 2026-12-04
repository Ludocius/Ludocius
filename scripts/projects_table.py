"""Rewrite the README projects table from the owner's GitHub contributions of the last year."""
import datetime
import json
import os
import re
import sys
import urllib.request

# Repos left out on purpose: the profile repo itself and work the owner chose not to list.
EXCLUDED = {"Ludocius/Ludocius", "JuanOlaya/juanolaya.github.io"}
ACTIVE_DAYS, SLOWING_DAYS = 14, 60
START, END = "<!-- projects:start -->", "<!-- projects:end -->"

QUERY = """query($login:String!,$from:DateTime!){user(login:$login){contributionsCollection(from:$from){
commitContributionsByRepository(maxRepositories:50){
repository{nameWithOwner url description isArchived isFork owner{login}}
contributions(first:100,orderBy:{field:OCCURRED_AT,direction:DESC}){nodes{occurredAt commitCount}}}}}}"""


def fetch_repositories(login, token, since):
    body = json.dumps({"query": QUERY, "variables": {"login": login, "from": since.isoformat()}})
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body.encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-projects-table"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if "errors" in payload:
        sys.exit(f"graphql: {payload['errors']}")
    return payload["data"]["user"]["contributionsCollection"]["commitContributionsByRepository"]


def status(repo, days_idle):
    if repo["isArchived"]:
        return 3, "✅ Concluded"
    if days_idle <= ACTIVE_DAYS:
        return 0, "🟢 Active"
    if days_idle <= SLOWING_DAYS:
        return 1, "🟡 Slowing down"
    return 2, "⚪ Inactive"


def describe(entry, login, today):
    repo, nodes = entry["repository"], entry["contributions"]["nodes"]
    last = datetime.date.fromisoformat(nodes[0]["occurredAt"][:10])
    days_idle = (today - last).days
    recent = sum(n["commitCount"] for n in nodes
                 if (today - datetime.date.fromisoformat(n["occurredAt"][:10])).days <= 30)
    rank, label = status(repo, days_idle)
    role = "Creator" if repo["owner"]["login"] == login else "Contributor"
    return rank, -recent, repo["nameWithOwner"], {
        "name": f'[{repo["nameWithOwner"]}]({repo["url"]})', "role": role, "status": label,
        "recent": recent, "last": last.isoformat(), "about": (repo["description"] or "").replace("|", "/"),
    }


def table(rows):
    lines = ["| Project | Role | Status | Commits (30 days) | Last activity | About |",
             "|---|---|---|---:|---|---|"]
    lines += [f'| {r["name"]} | {r["role"]} | {r["status"]} | {r["recent"]} | {r["last"]} | {r["about"]} |'
              for r in rows]
    note = (f"_Updated daily. Active: commits in the last {ACTIVE_DAYS} days; slowing down: last "
            f"{SLOWING_DAYS} days; inactive: older; concluded: archived repository._")
    return "\n".join(lines + ["", note])


def main():
    login, readme = sys.argv[1], sys.argv[2]
    today = datetime.datetime.now(datetime.timezone.utc).date()
    since = datetime.datetime.combine(today - datetime.timedelta(days=365), datetime.time(),
                                      datetime.timezone.utc)
    entries = fetch_repositories(login, os.environ["GITHUB_TOKEN"], since)
    keyed = sorted(describe(e, login, today) for e in entries
                   if e["repository"]["nameWithOwner"] not in EXCLUDED and not e["repository"]["isFork"])
    text = open(readme, encoding="utf-8").read()
    block = f"{START}\n{table([row for *_, row in keyed])}\n{END}"
    updated = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    with open(readme, "w", encoding="utf-8", newline="\n") as out:
        out.write(updated)


if __name__ == "__main__":
    main()
