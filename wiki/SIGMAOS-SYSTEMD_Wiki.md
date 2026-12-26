# SigmaOS-SigmaOS-systemd Component Wiki

Per-store service manager for unit enablement and simple process lifecycle management

## Overview

SigmaOS-SigmaOS-systemd is a SigmaOS component. It follows the fleet-wide engineering principles: single responsibility, fail-fast errors, secure defaults, AAA-tested code, and SigmaOS identity only.

## Component Contract

See COMPONENT.toml for the machine-readable contract (provides, depends_on, maturity). See AGENTS.md for agent/contributor rules.

## Development & verification

Run the build/test/lint gates before committing:

```sh
cargo build
cargo test
cargo clippy -- -D warnings
cargo fmt --check
```

## Roadmap

**Next milestone:** Maintained

## Debian / Mint track

- Signed .deb publish into trixie-sigmaos via SigmaOS-pkgs-deb
- Installed-system verification on clean trixie: apt install sigmaos-systemd

## Maintenance & R&D (Debian-like stability)

- Track Debian stable releases and backport safe semantics.
- Maintain a compatibility matrix: every option vs. Debian reference behavior.
- Regression watch: run differential tests on every Debian point release in CI.

## See Also

- [Home](Home.md)
- [SigmaOS connector](https://github.com/AaryanSinghChauhan09/SigmaOS) — fleet registry and hub
