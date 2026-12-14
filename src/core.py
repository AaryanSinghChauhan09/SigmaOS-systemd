"""systemd-style unit management for SigmaOS-systemd.

Principles: pure plan / thin execute (enable computes a symlink plan before
applying it into an isolated store -- self_test never touches the real
/system), fail-fast on dependency cycles and missing ExecStart, deterministic
ordering, least astonishment (status words are explicit).
"""
import argparse, json, os, re, shlex, signal, subprocess, sys, time

ENGINE = {
    "name": "sigma-unit",
    "summary": "Enable, start and inspect service units (isolated store)",
    "language": "python",
    "verbs": ["enable", "disable", "start", "stop", "status", "cat"],
    "principles": ["Pure Plan / Thin Execute", "Fail-Fast",
                   "Deterministic Testing", "KISS", "Information Hiding"],
}

cli_doc = """\
$ sigma-unit --store ./store enable sshd.service
$ sigma-unit --store ./store start sshd.service
$ sigma-unit --store ./store stop sshd.service
$ sigma-unit --store ./store status sshd.service
$ sigma-unit --store ./store cat sshd.service
"""

_UNIT_RE = re.compile(r"^[A-Za-z0-9_.@-]+\.(service|target|socket)$")
_TARGET_RE = re.compile(r"^[A-Za-z0-9_.@-]+\.target$")
_STATE = ("started", "stopped")
_CHILDREN = {}


class UnitError(Exception):
    pass


def parse_unit(text, name="<unit>"):
    """Pure: parse INI-style unit text into a structured dict."""
    unit, section = {}, None
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            if section not in ("Unit", "Service", "Install"):
                raise UnitError(f"{name}: line {lineno}: unknown section {line}")
            continue
        if "=" not in line:
            raise UnitError(f"{name}: line {lineno}: expected Key=Value: {line!r}")
        key, _, value = line.partition("=")
        key = key.strip()
        if section is None:
            raise UnitError(f"{name}: line {lineno}: key outside any section")
        if section == "Unit" and key == "Description":
            unit["description"] = value.strip()
        elif section == "Unit" and key in ("Wants", "Requires", "After"):
            unit[key.lower()] = value.split()
        elif section == "Service" and key == "ExecStart":
            unit["exec_start"] = value.strip()
        elif section == "Service" and key == "Type":
            unit["type"] = value.strip()
        elif section == "Install" and key == "WantedBy":
            unit["wanted_by"] = value.split()
        # unknown keys are ignored (forward compatibility)
    for req in ("exec_start",):
        if not unit.get(req):
            raise UnitError(f"{name}: missing {req}")
    if unit.get("type") is None:
        unit["type"] = "simple"
    for target in unit.get("wanted_by", []):
        if not _TARGET_RE.fullmatch(target):
            raise UnitError(f"{name}: invalid WantedBy target: {target!r}")
    return unit


def load_unit(store, name):
    if not _UNIT_RE.match(name):
        raise UnitError(f"bad unit name: {name!r}")
    path = os.path.join(store, "units", name)
    if not os.path.isfile(path):
        raise UnitError(f"no such unit: {name}")
    with open(path, "r", encoding="utf-8") as fh:
        unit = parse_unit(fh.read(), name=name)
    unit["name"] = name
    return unit


def enable_plan(store, unit):
    """Pure: compute the WantedBy symlink paths an enable would create."""
    targets = unit.get("wanted_by", [])
    if not targets:
        raise UnitError(f"{unit['name']}: no WantedBy= target; cannot enable")
    if any(not _TARGET_RE.fullmatch(target) for target in targets):
        raise UnitError(f"{unit['name']}: invalid WantedBy target")
    return [os.path.join(store, "links", f"{t}.wants", unit["name"])
            for t in sorted(targets)]


def _apply_links(store, unit, links, enabled=True):
    """Thin execute layer: only ever touches the isolated store."""
    created = []
    for link in links:
        if enabled:
            os.makedirs(os.path.dirname(link), exist_ok=True)
            target = os.path.relpath(
                os.path.join(store, "units", unit["name"]),
                os.path.dirname(link),
            )
            if os.path.lexists(link):
                if not os.path.islink(link) or os.readlink(link) != target:
                    raise UnitError(f"enablement path exists but is not the expected link: {link}")
            else:
                os.symlink(target, link)
                created.append(link)
        elif os.path.lexists(link):
            if not os.path.islink(link):
                raise UnitError(f"refusing to remove non-link enablement path: {link}")
            target = os.path.relpath(
                os.path.join(store, "units", unit["name"]),
                os.path.dirname(link),
            )
            if os.readlink(link) != target:
                raise UnitError(f"refusing to remove unrelated enablement link: {link}")
            os.remove(link)
            created.append(link)
    return created


