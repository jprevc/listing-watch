## Agent skills

### Issue tracker

Issues live in GitHub Issues for `jprevc/listing-watch` (via the `gh` CLI). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five canonical labels (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout: `CONTEXT.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### Screenshots

Before/after UI shots come from `scripts/compare`. See `docs/agents/screenshots.md`.

### Checks

The checks CI runs (`.github/workflows/main.yml`): `uv run pytest`, `uv run ruff check`, `uv run mypy .` and `uv run pylint listing_watch tests plugins/notificators/listing_watch_notificators plugins/notificators/tests`. The Notificators Plugin (`plugins/notificators`) is part of this repo and these checks. There are no releases: don't bump versions or wait for PyPI or Docker Hub (`docs/adr/0003-deploy-from-git-without-releases.md`). While iterating, run single test files (`uv run pytest tests/<file> --no-cov`).
