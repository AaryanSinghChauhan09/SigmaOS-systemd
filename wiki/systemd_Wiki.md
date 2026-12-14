# SigmaOS-systemd Component Wiki

## Overview
SigmaOS-systemd manages services in an explicitly selected store. It can create enablement links, launch simple services, stop their process groups, and report whether a tracked process is still running. It is not PID 1 and does not provide cgroups, readiness, restart policies, or privilege separation.

## Principles
- **Single Responsibility**: Each component has a single well-defined purpose
- **SigmaOS-systemd Abstraction**: Clear abstraction over the component's APIs and functionality
- **Fail-Fast on SigmaOS-systemd Initialization Errors**: Fail-fast principle for initialization errors
- **Deterministic SigmaOS-systemd Setup**: Deterministic initialization and configuration
- **Clear Abstraction Over SigmaOS-systemd APIs**: Well-defined, clear APIs
- **Composition over Inheritance for SigmaOS-systemd extensions**: Use composition patterns for extensions

## Architecture
SigmaOS-systemd follows a SigmaOS-systemd pattern:
- **SigmaOS-systemd Core**: Provides SigmaOS-systemd support, SigmaOS-systemd management, and SigmaOS-systemd tracking
- **Management**: Supports SigmaOS-systemd management, SigmaOS-systemd configuration, and SigmaOS-systemd lifecycle
- **Tracking**: Supports SigmaOS-systemd status, SigmaOS-systemd tracking, and SigmaOS-systemd lifecycle
- **Error Handling**: Fail-fast on invalid SigmaOS-systemd configurations or unsupported SigmaOS-systemd types

## API
The component provides the following public APIs:
- Manage a SigmaOS-systemd by given configuration
- Register a SigmaOS-systemd by given name
- Get SigmaOS-systemd status and SigmaOS-systemd availability
- Track SigmaOS-systemd management and SigmaOS-systemd tracking
- Error types for SigmaOS-systemd failure scenarios or unsupported SigmaOS-systemd types

## Test Structure (Arrange-Act-ASSERT)
All tests follow the AAA pattern:
1. **Arrange**: Set up test environment with specific SigmaOS-systemd configuration
2. **Act**: Execute the code under test (SigmaOS-systemd init, SigmaOS-systemd management)
3. **Assert**: Verify the expected SigmaOS-systemd results

## Development
- Follows best practices with clear abstraction boundaries
- SigmaOS-systemd initialization is best-effort; gracefully degrades on unsupported configurations
- Comprehensive error types for all SigmaOS-systemd failure scenarios
- Unit tests provided for SigmaOS-systemd management and configuration
- Integration tests for full SigmaOS-systemd system with actual SigmaOS-systemd integration

## Supported service lifecycle
- `Type=simple` `ExecStart` is parsed into argv and launched without a shell.
- `Wants=` and `Requires=` units start before the requested service.
- Process IDs and Linux `/proc` start-time identities are stored in `state.json` to avoid signaling a reused PID.
- Standard output and error append to `logs/<unit>.log` within the selected store.
- `stop` sends `SIGTERM` to the process group and escalates after five seconds.

Other unit types, readiness notification, restart policies, cgroups, and privilege separation are not implemented.
