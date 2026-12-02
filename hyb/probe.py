"""Stage-4 probe, record only: when the agent's last reply carries a `hyb unit <id>` receipt, keep the
text and stat each path it names, at the moment the turn ended. It never blocks and never judges;
whether a "missing" path was a real miss is for the human to confirm."""

import errno
import hashlib
import os
import re

from . import lines as L
from . import store

MARK = re.compile(r"hyb unit #?(\d{6}-[0-9a-f]{4})")
TAGGED = re.compile(r"\[path\]\s*`?([^\s`]+)")
MAX_PATHS = 30
LEAD = "\"'([{<*"
TRAIL = "\"')]}>,;:*"


def _clean(token):
    token = token.strip(LEAD).rstrip(TRAIL)
    if token.endswith(".") and token not in (".", ".."):
        token = token.rstrip(".")
    token = re.sub(r":\d+(:\d+)?$", "", token)  # file.py:12
    return token.split("#", 1)[0]               # notebook.ipynb#cell-3


EXT = re.compile(r"\.[A-Za-z][A-Za-z0-9]{0,7}$")


def _rule(token):
    """Which rule makes an untagged token a path, or None. Prose is full of slashes (w/o, train/val,
    and/or, loss/acc, p:/o:) and dots (0.34, e.g, os.path.exists), so an untagged token needs a file
    extension or a trailing `/` to count, and a lone `/word` (a slash command like /hyb:report) does not."""
    if not token or "://" in token or token.startswith("//") or token.startswith(".hyb"):
        return None
    if not re.search(r"[A-Za-z0-9_]", token) or re.fullmatch(r"[\d/.:=-]+", token):
        return None
    if token.startswith(("./", "../", "~/")):
        return "anchored"
    if token.startswith("/"):
        return "anchored" if ("/" in token[1:].rstrip("/") or EXT.search(token)) else None
    if "/" in token.strip("/") and EXT.search(token):
        return "slash"
    if token.endswith("/") and len(token.strip("/")) >= 3:
        return "slash"  # a folder: results/, runs/abl/ (but not w/)
    return None


REMOTE_LINE = re.compile(r"\[remote\]", re.I)
HOST_PATH = re.compile(r"^[A-Za-z0-9_.-]{2,}:/")  # gpu01:/data/... lives on another machine


def paths_in(text):
    """[(token, rule)] in order of appearance, `[path]`-tagged items first. Files on another machine
    (a `[remote]` item, or `host:/path`) cannot be checked here and are left out."""
    found = {}
    for m in TAGGED.finditer(text):
        token = _clean(m.group(1))
        if token and not token.startswith(".hyb") and "://" not in token and not HOST_PATH.match(token):
            found.setdefault(token, "tagged")
    local = "\n".join(l for l in text.splitlines() if not REMOTE_LINE.search(l))
    for raw in local.replace("`", " ").split():
        token = _clean(raw)
        rule = None if HOST_PATH.match(token) else _rule(token)
        if rule:
            found.setdefault(token, rule)
    return list(found.items())[:MAX_PATHS]


def verdict_of(text):
    """The receipt's verdict line, whatever language its heading is in; None if there is none."""
    heads = [L.locale(lang)["receipt"]["verdict"] for lang in L.LANGS]
    for line in text.splitlines():
        line = line.replace("**", "").strip().lstrip("#>*-0123456789.) ").strip()
        for head in heads:
            rest = line[len(head):].lstrip() if line.startswith(head) else ""
            if rest[:1] in (":", "："):
                return rest[1:].strip()[:200] or None
    return None


def _heading(line, key):
    """The rest of the line if it starts with the receipt heading `key` in any language, else None."""
    line = line.replace("**", "").strip().lstrip("#>*-0123456789.) ").strip()
    for head in (L.locale(lang)["receipt"][key] for lang in L.LANGS):
        rest = line[len(head):].lstrip() if line.startswith(head) else ""
        if rest[:1] in (":", "："):
            return rest[1:].strip()
    return None


