"""Unit lifecycle: one unit = one task handed to an agent.

Opening: `p:` or `s:` opens a new unit. `o:` and `m:` attach to the open unit of this
session first, then to the most recent open unit in the project, and open a new one
only if none is open. `u:` finishes ("closes") a unit: the user has read the result.
A `u:` without `#id` goes only where there is no doubt (this session's one open unit,
the one it opened last); otherwise nothing is saved and the user gets lines to pick
from. A skip is finished when written: there is no prediction to compare.
`#<id>` after the colon picks a unit explicitly.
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


# `u: none`: nothing to add after reading. It finishes the work like any u:, but is not a limit to state
# when the result goes out (it used to become limit 1 in hyb promote).
NONE_U = {"none", "nothing", "n/a", "na", "-", "—", "없음", "없다", "해당 없음", "해당없음", "无", "没有", "無", "なし", "特になし"}


def is_none_u(text):
    return (text or "").strip().strip(".。!！").strip().lower() in NONE_U


def is_skip(unit):
    return bool(unit and unit.get("lines")) and unit["lines"][0]["key"] == "skip"


def _challenged_open(root, session, seq):
    """This session's latest open unit, if it was challenged in this message or the one before.
    Counted in messages, so it works the same on hosts that record no receipts."""
    mine = [e for e in store.load_open_index(root) if e.get("session") == session]
    if not mine or seq is None:
        return None
    unit = store.load_unit(root, max(mine, key=lambda e: e["opened_at"])["id"])
    at = (unit or {}).get("challenged_seq")
    return unit if at is not None and 0 <= seq - at <= 1 else None


def pick_for_u(root, session):
    """(unit, []) when a `u:` without `#id` has an obvious target, else (None, candidates)."""
    predicted = lambda e: any(l["key"] == "predict" for l in (store.load_unit(root, e["id"]) or {}).get("lines", []))
    entries = store.load_open_index(root)
    # Only work with a prediction waits for a u:; an m: alone (before the p:) does not make it unclear.
    mine = [e for e in entries if e.get("session") == session and predicted(e)]
    if session == "cli":  # the terminal belongs to no session: only the project's one open unit is obvious
        mine = [e for e in entries if predicted(e)]
    last = store.load_session(root, session).get("last_unit")
    if len(mine) == 1 and (session == "cli" or last in (None, mine[0]["id"])):
        return store.load_unit(root, mine[0]["id"]), []
    pool = [store.load_unit(root, e["id"]) for e in sorted(mine, key=lambda e: e["opened_at"], reverse=True)]
    pool += [store.load_unit(root, e["id"]) for e in sorted(entries, key=lambda e: e["opened_at"], reverse=True)
             if e not in mine and (e.get("session") == session or predicted(e))]
    if last and last not in [u["id"] for u in pool if u]:
        pool.insert(0, store.load_unit(root, last))  # e.g. the work just skipped: a late u: #id is fine
    pool = [u for u in pool if u]
    if not pool:
        folder = store.hyb_dir(root, "units")
        names = sorted(n[:-5] for n in os.listdir(folder) if n.endswith(".json")) if os.path.isdir(folder) else []
        done = [store.load_unit(root, n) for n in names[-12:]]
        pool = sorted((u for u in done if u), key=lambda u: u.get("closed_at") or u["opened_at"], reverse=True)
    return None, pool[:3]


def open_new(root, session, title):
    unit = {"id": _new_id(root), "session": session, "title": title,
            "opened_at": store.iso(store.now()), "status": "open", "lines": []}
    store.save_unit(root, unit)
    store.mark_open(root, {"id": unit["id"], "session": session, "opened_at": unit["opened_at"]})
    return unit


def target(root, session, keys, ref, title, seq=None):
    """Pick the unit for a batch of lines. Returns (unit, error_ref)."""
    if ref:
        unit = find(root, ref)
        return (unit, None) if unit else (None, ref)
    if "predict" in keys and "skip" not in keys:
        challenged = _challenged_open(root, session, seq)
        if challenged:  # a p: right after a challenge revises that work; the first p: stays the original
            return challenged, None
    if any(k in OPENS_NEW for k in keys):
        return open_new(root, session, title), None
    return latest_open(root, session) or open_new(root, session, title), None


def add_lines(root, unit, lines):
    """Append lines; `unchecked` closes the unit, and so does a skip that opened it. Returns True if it
    closed."""
    unit.setdefault("lines", []).extend(lines)
    closed = (any(l["key"] == "unchecked" for l in lines) or is_skip(unit)) and unit["status"] == "open"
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


def undo(root, saves):
    """Take back the lines of one message (`hyb undo`). Returns [(unit id, removed keys, unit deleted)]."""
    out = []
    for entry in reversed(saves):
        unit = store.load_unit(root, entry["unit"])
        if not unit:
            continue
        mine = lambda l: l.get("save") == entry["save"]
        keep = [l for l in unit.get("lines", []) if not mine(l)]
        removed = [l["key"] for l in unit.get("lines", []) if mine(l)]
        if entry.get("opened") and not keep:
            for ext in ("json", "md"):
                try:
                    os.remove(store.unit_path(root, unit["id"], ext))
                except FileNotFoundError:
                    pass
            store.mark_closed(root, unit["id"])
            out.append((unit["id"], removed, True))
            continue
        unit["lines"] = keep
        if entry.get("closed") and unit["status"] == "closed":
            unit["status"] = "open"
            unit.pop("closed_at", None)
            store.mark_open(root, {"id": unit["id"], "session": unit.get("session"), "opened_at": unit["opened_at"]})
        store.save_unit(root, unit)
        out.append((unit["id"], removed, False))
    return out


def is_expired(unit, days, now=None):
    if unit["status"] != "open" or is_skip(unit):
        return False
    opened = datetime.datetime.fromisoformat(unit["opened_at"])
    return (now or store.now()) - opened > datetime.timedelta(days=days)
