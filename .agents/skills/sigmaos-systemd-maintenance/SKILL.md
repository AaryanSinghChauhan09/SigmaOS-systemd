---
name: sigmaos-systemd-maintenance
description: Maintain SigmaOS-systemd (system): Per-store service manager for unit enablement and simple process lifecycle management
---

# SigmaOS-systemd Maintenance & Parity Skill

Use this skill whenever modifying `SigmaOS-systemd` code, manifests, tests, or documentation.

## 1. Current Component Status (Observed)

- **Component:** `SigmaOS-systemd` · **Version:** `0.1.0` · **Category:** `system` · **Maturity:** `Beta`
- **Primary Language:** `Rust` · **Source Files:** 2 (905 non-empty LOC) · **Dedicated Test Files:** 2
- **Rust Safety Guard (`#![forbid(unsafe_code)]`):** Yes
- **Provides:** `unit-manager`, `unit-file-enablement`, `simple-service-lifecycle`
- **Depends On:** None declared
- **Test Evidence:** cargo test: 30 lib + 1 integration tests incl. dependency-ordered startup resolution (topo sort, missing deps, cycles); CI green (run 51571477983); clippy/fmt clean
- **Next Milestone:** Validate start, stop, dependency failure, and process recovery behavior in the component CI environment

## 2. Source of Truth

- `COMPONENT.toml`: component contract (`provides`, `depends_on`), version, and maturity.
- `STATUS.md` & `wiki/`: current working status, connections, and dated roadmap.
- `tools-sigmaos.sh`: fleet interconnect hook.
- Key source files: `src/__init__.py`, `src/core.py`, `src/lib.rs`, `src/sigmasystemd.rs`

## 3. Domain Rules & Open-Source OS Parity (Init System & Service Supervision)

- **Competitor Parity Benchmarks (Internal Reference Only):** Devuan init-freedom, systemd unit/socket activation, OpenRC dependency graphs, runit/s6 lightweight supervision, FreeBSD rc.d.
- **SigmaOS Core Mandates:**
  - **No Demo & No Stub:** ship real, tested code; never leave `todo!()` or dummy outputs.
  - **SigmaOS Identity Only:** never leak upstream/external project names into shipped code, comments, or UI. Maintain `GPL-3.0-or-later`.
  - **SOLID, GRASP & Systems Discipline:** Single Responsibility, Interface Segregation, Separation of Mechanism & Policy, Fail-Fast, Secure Defaults, DRY/KISS/YAGNI.
  - **Git & Security Hygiene:** single `main` branch (feature branches only for isolated tests, merged after passing), zero hardcoded secrets, no stale tags/releases.
- **Domain-Specific Rules:**
  - Separate mechanism (process supervision, socket activation) from policy (service enablement, targets) without hardcoding PID-1 assumptions.
  - Avoid deadlocks and priority inversion in dependency startup; fail fast on cyclic or missing service units.
  - Enforce least-privilege service execution, clean signal/exit-code handling, and structured logging.
  - Maintain swappable init unit parity across systemd, OpenRC, runit, and s6.

## 4. Known Gaps & Competitor Parity Checklist

- [ ] Ensure unit/service lifecycle transitions are covered by isolated AAA tests.
- [ ] Verify dependency ordering and cyclic-graph rejection tests pass.
- [ ] Document swappable init integration in `STATUS.md` and `wiki/`.

## 5. Mandatory Verification Gate

Run these checks before committing or marking any change done (never report a check as passing unless run on the final tree):

```sh
cargo fmt --all -- --check
cargo clippy --all-targets --all-features -- -D warnings
cargo build
cargo test
```

When `[contract]` (`provides` or `depends_on`) changes, also run `make verify` in `SigmaOS`.