def unchecked_of(text):
    """The receipt's Unchecked items as one string ('; '-joined when they are listed on lines below)."""
    rows = text.splitlines()
    for i, line in enumerate(rows):
        rest = _heading(line, "unchecked")
        if rest is None:
            continue
        if rest:
            return rest
        items = []
        for nxt in rows[i + 1:]:
            if not nxt.strip() or not nxt.strip().startswith(("-", "*", "•")):
                break
            items.append(nxt.strip().lstrip("-*• ").strip())
        return "; ".join(items) or None
    return None


def asked_for(text, key):
    """True if the reply has the agent's one-line `hyb:` question asking for that line (`p` or `m`): not the
    receipt's `hyb unit` line, nor a hyb notice that Antigravity passes on at the top of a reply."""
    for line in text.splitlines():
        line = line.replace("**", "").strip().lstrip(">*- ").strip()
        if line.startswith(("hyb:", "hyb：")) and key + ":" in line:
            return True
    return False


def asked_for_p(text):
    return asked_for(text, "p")


NUDGE_EVENTS = {"p": "nudge_seen", "m": "nudge_m_seen"}


def record_nudge(root, session, payload):
    text = payload.get("last_assistant_message") or ""
    asked = [k for k in NUDGE_EVENTS if asked_for(text, k)]
    if not asked or store.load_config(root).get("paused"):
        return None
    digest = hashlib.sha1((session + "\0" + text).encode("utf-8")).hexdigest()[:16]
    if store.claim_once(root, "nudge-" + digest):
        for key in asked:
            store.append_event(root, session, {"type": NUDGE_EVENTS[key]})
    return True


def check(path):
    """('exists' | 'missing' | 'unchecked', errno name or None). os.path.exists would fold the last two."""
    try:
        os.stat(path)
        return "exists", None
    except OSError as exc:
        if exc.errno in (errno.ENOENT, errno.ENOTDIR):
            return "missing", None
        return "unchecked", errno.errorcode.get(exc.errno, str(exc.errno))
    except ValueError:
        return "unchecked", "invalid"


def record_receipt(root, session, payload):
    text = payload.get("last_assistant_message") or ""
    marks = MARK.findall(text)
    if not marks or store.load_config(root).get("paused"):
        return None
    digest = hashlib.sha1((session + "\0" + text).encode("utf-8")).hexdigest()[:16]
    if not store.claim_once(root, "receipt-" + digest):
        return None  # the same Stop reached hyb twice
    unit_id = marks[-1]
    cwd = payload.get("cwd") or root
    checks, seen = [], set()
    for token, rule in paths_in(text):
        resolved = os.path.normpath(os.path.join(cwd, os.path.expanduser(token)))
        if resolved in seen:
            continue  # the same file written two ways (absolute and relative) counts once
        seen.add(resolved)
        status, err = check(resolved)
        item = {"path": token, "rule": rule, "status": status}
        if resolved != token:
            item["resolved"] = resolved
        if err:
            item["errno"] = err
        checks.append(item)
    ts = store.iso(store.now())
    unit = store.load_unit(root, unit_id)
    if unit and not unit.get("receipt_at"):  # stops the receipt reminders for this unit
        unit["receipt_at"] = ts
        store.save_unit(root, unit)
    store.append_receipt(root, unit_id, {"ts": ts, "session": session, "digest": digest,
                                         "text": text, "paths": checks})
    counts = {s: sum(c["status"] == s for c in checks) for s in ("exists", "missing", "unchecked")}
    store.append_event(root, session, dict({"type": "receipt_seen", "unit": unit_id, "paths": len(checks),
                                            "verdict": verdict_of(text),
                                            "missing_paths": [c["path"] for c in checks
                                                              if c["status"] == "missing"][:5]}, **counts))
    return checks
