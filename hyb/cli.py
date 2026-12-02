"""`hyb` command line.

  hyb hook <agent> <event>     read a hook payload on stdin, print the hook output (always exit 0)
  hyb init [--handle H] [--lang ko]
  hyb p|o|m|u|s TEXT [--unit ID]   record a line from the terminal (no hook needed)
  hyb report [--days N]
  hyb help [--lang L]
  hyb tutorial [NAME] [--lang L] [--sandbox]
  hyb update                   update the Claude Code plugin (runs Claude Code's own updater)
"""

import argparse
import contextlib
import io
import json
import os
import secrets
import sys
import tempfile

from . import hooks, report, store, units
from . import lines as L

_HERE = os.path.dirname(os.path.abspath(__file__))
TUTORIAL_DIR = os.path.join(_HERE, "tutorials")
PLUGIN_ROOT = os.path.dirname(_HERE)


def _project_root(cwd):
    """Git top level if inside a repository, else cwd."""
    path = os.path.abspath(cwd)
    probe = path
    while True:
        git = os.path.join(probe, ".git")
        # A real repository has .git/HEAD (or a .git file in a worktree); a stray empty .git folder,
        # such as one someone left in /tmp, must not pull .hyb/ up there.
        if os.path.isfile(git) or os.path.isfile(os.path.join(git, "HEAD")):
            return probe
        parent = os.path.dirname(probe)
        if parent == probe:
            return path
        probe = parent


def cmd_hook(args):
    try:
        raw = "" if sys.stdin.isatty() else sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        if not isinstance(payload, dict):
            payload = {}
        out = hooks.handle(args.agent, args.event, payload)
        if out is not None:
            print(json.dumps(out, ensure_ascii=False))
    except Exception:
        pass  # a hook must never block the agent
    return 0


def cmd_init(args):
    root = _project_root(os.getcwd())
    cfg, created = store.init(root, handle=args.handle, language=args.lang or "en")
    msg = L.locale(cfg["language"])["cli"]["init_done" if created else "init_exists"]
    print(msg.format(path=store.hyb_dir(root), since=cfg["since"]))
    if not created and args.lang and args.lang != cfg["language"]:  # `hyb init --lang ko` again switches
        cfg["language"] = args.lang
        store.save_config(root, cfg)
        print(L.locale(args.lang)["cli"]["lang_changed"])
    return 0


def cmd_line(args):
    root = store.find_root(os.getcwd())
    if root is None:
        print(L.locale(L.env_lang())["cli"]["no_hyb"].format(cwd=os.getcwd()), file=sys.stderr)
        return 1
    cfg = store.load_config(root)
    loc = L.locale(cfg["language"])
    if cfg.get("paused"):  # the same answer as in the chat: off means nothing is recorded (and nothing opened)
        print(loc["messages"]["paused"], file=sys.stderr)
        return 1
    key = L.SHORTCUTS[args.cmd]
    text = " ".join(args.text)
    session = "cli"
    if key == "unchecked" and not args.unit:  # the same rule as in the chat: never guessed
        unit, choices = units.pick_for_u(root, session)
        if unit is None:
            print(hooks._unclear_u(cfg["language"], [(key, None, text, None)], choices)["systemMessage"],
                  file=sys.stderr)
            return 1
        missing = None
    else:
        unit, missing = units.target(root, session, [key], args.unit, text[:40])
    if missing:
        print(loc["messages"]["unit_not_found"].format(unit=missing), file=sys.stderr)
        return 1
    save_id = secrets.token_hex(4)
    fresh = not unit.get("lines")
    record = {"key": key, "text": text, "lang": None, "ts": store.iso(store.now()),
              "prompt_id": None, "source": "cli", "save": save_id}
    closed = units.add_lines(root, unit, [record])
    hooks.remember_save(root, session, {}, unit, save_id, [key], fresh, closed)
    store.touch_last_line(root)
    store.append_event(root, session, {"type": "lines_saved", "unit": unit["id"], "keys": [key],
                                       "closed": closed, "via": "cli"})
    print(loc["cli"]["recorded"].format(label=loc["labels"][key], unit=unit["id"],
                                        closed=loc["messages"]["closed"] if closed else ""))
    return 0


def cmd_report(args):
    root = store.find_root(os.getcwd())
    if root is None:
        print(L.locale(L.env_lang())["cli"]["no_hyb"].format(cwd=os.getcwd()), file=sys.stderr)
        return 1
    print(report.build(root, days=args.days, detail=args.detail))
    return 0


def cmd_show(args):
    root = _root_or_fail()
    if root is None:
        return 1
    print(report.show(root, args.unit, full=args.full))
    return 0


