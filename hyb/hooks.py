"""Hook handlers. Agent-neutral: they take hyb's payload dict (see hosts.py) and
return the output dict to print (or None). They never raise and never block."""

import datetime
import difflib
import os
import re
import secrets
import shlex

from . import hosts
from . import lines as L
from . import probe, provenance, store, units

INJECT_RECEIPT_KEYS = ("predict", "otherwise")
# `hyb <command>` typed as the whole message runs here, so it works the same in every agent.
# update and install are left out: they take longer than a hook may run.
CHAT_COMMANDS = ("init", "report", "show", "help", "tutorial", "challenge", "promote", "revisit", "mode", "off",
                 "on", "idle", "resume", "undo", "version")
TERMINAL_ONLY = ("update", "install", "p", "o", "m", "u", "s")
# Commands that change something: typed as a question (`hyb off 이거 끄면 어떻게 돼?`) they go to the agent.
CHANGES = ("init", "mode", "off", "on", "resume", "idle", "undo")
DEDUP_SECONDS = 20  # Antigravity: the same input again within this time is the host calling twice
MAX_STOP_ATTEMPTS = 2  # after this many Stops without finding the entry, give up: "unknown"
MAX_REMINDERS = 3  # later turns that repeat the receipt layout for a still-open unit
NUDGE_FULL_EVERY = 10  # messages between full nudge texts; a one-line pointer in between
STRICT_DEBUG_MESSAGES = 6  # strict: messages after a p: it keeps covering until the user finishes it (u:)


def _msg(lang, name, **kw):
    return L.locale(lang)["messages"][name].format(**kw)


def _title(request, found):
    text = request.splitlines()[0] if request else (found[0][2] if found else "")
    text = text.strip()
    return text if len(text) <= 40 else text[:39] + "…"


def _out(message=None, context=None):
    out = {}
    if message:
        out["systemMessage"] = message
    if context:
        out["hookSpecificOutput"] = {"hookEventName": "UserPromptSubmit", "additionalContext": context}
    return out or None


def _merge(*parts):
    parts = [p for p in parts if p]
    messages = [p["systemMessage"] for p in parts if p.get("systemMessage")]
    contexts = [p["hookSpecificOutput"]["additionalContext"] for p in parts if p.get("hookSpecificOutput")]
    return _out("\n".join(messages) or None, "\n\n".join(contexts) or None)


def chat_command(prompt):
    """argv if the whole message is one `hyb <command> ...` line, else None (an ordinary prompt)."""
    text = (prompt or "").strip()
    if not text.startswith("hyb ") or "\n" in text:
        return None
    try:
        argv = shlex.split(text)[1:]
    except ValueError:
        return None
    if argv and argv[0] in CHANGES and _is_question(text):
        return None
    return argv if argv and argv[0] in CHAT_COMMANDS else None


def _is_question(text):
    return text.rstrip().endswith(("?", "？"))


def _chat_hint(prompt, payload):
    """`hyb <word>` that is not a chat command: say where it runs, or which command was meant.
    Anything longer, or not a plain word (a question about hyb, say), stays an ordinary prompt."""
    text = (prompt or "").strip()
    if text != "hyb" and (not text.startswith("hyb ") or "\n" in text or _is_question(text)):
        return None  # the common case: nothing read from disk
    from . import cli
    root = store.find_root(payload.get("cwd") or os.getcwd())
    t = L.locale(store.load_config(root)["language"] if root else L.env_lang())["cli"]
    if text == "hyb":
        return {"_command": "hyb", "_output": t["chat_bare"]}
    try:
        words = shlex.split(text)[1:]
    except ValueError:
        return None
    if not words or len(words) > 3 or not re.fullmatch(r"[a-z][a-z-]*", words[0]):
        return None
    word = words[0]
    if word in TERMINAL_ONLY:
        text = t["chat_terminal_only"].format(word=word, bin=os.path.join(cli.PLUGIN_ROOT, "bin", "hyb"))
        text += t["chat_update_hint"] if word == "update" else ""
    else:
        guess = difflib.get_close_matches(word, CHAT_COMMANDS + TERMINAL_ONLY, n=1, cutoff=0.7)
        if not guess:
            return None
        text = t["chat_unknown"].format(word=word, guess=guess[0])
    return {"_command": "hyb " + " ".join(words), "_output": text}


