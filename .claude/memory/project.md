# Project Memory

Shared memory for the Ludocius GitHub profile repo: decisions, conventions, debt and workarounds. History below Current State is append-only.

## Current State
<!-- Bounded digest, max 40 lines, each line max 200 characters. History below is append-only. -->
- Active spec: none
- Last checkpoint: Checkpoint [2026-12-19 18:34]
### Conventions
- Card scripts read external sites fail-open: a failing source logs `::warning::` and is skipped, the workflow must not fail.
- HackerRank activity comes from `recent_challenges` (cursor paging); never from `submission_histories`, which lags days.
- Exercises cell = Codewars katas completed + HackerRank challenges solved in the current year (same scope as other cells).
- Practice mirroring lives in separate public repo `Ludocius/practice-log`, one commit per exercise, author = noreply email.
- Fetches retry only 429/5xx/network errors (3 tries, backoff); other 4xx fail at once. Cards fall back live → basic query → keep old cards.
- `scripts/version_assets.py` pins every README `assets/*.svg` to the raw URL of its last commit SHA; `?v=` does not bust GitHub's cache.
- `stats-card.yml` commits the cards first, then the README that points at them, and needs `fetch-depth: 0`.
- Project cards: pills are only for the stack and use the status color; the status is a "state" metric beside commits and last activity.
- Manual refresh order: `sync.yml` in practice-log first, then `stats-card.yml` in Ludocius. Compare `completedAt` with the last run before suspecting a bug.
- Windows task `practice-log-sync` runs practice-log `trigger_sync.py` every 15 min and starts both workflows only on new practice.
### Debt
- With the PC off or signed out, only GitHub's crons run, with possible gaps of hours; solves show late but are not lost.
- practice-log `DESCRIPTION_TOKEN` secret not created yet; its repo "About" stays static until it exists.
- HackerRank endpoints are undocumented/unofficial; they may change or block runners without notice.
- GitHub Events API trims PR payloads (no `title`); `last_activity.py` falls back to `PR #n` only.
- `actions/checkout@v4` triggers a Node 20 deprecation warning in both repos; bump to v5 later. (Resolved 2026-12-08: v5.)
- Stack pills hide languages under 0.25% and build/template/markup files (`NOT_STACK`), so a card lists fewer languages than GitHub.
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

## Checkpoint [2026-12-15 20:53]

### Decisions
- practice-log issue #1 closed (`a52e545`): `actions/checkout` pinned by SHA `fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09 # v5` (verified against the `v5` tag) and the HackerRank cursor URL-encoded with `urllib.parse.quote(cursor, safe="")`.
- practice-log: README stats block (`<!-- stats:start/end -->`) and repo "About" description are rebuilt from `log.json` on each sync, never from a live API, so they survive both sites being down.
- practice-log "About" update is best-effort and needs a `DESCRIPTION_TOKEN` secret (fine-grained, Administration: write); GITHUB_TOKEN cannot edit repo settings. Without it the sync only logs a message.
- "Project description" in the user's sense means the profile project cards (`scripts/project_cards.py`), not the repo About field; first attempt misread it.
- Project cards (`a80e1ee`): live bullets generated in the same GraphQL query — release count + latest tag/date, and up to 2 of the owner's PRs merged in the last 30 days ("Merged: <title>"). User chose releases + PRs over PRs-only or releases-only.
- Hand-written `profile.json` highlights stay for timeless "what it does" bullets only; the stale "Eight releases up to v0.7.0" bullet was dropped (creep was already at v0.10.1).

### Conventions
- External fetches retry only transient errors (429, 5xx, URLError, timeout) 3 times with 2s/4s backoff; other 4xx fail at once.
- Project cards degrade in steps: live query → basic query (no live bullets) → keep previous cards with `::warning::`; the workflow never goes red on API errors. GraphQL partial errors with `data.user` present are used with a warning.
- PR titles on cards drop the conventional-commit prefix (`fix(scope)!:`), get a capital first letter and are cut at a word boundary at 90 chars.

### Debt / Workarounds
- `DESCRIPTION_TOKEN` secret is not created yet in practice-log, so its "About" description is still static.
- `recent_prs` reads only the first 20 PR contributions per repo for the year (DESC); enough for 2 bullets in 30 days.
- Card generator must run without `python -I`: it imports the sibling `cards` module from `scripts/`.

## Checkpoint [2026-12-15 20:57]

### Decisions
- Project card URLs carry `?v=<hash>` (`9f64024`): `write_variants` returns the first 10 hex of a SHA-256 over all SVG variants and `picture(..., version=)` appends it to every src/srcset.
- Content hash chosen over a timestamp so unchanged cards keep the same URL and the hourly job does not churn the README; verified stable across two consecutive runs.
- Verified GitHub keeps the query string when rewriting relative images to `/raw/master/...svg?v=...`, and that URL serves the fresh card.
- Scope limited to project cards; profile, stats and last-activity cards still use plain URLs.

### Conventions
- New card images that must show fresh data pass `write_variants`' return value as `picture(version=...)`.

