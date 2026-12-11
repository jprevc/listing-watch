# Change Log

## [Unreleased]
### Changed
- **Breaking:** needs Listing Watch Core 5. The Pushover Notificator no longer implements `send_items`;
  `send_text` splits messages longer than 1024 characters itself, repeating the `Query: ...` header in
  each part.

## [1.0.0]
### Added
- Email, Pushover and ntfy Notificators, extracted from the Listing Watch Core (released as
  `listing-watch` 4.0.0) with their history. They keep their names and Config Field keys, so existing
  Notification Profiles keep working.
