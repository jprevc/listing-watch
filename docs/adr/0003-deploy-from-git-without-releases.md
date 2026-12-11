# Deploy from git, without releases, and keep the Notificators in the Core's repo

Listing Watch is deployed from git: the server builds the Core, the Notificators and the Spiders from each repo's `master` and names a deploy by their commits. Yet the three repos were wired to each other through PyPI version ranges, tags and Docker Hub images, which the deploy never used. Each one could fall behind `master`, and every breaking change to the Plugin interface needed a chain of releases in a fixed order: tag the Core, publish it, bump and relock the Plugins, tag and publish them, rebuild the Core image. Core 5 got stuck in that chain. The Notificators pinned Core 4 and tested against it from PyPI, the Core image installed a Notificators 2.x that PyPI didn't have, so the deploy failed, and the issue that would fix it waited on a release that waited on it.

So there are no releases. Nothing goes to PyPI or Docker Hub, versions are never bumped, and `master` is what runs. The Notificators Plugin moved into this repo as `plugins/notificators`, a uv workspace member: a Core change and the Notificator change it needs are one PR, tested together. It stays a separate package that uses only the Plugin interface and registers through entry points, so the Plugin boundary of [ADR-0001](0001-split-core-spiders-notificators.md) holds. The Spiders stay in their private repo and depend on the Core's `master` through a git source, without a version range.

## Considered Options

- **Keep releasing, with tighter automation.** Every step of the chain can be automated, but it is still a chain that exists only for outside users, and the deploy can't run ahead of it. Rejected.
- **Stop releasing, but keep the Notificators in their own repo**, depending on the Core's `master` through a git source like the Spiders. This removes the releases, but a breaking Core change still lands as two PRs in two repos, merged in the right order. Rejected.

## Consequences

- The existing releases (`listing-watch` 4.0.0 and 4.1.0 and `listing-watch-notificators` 1.0.0 on PyPI, `josprevc/listing-watch:v4.1.0` on Docker Hub) stay up but are out of date. Outside users run from git.
- CI builds the Core's Docker image, since the deploy builds it from `master`.
- The changelog is dated, not versioned.
- The Spiders find out about a breaking Core change in their own CI, which tests against the Core's current `master`.