def cmd_promote(args):
    from . import flow
    root = _root_or_fail()
    if root is None:
        return 1
    text, context = flow.promote(root, args.unit, args.choices, form=args.form or "")
    print(text)
    if context:  # in a terminal there is no agent: show what it would be asked to write
        print("\n" + L.locale(store.load_config(root)["language"])["flow"]["promote_terminal"] + "\n" + context)
    return 0


def cmd_revisit(args):
    from . import flow
    root = _root_or_fail()
    if root is None:
        return 1
    print(flow.revisit(root, drop=args.unit if args.action == "drop" else None))
    return 0


def _lang(args):
    if getattr(args, "lang", None):
        return args.lang
    root = store.find_root(os.getcwd())
    return store.load_config(root)["language"] if root else L.env_lang()


def help_text(lang):
    loc = L.locale(lang)
    h = loc["help"]
    short = {key: s for s, key in L.SHORTCUTS.items()}
    rows = [(short[k] + ":", loc["prefixes"][k][0] + ":", h["when"][k]) for k in L.KEYS]
    width = max(len(r[1]) for r in rows)
    out = [h["title"]]
    out += ["  %s  %s  %s" % (s, full.ljust(width), when) for s, full, when in rows]
    out += ["  " + h["unit_ref"], "  " + h["challenge"], "", h["example_title"]]
    out += ["  " + line for line in h["example"]]
    out += ["", h["commands"]]
    return "\n".join(out)


def cmd_help(args):
    print(help_text(_lang(args)))
    return 0


def load_tutorials(lang):
    """{name: {"title", "body"}} from hyb/tutorials/<lang>.md, or None if missing."""
    path = os.path.join(TUTORIAL_DIR, lang + ".md")
    if not os.path.isfile(path):
        return None
    sections, current = {}, None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("## "):
                name, _, title = line[3:].strip().partition(" — ")
                current = name
                sections[name] = {"title": title, "body": []}
            elif current:
                sections[current]["body"].append(line.rstrip("\n"))
    return sections


def cmd_tutorial(args):
    if args.walkthrough:
        with open(os.path.join(TUTORIAL_DIR, "walkthrough.md"), encoding="utf-8") as fh:
            print(fh.read().strip())
        return 0
    lang = _lang(args)
    t = L.locale(lang)["tutorial"]
    if args.sandbox:
        path = tempfile.mkdtemp(prefix="hyb-practice-")
        store.init(path, language=lang)
        print(t["sandbox_done"].format(path=path, plugin=PLUGIN_ROOT))
        return 0
    sections = load_tutorials(lang)
    if sections is None:
        print(t["fallback"])
        sections = load_tutorials("en")
    words = args.name or []
    if len(words) == 1 and words[0] in sections:
        sec = sections[words[0]]
        print("# " + sec["title"])
        print("\n".join(sec["body"]).strip())
        return 0
    if args.chat:  # /hyb:tutorial: anything else is a research topic, and the agent writes the walkthrough
        print(help_text(lang) + "\n")
        print(t["list_title"])
        for name, sec in sections.items():
            print("  %-12s %s" % (name, sec["title"]))
        with open(os.path.join(TUTORIAL_DIR, "walkthrough.md"), encoding="utf-8") as fh:
            print("\nResearch topic from the user (may be empty): %s\n\n%s" % (" ".join(words), fh.read().strip()))
        return 0
    if not words:
        print(t["list_title"])
        for name, sec in sections.items():
            print("  %-12s %s" % (name, sec["title"]))
        return 0
    print(t["unknown"].format(name=" ".join(words)), file=sys.stderr)
    return 1
    print("# " + sec["title"])
    print("\n".join(sec["body"]).strip())
    return 0


def _root_or_fail():
    root = store.find_root(os.getcwd())
    if root is None:
        print(L.locale(L.env_lang())["cli"]["no_hyb"].format(cwd=os.getcwd()), file=sys.stderr)
    return root


def cmd_challenge(args):
    """For hosts without hooks and for /hyb:challenge: print the challenge for the agent."""
    root = _root_or_fail()
    if root is None:
        return 1
    lang = store.load_config(root)["language"]
    out, unit = hooks.challenge_request(root, args.session or "cli", args.unit, " ".join(args.focus), None, lang)
    if unit is None:
        print(out["systemMessage"], file=sys.stderr)
        return 1
    print(L.locale(lang)["cli"]["challenge_cli"])
    print(out["hookSpecificOutput"]["additionalContext"])
    return 0


def _switch(root, cfg, off, event):
    cfg["paused"] = store.iso(store.now()) if off else None
    store.save_config(root, cfg)
    store.append_event(root, "cli", event)
    t = L.locale(cfg["language"])["cli"]
    print(t["off_done" if off else "on_done"].format(mode=cfg["mode"]))


