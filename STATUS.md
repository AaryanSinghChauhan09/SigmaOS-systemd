# SigmaOS-systemd — Status, Connections & AI Agent Development Rules

> **Last Inspected:** 2026-12-08 | **Component ID:** `sigmaos-systemd` | **License:** `GPL-3.0-or-later`

## 1. Current Working Status

- **Description:** Per-store service manager for unit enablement and simple process lifecycle management
- **Working State:** **Implemented & Tested**
- **Component Metadata:** Name `SigmaOS-systemd` · Version `0.1.0` · Kind `unit_manager` · Category `System Services`
- **Declared Maturity:** `Unspecified` | **Active Registry (`COMPONENTS-ACTIVE.toml`):** Yes
- **Test Evidence:** Python syntax parsed; process lifecycle and unit tests still require runtime validation
- **Next Milestone:** Validate start, stop, dependency failure, and process recovery behavior in the component CI environment
- **Primary Language & Build:** `Rust` (`Cargo.toml`, `Makefile`)
- **Codebase Footprint:** 7 source file(s), 1121 non-empty LOC, 2 dedicated test file(s), Unit/Inline Tests: Yes
- **Rust Safety Guard:** Yes (`#![forbid(unsafe_code)]` present)
- **CI Workflows:** `ci.yml`
- **Git State:** Branch `main` · Remote `https://github.com/AaryanSinghChauhan09/SigmaOS-systemd.git` · Last Commit: `a576161 (2026-12-07) chore: mark consolidated into SigmaOS-service-files (scaffold stub removal)` · Dirty Paths: 2

## 2. Connection Status (SigmaOS Fleet Interconnectivity)

- **Provides:** unit-manager, unit-file-enablement, simple-service-lifecycle
- **Consolidation / Suite Status:** Standalone (not part of a consolidated suite in `CONSOLIDATION.toml`)
- **Fleet Control Plane (`SigmaOS`):** `tools-sigmaos.sh` Present · `AGENTS.md` Present · `COMPONENTS.toml` Registered
- **GitHub Wiki Staging (`wiki/`):** Present (WARNING: contains unreplaced `$comp` placeholder)
- **Reverse Dependents (0):** None
- **Declared Dependencies (1, 0 unresolved):**
- `SigmaOS-system` -> Resolved to sibling `SigmaOS-system` (Maturity: `Implemented`, LOC: 535)

## 3. AI Agent Rules for Future Development

### 3.1 Core SigmaOS Engineering Rules (Mandatory)

- **No Demo & No Stub:** Every scaffold or placeholder must be upgraded to real, tested, production-ready code. Never leave `todo!()`, `unimplemented!()`, or dummy outputs.
- **SigmaOS Identity Only:** Shipped code, comments, UI strings, and docs must carry SigmaOS identity only — never reference upstream/external project names in shipped code or UI.
- **Verification Gate:** Before marking any change done:
  - Enforce `#![forbid(unsafe_code)]` in crate root (`src/lib.rs` / `src/main.rs`).
  - Run `cargo fmt --all -- --check`, `cargo clippy --all-targets --all-features -- -D warnings`, `cargo build`, and `cargo test`.
- **Testing Standard (AAA + FIRST):** Write Fast, Isolated, Repeatable, Self-Validating, Timely tests using Arrange-Act-Assert, including deterministic failure-path tests.
- **Security & Git Hygiene:** Single `main` branch (feature branches only for tested work, merged after tests pass). Never commit secrets/keys/tokens; use env vars or SigmaOS secret manager. Maintain `GPL-3.0-or-later` licensing and SOLID/DRY/KISS/YAGNI principles.
- **Registry Sync:** Keep `COMPONENT.toml` truthful and run `make verify` in `SigmaOS` when changing `[contract]` `provides` or `depends_on`.

### 3.2 Domain-Specific Rules (Init System, Service Supervision & Daemons)

Architectural and reliability patterns inspired by mature open-source components in this domain:

- **Comparable Open-Source Inspirations:** systemd (unit dependency graph, socket activation, sd_notify); s6 & runit (minimal, race-free process supervision); OpenRC (declarative service dependencies & runlevels).

- Model service startup as a DAG with cycle detection, explicit readiness signaling, and bounded restart backoff.
- Separate mechanism (process spawning, cgroups, signal handling) from policy (unit definitions, runlevel profiles).
- Handle `SIGTERM`/`SIGHUP` cleanly with deterministic shutdown timeouts and no zombie child processes.
- Test dependency ordering, crash-restart throttling, and timeout escalation in isolated unit tests.

## 4. Future Development Plan (Open-Source Inspired Roadmap)

### 4.1 Immediate Actions (Stabilize & Verify)

- [ ] Replace `$comp` template placeholders in `wiki/` and sync to the SigmaOS GitHub Wiki.

### 4.2 Architecture & Feature Roadmap (Init System, Service Supervision & Daemons)

1. Implement DAG-based service dependency resolution, socket activation, and readiness notification (`sd_notify`/s6 pattern).
2. Enforce per-service cgroups v2 resource limits, capability bounding sets, and structured journal logging.
3. Add deterministic chaos/restart-backoff integration tests for crash loops and graceful shutdown timeouts.

## Debian-Edition Readiness

SigmaOS ships two base tracks (Arch pacman / Debian trixie apt). Debian-track obligations for this component:

- [ ] `.deb` packaging: lintian-clean build (component `build-deb.sh` or the
      `SigmaOS-pkgs-deb` `trixie-sigmaos` overlay) with a
      `dpkg-parsechangelog`-valid `debian/changelog`.
- [ ] Debian-track semantics: match the reference tool's Debian behavior
      (config paths, exit codes, systemd units). If consumed by the live
      image, add it via `SigmaOS-ISO/iso/debian-live` package lists or `includes.chroot`
      and verify through the `debian-installer-e2e` / `debian-live-build`
      gates rather than the Arch ISO path.

<!-- sigmaos-whats-next:begin -->

## What's next

- **Declared maturity:** `Beta`
- **Next milestone:** Validate start, stop, dependency failure, and process recovery behavior in the component CI environment
- **Test evidence:** cargo test: 30 lib + 1 integration tests incl. dependency-ordered startup resolution (topo sort, missing deps, cycles); CI green (run 51571477983); clippy/fmt clean
- Declared next milestone: Validate start, stop, dependency failure, and process recovery behavior in the component CI environment
- Harden edge cases, extend differential tests against the reference behavior, and wire the component into the ISO image / dependent suites.
- Agent entry points: `AGENTS.md` (rules), `STATUS.md` (current state + fleet connections), `COMPONENT.toml` (contract), `wiki/` (full docs).

<!-- sigmaos-whats-next:end -->