def _challenge_line(rest):
    """`hyb challenge [--unit ID] [focus]` is the same request as `c: [#ID] [focus]`."""
    ref, words, it = None, [], iter(rest)
    for word in it:
        if word == "--unit":
            ref = next(it, None)
        else:
            words.append(word)
    return "c: " + ("#%s " % ref if ref else "") + " ".join(words)


def _chat(argv, payload, env):
    """Run a typed `hyb` command. Returns hyb's output dict, {} if another install already ran it,
    or None when the message is not valid hyb grammar (then it is an ordinary prompt)."""
    from . import cli  # cli imports this module
    cwd = payload.get("cwd") or os.getcwd()
    root = store.find_root(cwd)
    if root is not None:
        cfg = store.load_config(root)
        if cfg.get("prompt_source") == "human-pane" and env.get("HYB_HUMAN_PANE") != "1":
            return None
    name, rest = argv[0], argv[1:]
    if name == "tutorial" and rest and not rest[0].startswith("-") and \
            rest[0] not in (cli.load_tutorials("en") or {}):
        topic = " ".join(rest)  # a research topic: the agent writes the walkthrough
        parts = [cli.run_captured(a, cwd)[1].strip() for a in (["help"], ["tutorial"], ["tutorial", "--walkthrough"])]
        context = "hyb: the user asked for a walkthrough.\n\n%s\n\n%s\n\nResearch topic from the user: %s\n\n%s" % (
            parts[0], parts[1], topic, parts[2])
        return _out(None, context)
    if not cli.parses(argv):
        if len(rest) <= 2 and all(re.fullmatch(r"[-A-Za-z0-9_:.#]+", a) for a in rest):  # a typo, not a question
            t = L.locale(store.load_config(root)["language"] if root else L.env_lang())["cli"]
            return {"_command": "hyb " + " ".join(argv),
                    "_output": t["chat_bad_args"].format(cmd="hyb " + " ".join(argv), usage=cli.usage(name))}
        return None
    if name == "promote" and root is not None:  # once decided, the agent writes the paste-ready text
        from . import flow
        args = cli.build_parser().parse_args(argv)
        text, context = flow.promote(root, args.unit, args.choices,
                                     form=payload.get("_promote_form") or args.form or "")
        if context:
            return _out(text, context)
        return {"_command": "hyb " + " ".join(argv), "_output": text}
    if root is not None and payload.get("prompt_id") and not store.claim_once(root, "cmd-" + payload["prompt_id"]):
        return {}
    if root is not None and not payload.get("prompt_id") and payload.get("dedup_key"):  # Antigravity calling twice
        state = store.load_session(root, payload.get("session_id") or "nosession")
        at = state.get("cmd_at")
        if state.get("cmd_key") == payload["dedup_key"] and at and \
                store.now() - datetime.datetime.fromisoformat(at) < datetime.timedelta(seconds=DEDUP_SECONDS):
            return {}
        state["cmd_key"], state["cmd_at"] = payload["dedup_key"], store.iso(store.now())
        store.write_json(store.session_path(root, payload.get("session_id") or "nosession"), state)
    if name == "undo" and root is not None:  # this session's last message, not the project's
        return {"_command": "hyb undo", "_output": undo(root, payload.get("session_id") or "nosession")}
    _, text = cli.run_captured(argv, cwd)
    return {"_command": "hyb " + " ".join(argv), "_output": text.strip()}