def cmd_off(args):
    """Turn hyb off in this project. The mode is kept, so `hyb on` comes back to it."""
    root = _root_or_fail()
    if root is None:
        return 1
    _switch(root, store.load_config(root), True, {"type": "off", "reason": " ".join(args.reason)})
    return 0


def cmd_on(args):
    root = _root_or_fail()
    if root is None:
        return 1
    _switch(root, store.load_config(root), False, {"type": "on"})
    return 0


def cmd_idle(args):
    root = _root_or_fail()
    if root is None:
        return 1
    cfg = store.load_config(root)
    reason = " ".join(args.reason)
    if args.answer == "stop":  # the same as `hyb off "reason"`
        _switch(root, cfg, True, {"type": "idle_stop", "reason": reason})
        return 0
    store.append_event(root, "cli", {"type": "idle_" + args.answer, "reason": reason})
    print(L.locale(cfg["language"])["cli"]["idle_%s_done" % args.answer])
    return 0


def cmd_undo(args):
    """Take back the lines the last message saved (from a terminal: the project's last save)."""
    root = _root_or_fail()
    if root is None:
        return 1
    print(hooks.undo(root, args.session or None))
    return 0


def cmd_version(args):
    from . import __version__
    print("hyb " + __version__)
    return 0


def cmd_mode(args):
    root = _root_or_fail()
    if root is None:
        return 1
    cfg = store.load_config(root)
    if args.mode:
        cfg["mode"] = args.mode
        store.save_config(root, cfg)
        store.append_event(root, "cli", {"type": "mode", "mode": args.mode})
    t = L.locale(cfg["language"])["cli"]
    print((t["mode_off"] if cfg.get("paused") else t["mode_now"]).format(mode=cfg["mode"]))
    return 0


