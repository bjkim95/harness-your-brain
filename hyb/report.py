"""`hyb report`: what was recorded, and what could not be confirmed."""

import datetime
import json
import os

from . import lines as L
from . import probe, store, units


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


def _detail(root, days=None, now=None):
    """Every count, for `hyb report --detail`."""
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


SHORT = {key: short for short, key in L.SHORTCUTS.items()}


def _first(unit, key):
    return next((l for l in unit.get("lines", []) if l["key"] == key), None)


def latest_prediction(unit):
    """(the latest p:, whether it revises an earlier one). After a challenge the revision is the prediction
    that stands; `hyb show` keeps the original."""
    preds = [l for l in unit.get("lines", []) if l["key"] == "predict"]
    return (preds[-1], len(preds) > 1) if preds else (None, False)


def last_verdict(root, uid):
    """The verdict of the unit's latest receipt that has one, read from the receipts themselves (not from
    recent events). A later reply that only carries the `hyb unit` line is recorded too, without a verdict."""
    path = store.hyb_dir(root, "receipts", store._safe(uid) + ".jsonl")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        rows = [json.loads(l) for l in fh if l.strip()]
    return next((v for v in (probe.verdict_of(r.get("text", "")) for r in reversed(rows)) if v), None)


def _lead(unit, t=None):
    """The line that stands for a unit: its prediction (the latest, marked if revised), else its first line."""
    pred, revised = latest_prediction(unit)
    line = pred or (unit.get("lines") or [None])[0]
    if not line:
        return unit.get("title", "")
    mark = (t or {}).get("lead_revised", "") if revised else ""
    return "%s: %s%s" % (SHORT.get(line["key"], line["key"]), line["text"], mark)


def _ts(value):
    return datetime.datetime.fromisoformat(value) if value else None


def build(root, days=None, now=None, detail=False):
    """What needs you first, then your own lines next to the agent's verdict. Zeros are not shown."""
    if detail:
        return _detail(root, days, now)
    cfg = store.load_config(root)
    loc = L.locale(cfg["language"])
    t = loc["report"]
    now = now or store.now()
    days = days or cfg["review_window"]
    start = now - datetime.timedelta(days=days)
    out = [t["header"].format(name=os.path.basename(root), days=days, since=cfg["since"])]
    if cfg.get("paused"):
        out.append(t["paused"].format(since=cfg["paused"][:10]))
    last = store.last_line_time(root, cfg)
    events = store.read_events(root)

    all_units = _all_units(root)
    if not all_units:
        out.append(t["not_tracking"])
        return "\n".join(out)
    expiry = cfg["unit_expiry"]
    expired = [u for u in all_units if units.is_expired(u, expiry, now)]
    live = [u for u in all_units if u["status"] == "open" and u not in expired]
    skips = [u for u in all_units if units.is_skip(u)]  # finished when written (older ones may be open)
    waiting = sorted((u for u in live if u not in skips), key=lambda u: u["opened_at"])
    recent = [e for e in events if e.get("ts") and _ts(e["ts"]) >= start]
    missing = []
    for e in recent:
        if e["type"] == "receipt_seen":
            missing += [(e["unit"], p) for p in e.get("missing_paths", [])]

    pad = " " * 21
    needs = []
    for u in waiting:
        age = (now - _ts(u["opened_at"])).days
        left = expiry - age
        needs.append("  ● %s  %3dd  %s" % (u["id"], age, _lead(u, t)))
        needs.append(pad + (t["expires_soon"] if left <= 3 else t["no_u"]).format(left=left, short=u["id"][-4:]))
    for uid, path in missing[-5:]:
        needs += ["  ● " + path, pad + t["missing_path"].format(unit=uid)]
    if needs:
        out += ["", t["needs"]] + needs

    closed = [u for u in all_units if u["status"] == "closed" and not units.is_skip(u) and
              _ts(u.get("closed_at")) and _ts(u["closed_at"]) >= start]
    if closed:
        out += ["", t["closed_title"]]
        for u in sorted(closed, key=lambda u: u["closed_at"]):
            out.append("  %s  %s" % (u["id"], _lead(u, t)))
            verdict = last_verdict(root, u["id"])  # the receipt may be older than the window
            if verdict:
                out.append(" " * 15 + "%s: %s" % (t["verdict"], verdict))
            done = _first(u, "unchecked")
            if done:
                out.append(" " * 15 + "u: " + done["text"])

    fresh_skips = [u for u in skips if _ts(u["opened_at"]) >= start]
    if fresh_skips:
        out += ["", t["skipped_title"]]
        out += ["  %s  %s   (\"%s\")" % (u["id"], _lead(u, t), u.get("title", "")) for u in fresh_skips]

    opened = [u for u in all_units if _ts(u["opened_at"]) >= start]
    sp = t["summary_parts"]
    counts = [("tasks", len(opened)), ("predictions", sum(bool(_first(u, "predict")) for u in opened)),
              ("skips", sum(bool(u["lines"]) and u["lines"][0]["key"] == "skip" for u in opened)),
              ("closed", len(closed)), ("nudges", sum(e["type"] == "nudge_seen" for e in recent)),
              ("nudges_m", sum(e["type"] == "nudge_m_seen" for e in recent))]
    summary = [sp[k].format(n=n) for k, n in counts if n] + [sp["last"].format(n=(now - last).days)]
    out += ["", sp["lead"].format(days=days) + " · ".join(summary)]
    if expired:
        out.append(t["expired_note"].format(days=expiry, n=len(expired)))
    relayed = sum(e["type"] == "relayed_skipped" for e in recent)
    if relayed:
        out.append(t["relayed_note"].format(n=relayed))
    from . import flow  # report is the way in: a line to copy, nothing to remember
    latest = flow.latest_closed(closed)
    if latest:
        out.append(loc["flow"]["report_promote_hint"].format(short=latest["id"][-4:]))
    deferred = flow.candidates(root)
    if deferred:
        out.append(loc["flow"]["report_revisit_hint"].format(n=len(deferred)))
    errors = sum(e["type"] == "hook_error" for e in recent)
    if errors:
        out.append(t["errors_note"].format(n=errors))
    out.append(t["detail_hint"])
    return "\n".join(out)


