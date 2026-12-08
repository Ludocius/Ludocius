# Project Memory

Shared memory for the Ludocius GitHub profile repo: decisions, conventions, debt and workarounds. History below Current State is append-only.

## Current State
<!-- Bounded digest, max 40 lines, each line max 200 characters. History below is append-only. -->
- Active spec: none
- Last checkpoint: Checkpoint [2026-12-08 16:33]
### Conventions
- Card scripts read external sites fail-open: a failing source logs `::warning::` and is skipped, the workflow must not fail.
- HackerRank activity comes from `recent_challenges` (cursor paging); never from `submission_histories`, which lags days.
- Exercises cell = Codewars katas completed + HackerRank challenges solved in the current year (same scope as other cells).
- Practice mirroring lives in separate public repo `Ludocius/practice-log`, one commit per exercise, author = noreply email.
### Debt
- HackerRank endpoints are undocumented/unofficial; they may change or block runners without notice.
- GitHub Events API trims PR payloads (no `title`); `last_activity.py` falls back to `PR #n` only.
- `scripts/__pycache__/cards.cpython-313.pyc` is tracked in git; do not `rm -rf scripts/__pycache__`.
- `actions/checkout@v4` triggers a Node 20 deprecation warning in both repos; bump to v5 later. (Resolved 2026-12-08: v5.)
- README card images are cached ~5 min; use Ctrl+F5 before assuming a card did not update.
<!-- end current state -->

## Checkpoint [2026-12-08 16:30]

### Decisions
- Fixed "profile cards" pipeline: `last_activity.py` crashed with `KeyError: 'title'` because the Events API trims PR objects; added `pr_label()` that omits the title when absent.
- Created public repo `Ludocius/practice-log`: hourly workflow `sync.yml` runs `sync_practice.py`, which commits one dated commit per Codewars kata / HackerRank challenge so practice shows on the contribution graph.
- practice-log imports only from START_DAY 2026-12-08; past history deliberately not backfilled (user choice).
- Separate repo chosen over the profile repo so profile history isn't flooded and GITHUB_TOKEN can push to its own repo.
- Public repo chosen because private-repo commits only count if "Private contributions" is enabled.
- Added an `exercises` cell to the stats card (`scripts/stats_card.py`): year-to-date Codewars katas + HackerRank challenges; user accepted the year scope (shows 21, not just today's 2).
- Layouts widened: wide card 7 columns (794 px), compact 4 columns (4+3 grid).
- HackerRank source switched from `submission_histories` to `recent_challenges` in both repos after a live test showed the former lagging.

### Conventions
- Contribution commits: author `Ludocius <{id}+Ludocius@users.noreply.github.com>` (id fetched at runtime), GIT_AUTHOR_DATE = real solve time, committer = github-actions[bot].
- `practice-log/log.json` holds `codewars` (kata ids) and `hackerrank` (ch_slugs) lists for dedupe; each commit modifies it.
- External-source fetches are fail-open with `::warning::` annotations.
- Generated SVG conflicts with the hourly bot are resolved by re-rendering, not by merging.

### Debt / Workarounds
- Git does not parse fractional seconds; API timestamps are truncated to `YYYY-MM-DDTHH:MM:SSZ`.
- HackerRank counts solved challenges, not submissions; retries of a solved challenge add nothing.
- HackerRank and Codewars dates are in UTC; late-evening local solves land on the next UTC day.
- Codewars sync reads only page 0 (200 newest katas); fine for hourly runs.
- `.idea/` files are staged in the index (not by Claude); never committed this session.
- Tracked `scripts/__pycache__/cards.cpython-313.pyc` must not be deleted when cleaning caches.

## Checkpoint [2026-12-08 16:33]

### Decisions
- Bumped `actions/checkout` from v4 to v5 in `stats-card.yml` (Ludocius) and `sync.yml` (practice-log); both runs succeed with no Node 20 warning. Resolves the checkout debt item.
- Verified via GraphQL `contributionsCollection` that practice-log commits count on the contribution graph (4 on 2026-12-08: 2 exercises + 2 setup commits).

### Conventions
- Verify contribution-graph effects with GraphQL `commitContributionsByRepository` for the day, not only the profile UI.

### Debt / Workarounds
- Profile README images are cached by GitHub/browser for ~5 minutes; a fresh card may need Ctrl+F5 to show new numbers.
