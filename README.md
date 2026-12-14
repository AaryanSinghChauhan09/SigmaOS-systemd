# SigmaOS-systemd

Per-store service manager for `enable`, `disable`, `start`, `stop`, `status`,
and `cat`. Enablement creates relative wants-links to unit files. `start`
launches `Type=simple` `ExecStart` commands without a shell, records process
identity in the store, and appends output to `logs/<unit>.log`. `stop` signals
the tracked process group and escalates to `SIGKILL` after five seconds.
`Wants=` and `Requires=` dependencies start before the requested unit.

```sh
sigma-unit --store /run/sigma-services start network-manager.service
sigma-unit --store /run/sigma-services status network-manager.service
sigma-unit --store /run/sigma-services stop network-manager.service
```

This is a user-session service runner, not PID 1: it does not provide cgroups,
readiness notification, restart policies, or privilege separation. Run it with
a dedicated store for services that should share a lifecycle.

- **Category:** System Services
- **Engine:** unit_manager
- **Language:** Python

## Run

```sh
python3 bin/sigma-systemd --store /run/sigma-services status network-manager.service
```

Part of the SigmaOS multi-repository component ecosystem.
