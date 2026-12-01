"""`hyb promote` and `hyb revisit`: occasional workflows, run as commands rather than new prefixes.

promote: before a result goes into text others rely on, show its verdict and sources next to every
limit on record, and have the user decide each one (state / omit with a reason / hold). Nothing is
judged for them; the agent only writes the paste-ready text once every limit has a decision.
revisit: a few deferred items at a time (skips, units closed without u:, limits left out when
promoted), with the exact line to type to answer or to drop each one.
"""

import json
import os
import re

from . import lines as L
from . import probe, store, units

DECISIONS = {"state": ("state", "명시", "明记", "明記"),
             "omit": ("omit", "생략", "省略"),
             "hold": ("hold", "보류", "保留")}
REVISIT_AT_ONCE = 3


def _receipts(root, uid):
    path = store.hyb_dir(root, "receipts", store._safe(uid) + ".jsonl")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _limits(root, unit):
    """[(text, where)]: the latest receipt's Unchecked items, then the user's u: lines."""
    out = []
    receipts = _receipts(root, unit["id"])
    if receipts:
        for item in re.split(r"[;；]", probe.unchecked_of(receipts[-1].get("text", "")) or ""):
            if item.strip():
                out.append((item.strip(), "from_receipt"))
    out += [(l["text"], "from_u") for l in unit.get("lines", []) if l["key"] == "unchecked"]
    return out


def _parse(choices):
    """{n: (decision, reason)} from tokens like 1:state 2:omit:"why" (any language's words)."""
    out = {}
    for token in choices:
        m = re.fullmatch(r"(\d+):([^:]+)(?::(.*))?", token.strip())
        if not m:
            continue
        word = m.group(2).strip().lower()
        decision = next((k for k, words in DECISIONS.items() if word in words), None)
        if decision:
            out[int(m.group(1))] = (decision, (m.group(3) or "").strip())
    return out


def _target(root, ref):
    if ref:
        return units.find(root, ref.lstrip("#"))
    every = [store.load_unit(root, f[:-5]) for f in sorted(os.listdir(store.hyb_dir(root, "units")))
             if f.endswith(".json")]
    return latest_closed(every)


def latest_closed(every):
    """The latest finished unit with a prediction (a result worth taking out); else any finished one."""
    closed = [u for u in every if u and u["status"] == "closed" and not units.is_skip(u)]
    predicted = [u for u in closed if any(l["key"] == "predict" for l in u.get("lines", []))]
    pool = predicted or closed
    return max(pool, key=lambda u: u.get("closed_at", "")) if pool else None


def promote(root, ref=None, choices=()):
    """Returns (text for the user, instruction for the agent or None)."""
    cfg = store.load_config(root)
    loc = L.locale(cfg["language"])
    t = loc["flow"]
    unit = _target(root, ref)
    if not unit:
        return t["promote_no_unit"], None
    receipts = _receipts(root, unit["id"])
    verdict = probe.verdict_of(receipts[-1].get("text", "")) if receipts else None
    sources = [p["path"] for p in (receipts[-1].get("paths", []) if receipts else [])]
    limits = _limits(root, unit)
    short = unit["id"][-4:]
    out = [t["promote_title"].format(unit=unit["id"], title=unit.get("title", ""))]
    lead = next((l for l in unit.get("lines", []) if l["key"] == "predict"), None)
    if lead:
        out.append("  p: " + lead["text"])
    if verdict:
        out.append("  %s: %s" % (loc["report"]["verdict"], verdict))
    if sources:
        out.append("  %s %s" % (t["promote_sources"], ", ".join(sources)))
    if not limits:
        out += ["", t["promote_no_limits"]]
    else:
        out += ["", t["promote_limits"]]
        out += ["  %d. %s  (%s)" % (i, text, t[where]) for i, (text, where) in enumerate(limits, 1)]
    decided = _parse(choices)
    if not decided:  # first call: show, and hand over the line to copy
        line = "hyb promote %s %s" % (short, " ".join("%d:%s" % (i, t["state"]) for i in range(1, len(limits) + 1)))
        out += ["", t["promote_choose"], "  " + line.rstrip()]
        return "\n".join(out), None
    pending = [i for i in range(1, len(limits) + 1)
               if i not in decided or (decided[i][0] == "omit" and not decided[i][1])]
    if pending:
        out += ["", t["promote_missing"].format(nums=", ".join(map(str, pending)))]
        return "\n".join(out), None
    record = {"ts": store.iso(store.now()), "n_lines": len(unit.get("lines", [])),
              "limits": [{"text": text, "from": where[5:], "decision": decided[i][0], "reason": decided[i][1]}
                         for i, (text, where) in enumerate(limits, 1)]}
    held = [i for i in decided if decided[i][0] == "hold"]
    omitted = [i for i in decided if decided[i][0] == "omit"]
    record["held"] = bool(held)
    unit.setdefault("promotions", []).append(record)
    store.save_unit(root, unit)
    store.append_event(root, "cli", {"type": "promote_held" if held else "promoted", "unit": unit["id"]})
    if held:
        return "\n".join(out + ["", t["promote_held"].format(nums=", ".join(map(str, sorted(held))))]), None
    if omitted:
        out += ["", t["promote_ask"].format(nums=", ".join(map(str, sorted(omitted))))]
    out += [t["promote_done"]]
    stated = "; ".join(limits[i - 1][0] for i in sorted(decided) if decided[i][0] == "state") or "-"
    context = t["inject_promote"].format(unit=unit["id"], verdict=verdict or (lead or {}).get("text", ""),
                                        stated=stated, sources=", ".join(sources) or "-")
    return "\n".join(out), context


