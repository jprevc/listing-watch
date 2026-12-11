# Listing Watch Notificators

A [Listing Watch](../../README.md) Plugin that provides three Notificators: **Email** (Gmail SMTP),
**Pushover** and **ntfy**. They appear in the Notification Profile form.

It is a separate package (`listing-watch-notificators`) because the Core ships no Notificators of its own:
it uses only the public Plugin interface, so it doubles as a worked example of a Notificator Plugin. It
lives in the Core's repo, as a uv workspace member, so a Core change and the Notificator change it needs
are one PR, tested together. `uv sync --group web` and the Docker image install it. Until 2026-12 it was
its own repo, `jprevc/listing-watch-notificators`, now archived; its history was merged in here.

It registers its Notificators under the `listing_watch.notificators` entry-point group, as `email`,
`pushover` and `ntfy`. Notification Profiles store these names, so they must never change.

## Email

1. Create an [App Password](https://myaccount.google.com/apppasswords) for your Gmail account.
2. Enter the username and password into an email notification profile.

## Pushover

1. Sign up at [Pushover](https://pushover.net/signup) and note your **user token**.
2. Register your app at [Pushover Apps](https://pushover.net/apps/build) and get an **API token**.
3. Enter the user token(s) and API token into a Pushover notification profile.
4. Install the [Pushover app](https://pushover.net/) on your device(s) to receive notifications.

Trial expires after 30 days; a one-time purchase is required to continue. See [Pushover pricing](https://pushover.net/pricing).

- [Android](https://play.google.com/store/apps/details?id=net.superblock.pushover)
- [App Store](https://apps.apple.com/us/app/pushover-notifications/id506088175)

## ntfy

1. Pick a topic name (a unique, unguessable string) on the public [ntfy.sh](https://ntfy.sh/) service, or run your own [self-hosted ntfy server](https://docs.ntfy.sh/install/).
2. Subscribe to that topic in the [ntfy app](https://ntfy.sh/#subscribe) (Android/iOS/web) or CLI to receive notifications.
3. Configure the notification profile with `topic` (required), and optionally `server` (defaults to `https://ntfy.sh`), `priority`, `tags`, and authentication (`token`, or `username`+`password` for a protected topic/self-hosted server).

## Development

From the repo root, the Core's checks cover this package too:

```bash
uv sync --group web --group dev
uv run pytest plugins/notificators/tests --no-cov
```

The tests include the Core's Plugin contract check (`listing_watch.contract.check_plugin`).