def user_prompt_submit(payload, env=None, host="claude"):
    env = os.environ if env is None else env
    prompt = payload.get("prompt") or ""
    argv = chat_command(prompt)
    if argv is None:  # `hyb promote …` with the form wanted on the lines below it
        first, _, rest = prompt.strip().partition("\n")
        head = chat_command(first)
        if head and head[0] == "promote" and rest.strip():
            argv, payload = head, dict(payload, _promote_form=rest.strip())
    if argv and argv[0] == "challenge":
        prompt = _challenge_line(argv[1:])
    elif argv:
        try:
            out = _chat(argv, payload, env)
        except Exception:
            out = None
        if out is not None:
            return out
    else:
        hint = _chat_hint(prompt, payload)
        if hint:
            return hint
    root = store.find_root(payload.get("cwd") or os.getcwd())
    if root is None:
        if not L.looks_like_prefix(prompt):
            return None  # the common case in projects without .hyb/: no file read at all
        found, _ = L.parse_prompt(prompt)
        if found and not L.is_relayed(prompt):
            return {"systemMessage": _msg(found[0][1] or L.env_lang(), "no_hyb")}
        return None  # nothing written anywhere

    cfg = store.load_config(root)
    session = payload.get("session_id") or "nosession"
    found = []
    payload = _with_reply(payload)
    if payload.get("last_assistant_message"):  # Antigravity: the previous reply, if Stop missed it
        try:
            probe.record_receipt(root, session, payload)
        except Exception:
            pass
    try:
        payload = dict(payload, _seq=_count_message(root, session, payload))
        relayed = L.is_relayed(prompt) or (
            cfg.get("prompt_source") == "human-pane" and env.get("HYB_HUMAN_PANE") != "1")
        if relayed:
            inner, _ = L.parse_prompt("\n".join(prompt.splitlines()[1:]), cfg["short_aliases"])
            outer, _ = L.parse_prompt(prompt, cfg["short_aliases"])
            if not (inner or outer):
                return None
            store.append_event(root, session, {"type": "relayed_skipped",
                                               "prompt_id": payload.get("prompt_id"),
                                               "lines": len(inner or outer)})
            return {"systemMessage": _msg(cfg["language"], "relayed")}

        found, request, joined = L.parse_prompt(prompt, cfg["short_aliases"], with_joined=True)
        if cfg.get("paused"):
            return {"systemMessage": _msg(cfg["language"], "paused")} if found else None
        notice = _daily_notice(root, cfg, session, writing=bool(found))
        if not found:
            reminder = _reminder(root, cfg, session)  # stands in for the p: nudge on this turn
            # strict: a message a line still covers gets no "do not start" nudge (it would contradict the gate)
            covered = cfg.get("mode") == "strict" and _has_line(root, cfg, session)
            full = _nudge_in_full(root, cfg, session, ("m",) if reminder or covered else ("p", "m"))
            p_nudge = None if covered else _nudge(cfg, full.get("p"))
            return _merge(notice, reminder or p_nudge, _nudge_m(cfg, full["m"]))
        if payload.get("prompt_id") and not store.claim_once(root, payload["prompt_id"]):
            return None  # the same prompt reached hyb twice (e.g. installed two ways)
        dedup = payload.get("dedup_key")
        if dedup:
            state = store.load_session(root, session)
            seen_at = state.get("last_dedup_at")
            if state.get("last_dedup") == dedup and seen_at and \
                    store.now() - datetime.datetime.fromisoformat(seen_at) < datetime.timedelta(seconds=DEDUP_SECONDS):
                return None  # the host called again for the same prompt; the same text later is a new prompt
            state["last_dedup"], state["last_dedup_at"] = dedup, store.iso(store.now())
            store.write_json(store.session_path(root, session), state)

        lang = next((lg for _, lg, _, _ in found if lg), cfg["language"])
        records = [f for f in found if f[0] in L.KEYS]
        procedures = [f for f in found if f[0] in L.PROCEDURES]
        empty = [f for f in records if not f[2].strip()]
        records = [f for f in records if f[2].strip()]
        notes = []
        if empty:  # "p:" alone on its line: the words went to the next line, which is not part of it
            loc = L.locale(lang)
            notes.append({"systemMessage": _msg(lang, "empty_line", labels=", ".join(
                dict.fromkeys(loc["labels"][k] for k, _, _, _ in empty)))})
        hold = bool(procedures) and any(f[0] in INJECT_RECEIPT_KEYS for f in records)
        # u: closes the unit that was open before this message; a p: or s: next to it opens the next one.
        closers = [f for f in records if f[0] == "unchecked" and not f[3]]
        rest = [f for f in records if f not in closers]
        opens = any(f[0] in units.OPENS_NEW for f in rest)
        batches = [closers, rest] if closers and opens else [records]
        saved, unit, failed = [], None, False
        for batch in batches:
            if not batch:
                continue
            out, got = _save(root, cfg, session, payload, batch, request, host, lang, hold=hold)
            saved.append(out)
            if got is None:
                failed = True  # e.g. an unknown #id or an unclear u:; the other batch still counts
            else:
                unit = got
        if failed and unit is None:
            if not request.strip() and not procedures:  # nothing else to do: a one-line reply, no new work
                saved.append(_out(None, _msg(lang, "inject_not_saved")))
            return _merge(*notes, *saved)
        if records:
            store.touch_last_line(root)
        if closers and not opens and not failed and not request.strip() and not procedures:
            notes.append(_out(None, _msg(lang, "inject_closing", unit=unit["id"])))
        if hold:
            notes.append(_out(None, _msg(lang, "challenge_hold")))
        if joined and saved:  # say so: an indented line was taken as part of the line above, not the request
            notes.append(_out(_msg(lang, "joined", n=joined)))
        challenged = _challenge(root, session, procedures, unit, lang) if procedures else None
        return _merge(notice, *saved, challenged, *notes)
    except Exception as exc:  # fail open, but say so
        try:
            store.append_event(root, session, {"type": "hook_error", "event": "UserPromptSubmit",
                                               "error": repr(exc)})
        except Exception:
            pass
        if found:
            return {"systemMessage": _msg(cfg.get("language", "en"), "save_failed")}
        return None


