"""Put the owner's latest public GitHub action in the stats card's hover text, as a one-line handover."""
import html
import json
import os
import re
import sys
import urllib.request

# The profile repo is skipped: its own updates would always be the latest event.
SKIPPED_REPOS = {"Ludocius/Ludocius"}
START, END = "<!-- activity:start -->", "<!-- activity:end -->"
MAX_TITLE = 70


def fetch_events(login, token):
    request = urllib.request.Request(
        f"https://api.github.com/users/{login}/events/public?per_page=50",
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-last-activity"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def short(text):
    line = (text or "").splitlines()[0] if text else ""
    return line if len(line) <= MAX_TITLE else line[:MAX_TITLE - 1] + "…"


def pr_label(pr):
    # The events API trims PR payloads; the title is often missing.
    title = pr.get("title")
    return f"PR #{pr['number']}: {short(title)}" if title else f"PR #{pr['number']}"


def describe(event):
    payload, kind = event["payload"], event["type"]
    if kind == "PullRequestEvent":
        pr = payload["pull_request"]
        verb = "merged" if payload["action"] == "closed" and pr.get("merged") else payload["action"]
        return f"{verb} {pr_label(pr)}"
    if kind == "PullRequestReviewEvent":
        return f"reviewed {pr_label(payload['pull_request'])}"
    if kind in ("IssuesEvent", "IssueCommentEvent"):
        verb = "commented on" if kind == "IssueCommentEvent" else f"{payload['action']} issue"
        return f"{verb} #{payload['issue']['number']}: {short(payload['issue']['title'])}"
    if kind == "PushEvent":
        commits = payload.get("commits") or []
        branch = payload.get("ref", "").removeprefix("refs/heads/") or "a branch"
        return f"pushed: {short(commits[-1]['message'])}" if commits else f"pushed to {branch}"
    if kind == "ReleaseEvent":
        return f"released {payload['release']['tag_name']}"
    return None


def handover(events):
    # The events API does not return events strictly newest first; a late PushEvent can lead the list.
    for event in sorted(events, key=lambda e: e["created_at"], reverse=True):
        if event["repo"]["name"] in SKIPPED_REPOS:
            continue
        summary = describe(event)
        if summary:
            when = event["created_at"].replace("T", " ")[:16]
            return f"Last: {summary} · {event['repo']['name']} · {when} UTC"
    return "No recent public activity"


def picture(hover):
    title = html.escape(hover, quote=True)
    return (f'{START}\n<picture>\n'
            f'  <source media="(max-width: 640px) and (prefers-color-scheme: dark)" '
            f'srcset="assets/stats-dark-compact.svg" />\n'
            f'  <source media="(max-width: 640px)" srcset="assets/stats-light-compact.svg" />\n'
            f'  <source media="(prefers-color-scheme: dark)" srcset="assets/stats-dark.svg" />\n'
            f'  <img alt="GitHub activity this year" title="{title}" width="100%" src="assets/stats-light.svg" />\n'
            f'</picture>\n{END}')


def main():
    login, readme = sys.argv[1], sys.argv[2]
    hover = handover(fetch_events(login, os.environ["GITHUB_TOKEN"]))
    text = open(readme, encoding="utf-8").read()
    updated = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: picture(hover), text, flags=re.S)
    with open(readme, "w", encoding="utf-8", newline="\n") as out:
        out.write(updated)


if __name__ == "__main__":
    main()