### Debt / Workarounds
- Profile, stats and last-activity card URLs are not versioned yet, so they can still show a cached image for ~5 min.
- Running `py_compile` locally rewrites the tracked `scripts/__pycache__/cards.cpython-313.pyc` and blocks `git pull --rebase`; restore it with `git checkout --` before pulling.

## Checkpoint [2026-12-15 21:03]

### Decisions
- Resolved debt "only project cards are versioned" (`f134c61`): `scripts/version_assets.py` runs last in `stats-card.yml` and stamps every `assets/*.svg` the README embeds with `?v=<sha256[:10]>`.
- The per-project hash in `cards.py`/`project_cards.py` (`9f64024`) was reverted in favour of that single README-wide step; `picture(version=...)` no longer exists.
- Resolved debt "tracked .pyc dirties the tree": `scripts/__pycache__/cards.cpython-313.pyc` untracked and `__pycache__/` added to `.gitignore`.
- Verified on the live profile: 0 unversioned asset URLs; run 49697457720 succeeded.

### Conventions
- Any new image the README embeds under `assets/` is versioned automatically by `version_assets.py`; no per-script work needed.

### Debt / Workarounds
- A missing asset referenced in the README is left unversioned with a `::warning::` instead of failing the job.
- Local renders on Windows write CRLF SVGs, so local hashes differ from CI ones; only CI output is committed.

## Checkpoint [2026-12-17 23:50]

### Decisions
- "Kata solved but not showing" was schedule lag, not a bug: solved 02:49 UTC, last sync 00:42 UTC. A manual run recorded it (practice-log `edbc918`); exercises went from 21 to 22. No code changed.

### Conventions
- To refresh at once, run `sync.yml` in practice-log first and, when it ends, `stats-card.yml` in Ludocius, so the cards see the new commit.
- Diagnose a missing exercise by comparing its `completedAt` with the last sync run before looking for a bug.

### Debt / Workarounds
- GitHub delays or drops most runs of the hourly crons: real gaps in practice-log were about 3 to 27 hours between 2026-12-09 and 2026-12-18. Solves are delayed, not lost.
- The "Updated hourly" note under the project cards and the practice-log README ("An hourly workflow") overstate the real frequency.

## Checkpoint [2026-12-17 23:53]

### Decisions
- Resolved debt "GitHub delays or drops hourly cron runs": the Windows task `practice-log-sync` runs `trigger_sync.py` every 15 minutes (practice-log `948d21e`) and starts `sync.yml`, then `stats-card.yml`, only when there is new practice.
- User chose the local task plus more frequent crons over crons only (no guarantee) and an external cron service (needs an account and a stored token).
- Both workflows are scheduled every 15 minutes as a fallback and check out the branch tip, so a queued run sees the previous push; `stats-card.yml` gained a concurrency group (`01ba55e`).
- Resolved debt "Updated hourly notes overstate it": card note and practice-log README corrected.

### Conventions
- `trigger_sync.py` compares the remote `log.json` with `%LOCALAPPDATA%\practice-log\shown.json`, so failed card refreshes and solves recorded by GitHub's own cron are also shown.

### Debt / Workarounds
- The task only runs with the PC on and the user signed in; otherwise only GitHub's best-effort crons apply.
- The task runs from the local practice-log folder; if it moves, run `install_trigger.ps1` again. Log: `%LOCALAPPDATA%\practice-log\trigger.log`.
- The path for a new solve was tested with mocks only; not yet seen with a real kata.

## Checkpoint [2026-12-19 18:34]

### Decisions
- Corrected the `?v=<hash>` cache busting (2026-12-15 checkpoints), which never worked: GitHub redirects `/raw/master/x.svg?v=` to raw.githubusercontent.com without the query, and that CDN ignores queries and caches for 300 s.
- README images are now pinned by commit (`cd835ba`): `version_assets.py` writes `https://raw.githubusercontent.com/<repo>/<last commit sha>/<path>`, so a changed card gets a new path and an unchanged one keeps its URL.
- Project cards show the stack from GitHub's detected languages, up to 3 (`bac9a9f`). Hexagon outlines were tried first and replaced by the existing status pill for a single style (`4dabfbf`).
- The status moved from a pill to a "state" figure in the metrics row (`94d79c7`).
- Links (`54303e2`): LinkedIn badge removed because the GitHub profile already shows it, Credly added, and Coursera now points to a certificate page because Coursera discontinued its profile pages.

### Conventions
- The workflow commits assets ("chore: refresh profile cards") before the README ("chore: point the README at the current cards"), because the pin needs the SHA of the asset commit; checkout uses `fetch-depth: 0` for the same reason.
- New pills reuse `pill()` in white text on the project's status color; stack is a right-aligned column on wide cards and a row on compact ones.
- Check image changes on the live profile in a browser, not only by fetching the SVG: the fetch looked right while the browser showed a stale card.

### Debt / Workarounds
- `stack()` drops `NOT_STACK` entries (Makefile, Dockerfile, Go Template, Tape, HTML, CSS) and shares under 0.25%, so creep shows only Go and Shell.
- Credly cannot import Coursera certificates: it accepts only Microsoft, Oracle, Pluralsight and Open Badges.
- The Coursera badge links to one certificate, since there is no public profile page to link to.