def _count_message(root, session, payload):
    """Number this session's messages (strict and the challenge window count in messages). A second
    delivery of the same message is not counted again."""
    state = store.load_session(root, session)
    key = payload.get("prompt_id") or payload.get("dedup_key")
    at = state.get("seq_at")
    again = key and state.get("seq_key") == key and (
        payload.get("prompt_id") or (at and store.now() - datetime.datetime.fromisoformat(at) <
                                     datetime.timedelta(seconds=DEDUP_SECONDS)))
    if not again:
        state["seq"] = state.get("seq", 0) + 1
        state["seq_key"], state["seq_at"] = key, store.iso(store.now())
        store.write_json(store.session_path(root, session), state)
    return state.get("seq", 0)


def remember_save(root, session, payload, unit, save_id, keys, fresh, closed, late=False):
    """What `hyb undo` takes back (this message's lines), and what strict and u: look at."""
    state = store.load_session(root, session)
    key = payload.get("prompt_id") or payload.get("dedup_key") or save_id
    last = state.get("last_save") if (state.get("last_save") or {}).get("key") == key else None
    entry = {"unit": unit["id"], "save": save_id, "keys": keys, "opened": fresh, "closed": closed,
             "line_seq_before": state.get("line_seq") if last is None else last["line_seq_before"],
             "line_unit_before": state.get("line_unit") if last is None else last.get("line_unit_before"),
             "last_unit_before": state.get("last_unit") if last is None else last["last_unit_before"]}
    record = {"key": key, "session": session, "saves": (last or {}).get("saves", []) + [entry],
              "line_seq_before": entry["line_seq_before"], "line_unit_before": entry["line_unit_before"],
              "last_unit_before": entry["last_unit_before"]}
    state["last_save"] = record
    if fresh:
        state["last_unit"] = unit["id"]
    if not late and any(k in units.OPENS_NEW for k in keys):
        state["line_seq"] = payload.get("_seq", state.get("seq", 0))
        state["line_unit"] = unit["id"]
    store.write_json(store.session_path(root, session), state)
    store.write_json(store.hyb_dir(root, "last_save.json"), record)


def undo(root, session=None):
    """Take back the lines saved by the last message (of this session, or of the project from a terminal)."""
    lang = store.load_config(root)["language"]
    record = (store.load_session(root, session).get("last_save") if session else
              store.read_json(store.hyb_dir(root, "last_save.json"), None))
    if not record or record.get("undone"):
        return _msg(lang, "undo_nothing")
    done = units.undo(root, record["saves"])
    state = store.load_session(root, record["session"])
    if (state.get("last_save") or {}).get("key") == record["key"]:
        state["line_seq"], state["last_unit"] = record["line_seq_before"], record["last_unit_before"]
        state["line_unit"] = record.get("line_unit_before")
        state["last_save"] = dict(record, undone=True)
        store.write_json(store.session_path(root, record["session"]), state)
    store.write_json(store.hyb_dir(root, "last_save.json"), dict(record, undone=True))
    store.append_event(root, session or "cli", {"type": "undo", "units": [u for u, _, _ in done]})
    loc = L.locale(lang)
    parts = ["%s → %s%s" % (", ".join(dict.fromkeys(loc["labels"][k] for k in keys)), uid,
                            loc["messages"]["undo_gone"] if gone else "") for uid, keys, gone in done]
    return _msg(lang, "undo_done", what="; ".join(parts))


def _unclear_u(lang, found, choices):
    """A u: without #id and no obvious unit: save nothing, hand over the lines to pick from."""
    text = next((b for k, _, b, _ in found if k == "unchecked"), "")
    if not choices:
        return {"systemMessage": _msg(lang, "u_nothing_open")}
    rows = ["  u: #%s %s   (%s)" % (u["id"][-4:], text, u.get("title", "")) for u in choices]
    return {"systemMessage": _msg(lang, "u_unclear") + "\n" + "\n".join(rows)}


