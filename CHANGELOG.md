# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.2.0] - 2026-12-23

### Added

- Shared `scripts/agent_context/repo_scope.py` for directory exclusions,
  hidden-dir policy, `.agent-docs.json` loading, and automatic git-worktree
  exclusion across scanner, checker, and smoke tool.
- Checker rules with stable IDs (`DOC-*`), per-path `required_sections_by_path`,
  same-file anchor checking, GitHub duplicate-heading suffixes (`-1`, `-2`),
  `path:line` evidence checks, and documented `npm run`/Python-script manifest
  checks.
- Checker config options `check_evidence`, `check_commands`,
  `required_sections_by_path`, and `auto_exclude_worktrees`.
- Smoke results schema `agent-context-smoke/v1`, fence shell tracking
  (`bash`/`powershell`/`cmd`), explicit `--run-info` / `--allow-dangerous`
  gates, and an `--allow-unknown` gate for unclassified commands.
- Lite path in `SKILL.md`; precedence rule "Code wins" and `Open questions`
  section in templates; stale-instruction anti-pattern.
- New tests, including security regressions for CWD escape, `--help` script
  classification, `.env` reads, and explicit opt-ins for dangerous/unknown
  categories.

### Changed

- `smoke_commands.py` executes nothing by default. `--run-safe` runs only known
  read-only flags and no longer includes `info`. Execution uses an explicit
  argv/shell adapter instead of `shell=True`.
- Working directories are confined to the repository root; `cd ..` and symlink
  escapes are skipped.
- Arbitrary scripts with `--help`/`--list` are no longer classified `safe`.
- Obvious secret reads (`cat .env`, keys/tokens) are skipped and never auto-run.
- Scanner recognises skill-only repositories as not S3, reports actual worktree
  paths, and excludes registered worktrees from units/docs.
- Checker checks `CLAUDE.md` content as well as `AGENTS.md`.
- `SKILL.md` shortened; state-specific procedures moved to references.

## [1.1.1] - 2026-11-26

### Changed

- CI actions updated via Dependabot: `actions/checkout` to v7 and
  `actions/setup-python` to v7 (#1, #2).

## [1.1.0] - 2026-11-26

### Added

- Mojibake detection in checked Markdown.
- Path-based `exclude` globs in `.agent-docs.json`.
- Package-manager install patterns (`choco`, `winget`, `scoop`, `brew`, `apt`,
  `dnf`, `pacman`, `apk`) classified as `setup`.
- Database bootstrap tools (`createdb`, `dropdb`, `pg_ctl`, `initdb`)
  classified as `dangerous`.
- Tests, fixtures, CI, release workflow, and public repository files.

### Changed

- `include` patterns are authoritative: nested `docs/`/`doc/` directories are
  checked only when listed.
- GitHub-compatible anchor slugs: punctuation is removed, every whitespace
  character becomes a hyphen, runs are not collapsed.
- Smoke classification is boundary-aware for long flags; short `-h`/`-V` no
  longer mark a command as safe.
- System service detection uses a token boundary, avoiding false positives from
  paths such as `src/redis_service`.

### Fixed

- Site-absolute links (`/docs/...`) are skipped instead of treated as missing
  repository files.
- `choco install ... --version=5.3.3` and `postgres ... -h HOST` are no longer
  classified as safe.
- `--json` output of the smoke tool is pure JSON.

## [1.0.0] - 2026-11-25

### Added

- Initial release: repository scanner, agent documentation checker, command
  extraction and classification, state/mode workflow, references, profiles, and
  templates.
