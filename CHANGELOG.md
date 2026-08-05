# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `__version__` attribute on the package (`from nerdicons import __version__`).
- `IconRegistry.__iter__` — iterate over all icons with `for icon in icons`.
- `IconRegistry.__contains__` — membership test with `"fa-github" in icons`.
- `IconRegistry.__getitem__` — subscript access with `icons["fa-github"]`.
- `IconRegistry.namespaces()` — list available namespace keys.
- `Icon.__repr__` for debugger / REPL friendliness.
- CLI `get` command for exact icon lookup.
- CLI `--version` flag.
- CLI `--json` flag on `search` for machine-readable output.
- CLI `--format` option on `search` for custom output templates.
- CLI respects `NO_COLOR` environment variable.
- Generator `--check` flag to verify generated files are up-to-date.
- Generator `--dry-run` flag to preview without writing.
- Comprehensive test suite covering CLI, generator, and edge cases.
- `.editorconfig` for consistent editor settings.
- GitHub issue and PR templates.
- Dependabot configuration.
- CI matrix across Python 3.11–3.13.

### Changed

- Search ranking now prefers shorter, more specific names on equal score.
- `CONTRIBUTING.md` expanded with code style guide and PR checklist.
- CI workflow adds pip caching, format checking, and concurrency groups.
- Release workflow uses trusted publishing with attestations.

## [0.1.0] — 2026-08-02

### Added

- Initial release with 10,995 icons from Nerd Fonts 3.5.0.
- Typed attribute access (`icons.fa.github`).
- Exact lookup by name, glyph, or codepoint (`icons.get()`).
- Fuzzy search (`icons.search()`).
- Interactive terminal browser (`nerdicons browse`).
- CLI commands: `search`, `browse`, `copy`, `stats`, `doctor`.
- Deterministic code generator from upstream `glyphnames.json`.
- Full type coverage with mypy strict + pyright strict.

[Unreleased]: https://github.com/programmersd21/nerdicons/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/programmersd21/nerdicons/releases/tag/v0.1.0
