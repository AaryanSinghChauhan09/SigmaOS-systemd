# Changelog

## Unreleased

- Create real relative wants-links when enabling units and refuse to overwrite or remove unrelated filesystem entries.
- Validate `WantedBy` targets before using them to construct store paths.
- Launch `Type=simple` services, persist their process identities, capture logs, and add a stop command with process-group termination.
- Start `Wants=` and `Requires=` dependencies before the requested service.
