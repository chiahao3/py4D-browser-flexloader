# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Releases before 0.1.0 are listed on the
[GitHub releases page](https://github.com/chiahao3/py4D-browser-flexloader/releases).

## [0.1.0] - 2026-12-01
### Added
- Tests for the plugin glue against the 1.6 API (dialog parenting, `set_datacube`, status bar, error reporting)
- CI: install the Qt runtime libraries the offscreen widget tests need; bump `actions/checkout` and `actions/setup-python` to v7 (Node 24)
### Changed
- Migrate to the py4D-browser v1.6 versioned plugin API: declare `api_version = (1, 6)` and reach the browser only through the `PluginAPI1` broker (`set_datacube`, dialog parenting, status bar); no full access is needed
- Bump the minimum `py4d-browser` requirement to 1.6.0
- After a load, show `Loaded <file>:<dataset path>` on the status bar. py4D-browser 1.6's plugin API cannot set the window title, so the title is no longer updated (as with py4D-browser's own **Open Raw...**)
- README: add a plugin/py4D-browser compatibility table with upgrade and pinning commands, and a Development section
### Removed
- Remove the fallback that updated the views, scale bars and window title directly on the `DataViewer`; 1.6's `set_datacube` resets both views and emits `signal_datacube_changed` itself