def enable(store, unit):
    links = enable_plan(store, unit)
    created = _apply_links(store, unit, links, enabled=True)
    return {"planned": links, "created": created}


def disable(store, unit):
    if any(not _TARGET_RE.fullmatch(target) for target in unit.get("wanted_by", [])):
        raise UnitError(f"{unit['name']}: invalid WantedBy target")
    links = [os.path.join(store, "links", f"{t}.wants", unit["name"])
             for t in sorted(unit.get("wanted_by", []))]
    removed = _apply_links(store, unit, links, enabled=False)
    return {"planned": links, "removed": removed}


def _state_path(store):
    return os.path.join(store, "state.json")


def _read_state(store):
    if not os.path.exists(_state_path(store)):
        return {}
    with open(_state_path(store), "r", encoding="utf-8") as fh:
        return json.load(fh)


def _write_state(store, state):
    os.makedirs(store, exist_ok=True)
    tmp = _state_path(store) + ".tmp"
    fd = os.open(
        tmp,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0),
        0o600,
    )
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1, sort_keys=True)
    os.replace(tmp, _state_path(store))


def start(store, name):
    """Launch a unit and its dependencies in deterministic dependency order."""
    units = _load_all(store)
    if name not in units:
        raise UnitError(f"no such unit: {name}")
    chain = _closure(units, name)
    order = _topo({n: units[n] for n in chain})   # only the unit's own graph
    started = []
    state = _read_state(store)
    for n in order:
        record = state.get(n)
        if _record_is_active(record):
            continue
        unit = units[n]
        if unit["type"] != "simple":
            raise UnitError(f"{n}: unsupported service Type={unit['type']!r}; only simple is implemented")
        try:
            argv = shlex.split(unit["exec_start"])
        except ValueError as error:
            raise UnitError(f"{n}: invalid ExecStart command: {error}") from error
        if not argv:
            raise UnitError(f"{n}: ExecStart has no executable")
        log_dir = os.path.join(store, "logs")
        os.makedirs(log_dir, exist_ok=True)
        log_path = os.path.join(log_dir, n + ".log")
        try:
            log_fd = os.open(
                log_path,
                os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0),
                0o600,
            )
            os.fchmod(log_fd, 0o600)
            with os.fdopen(log_fd, "ab") as log:
                process = subprocess.Popen(
                    argv,
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    close_fds=True,
                    start_new_session=True,
                )
        except OSError as error:
            raise UnitError(f"{n}: could not launch {argv[0]!r}: {error}") from error
        _CHILDREN[process.pid] = process
        try:
            identity = _wait_for_process_identity(process.pid, process)
        except UnitError:
            _terminate_untracked_process(process.pid)
            raise
        if identity is None:
            _terminate_untracked_process(process.pid)
            raise UnitError(f"{n}: service exited before it could be tracked")
        state[n] = {
            "state": "started",
            "pid": process.pid,
            "start_time": identity,
            "command": argv,
        }
        try:
            _write_state(store, state)
        except OSError as error:
            _terminate_untracked_process(process.pid)
            raise UnitError(f"{n}: could not persist process identity: {error}") from error
        started.append(n)
    return started


def _proc_start_time(pid):
    """Read Linux process start ticks to protect against PID reuse."""
    try:
        with open(f"/proc/{pid}/stat", "r", encoding="utf-8") as proc_stat:
            raw = proc_stat.read()
    except FileNotFoundError:
        return None
    except OSError as error:
        raise UnitError(f"cannot inspect process {pid}: {error}") from error
    close = raw.rfind(")")
    if close < 0:
        raise UnitError(f"cannot parse process identity for {pid}")
    fields = raw[close + 2:].split()
    try:
        return int(fields[19])  # field 22, starttime; fields start at field 3
    except (IndexError, ValueError) as error:
        raise UnitError(f"cannot parse process identity for {pid}") from error


def _wait_for_process_identity(pid, process):
    deadline = time.monotonic() + 0.5
    while time.monotonic() < deadline:
        identity = _proc_start_time(pid)
        if identity is not None:
            return identity
        if process.poll() is not None:
            return None
        time.sleep(0.01)
    return _proc_start_time(pid)


def _record_is_active(record):
    if not isinstance(record, dict) or record.get("state") != "started":
        return False
    pid, expected = record.get("pid"), record.get("start_time")
    if not isinstance(pid, int) or pid <= 1 or not isinstance(expected, int) or expected < 0:
        return False
    return _proc_start_time(pid) == expected