def _save(root, cfg, session, payload, found, request, host, lang, hold=False):
    """Save record lines. Returns (output, unit); unit is None when nothing was saved."""
    confirms = hosts.HOSTS.get(host, {}).get("confirms_source", False)
    keys = [k for k, _, _, _ in found]
    ref = next((r for _, _, _, r in found if r), None)
    seq = payload.get("_seq")
    if "unchecked" in keys and not ref and not any(k in units.OPENS_NEW for k in keys):
        unit, choices = units.pick_for_u(root, session)
        if unit is None:
            return _unclear_u(lang, found, choices), None
        missing = None
    else:
        unit, missing = units.target(root, session, keys, ref, _title(request, found), seq=seq)
    if missing:
        store.append_event(root, session, {"type": "unit_not_found", "ref": missing})
        return {"systemMessage": _msg(lang, "unit_not_found", unit=missing)}, None

    # A line aimed (#id) at work that is already done, expired or skipped is written afterwards:
    # u: and m: are marked so; a prediction cannot be written after the result.
    late = bool(ref) and (unit["status"] == "closed" or units.is_expired(unit, cfg["unit_expiry"]) or
                          (unit.get("lines") and unit["lines"][0]["key"] == "skip"))
    if late and "predict" in keys:
        return {"systemMessage": L.locale(lang)["flow"]["p_after_result"].format(short=unit["id"][-4:])}, None
    prompt_id = payload.get("prompt_id")
    ts = store.iso(store.now())
    source = "unverified" if confirms else "unconfirmable"
    had = {l["key"] for l in unit.get("lines", [])}
    fresh = not unit.get("lines")
    save_id = secrets.token_hex(4)  # what `hyb undo` takes back: two saves can share a second
    records = []
    for k, lg, body, _ in found:
        rec = {"key": k, "text": body, "lang": lg, "ts": ts, "prompt_id": prompt_id,
               "source": source, "host": host, "save": save_id}
        if late:
            rec["retro"] = True
        if k in INJECT_RECEIPT_KEYS and k in had:
            # A second p:/o: in the same unit is a revision; the first one stays the original.
            rec["revision"] = True
            rec["after_challenge"] = bool(unit.get("challenged_at"))
        records.append(rec)
    closed = units.add_lines(root, unit, records)
    remember_save(root, session, payload, unit, save_id, keys, fresh, closed, late)

    transcript = payload.get("transcript_path")
    if prompt_id and confirms:
        try:
            offset = os.path.getsize(transcript) if transcript else 0
        except OSError:
            offset = 0
        before = store.load_session(root, session).get("pending", {}).get(prompt_id) or {}
        ids = before.get("units") or ([before["unit"]] if before.get("unit") else [])
        store.add_pending(root, session, prompt_id, {"units": ids + [unit["id"]], "transcript_path": transcript,
                                                     "offset": offset, "ts": ts, "attempts": 0})
    store.append_event(root, session, {"type": "lines_saved", "unit": unit["id"],
                                       "prompt_id": prompt_id, "keys": keys, "closed": closed})

    loc = L.locale(lang)
    labels = ", ".join(dict.fromkeys(loc["labels"][k] for k in keys))
    message = _msg(lang, "saved", labels=labels, unit=unit["id"], title=unit["title"]) + (
        loc["messages"]["closed"] if closed and "unchecked" in keys else "")
    inject = []
    if any(k in INJECT_RECEIPT_KEYS for k in keys) and not hold:  # with c:, the challenge comes first
        inject.append(_msg(lang, "inject_receipt", unit=unit["id"]))
        inject.append(_msg(lang, "inject_factcheck"))
    if "understanding" in keys:
        inject.append(_msg(lang, "inject_understanding"))
    return _out(message, "\n\n".join(inject) or None), unit


