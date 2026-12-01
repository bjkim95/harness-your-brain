"""`hyb report`: what was recorded, and what could not be confirmed."""

import datetime
import os

from . import lines as L
from . import store, units


def _all_units(root):
    folder = store.hyb_dir(root, "units")
    out = []
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if name.endswith(".json"):
                unit = store.read_json(os.path.join(folder, name), None)
                if unit:
                    out.append(unit)
    return out


def build(root, days=None, now=None):
    cfg = store.load_config(root)
    loc = L.locale(cfg["language"])
    t = loc["report"]
    now = now or store.now()
    days = days or cfg["review_window"]
    start = now - datetime.timedelta(days=days)
    out = ["%s — %s" % (t["title"], root), t["since"].format(since=cfg["since"], days=days)]
    if cfg.get("paused"):
        out.append(t["paused"].format(since=cfg["paused"][:10]))
    last = store.last_line_time(root, cfg)
    out.append(t["last_line"].format(days=(now - last).days))
    all_events = store.read_events(root)
    idle = store.read_json(store.hyb_dir(root, "idle.json"), {})
    if idle.get("asked_for") == store.iso(last) and not cfg.get("paused"):
        answered = any(e["type"] in ("idle_stop", "idle_slipped") and e.get("ts", "") >= idle["first_asked_at"]
                       for e in all_events)
        if not answered:
            out.append(t["idle_unanswered"].format(n=len(idle.get("sessions", []))))

    all_units = _all_units(root)
    if not all_units:
        out.append(t["not_tracking"])
        return "\n".join(out)

    expired = [u for u in all_units if units.is_expired(u, cfg["unit_expiry"], now)]
    open_ = [u for u in all_units if u["status"] == "open" and u not in expired]
    closed = [u for u in all_units if u["status"] == "closed"]
    out.append(t["units"].format(open=len(open_), closed=len(closed), expired=len(expired)))

    recent = [l for u in all_units for l in u.get("lines", [])
              if datetime.datetime.fromisoformat(l["ts"]) >= start]
    counts = {k: 0 for k in L.KEYS}
    sources = {"human": 0, "relayed": 0, "unverified": 0, "unknown": 0, "cli": 0, "unconfirmable": 0}
    for line in recent:
        counts[line["key"]] = counts.get(line["key"], 0) + 1
        sources[line.get("source", "unverified")] = sources.get(line.get("source", "unverified"), 0) + 1
    out.append(t["lines"].format(counts=", ".join("%s %d" % (loc["labels"][k], counts[k]) for k in L.KEYS)))
    out.append(t["provenance"].format(human=sources["human"], relayed=sources["relayed"],
                                      unverified=sources["unverified"] + sources["unknown"],
                                      cli=sources["cli"], nohost=sources["unconfirmable"]))

    events = [e for e in all_events
              if e.get("ts") and datetime.datetime.fromisoformat(e["ts"]) >= start]
    out.append(t["relayed_messages"].format(n=sum(e["type"] == "relayed_skipped" for e in events)))
    out.append(t["errors"].format(n=sum(e["type"] == "hook_error" for e in events)))

    receipts = [e for e in all_events if e["type"] == "receipt_seen"]
    if receipts:  # since the start, not the review window: the stage-4 decision counts all of them
        out.append(t["receipts"].format(units=len({e["unit"] for e in receipts}), replies=len(receipts),
                                        **{k: sum(e.get(k, 0) for e in receipts)
                                           for k in ("exists", "missing", "unchecked")}))
        missing = [(e["unit"], p) for e in receipts for p in e.get("missing_paths", [])]
        if missing:
            out.append(t["receipt_missing"])
            out += ["  - %s  (%s)" % (p, u) for u, p in missing[-5:]]

    for heading, pool in ((t["open_list"], open_), (t["expired_list"], expired)):
        if pool:
            out.append(heading)
            for u in sorted(pool, key=lambda u: u["opened_at"]):
                age = (now - datetime.datetime.fromisoformat(u["opened_at"])).days
                out.append("  - %s  %s  \"%s\"" % (u["id"], t["age"].format(days=age), u.get("title", "")))
    return "\n".join(out)
