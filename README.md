# Listing Watch

**A self-hosted web app that watches classifieds and listings sites on a schedule and notifies you the moment something new appears.**

[![Tests](https://github.com/jprevc/listing-watch/actions/workflows/main.yml/badge.svg)](https://github.com/jprevc/listing-watch/actions/workflows/main.yml)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

![The Query list, with two Queries watching the Demo Market](https://raw.githubusercontent.com/jprevc/listing-watch/master/docs/screenshots/queries-light.png)

You set up a **Query**: a site to watch, how often to check it, and where to send alerts. On every run, a
**Spider** crawls the site, the new **Items** are diffed against everything already seen, and only the new
ones are sent to your **Notification Profiles** (ntfy, Pushover, Email). Spiders and Notificators are
installed as Plugins, so adding a site means writing a small Python package, not changing the app.

## Try it in one command

The repo includes a self-contained demo: a fake classifieds site that posts a new listing every 2 minutes,
a [demo Spider Plugin](demo/plugin) that crawls it, and a local [ntfy](https://ntfy.sh) server to receive
the alerts. You need only Docker.

```bash
git clone https://github.com/jprevc/listing-watch.git
cd listing-watch
docker compose up --build
```

| Open                                        | To see                                                      |
|---------------------------------------------|-------------------------------------------------------------|
| http://localhost:8000 (sign in `demo`/`demo`) | Listing Watch, with two Queries already set up              |
| http://localhost:8080/listing-watch-demo    | The notifications arriving                                   |
| http://localhost:8001                       | The fake classifieds site being watched                      |

The first run finds the listings already posted. After that, each new listing reaches ntfy within a
minute of being posted. `docker compose down -v` resets everything.

<table>
  <tr>
    <td><img alt="Notifications arriving in ntfy" src="https://raw.githubusercontent.com/jprevc/listing-watch/master/docs/screenshots/ntfy.png"></td>
    <td><img alt="Found items" src="https://raw.githubusercontent.com/jprevc/listing-watch/master/docs/screenshots/items.png"></td>
  </tr>
  <tr>
    <td><img alt="Run history" src="https://raw.githubusercontent.com/jprevc/listing-watch/master/docs/screenshots/runs.png"></td>
    <td><img alt="The Query list in the dark theme" src="https://raw.githubusercontent.com/jprevc/listing-watch/master/docs/screenshots/queries-dark.png"></td>
  </tr>
</table>

## Features

- **Per-Query schedules**: a simple interval or a cron expression, or manual runs only. "Run now" and
  "Stop" work on any Query.
- **Reliable delivery**: an Item is never lost because a notification failed. It stays pending and goes
  out with the next run (see [ADR-0002](docs/adr/0002-track-delivery-per-item-and-profile.md)).
- **Failing alerts**: a Query whose crawl fails 3 runs in a row alerts its Notification Profiles once, and
  again when it recovers, so a broken Spider doesn't go unnoticed.
- **Plugins for sites and channels**: Spiders and Notificators are discovered through Python entry points.
  The settings each one needs are rendered as form fields in the web UI.
- **Multi-user**: everyone on a shared instance has their own Queries and Notification Profiles.
- **Responsive UI** with light and dark themes, built with Django, htmx, Alpine.js and Tailwind.

<p align="center">
  <img alt="The Query form, with the Spider's own Max price setting" src="https://raw.githubusercontent.com/jprevc/listing-watch/master/docs/screenshots/query-form.png" width="58%">
  &nbsp;
  <img alt="The Query list on a phone" src="https://raw.githubusercontent.com/jprevc/listing-watch/master/docs/screenshots/queries-mobile.png" width="26%">
</p>

## Architecture

```mermaid
flowchart LR
    subgraph Core["Core (this repo)"]
        UI[Web UI] --> DB[(SQLite)]
        DB --> Scheduler
        Scheduler --> Run[Run a Query]
        Run -->|diff against seen Items| DB
        Run --> Deliver[Send pending Deliveries]
    end
    subgraph Plugins
        Spiders
        Notificators
    end
    Run -->|entry points| Spiders
    Deliver -->|entry points| Notificators
```

The Core is the web UI, the scheduler and the Plugin interface. It ships no Spiders and no Notificators,
and never imports a concrete one. Everything is discovered at runtime through the `listing_watch.spiders`
and `listing_watch.notificators` entry-point groups. The [Notificators Plugin](plugins/notificators), a
separate package in this repo, provides ntfy, Pushover and Email. The Spiders for real sites live in a private Plugin
([ADR-0001](docs/adr/0001-split-core-spiders-notificators.md) explains why), which is why this repo comes
with a demo instead.

### Engineering notes

- **Plugin contract.** [`listing_watch.contract.check_plugin`](listing_watch/contract.py) lets a Plugin check
  itself against the Core's interface from its own tests. A Query or Notification Profile whose Plugin
  isn't installed is kept and shown as *Unavailable*, never deleted.
- **One Delivery per Item and Profile.** Overlapping runs of the same Query (a "Run now" during a scheduled
  run) claim pending Deliveries with a single conditional `UPDATE`, so nothing is sent twice. Claims left
  by a run that died expire after 15 minutes.
- **SQLite under concurrent writers.** The web workers and the scheduler process write the same database.
  WAL mode, `IMMEDIATE` transactions and a long busy timeout fixed a bug where "database is locked" once
  silently killed APScheduler's thread (see [`settings.py`](webui/webui/settings.py)).
- **Stopping a crawl safely.** A Spider can run a headless browser on a greenlet-driven event loop, where
  Django ORM calls aren't allowed. The "Stop" signal is polled on a separate thread and handed to the
  Spider as a plain flag.
- **Docs for decisions, not just code.** [ADRs](docs/adr), a domain glossary ([CONTEXT.md](CONTEXT.md)) and a
  [changelog](CHANGELOG.md).
- **CI/CD.** Tests, ruff, mypy and pylint run on every push, and the Docker image is built. There are no
  releases: a merge to `master` is deployed from git ([ADR-0003](docs/adr/0003-deploy-from-git-without-releases.md)).

## Writing a Spider Plugin

[`demo/plugin`](demo/plugin) is a complete, standard-library-only example. A Plugin is an ordinary Python
package that depends on `listing-watch`. The Core isn't on PyPI any more (the old 4.x releases there
are out of date), so depend on it from git:

```toml
[project]
dependencies = ["listing-watch"]

[tool.uv.sources]
listing-watch = { git = "https://github.com/jprevc/listing-watch", branch = "master" }
```

Then:

1. Subclass **`listing_watch.spiders.Spider`**, set its `name`, and implement `run()` so it returns
   Item dicts. Every Item needs a `title` and a `url`; `price` is optional, and extra keys are allowed.
   List the keys in `item_fields` so they can be used as placeholders in **`message_body_format`**.
2. Declare any settings the Spider needs from the user as `config_fields`; the Query form renders them.
3. Register the class in your `pyproject.toml`:

   ```toml
   [project.entry-points."listing_watch.spiders"]
   cars = "my_plugin.spiders:CarsSpider"
   ```

4. Check it against the Plugin interface from your tests with
   `listing_watch.contract.check_plugin("my-plugin")`.

The Core's Docker image (`docker build -t listing-watch-core .` in this repo) has no Spiders. To deploy,
build an image `FROM` it that installs your Spider
Plugin, plus anything its Spiders need (e.g. a browser). [`demo/Dockerfile`](demo/Dockerfile) does exactly
that.

## Notification configuration

Notificators also come from Plugins. This repo's [Notificators Plugin](plugins/notificators) provides
**Email** (Gmail SMTP), **Pushover** and **ntfy**; see its README for how to set each one up. The Docker
image and `uv sync --group web` both install it.

Each Notificator is set up once as a reusable **Notification Profile** under "Notification profiles", then
attached to any Query. Mark a profile as default for its type to have it pre-selected whenever you add a
Query. Profiles are private to the account that created them.

## Error reporting

Set `SENTRY_DSN` to send errors to a Sentry-compatible server such as a self-hosted GlitchTip. Without it
nothing is reported.

| Variable | Meaning |
| --- | --- |
| `SENTRY_DSN` | The server's DSN. Reporting is on only when this is non-empty. |
| `SENTRY_ENVIRONMENT` | Environment name. Default `production`. |
| `SENTRY_RELEASE` | Release name, e.g. the deployed commit. Default: the installed `listing_watch` version, which is never bumped. |

Only ERROR logs become events. One failed run logs a WARNING, since it is usually the outside site; a Query
becoming Failing is one ERROR, grouped by Spider and error class, with no Query name, URL or search terms.

## Running without Docker

```bash
uv sync --group web --group dev    # the Core and the Notificators Plugin
uv pip install <your Spider Plugin>  # Spiders come from a Plugin, e.g. ./demo/plugin
cd webui
python manage.py migrate
python manage.py createsuperuser

python manage.py runserver        # web UI, in one terminal
python manage.py runscheduler     # cron-driven scheduler, in another terminal
```

Visit `http://localhost:8000/`.

## Development

```bash
uv sync --group web --group dev
uv run pytest       # the Core's tests and the Notificators'
```

The demo Plugin has its own tests:

```bash
uv pip install -e ./demo/plugin
uv run --no-sync pytest demo/plugin/tests --no-cov
```