def challenge_request(root, session, ref, focus, unit, lang):
    """Build the challenge for a unit's latest p:/o: lines. Returns (output, unit or None)."""
    if unit is None:
        unit = units.find(root, ref) if ref else units.latest_open(root, session)
    latest = {}
    for line in (unit or {}).get("lines", []):
        if line["key"] in INJECT_RECEIPT_KEYS:
            latest[line["key"]] = line  # the most recent version of each
    wanted = {"p": "predict", "o": "otherwise"}.get(focus.strip().lower())
    if wanted:
        latest = {k: v for k, v in latest.items() if k == wanted}
        focus = ""
    if not latest:
        return {"systemMessage": _msg(lang, "no_challenge_target")}, None
    loc = L.locale(lang)
    quoted = "\n".join("- %s: %s" % (loc["labels"][k], latest[k]["text"]) for k in INJECT_RECEIPT_KEYS
                       if k in latest)
    angle = loc["messages"]["challenge_focus"].format(focus=focus) if focus else ""
    context = _msg(lang, "inject_challenge", lines=quoted, focus=angle)
    unit["challenged_at"] = store.iso(store.now())
    unit["challenged_seq"] = store.load_session(root, session).get("seq")
    store.save_unit(root, unit)
    store.append_event(root, session, {"type": "challenge", "unit": unit["id"], "focus": focus or wanted})
    message = _msg(lang, "challenge_saved", unit=unit["id"], short=unit["id"][-4:])
    return _out(message, context), unit


def _challenge(root, session, procedures, unit, lang):
    ref = next((r for _, _, _, r in procedures if r), None)
    focus = next((b for _, _, b, _ in procedures if b), "")
    out, _ = challenge_request(root, session, ref, focus, unit, lang)
    return out


def _reminder(root, cfg, session):
    """Repeat the receipt layout on later turns while this session's prediction is still open,
    until a receipt for it is seen (Claude) or MAX_REMINDERS turns have passed (any host)."""
    mine = [e for e in store.load_open_index(root) if e.get("session") == session]
    if not mine:
        return None
    unit = store.load_unit(root, max(mine, key=lambda e: e["opened_at"])["id"])
    if not unit or unit.get("receipt_at") or unit.get("reminders", 0) >= MAX_REMINDERS or \
            units.is_expired(unit, cfg["unit_expiry"]) or \
            not any(l["key"] in INJECT_RECEIPT_KEYS for l in unit.get("lines", [])):
        return None
    unit["reminders"] = unit.get("reminders", 0) + 1
    store.save_unit(root, unit)
    return _out(None, _msg(cfg["language"], "inject_reminder", unit=unit["id"]))


def _daily_notice(root, cfg, session, writing=False):
    """Once per session per day, on its first message, a line for the user (not the agent): the work still
    open, or with nothing open, how long since the last line. herdr sessions live for days, so "per day"."""
    now = store.now()
    today = now.date().isoformat()
    state = store.load_session(root, session)
    if state.get("notice_day") == today:
        return None
    state["notice_day"] = today
    store.write_json(store.session_path(root, session), state)
    lang = cfg["language"]
    limit = datetime.timedelta(days=cfg["unit_expiry"])
    live = [e for e in store.load_open_index(root)
            if now - datetime.datetime.fromisoformat(e["opened_at"]) <= limit and
            not units.is_skip(store.load_unit(root, e["id"]))]  # a skip needs no u: (older .hyb folders)
    if live:
        oldest = min(live, key=lambda e: e["opened_at"])
        unit = store.load_unit(root, oldest["id"]) or {}
        days = (now - datetime.datetime.fromisoformat(oldest["opened_at"])).days
        return {"systemMessage": _msg(lang, "notice_open", n=len(live), unit=oldest["id"], short=oldest["id"][-4:],
                                      title=unit.get("title", ""), days=days,
                                      line=u_line(root, session, unit, lang) if unit else "u:")}
    quiet = (now - store.last_line_time(root, cfg)).days
    if not writing and cfg.get("idle_check") and quiet >= cfg["idle_check"]:  # a line now is the answer
        store.append_event(root, session, {"type": "idle_asked", "days": quiet})
        return {"systemMessage": _msg(lang, "notice_quiet", days=quiet)}
    return None


def _nudge_in_full(root, cfg, session, kinds):
    """For each nudge about to be sent ("p", "m"): the full text the first time in a session, after a mode
    change, and every NUDGE_FULL_EVERY messages; a short pointer back to it in between, so a long session does
    not collect the same paragraph every turn. Repeating it now and then keeps it in reach after the host
    compacts the chat. Only a text actually sent in full counts as sent."""
    if cfg.get("mode") not in ("nudge", "strict"):
        return dict.fromkeys(kinds, True)
    state = store.load_session(root, session)
    seq, sent = state.get("seq", 0), state.get("nudge_full") or {}
    full = {}
    for kind in kinds:
        last = sent.get(kind) or {}
        full[kind] = not (last.get("mode") == cfg["mode"] and
                          0 <= seq - last.get("seq", -NUDGE_FULL_EVERY) < NUDGE_FULL_EVERY)
        if full[kind]:
            sent[kind] = {"seq": seq, "mode": cfg["mode"]}
    if any(full.values()):
        state["nudge_full"] = sent
        store.write_json(store.session_path(root, session), state)
    return full