def _process_group_exists(pgid):
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _terminate_untracked_process(pgid):
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        return
    deadline = time.monotonic() + 1
    while time.monotonic() < deadline and _process_group_exists(pgid):
        time.sleep(0.05)
    if _process_group_exists(pgid):
        try:
            os.killpg(pgid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    child = _CHILDREN.pop(pgid, None)
    if child is not None:
        try:
            child.wait(timeout=1)
        except subprocess.TimeoutExpired:
            pass


def stop(store, name):
    state = _read_state(store)
    record = state.get(name)
    if not isinstance(record, dict) or record.get("state") != "started":
        raise UnitError(f"unit not active: {name}")
    pid, expected = record.get("pid"), record.get("start_time")
    if not isinstance(pid, int) or pid <= 1 or not isinstance(expected, int) or expected < 0:
        raise UnitError(f"unit has no valid process identity: {name}")
    if _proc_start_time(pid) == expected:
        deadline = time.monotonic() + 5
        try:
            os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        except PermissionError as error:
            raise UnitError(f"permission denied stopping {name} (pid {pid})") from error
        child = _CHILDREN.pop(pid, None)
        if child is not None:
            try:
                child.wait(timeout=max(0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                pass
        while time.monotonic() < deadline and _process_group_exists(pid):
            time.sleep(0.05)
        if _process_group_exists(pid):
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            kill_deadline = time.monotonic() + 1
            while time.monotonic() < kill_deadline and _process_group_exists(pid):
                time.sleep(0.05)
        if _process_group_exists(pid):
            raise UnitError(f"service process group {pid} did not stop")
    else:
        if _process_group_exists(pid):
            raise UnitError(
                f"process identity changed for {name}; refusing to signal process group {pid}"
            )
        _CHILDREN.pop(pid, None)
    record["state"] = "stopped"
    record.pop("pid", None)
    record.pop("start_time", None)
    _write_state(store, state)
    return "stopped"


def status(store, name):
    if name not in _load_unit_names(store):
        raise UnitError(f"no such unit: {name}")
    record = _read_state(store).get(name)
    if _record_is_active(record):
        return "started"
    if isinstance(record, dict) and record.get("state") == "started":
        return "failed"
    return "stopped"


def _load_unit_names(store):
    units_dir = os.path.join(store, "units")
    if not os.path.isdir(units_dir):
        raise UnitError(f"store has no units directory: {units_dir}")
    return sorted(os.listdir(units_dir))


def _load_all(store):
    return {name: load_unit(store, name) for name in _load_unit_names(store)}


def _topo(units):
    indeg = {n: len(_dependencies(u)) for n, u in units.items()}
    dependents = {n: [] for n in units}
    for n, u in units.items():
        for dep in _dependencies(u):
            if dep not in units:
                raise UnitError(f"{n}: unknown dependency {dep!r}")
            dependents[dep].append(n)
    ready = sorted(n for n, d in indeg.items() if d == 0)
    order = []
    while ready:
        n = ready.pop(0)
        order.append(n)
        for m in sorted(dependents[n]):
            indeg[m] -= 1
            if indeg[m] == 0:
                ready.append(m)
        ready.sort()
    if len(order) != len(units):
        cyclic = sorted(n for n, d in indeg.items() if d > 0)
        raise UnitError("dependency cycle: " + ", ".join(cyclic))
    return order


def _closure(units, name):
    seen = set()

    def add(n):
        if n in seen:
            return
        seen.add(n)
        for dep in _dependencies(units[n]):
            if dep not in units:
                raise UnitError(f"{n}: unknown dependency {dep!r}")
            add(dep)

    add(name)
    return seen


def _dependencies(unit):
    return sorted(set(unit.get("wants", []) + unit.get("requires", [])))


def cat_unit(store, name):
    path = os.path.join(store, "units", name)
    if not _UNIT_RE.match(name) or not os.path.isfile(path):
        raise UnitError(f"no such unit: {name}")
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def write_unit(store, name, text):
    """Helper: install a unit file into the isolated store."""
    if not _UNIT_RE.match(name):
        raise UnitError(f"bad unit name: {name!r}")
    parse_unit(text, name=name)  # fail-fast: reject bad unit text
    os.makedirs(os.path.join(store, "units"), exist_ok=True)
    path = os.path.join(store, "units", name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog=ENGINE["name"], description=ENGINE["summary"])
    p.add_argument("--store", default="./sigma-unit-store",
                   help="isolated unit store directory")
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("enable", help="plan + apply WantedBy links")
    e.add_argument("unit")
    d = sub.add_parser("disable", help="remove WantedBy links")
    d.add_argument("unit")
    s = sub.add_parser("start", help="start unit and its dependencies")
    s.add_argument("unit")
    stop_parser = sub.add_parser("stop", help="stop a running unit")
    stop_parser.add_argument("unit")
    st = sub.add_parser("status", help="show unit state")
    st.add_argument("unit")
    c = sub.add_parser("cat", help="print the unit file")
    c.add_argument("unit")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        unit = None
        if args.cmd in ("enable", "disable"):
            unit = load_unit(args.store, args.unit)
        if args.cmd == "enable":
            res = enable(args.store, unit)
            for link in res["planned"]:
                print(f"link {link}")
            print(f"enabled {args.unit} ({len(res['planned'])} link(s))")
        elif args.cmd == "disable":
            res = disable(args.store, unit)
            print(f"disabled {args.unit} ({len(res['removed'])} link(s) removed)")
        elif args.cmd == "start":
            for n in start(args.store, args.unit):
                print(f"started {n}")
        elif args.cmd == "stop":
            print(stop(args.store, args.unit))
        elif args.cmd == "status":
            print(status(args.store, args.unit))
        elif args.cmd == "cat":
            sys.stdout.write(cat_unit(args.store, args.unit))
        return 0
    except (UnitError, OSError, ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


def self_test() -> None:
    """Exercise unit operations in a temporary store and reap test services."""
    import tempfile
    with tempfile.TemporaryDirectory() as store:
        write_unit(store, "networkd.service",
                   "[Unit]\nDescription=Network daemon\n"
                   "[Service]\nExecStart=/bin/sleep 60\n"
                   "[Install]\nWantedBy=multi-user.target\n")
        write_unit(store, "sshd.service",
                   "[Unit]\nDescription=SSH server\nWants=networkd.service\n"
                   "After=networkd.service\n"
                   "[Service]\nExecStart=/bin/sleep 60\nType=simple\n"
                   "[Install]\nWantedBy=multi-user.target\n")
        # parse
        u = load_unit(store, "sshd.service")
        assert u["exec_start"] == "/bin/sleep 60"
        assert u["wants"] == ["networkd.service"]
        assert u["wanted_by"] == ["multi-user.target"]
        assert u["type"] == "simple"
        # enable: pure plan, then apply into isolated store
        n = load_unit(store, "networkd.service")
        plan = enable_plan(store, n)
        assert plan == [os.path.join(store, "links", "multi-user.target.wants",
                                     "networkd.service")]
        res = enable(store, n)
        assert res["created"] == plan and os.path.isfile(plan[0])
        assert enable(store, n)["created"] == []        # idempotent
        # start: dependency order in an isolated store
        order = start(store, "sshd.service")
        assert order.index("networkd.service") < order.index("sshd.service")
        assert status(store, "sshd.service") == "started"
        assert status(store, "networkd.service") == "started"
        # stop / status transition
        assert stop(store, "sshd.service") == "stopped"
        assert stop(store, "networkd.service") == "stopped"
        assert status(store, "sshd.service") == "stopped"
        # disable removes the link
        dis = disable(store, n)
        assert dis["removed"] == plan and not os.path.exists(plan[0])
        # cat returns the original text
        assert "ExecStart=/bin/sleep 60" in cat_unit(store, "sshd.service")
        # fail-fast
        write_unit(store, "loopa.service",
                   "[Unit]\nDescription=a\nWants=loopb.service\n"
                   "[Service]\nExecStart=/bin/true\n")
        write_unit(store, "loopb.service",
                   "[Unit]\nDescription=b\nWants=loopa.service\n"
                   "[Service]\nExecStart=/bin/true\n")
        try:
            start(store, "loopa.service")
        except UnitError as e:
            assert "cycle" in str(e)
        else:
            raise AssertionError("cycle not detected")
        try:
            enable(store, load_unit(store, "loopa.service"))  # no WantedBy
        except UnitError as e:
            assert "WantedBy" in str(e)
        else:
            raise AssertionError("enable without WantedBy not rejected")
        for bad_call in (
            lambda: load_unit(store, "bad name.service"),
            lambda: load_unit(store, "ghost.service"),
            lambda: parse_unit("Description=outside\n[Service]\nExecStart=/bin/true\n"),
            lambda: parse_unit("[Service]\nType=simple\n"),
            lambda: parse_unit("[Nope]\nExecStart=/bin/true\n"),
            lambda: parse_unit("[Service]\nExecStart\n"),
            lambda: stop(store, "ghost.service"),
            lambda: status(store, "ghost.service"),
            lambda: start(store, "ghost.service"),
        ):
            try:
                bad_call()
            except UnitError:
                pass
            else:
                raise AssertionError("expected UnitError")
        # CLI smoke through main()
        assert main(["--store", store, "cat", "sshd.service"]) == 0
        assert main(["--store", store, "enable", "sshd.service"]) == 0
        assert main(["--store", store, "start", "sshd.service"]) == 0
        assert main(["--store", store, "status", "sshd.service"]) == 0
        assert main(["--store", store, "disable", "sshd.service"]) == 0
        assert main(["--store", store, "cat", "ghost.service"]) == 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
