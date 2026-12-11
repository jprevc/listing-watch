## Agent skills

### Issue tracker

Issues are tracked in GitHub Issues on jprevc/listing-watch-notificators, through the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default triage labels, used as-is: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### Checks

Run what CI (`.github/workflows/main.yml`) runs before calling a change done:

    uv sync
    uv run pytest
    uv run mypy listing_watch_notificators
    uv run pylint listing_watch_notificators tests

While iterating, run one test file or test: `uv run pytest tests/test_notificators.py -k <name> --no-cov`.
