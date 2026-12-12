# Before/after screenshots

A change that shows in the UI (a page looks, reads or counts differently) needs before/after screenshots in the PR's Evidence.

## Run it

```sh
scripts/compare <n> <out-dir> [page...]
```

- Runs `origin/<default branch>` (a throwaway `git worktree`) as **before** and this worktree as **after**, each on its own throwaway SQLite database, seeded from `demo/seed_demo.py` plus `scripts/seed_shots.py`. Synthetic data only: never point it at a real database.
- Shoots each page in light and dark, at desktop (1280 px) and phone (390 px) size, into `<out-dir>/before/` and `<out-dir>/after/` as `<page>-<size>-<scheme>.png`.
- With no page names it shoots every page. An unknown name fails and lists the known ones.
- Servers and the worktree are removed on exit and on error.
- Needs `node`, `npm`, `uv` and a Chromium (`/usr/bin/chromium`, or `CHROMIUM_PATH`). `scripts/playwright` installs `playwright-core` into `~/.cache/listing-watch-shots` on first use; it downloads no browser.

## Publish

```sh
SHOTS_BASE_URL=<where the images are hosted> scripts/publish-shots <out-dir> queries-desktop-light queries-phone-dark
```

Prints a Before/After Markdown table for the PR's Evidence, one row per shot. Pick the shots that show the change. Host the images where the PR can embed them (for example a gist or a release-free branch of your choosing); don't commit them to this repo.

## Extend it

- **New page:** add an entry to `scripts/pages.json` (`{"name": {"path": "/url/"}}`; add `"auth": false` for a page shown signed out). Pages use the `demo` / `demo` account.
- **New data a page needs:** add it to `scripts/seed_shots.py` (synthetic only).
- Write no one-off screenshot script.
