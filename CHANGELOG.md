# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [semantic versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - 2026-12-14

### Added

- Replay nine build updates offline with `python3 tools/quiet_replay.py`. Compare mandatory rules, ambiguous updates and snippet selection with a labeled synthetic benchmark.
- Select per-user skill directories for Codex, Cursor, Claude Code and OpenClaw. A host-specific uninstall keeps the shared CLI.

### Changed

- Update the pinned upstream `kerpopule/hermes-jev-skills` CLI from `0.22.1` (`a6f6344`) to `0.25.3` (`6e606eb`), pass `box` answers through the launcher validator and mock fixture, and document why `jev-blender` and `jev-video-qa` are not ported.

### Fixed

- Bind all ten installed workflows and the verifier to the chosen `--bin-dir`, including paths with spaces and quotes.
- Pin the GitHub Actions CI runner to `ubuntu-24.04` so Python 3.9 remains available after `ubuntu-latest` moved to 26.04.
- Preserve adopted/modified upstream checkouts during uninstall, reject dirty updates and unsafe linked skill paths, and make custom installer/manifest paths reliable.
- Isolate offline verification from stored credentials, external APIs and production state; tighten the loopback mock's request/response contract and error handling.
- Embed a pinned-CLI response validator in the launcher: cap confidence using the probability distribution, reject incomplete Score spreads and turn oversized numeric replies into normal error/fallback results.
- Use private temporary files and stop on command errors in skill examples. Preserve source evidence, original approval/notification policies and transcript constraints when using classifications or lossy digests.
- Correct provider-preference, outbound metadata, redaction, state-path and billing-limit claims for the pinned CLI. Document offline verification limits without promising live accuracy or performance.

## [0.1.0] - 2026-10-06

### Added

- Ten Grok Bot skills adapted from kerpopule/hermes-jev-skills 0.22.1: `jev-setup-grok`, `jev-search-loop`, `jev-social-research`, `jev-passage-filter`, `jev-mailbox-sort`, `jev-support-triage`, `jev-routine-wake`, `jev-typed-decision`, `jev-choose-turns` and `jev-watch-run`. Each has runnable examples, verified output with and without a key, fail-open behaviour and a "what leaves the machine" section.
- `install.sh`, an idempotent installer:
  - pins the upstream CLI to commit `a6f6344` (0.22.1), with `--ref` to choose another;
  - writes a `~/.local/bin/jev` launcher that keeps local state in `~/.local/state/jev`;
  - copies skills into Grok Bot's skill folder only if it exists, or into `--skills-dir`;
  - tracks the files it installs with a manifest, so edited skills are kept unless `--force` is given;
  - supports `--check` and `--uninstall`;
  - never handles API keys.
- `tools/verify_skills.py`, which runs every skill example in no-key mode or against `tools/mock_jev.py`, a local deterministic fake of the Jev endpoint.
- Tests that run with plain `python3 -m unittest` and need no key, plus GitHub Actions CI on Python 3.9 and 3.12.
- README, NOTICE (upstream credit and the per-skill mapping), SECURITY, CONTRIBUTING, Code of Conduct and the release checklist.

[Unreleased]: https://github.com/fal3/grokbot-jev-skills/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/fal3/grokbot-jev-skills/releases/tag/v0.2.0
[0.1.0]: https://github.com/fal3/grokbot-jev-skills/releases/tag/v0.1.0
