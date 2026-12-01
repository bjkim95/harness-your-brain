"""`hyb install <host>`: add hyb's hook to a host's own config file.

Dry run by default. With --write it backs the file up first, keeps every existing
entry, adds hyb's entry once, and refuses to touch a file it cannot parse.
Claude Code is installed as a plugin instead (/plugin install).
"""

import datetime
import json
import os
import shutil

from . import hosts, store

BIN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bin", "hyb")
TARGETS = {
    "codex": {"user": "~/.codex/hooks.json", "project": ".codex/hooks.json"},
    "gemini": {"user": "~/.gemini/settings.json", "project": ".gemini/settings.json"},
    "antigravity": {"user": "~/.gemini/config/hooks.json", "project": ".agents/hooks.json"},
}


class BadConfig(Exception):
    pass


def command(host):
    # `|| exit 0`: if the repo moves, python exits 2, which some hosts read as "block the prompt".
    return 'python3 -I "%s" hook %s %s || exit 0' % (BIN, host, hosts.HOSTS[host]["prompt"])


def _strings(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)
    elif isinstance(obj, str):
        yield obj


def entry(host):
    """The piece hyb adds, in the host's own config shape."""
    cmd = command(host)
    if host == "codex":
        return {"hooks": [{"type": "command", "command": cmd, "timeout": 10}]}
    if host == "gemini":
        return {"matcher": "*", "hooks": [{"name": "hyb", "type": "command", "command": cmd, "timeout": 10000}]}
    if host == "antigravity":
        return [{"type": "command", "command": cmd, "timeout": 10}]
    raise KeyError(host)


def merged(host, data):
    """Return (new data, changed). Existing entries are kept as they are."""
    data = json.loads(json.dumps(data or {}))
    marker = 'bin/hyb" hook %s ' % host
    if any(marker in s for s in _strings(data)):
        return data, False
    event = hosts.HOSTS[host]["prompt"]
    if host == "antigravity":
        data["hyb"] = {event: entry(host)}
    else:
        data.setdefault("hooks", {}).setdefault(event, []).append(entry(host))
    return data, True


def target_path(host, scope, cwd):
    rel = TARGETS[host][scope]
    return os.path.expanduser(rel) if scope == "user" else os.path.join(cwd, rel)


def install(host, scope, cwd, write=False):
    """Returns (path, changed, backup_path_or_None)."""
    path = target_path(host, scope, cwd)
    data = {}
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except ValueError as exc:
            raise BadConfig("%s: %s" % (path, exc))
        if not isinstance(data, dict):
            raise BadConfig("%s: top level is not an object" % path)
    new, changed = merged(host, data)
    backup = None
    if write and changed:
        if os.path.isfile(path):
            backup = "%s.hyb-backup-%s" % (path, datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
            shutil.copy2(path, backup)
        store.write_json(path, new)
    return path, changed, backup