def _state(root):
    return store.read_json(store.hyb_dir(root, "revisit.json"), {"dropped": [], "shown": []})


def candidates(root):
    """Deferred items, newest first: [(key, unit, kind, text)]."""
    cfg = store.load_config(root)
    dropped = set(_state(root)["dropped"])
    now = store.now()
    out = []
    folder = store.hyb_dir(root, "units")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".json"):
            continue
        unit = store.load_unit(root, name[:-5])
        if not unit or not unit.get("lines"):
            continue
        first = unit["lines"][0]
        when = unit["opened_at"]
        later_u = lambda start: any(l["key"] == "unchecked" for l in unit["lines"][start:])  # by order, not time
        if units.is_skip(unit) and not later_u(1):
            out.append((unit["id"], unit, "revisit_skip", "s: " + first["text"], when))
        elif units.is_expired(unit, cfg["unit_expiry"], now):
            out.append((unit["id"], unit, "revisit_expired", "%s: %s" % (first["key"][0], first["text"]), when))
        for p in unit.get("promotions", [])[-1:]:  # the latest decision; an earlier one was redone
            if "n_lines" in p and later_u(p["n_lines"]):  # a u: #id written after it answers what was left out
                continue
            for n, limit in enumerate(p["limits"], 1):
                if limit["decision"] == "omit":
                    out.append(("%s#%d" % (unit["id"], n), unit, "revisit_omitted",
                                "%s  (%s)" % (limit["text"], limit["reason"]), p["ts"]))
    out = [c for c in out if c[0] not in dropped]
    return sorted(out, key=lambda c: c[4], reverse=True)


def revisit(root, drop=None):
    cfg = store.load_config(root)
    t = L.locale(cfg["language"])["flow"]
    state = _state(root)
    if drop:
        found = [c[0] for c in candidates(root) if c[0].endswith(drop.lstrip("#")) or c[1]["id"].endswith(drop.lstrip("#"))]
        state["dropped"] = sorted(set(state["dropped"]) | set(found))
        store.write_json(store.hyb_dir(root, "revisit.json"), state)
        return t["revisit_dropped"].format(unit=", ".join(found) or drop)
    items = candidates(root)
    if not items:
        return t["revisit_empty"]
    seen = set(state["shown"])
    if all(c[0] in seen for c in items):
        seen = set()  # everything has been shown once: start over
    shown = ([c for c in items if c[0] not in seen] + [c for c in items if c[0] in seen])[:REVISIT_AT_ONCE]
    state["shown"] = sorted(seen | {c[0] for c in shown})  # the next `hyb revisit` shows the next ones
    store.write_json(store.hyb_dir(root, "revisit.json"), state)
    out = [t["revisit_title"].format(n=len(shown), total=len(items))]
    for key, unit, kind, text, _ in shown:
        out += ["", "  %s  %s · %s" % (key, unit.get("title", ""), t[kind].format(days=cfg["unit_expiry"])),
                "    " + text, t["revisit_answer"].format(short=unit["id"][-4:], key=key[-6:] if "#" in key else key[-4:])]
    out += ["", t["revisit_how"]]
    return "\n".join(out)
