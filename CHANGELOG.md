# Change Log

There are no releases: `master` is what runs, and changes are listed under the date they were merged
(see [ADR-0003](docs/adr/0003-deploy-from-git-without-releases.md)). Add new entries under a heading with
today's date. The versioned sections below are from when the Core was published to PyPI.

## 2026-12-11
### Changed
- No more releases. CI no longer publishes to PyPI or Docker Hub; it builds the Docker image instead.
  The existing PyPI and Docker Hub releases stay up but are out of date.
- The Notificators Plugin (Email, Pushover, ntfy) moved into this repo, from
  `jprevc/listing-watch-notificators`, as `plugins/notificators`. It is still a separate package,
  installed by `uv sync --group web` and the Docker image, which no longer installs it from PyPI.

### Notificators
- **Breaking:** needs Core 5.0.0 (below). The Pushover Notificator no longer implements
  `send_items`; `send_text` splits messages longer than 1024 characters itself, repeating the
  `Query: ...` header in each part.

## 5.0.0 (never released)
### Breaking (Plugin interface)
- `Notificator.send_items` and `Notificator._format_item` are removed. The Core renders each Query's
  message and calls `send_text(subject, message)`, so a Notificator only implements `send_text`.
  Notificators no longer receive Items. `{query}` still works in message formats.

### Added
- A Query whose crawl fails on 3 runs in a row is Failing: its Notification Profiles get one alert
  with the latest error, and one "working again" message once a run's crawl succeeds.
- A self-contained demo (`docker compose up --build`): a fake classifieds site, a demo Spider Plugin
  that crawls it, and a local ntfy server for the notifications.
- Errors are reported to a Sentry-compatible server (e.g. GlitchTip) when `SENTRY_DSN` is set. A Query
  becoming Failing is one event grouped by Spider and error class, without the Query's name or URL.

### Changed
- A single failed run is logged as a warning instead of an error.
- Each Item's Delivery is now tracked per Notification Profile: if a Notification Profile fails to send (or is Unavailable),
  its Items are sent with the Query's next run instead of being lost, for up to 7 days after they
  were found. A failed send no longer fails the run; the run history shows the pending count and
  the delivery errors instead.

### Fixed
- A "Run now" that overlaps a scheduled run of the same Query no longer sends the same Items to a
  Notification Profile twice.
- The Docker image's data volume is declared at `/app/data`. The relative path it used before is
  rejected by recent Docker versions when recreating a container.

### Removed
- `listing_watch.scrape`. Sending Items is done by the web UI.

## [4.1.0]
### Removed
- The built-in Spiders. Spiders now come only from Plugins, like Notificators, and the Core no longer
  depends on `requests`, `beautifulsoup4` or `playwright`. Queries whose Spider isn't installed are
  kept and shown as Unavailable.
- The browser and Xvfb setup from the Docker image. An image that needs a browser for its Spiders
  is built `FROM` the Core image.

## [4.0.0]
### Removed
- The Email, Pushover and ntfy Notificators. They now live in the
  [`listing-watch-notificators`](https://github.com/jprevc/listing-watch-notificators) Plugin, which
  registers them under the same names, so existing Notification Profiles keep working once it's
  installed. The Docker image installs it.

### Changed
- Published on PyPI as `listing-watch` (previously `news-crawlers`).

## [2.0.0] - 2021-08-14
### Added
- Support for Pushover notifications (https://pushover.net/)
- New option to send each new found item as a separate notification

### Changed
- Crawler configuration structure in .yaml files
    - Notification settings are now under separate field
    - message_body_format is now set for each notificator separately

## Notificators [1.0.0]
### Added
- Email, Pushover and ntfy Notificators, extracted from the Listing Watch Core (released as
  `listing-watch` 4.0.0) with their history. They keep their names and Config Field keys, so existing
  Notification Profiles keep working.