def _nudge_m(cfg, full=True):
    """Ask the agent to invite an m: when it stops for the user's go-ahead on an important proposal (it
    decides which), the moment the user is about to accept something."""
    if cfg.get("mode") not in ("nudge", "strict"):
        return None
    return _out(None, _msg(cfg["language"], "inject_nudge_m" + ("" if full else "_short")))


def _nudge(cfg, full=True):
    """Ask the agent to ask for a line before work the user will judge (it decides which). In strict mode
    "go ahead" is not enough, and the tool hook below holds the experiment command itself."""
    name = {"nudge": "inject_nudge", "strict": "inject_nudge_strict"}.get(cfg.get("mode"))
    return _out(None, _msg(cfg["language"], name + ("" if full else "_short"))) if name else None


# hyb's own controls and records: in strict mode only the user changes them
HYB_CONTROL = re.compile(r"\bhyb\b[^\n;&|]*\b(mode|off|on|resume|idle|undo)\b")
# Leaving .hyb/ out of a search is what the receipt layout asks for (`rg -g '!.hyb/**'`): not a change.
HYB_EXCLUDED = re.compile(r"""(['"]?!['"]?\.?/?\.hyb\S*|--exclude(-dir)?[= ]\S*\.hyb\S*|-not\s+-path\s+\S*\.hyb\S*|"""
                          r""":\(exclude\)\S*\.hyb\S*|:!\S*\.hyb\S*|-prune)""")
HYB_WRITE = re.compile(r"(^|[\s;&|(`])(rm|rmdir|mv|cp|tee|touch|chmod|chown|truncate|dd|ln|unlink|rsync|install|"
                       r"sed\s+-i|perl\s+-p?i|git\s+(rm|checkout|restore|clean|mv))\b|>|python\d?(\.\d+)?\s+-c")


def _changes_hyb(command):
    """Could this shell command change .hyb/? Reading or excluding it is fine; writing is the user's."""
    rest = HYB_EXCLUDED.sub(" ", command)
    return bool(re.search(r"\.hyb\b", rest)) and bool(HYB_WRITE.search(rest))


def _has_line(root, cfg, session):
    """Did the user write a p: or s: in this message or the one before (one question back from the agent)?
    A p: the user has not finished yet (no u:) also covers a few more messages: getting a run to start often
    takes several tries (a path, OOM, an argument), and that is still the same experiment. Not "until the
    receipt": agents report a failed run in the receipt layout too (seen live). Counted in messages, with a
    cap: one line used to open the gate for the whole session."""
    state = store.load_session(root, session)
    at = state.get("line_seq")
    if at is None:
        return False
    gap = state.get("seq", 0) - at
    if 0 <= gap <= 1:
        return True
    unit = store.load_unit(root, state["line_unit"]) if state.get("line_unit") else None
    return bool(unit) and 0 <= gap <= STRICT_DEBUG_MESSAGES and unit["status"] == "open" and \
        any(l["key"] == "predict" for l in unit.get("lines", []))


def pre_tool_use(payload):
    """strict mode: hold an experiment command until the user has written a line, and keep hyb's own
    controls and records out of the agent's hands. Other modes: nothing."""
    root = store.find_root(payload.get("cwd") or os.getcwd())
    if root is None:
        return None
    cfg = store.load_config(root)
    if cfg.get("mode") != "strict" or cfg.get("paused"):
        return None
    lang = cfg["language"]
    tool_input = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    path = tool_input.get("file_path") or tool_input.get("notebook_path") or tool_input.get("path") or ""
    if isinstance(path, str) and path and os.path.abspath(os.path.join(root, path)).startswith(store.hyb_dir(root)):
        return {"deny": _msg(lang, "strict_protect")}
    command = tool_input.get("command") or tool_input.get("cmd") or ""
    if isinstance(command, list):
        command = " ".join(str(c) for c in command)
    if not isinstance(command, str) or not command.strip():
        return None
    if HYB_CONTROL.search(command) or _changes_hyb(command):
        return {"deny": _msg(lang, "strict_protect")}
    session = payload.get("session_id") or "nosession"
    if any(re.search(p, command) for p in cfg["strict_commands"]) and not _has_line(root, cfg, session):
        store.append_event(root, session, {"type": "strict_held", "command": command[:200]})
        return {"deny": _msg(lang, "strict_block")}
    return None