def cmd_update(args):
    """Run Claude Code's own plugin updater for hyb. Codex and Antigravity: print the steps only."""
    import shutil
    import subprocess
    t = L.locale(_lang(args))["cli"]
    with open(os.path.join(PLUGIN_ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8") as fh:
        market = json.load(fh)["name"]
    if not shutil.which("claude"):
        print(t["update_no_claude"], file=sys.stderr)
        print(t["update_others"].format(market=market))
        return 1
    for cmd in (["claude", "plugin", "marketplace", "update", market],
                ["claude", "plugin", "update", "hyb@" + market]):
        print(t["update_running"].format(cmd=" ".join(cmd)), flush=True)
        try:
            code = subprocess.run(cmd, stdin=subprocess.DEVNULL, timeout=180).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
        if code != 0:
            print(t["update_failed"].format(code=code), file=sys.stderr)
            return 1
    print(t["update_done"])
    print(t["update_others"].format(market=market))
    return 0


def cmd_install(args):
    from . import install
    lang = _lang(args)
    t = L.locale(lang)["install"]
    if args.host == "claude":
        print(t["claude"])
        return 0
    if "plugin_" + args.host in t and not args.write:
        print(t["plugin_" + args.host].format(repo=PLUGIN_ROOT) + "\n")
    try:
        path, changed, backup = install.install(args.host, args.scope, os.getcwd(), write=args.write)
    except install.BadConfig as exc:
        print(t["bad_config"].format(error=exc), file=sys.stderr)
        return 1
    if not changed:
        print(t["already"].format(path=path))
    elif not args.write:
        adding = {event: install.entry(args.host, event) for event in changed}
        print(t["plan"].format(path=path, entry=json.dumps(adding, ensure_ascii=False, indent=2)))
    else:
        print(t["written"].format(path=path, backup=backup or "-"))
    return 0


def build_parser():
    from . import __version__
    parser = argparse.ArgumentParser(prog="hyb", description="harness-your-brain")
    parser.add_argument("--version", action="version", version="hyb " + __version__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("hook", help="run as an agent hook")
    p.add_argument("agent")
    p.add_argument("event")
    p.set_defaults(fn=cmd_hook)

    p = sub.add_parser("init", help="start using hyb in this project (again with --lang to switch language)")
    p.add_argument("--handle", default="")
    p.add_argument("--lang", default=None, choices=L.LANGS)
    p.set_defaults(fn=cmd_init)

    for short in L.SHORTCUTS:
        p = sub.add_parser(short, help="record a %s line" % L.SHORTCUTS[short])
        p.add_argument("text", nargs="+")
        p.add_argument("--unit", default=None)
        p.set_defaults(fn=cmd_line)

    p = sub.add_parser("report", help="what was recorded")
    p.add_argument("--days", type=int, default=None)
    p.add_argument("--detail", action="store_true", help="counts by source and receipt totals")
    p.set_defaults(fn=cmd_report)

    p = sub.add_parser("show", help="one unit in full: your lines, their source, the agent's receipts")
    p.add_argument("unit", nargs="?", default=None)
    p.add_argument("--full", action="store_true", help="also print each receipt's text")
    p.set_defaults(fn=cmd_show)

    p = sub.add_parser("promote", help="before a result goes into a paper or slides: decide each limit")
    p.add_argument("unit", nargs="?", default=None)
    p.add_argument("choices", nargs="*", help="1:state 2:omit:\"why\" 3:hold")
    p.add_argument("--form", default="", help="how to write it: two slide bullets, a LaTeX caption, …")
    p.set_defaults(fn=cmd_promote)

    p = sub.add_parser("revisit", help="a few deferred items at a time")
    p.add_argument("action", nargs="?", choices=["drop"])
    p.add_argument("unit", nargs="?", default=None)
    p.set_defaults(fn=cmd_revisit)

    p = sub.add_parser("help", help="the lines and shortcuts at a glance")
    p.add_argument("--lang", default=None, choices=L.LANGS)
    p.set_defaults(fn=cmd_help)

    p = sub.add_parser("tutorial", help="walk through one task with example lines")
    p.add_argument("name", nargs="*")
    p.add_argument("--chat", action="store_true", help="for /hyb:tutorial: other words are a research topic")
    p.add_argument("--lang", default=None, choices=L.LANGS)
    p.add_argument("--sandbox", action="store_true", help="make a throwaway practice folder")
    p.add_argument("--walkthrough", action="store_true", help="print the instructions an agent follows for a topic")
    p.set_defaults(fn=cmd_tutorial)

    p = sub.add_parser("challenge", help="ask the agent for the other side of your p:/o:")
    p.add_argument("focus", nargs="*")
    p.add_argument("--unit", default=None)
    p.add_argument("--session", default=None, help="the chat session (slash commands pass it)")
    p.set_defaults(fn=cmd_challenge)

    p = sub.add_parser("idle", help="answer hyb's question after a quiet stretch")
    p.add_argument("answer", choices=["stop", "slipped"])
    p.add_argument("reason", nargs="*")
    p.set_defaults(fn=cmd_idle)

    p = sub.add_parser("mode", help="nudge (the agent asks for a p: before work you will judge) or quiet")
    p.add_argument("mode", nargs="?", choices=["quiet", "nudge", "strict"])
    p.set_defaults(fn=cmd_mode)

    p = sub.add_parser("off", help="turn hyb off in this project (it keeps the mode for `hyb on`)")
    p.add_argument("reason", nargs="*")
    p.set_defaults(fn=cmd_off)

    for name in ("on", "resume"):
        p = sub.add_parser(name, help="turn hyb back on in this project, in the mode it had")
        p.set_defaults(fn=cmd_on)

    p = sub.add_parser("update", help="update the Claude Code plugin (runs Claude Code's own updater)")
    p.add_argument("--lang", default=None, choices=L.LANGS)
    p.set_defaults(fn=cmd_update)

    p = sub.add_parser("undo", help="take back the lines your last message saved")
    p.add_argument("--session", default=None, help="the chat session (slash commands pass it)")
    p.set_defaults(fn=cmd_undo)

    p = sub.add_parser("version", help="which hyb is running")
    p.set_defaults(fn=cmd_version)

    p = sub.add_parser("install", help="add hyb's hook to another agent's config (dry run unless --write)")
    p.add_argument("host", choices=sorted(["claude", "codex", "gemini", "antigravity"]))
    p.add_argument("--scope", choices=["user", "project"], default="user")
    p.add_argument("--write", action="store_true")
    p.add_argument("--lang", default=None, choices=L.LANGS)
    p.set_defaults(fn=cmd_install)

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.fn(args)


def usage(name):
    """One command's usage line, e.g. `usage: hyb mode [{quiet,nudge,strict}]`."""
    sub = next(a for a in build_parser()._actions if isinstance(a, argparse._SubParsersAction))
    return sub.choices[name].format_usage().strip()


def parses(argv):
    """True if argv is valid `hyb` grammar. Used to tell a typed command from an ordinary prompt."""
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            build_parser().parse_args(argv)
        return True
    except SystemExit:  # argparse exits on bad input; not an Exception subclass
        return False


def run_captured(argv, cwd):
    """Run a `hyb` command as if from `cwd` and return (exit code, everything it printed)."""
    buf, here = io.StringIO(), os.getcwd()
    try:
        os.chdir(cwd)
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try:
                code = main(argv)
            except SystemExit as exc:
                code = exc.code
    finally:
        os.chdir(here)
    return code, buf.getvalue()
