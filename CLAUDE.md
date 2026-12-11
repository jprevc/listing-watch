## Agent skills

### Issue tracker

Issues live in GitHub Issues for `jprevc/listing-watch` (via the `gh` CLI). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five canonical labels (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout: `CONTEXT.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### Checks

The checks CI runs (`.github/workflows/main.yml`): `uv run pytest`, `uv run ruff check`, `uv run mypy .` and `uv run pylint listing_watch tests`. While iterating, run single test files (`uv run pytest tests/<file> --no-cov`).
