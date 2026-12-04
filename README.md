# Luis Fernando Pinzon Marroquin

AI Software Engineer in Bogotá, Colombia. Five-plus years building backend systems in tech consulting, fintech and e-commerce (Accenture, Lulo Bank, Mercado Libre, CI&T, Lean Tech). In 2026 I moved most of my open-source time to AI-assisted security and agent governance tooling, built with spec-driven development and AI agents.

## Projects

<!-- projects:start -->
| Project | Role | Status | Commits (30 days) | Last activity | About |
|---|---|---|---:|---|---|
| [Ludocius/creep](https://github.com/Ludocius/creep) | Creator | 🟢 Active | 217 | 2026-12-04 | Model-agnostic CLI that finds vulnerabilities in your own code with whatever model you have, and tells you what it did not check. |
| [yeisonrestrepo/code-conductor](https://github.com/yeisonrestrepo/code-conductor) | Contributor | 🟢 Active | 206 | 2026-12-03 | A governance layer for Claude Code sessions: hooks that check an agent's commands before they run, a spec-first workflow, and project memory the next session reads. |
| [Ludocius/java-how-to-program-exercises](https://github.com/Ludocius/java-how-to-program-exercises) | Creator | ⚪ Inactive | 0 | 2026-09-05 | This repository is intended to allocate the exercises and the solution from the book: Java how to program late objects |

_Updated daily. Active: commits in the last 14 days; slowing down: last 60 days; inactive: older; concluded: archived repository._
<!-- projects:end -->

## Highlights

### [creep](https://github.com/Ludocius/creep) · creator · Go · Apache-2.0

A model-agnostic CLI that finds vulnerabilities in your own code with whatever model you have, small or large, local or cloud, and tells you what it did not check.

- Calibrates the model per vulnerability class and refuses one that is unfit; a deterministic planner that never reads the scanned code; the model reads redacted slices in a closed schema.
- Every model call goes through one gateway that redacts secrets and writes a write-ahead `egress.log`; model output is never executed on the host; no telemetry.
- A nightly scan verifies findings by running PoCs in a hardened sandbox; reports in SARIF, JSON, Markdown and HTML; a read-only MCP server.
- Eight releases from `v0.1.0` (Nov 17) to `v0.7.0` (Dec 3), signed commits, CodeQL and OpenSSF Scorecard, Homebrew and Scoop packages.
- Built through an agent loop (developer → tester → pentester → auditor) with ADRs and a threat model.

### [code-conductor](https://github.com/yeisonrestrepo/code-conductor) · contributor

A governance layer for Claude Code sessions: hooks that check an agent's commands before they run, a spec-first workflow and project memory.

- Brought guard enforcement, `cc-*` commands, band agents and context injection to Codex CLI, OpenCode and Antigravity CLI.
- Added the proxy agent as the default front door, with a checked outbound wrap.
- Fixed guard bypasses in the OpenCode plugin and supply-chain gaps in the installer (digest checks, npm `--prefix` isolation).
- Cut CI time by splitting the test suite and sharding the Windows leg.

## GitHub activity

<!-- activity:start -->
<picture>
  <source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="assets/stats-dark-compact.svg" />
  <source media="(max-width: 640px)" srcset="assets/stats-light-compact.svg" />
  <source media="(prefers-color-scheme: dark)" srcset="assets/stats-dark.svg" />
  <img alt="GitHub activity this year" title="Last: commented on #447: fix(security): v0.8.1 release pentest · Ludocius/creep · 2026-12-04 16:30 UTC" width="100%" src="assets/stats-light.svg" />
</picture>
<!-- activity:end -->

## Stack

- **Backend:** Java (Spring Boot, Vavr, Reactor), Kotlin, Python (Django)
- **Architecture:** Clean and Hexagonal Architecture, event-driven, CQRS, REST
- **Cloud and CI/CD:** AWS (serverless, RDS, EC2), GCP, Azure; Jenkins, GitHub Actions, Azure DevOps, CircleCI, Tekton; Docker, Kubernetes
- **Data:** PostgreSQL, MySQL, Oracle SQL, DynamoDB, MongoDB, Kafka, Redis
- **AI-assisted development:** Claude Code, GitHub Copilot, OpenCode, AI agents, prompt engineering

## Links

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=flat&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/luisfermarroquin/)
[![Codewars](https://img.shields.io/badge/Codewars-B1361E?style=flat&logo=codewars&logoColor=white)](https://www.codewars.com/users/Ludocius)
[![Coursera](https://img.shields.io/badge/Coursera-0056D2?style=flat&logo=coursera&logoColor=white)](https://www.coursera.org/user/9f6be8385667b5184b46bcaf4a8427d3)