def show(root, ref=None, full=False):
    """One unit in full: your lines with their source, and each receipt's verdict and paths."""
    cfg = store.load_config(root)
    loc = L.locale(cfg["language"])
    t = loc["report"]
    if ref:
        unit = units.find(root, ref)
    else:
        every = _all_units(root)
        unit = max(every, key=lambda u: u["opened_at"]) if every else None
    if not unit:
        return t["show_none"].format(ref=ref) if ref else t["show_empty"]
    stamp = lambda ts: ts[:16].replace("T", " ") if ts else ""
    state = t["show_closed"].format(at=stamp(unit.get("closed_at"))) if unit["status"] == "closed" else \
        t["show_open"].format(days=(store.now() - _ts(unit["opened_at"])).days)
    out = ['hyb show · %s "%s"' % (unit["id"], unit.get("title", "")),
           "%s · %s" % (t["show_opened"].format(at=stamp(unit["opened_at"])), state), ""]
    for line in unit.get("lines", []):
        tags = [t["show_sources"].get(line.get("source", ""), line.get("source", "")), stamp(line.get("ts"))[5:]]
        if line.get("revision"):
            tags.append(t["show_revised"])
        out.append("  %s: %s   (%s)" % (SHORT.get(line["key"], line["key"]), line["text"], " · ".join(tags)))
    path = store.hyb_dir(root, "receipts", store._safe(unit["id"]) + ".jsonl")
    receipts = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            receipts = [json.loads(l) for l in fh if l.strip()]
    for rec in receipts:
        checks = rec.get("paths", [])
        count = {k: sum(c["status"] == k for c in checks) for k in ("exists", "missing", "unchecked")}
        out += ["", "  " + t["show_receipt"].format(at=stamp(rec.get("ts")))]
        verdict = probe.verdict_of(rec.get("text", ""))
        if verdict:
            out.append("    %s: %s" % (t["verdict"], verdict))
        if checks:
            out.append("    " + t["show_paths"].format(**count))
        missing = [c["path"] for c in checks if c["status"] == "missing"]
        if missing:
            out.append("    " + t["show_missing"].format(paths=", ".join(missing)))
        if full:
            out += ["", *("    " + l for l in rec.get("text", "").splitlines())]
    if receipts and not full:
        out += ["", t["show_full_hint"].format(unit=unit["id"])]
    return "\n".join(out)
