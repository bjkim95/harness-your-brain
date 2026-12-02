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
GO = ("go", "진행", "继续", "進める")  # nothing to decide (no limits on record): carry on
REVISIT_AT_ONCE = 3


def _receipts(root, uid):
    path = store.hyb_dir(root, "receipts", store._safe(uid) + ".jsonl")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _limits(root, unit):
    """[(text, where)]: the latest receipt's Unchecked items, then the user's u: lines (not `u: none`)."""
    out = []
    receipts = _receipts(root, unit["id"])
    if receipts:
        for item in re.split(r"[;；]", probe.unchecked_of(receipts[-1].get("text", "")) or ""):
            if item.strip():
                out.append((item.strip(), "from_receipt"))
    out += [(l["text"], "from_u") for l in unit.get("lines", [])
            if l["key"] == "unchecked" and not units.is_none_u(l["text"])]
    return out


def _parse(choices):
    """({n: (decision, reason)}, [unknown words]) from tokens like 1:state 2:omit:"why" (any language's
    words). A reason typed without quotes arrives as several tokens: they are joined back."""
    tokens = []
    for token in choices:
        if re.match(r"\d+:", token) or not tokens:
            tokens.append(token)
        else:
            tokens[-1] += " " + token
    out, bad = {}, []
    for token in tokens:
        m = re.fullmatch(r"(\d+):([^:]+)(?::(.*))?", token.strip(), re.S)
        if not m:
            if token.strip().lower() not in GO:
                bad.append(token)
            continue
        word = m.group(2).strip().lower()
        decision = next((k for k, words in DECISIONS.items() if word in words), None)
        if decision:
            out[int(m.group(1))] = (decision, (m.group(3) or "").strip().strip('"'))
        else:
            bad.append(m.group(2))
    return out, bad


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


def promote(root, ref=None, choices=(), form=""):
    """Returns (text for the user, instruction for the agent or None). `form`: how the user wants the text
    (two slide bullets, a LaTeX caption …), typed on the lines under the command."""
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
    from .report import latest_prediction
    lead, revised = latest_prediction(unit)  # a p: rewritten after a challenge is the one that stands
    if lead:
        out.append("  p: " + lead["text"] + (loc["report"]["lead_revised"] if revised else ""))
    out.append("  %s: %s" % (loc["report"]["verdict"], verdict or t["promote_no_verdict"]))
    if sources:
        out.append("  %s %s" % (t["promote_sources"], ", ".join(sources)))
    if not limits:
        out += ["", t["promote_no_limits"]]
    else:
        out += ["", t["promote_limits"]]
        out += ["  %d. %s  (%s)" % (i, text, t[where]) for i, (text, where) in enumerate(limits, 1)]
    decided, bad = _parse(choices)
    if bad:
        out += ["", t["promote_bad_word"].format(words=", ".join(bad), state=t["state"], omit=t["omit"],
                                                  hold=t["hold"])]
        return "\n".join(out), None
    go = any(c.strip().lower() in GO for c in choices)
    if not decided and not (go and not limits):  # first call: show, and hand over the line to copy
        out += ["", t["promote_choose"] if limits else t["promote_choose_none"], "  " + _line(short, {}, limits, t)]
        return "\n".join(out), None
    pending = [i for i in range(1, len(limits) + 1)
               if i not in decided or (decided[i][0] == "omit" and not decided[i][1])]
    if pending:
        out += ["", t["promote_missing"].format(nums=", ".join(map(str, pending))), "  " + _line(short, decided, limits, t)]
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
    if verdict:
        context = t["inject_promote"].format(unit=unit["id"], verdict=verdict, stated=stated,
                                            sources=", ".join(sources) or "-")
    else:  # never the user's own p: in place of a result: the agent looks at the source first
        context = t["inject_promote_recheck"].format(unit=unit["id"], title=unit.get("title", ""), stated=stated)
    if form:
        context += t["inject_promote_form"].format(form=form)
    if omitted:
        context += t["inject_promote_omitted"].format(
            omitted="; ".join("%s (%s)" % (limits[i - 1][0], decided[i][1]) for i in sorted(omitted)))
    return "\n".join(out), context


def _line(short, decided, limits, t):
    """The `hyb promote` line to copy, keeping what was already decided."""
    if not limits:
        return "hyb promote %s %s" % (short, t["go"])
    words = []
    for i in range(1, len(limits) + 1):
        decision, reason = decided.get(i, ("state", ""))
        word = t[decision] + (':"%s"' % (reason or t["reason"]) if decision == "omit" else "")
        words.append("%d:%s" % (i, word))
    return "hyb promote %s %s" % (short, " ".join(words))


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