def _with_reply(payload):
    """Antigravity gives no reply text, only its transcript: read it, but only inside a hyb project."""
    if payload.get("last_assistant_message") or not payload.get("reply_transcript"):
        return payload
    return dict(payload, last_assistant_message=hosts.antigravity_last_reply(payload["reply_transcript"]))


def u_line(root, session, unit, lang):
    """The u: line to copy for this unit: with #id only when a plain u: would not land on it here."""
    meaning = L.locale(lang)["messages"]["u_meaning"]
    obvious, _ = units.pick_for_u(root, session)
    return "u: " + meaning if obvious and obvious["id"] == unit["id"] else "u: #%s %s" % (unit["id"][-4:], meaning)


def _receipt_hint(root, checks, payload):
    """After a receipt: the line the user writes once they have read the result (nothing to remember)."""
    marks = probe.MARK.findall(payload.get("last_assistant_message") or "")
    unit = store.load_unit(root, marks[-1]) if checks is not None and marks else None
    if not unit or unit["status"] != "open" or any(l["key"] == "unchecked" for l in unit.get("lines", [])):
        return None
    lang = store.load_config(root)["language"]
    line = u_line(root, payload.get("session_id") or "nosession", unit, lang)
    return {"systemMessage": _msg(lang, "receipt_seen", short=unit["id"][-4:], line=line)}


def stop(payload):
    """Confirm the source of lines saved earlier in this session, and note any receipt. The only output is
    a line for the user after a receipt."""
    root = store.find_root(payload.get("cwd") or os.getcwd())
    if root is None:
        return None
    session = payload.get("session_id") or "nosession"
    payload = _with_reply(payload)
    hint = None
    try:
        checks = probe.record_receipt(root, session, payload)  # before the early return: any turn
        hint = _receipt_hint(root, checks, payload)
        probe.record_nudge(root, session, payload)
    except Exception as exc:  # the record-only probe must never cost the source check below
        try:
            store.append_event(root, session, {"type": "hook_error", "event": "Stop/probe", "error": repr(exc)})
        except Exception:
            pass
    try:
        pending = store.load_session(root, session).get("pending", {})
        if not pending:
            return hint
        done = []
        for prompt_id, info in list(pending.items()):
            origin = provenance.lookup_origin(info.get("transcript_path") or payload.get("transcript_path"),
                                              prompt_id, info.get("offset", 0))
            if origin is None and info.get("attempts", 0) + 1 < MAX_STOP_ATTEMPTS:
                info["attempts"] = info.get("attempts", 0) + 1
                store.add_pending(root, session, prompt_id, info)
                continue
            source = provenance.source_from_origin(origin)
            ids = info.get("units") or [info["unit"]]
            for uid in ids:
                units.set_source(root, uid, prompt_id, source)
            store.append_event(root, session, {"type": "source_" + source, "prompt_id": prompt_id,
                                               "unit": ids[-1], "units": ids,
                                               "origin_kind": (origin or {}).get("kind")})
            done.append(prompt_id)
        if done:
            store.pop_pending(root, session, done)
    except Exception as exc:
        try:
            store.append_event(root, session, {"type": "hook_error", "event": "Stop", "error": repr(exc)})
        except Exception:
            pass
    return hint


def handle(host, event, raw):
    """Run the handler for a host's event and return what to print (None = nothing)."""
    event = event or raw.get("hook_event_name") or raw.get("hookEventName")
    if host == "auto":
        host = hosts.detect(event, raw)
    kind = hosts.kind_of(host, event)
    out = None
    try:
        payload = hosts.normalize(host, raw, kind) if kind else None
        if payload is not None:
            if kind == "prompt":
                out = user_prompt_submit(payload, host=host)
            elif kind == "stop":
                out = stop(payload)
            elif kind == "tool":
                out = pre_tool_use(payload)
    except Exception:
        out = None
    if host not in hosts.HOSTS:
        return None
    return hosts.render(host, kind, out)
