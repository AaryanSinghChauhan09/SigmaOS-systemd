---
name: sigmaos-systemd-maintenance
description: Maintenance rules, current status, competitor gap analysis, and verification gates for SigmaOS-systemd.
---

# SigmaOS-systemd — Component Maintenance Skill

Use this skill whenever modifying `SigmaOS-systemd` code, tests, manifests, or documentation.

## 1. Component Identity

| Field | Value |
|-------|-------|
| **Name** | `SigmaOS-systemd` |
| **Kebab** | `systemd` |
| **Description** | systemd unit manager: units, targets, dependencies |
| **Version** | 0.1.0 |
| **Kind** | component |
| **Category** | System Services |
| **Language** | rust |
| **License** | GPL-3.0-or-later |
| **Tier** | Tier 2 |
| **Provides** | "unit-manager", "unit-file-enablement", "simple-service-lifecycle" |
| **Depends on** | None declared |

## 2. Current Status

- **Working State:** Implemented — see STATUS.md
- **Maturity:** Alpha
- **Test Evidence:** 26 cargo #[test] cases; see STATUS.md for verification evidence
- **Next Milestone:** See STATUS.md §1 and wiki REMAINING_WORK.md backlog
- **CI Workflows:** ci.yml
- **Git State:** `main` @ 9934642; uncommitted changes present

## 3. Rules & Guidelines

### 3.1 Non-Negotiable Directives (all SigmaOS repos)

- **SigmaOS Identity Only:** No upstream distro names, trademarks, or project references in shipped code, CLI output, comments, or UI strings. Internal skills and gap matrices may name competitors for benchmarking only.
- **No Demo, No Stub:** Every scaffold, `todo!()`, `unimplemented!()`, or dummy output must be real, tested, production-ready code before the work is considered done.
- **No Unsafe Code:** Rust crates enforce `#![forbid(unsafe_code)]` at the crate root. Exceptions only for kernel/driver/FFI crates with explicit, justified, reviewed `unsafe` blocks.
- **GPL-3.0-or-later:** All SigmaOS components carry `GPL-3.0-or-later`. Never introduce an incompatible license or strip license headers.
- **Zero Hardcoded Secrets:** No API keys, tokens, passwords, or private keys in source, configuration files, or logs. Use environment variables or `SigmaOS-secret-manager`.

### 3.2 Component-Specific Rules

### System Services Rules
- **Init Agnostic:** Support swappable init backends (systemd, OpenRC, runit, s6) via COMPONENT.toml contracts.
- **Service Isolation:** Each service runs in its own process group with least-privilege defaults.
- **Dependency Ordering:** Declare service start/stop ordering explicitly; no implicit coupling.
- **Health Checks:** Every service exposes a status/health endpoint for the supervisor.

### 3.3 Build & Test Commands

```sh
cargo fmt --all -- --check
cargo clippy --all-targets --all-features -- -D warnings
cargo build
cargo test
```

## 4. Competitor Gap Analysis

Compare this component against open-source operating system equivalents. Never surface competitor names in shipped code or UI — use them only in internal skills, gap matrices, and wiki benchmarks.

| Competitor OS | Equivalent Feature | SigmaOS Status | Gap | Action |
|---------------|-------------------|----------------|-----|--------|
| systemd | Unit management, dependency ordering | SigmaOS-systemd exists | Full systemd unit parity | Verify dependency ordering & enablement links |
| OpenRC / runit / s6 | Swappable init contracts | Planned | No init abstraction layer | Add swappable init contracts in COMPONENT.toml |

## 5. Verification Gate (before any commit)

```sh
cargo fmt --all -- --check
cargo clippy --all-targets --all-features -- -D warnings
cargo build
cargo test
```

For `[contract]` (`provides` / `depends_on`) changes, also run:
```sh
make verify   # in sigmaos-work/SigmaOS/
```

## 6. Fleet Sync Requirements

- Keep `COMPONENT.toml` truthful: `description` must not be a placeholder, `provides` and `depends_on` must be accurate.
- Keep `AGENTS.md` current — must reference this skill and build/test commands.
- Keep `tools-sigmaos.sh` functional (`info`, `test`, `build`, `check`, `status` commands).
- Keep `wiki/` free of `$comp` placeholders; sync to GitHub Wiki (`SigmaOS.wiki.git`).
- Keep `STATUS.md` dated and accurate.
- Run `make verify` in `sigmaos-work/SigmaOS/` when `[contract]` fields change.

## 7. How to Apply This Skill

AI agents must load this skill before modifying `SigmaOS-systemd`:

```
Load: ~/.agents/skills/sigmaos-universal-component-maintenance/SKILL.md
Load: ~/.agents/skills/sigmaos-engineering-principles-extended/SKILL.md
Load: .agents/skills/sigmaos-systemd-maintenance/SKILL.md
Load: skills/sigmaos-systemd-maintenance/SKILL.md   (alternate path)
```

For domain-specific rules (Debian packaging, kernel development, desktop GUI, network protocols, security/auth, storage/filesystem), also load the matching domain skill from `~/.agents/skills/`.
