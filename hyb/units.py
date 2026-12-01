"""Unit lifecycle: one unit = one task handed to an agent.

Opening: `p:` or `s:` opens a new unit. `o:`, `m:`, `u:` attach to the open unit of
this session first, then to the most recent open unit in the project, and open a
new one only if none is open. `u:` closes the unit. `#<id>` after the colon picks a
unit explicitly.
"""

import datetime
import os
import secrets

from . import store

OPENS_NEW = ("predict", "skip")


def _new_id(root):
    day = store.now().strftime("%y%m%d")
    while True:
        uid = "%s-%s" % (day, secrets.token_hex(2))
        if store.load_unit(root, uid) is None:
            return uid


def find(root, ref):
    """Find a unit by full id or by its suffix (e.g. `a3f2`)."""
    unit = store.load_unit(root, ref)
    if unit:
        return unit
    for entry in reversed(store.load_open_index(root)):
        if entry["id"].endswith(ref):
            return store.load_unit(root, entry["id"])
    folder = store.hyb_dir(root, "units")  # closed units too: show, promote and late u: #id name them
    names = sorted(n[:-5] for n in os.listdir(folder) if n.endswith(".json")) if os.path.isdir(folder) else []
    for uid in reversed(names):
        if uid.endswith(ref):
            return store.load_unit(root, uid)
    return None


def latest_open(root, session):
    entries = store.load_open_index(root)
    mine = [e for e in entries if e.get("session") == session]
    for pool in (mine, entries):
        if pool:
            return store.load_unit(root, max(pool, key=lambda e: e["opened_at"])["id"])
    return None


def _challenged_open(root, session):
    """This session's latest open unit, if it was challenged and no receipt has come back yet."""
    mine = [e for e in store.load_open_index(root) if e.get("session") == session]
    if not mine:
        return None
    unit = store.load_unit(root, max(mine, key=lambda e: e["opened_at"])["id"])
    return unit if unit and unit.get("challenged_at") and not unit.get("receipt_at") else None


def open_new(root, session, title):
    unit = {"id": _new_id(root), "session": session, "title": title,
            "opened_at": store.iso(store.now()), "status": "open", "lines": []}
    store.save_unit(root, unit)
    store.mark_open(root, {"id": unit["id"], "session": session, "opened_at": unit["opened_at"]})
    return unit


def target(root, session, keys, ref, title):
    """Pick the unit for a batch of lines. Returns (unit, error_ref)."""
    if ref:
        unit = find(root, ref)
        return (unit, None) if unit else (None, ref)
    if "predict" in keys and "skip" not in keys:
        challenged = _challenged_open(root, session)
        if challenged:  # a p: right after a challenge revises that work; the first p: stays the original
            return challenged, None
    if any(k in OPENS_NEW for k in keys):
        return open_new(root, session, title), None
    return latest_open(root, session) or open_new(root, session, title), None


def add_lines(root, unit, lines):
    """Append lines; `unchecked` closes the unit. Returns True if it closed."""
    unit.setdefault("lines", []).extend(lines)
    closed = any(l["key"] == "unchecked" for l in lines) and unit["status"] == "open"
    if closed:
        unit["status"] = "closed"
        unit["closed_at"] = store.iso(store.now())
    store.save_unit(root, unit)
    if closed:
        store.mark_closed(root, unit["id"])
    return closed


def set_source(root, uid, prompt_id, source):
    """Confirm or downgrade the source of lines saved from one prompt."""
    unit = store.load_unit(root, uid)
    if not unit:
        return
    changed = False
    for line in unit.get("lines", []):
        if line.get("prompt_id") == prompt_id and line.get("source") == "unverified":
            line["source"] = source
            changed = True
    if changed:
        store.save_unit(root, unit)


def is_expired(unit, days, now=None):
    if unit["status"] != "open":
        return False
    opened = datetime.datetime.fromisoformat(unit["opened_at"])
    return (now or store.now()) - opened > datetime.timedelta(days=days)
