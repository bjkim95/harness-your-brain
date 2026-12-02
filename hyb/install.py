"""`hyb install <host>`: add hyb's hooks to a host's own config file (every event the host has, as the
plugin does: the prompt hook, and where the host has them the end-of-turn hook for receipts and the tool hook
for strict mode).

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


# The tool hook runs before every tool call: in shell, find .hyb/strict first and start Python only there.
FAST_TOOL = ("IN=$(cat); d=$(printf '%%s' \"$IN\" | grep -o '\"cwd\"[[:space:]]*:[[:space:]]*\"[^\"]*\"' | "
             "head -n 1 | sed 's/.*\"\\([^\"]*\\)\"$/\\1/'); [ -n \"$d\" ] || d=\"$PWD\"; "
             "while [ -n \"$d\" ] && [ ! -f \"$d/.hyb/strict\" ]; do d=\"${d%%/*}\"; done; [ -n \"$d\" ] || exit 0; "
             "printf '%%s' \"$IN\" | %s")


def events(host):
    spec = hosts.HOSTS[host]
    return [e for e in (spec["prompt"], spec.get("stop"), spec.get("tool")) if e]


def command(host, event=None):
    # `|| exit 0`: if the repo moves, python exits 2, which some hosts read as "block the prompt".
    event = event or hosts.HOSTS[host]["prompt"]
    cmd = 'python3 -I "%s" hook %s %s || exit 0' % (BIN, host, event)
    return FAST_TOOL % cmd if event == hosts.HOSTS[host].get("tool") else cmd


def _strings(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)
    elif isinstance(obj, str):
        yield obj


def entry(host, event=None):
    """The piece hyb adds for one event, in the host's own config shape."""
    cmd = command(host, event)
    if host == "codex":
        return {"matcher": "*", "hooks": [{"type": "command", "command": cmd, "timeout": 10}]}
    if host == "gemini":
        return {"matcher": "*", "hooks": [{"name": "hyb", "type": "command", "command": cmd, "timeout": 10000}]}
    if host == "antigravity":
        if event == hosts.HOSTS[host]["tool"]:
            return [{"matcher": "*", "hooks": [{"type": "command", "command": cmd, "timeout": 10}]}]
        return [{"type": "command", "command": cmd, "timeout": 10}]
    raise KeyError(host)


def merged(host, data):
    """Return (new data, the events added). Existing entries are kept as they are; an event hyb already has
    is not added again, so running it again over an older install adds only the hooks it lacked."""
    data = json.loads(json.dumps(data or {}))
    added = []
    for event in events(host):
        if any('bin/hyb" hook %s %s ' % (host, event) in s for s in _strings(data)):
            continue
        if host == "antigravity":
            group = data.setdefault("hyb", {})
            if not isinstance(group, dict):
                raise BadConfig("\"hyb\" is not an object")
            group[event] = entry(host, event)
        else:
            data.setdefault("hooks", {}).setdefault(event, []).append(entry(host, event))
        added.append(event)
    return data, added


def target_path(host, scope, cwd):
    rel = TARGETS[host][scope]
    return os.path.expanduser(rel) if scope == "user" else os.path.join(cwd, rel)


def install(host, scope, cwd, write=False):
    """Returns (path, the events added (empty: nothing to do), backup_path_or_None)."""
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
