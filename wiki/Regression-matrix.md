# SigmaOS-SigmaOS-systemd — Regression Matrix

Regression watch results for Debian point-release compatibility testing.

## Purpose

Track SigmaOS-SigmaOS-systemd output compatibility with Debian reference implementation across Debian point releases. Results are recorded here after each CI run.

## Test Matrix

| Debian Point Release | Flags Tested | Byte-Identical | Status | CI Run |
|---|---|---|---|---|
| trixie 13.1 | default options | pending | — | — |
| trixie 13.2 | common options | pending | — | — |
| trixie 13.3 | edge cases | pending | — | — |

## Validation Categories

| Category | Description | Example Flag |
|---|---|---|
| basic | Default behavior | (no flags) |
| common | Commonly used options | -h, --help |

## How to Record Results

After each CI run against a Debian point release:

1. Run cargo test to verify differential behavior
2. Run SigmaOS-SigmaOS-systemd against Debian reference implementation and compare output byte-by-byte
3. Add a row to the Test Matrix above
4. Commit and push to main

## See Also

- [Home](Home.md) — component overview
- [AGENTS.md](../AGENTS.md) — engineering rules
- [STATUS.md](../STATUS.md) — current state dashboard
