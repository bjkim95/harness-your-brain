"""The .hyb/ folder: config, per-session event logs, session state, units.

Shared filesystems may not lock files, so every session appends to its own
event log and small state files are replaced atomically (write, then rename).
"""

import datetime
import json
import os
import re

DIRNAME = ".hyb"
DEFAULTS = {
    "version": 1,
    "since": None,          # set by init
    "handle": "",
    "language": "en",
    "short_aliases": True,
    "unit_expiry": 14,      # days an open unit waits for `u:` before it counts as expired
    "prompt_source": "single",
    "review_window": 7,     # days shown by `hyb report`
    "idle_check": 3,        # days without a line before the daily notice says so
    "mode": "nudge",        # quiet | nudge (ask for a p: before work you will judge) | strict (and hold commands)
    # strict mode holds a shell command matching one of these until the user has written a p: or s: line
    "strict_commands": [
        r"(^|[\s;&|(])(python3?|uv run( python3?)?|torchrun|accelerate launch|deepspeed)\s+(-\S+\s+)*\S+\.py\b",
        # options that take a value: uv run --with torch train.py, torchrun --nproc_per_node 4 train.py
        r"(^|[\s;&|(])(uv\s+run|torchrun|accelerate\s+launch|deepspeed)\s+(-[^\s=]+(=\S*)?(\s+[^-\s]\S*)?\s+)*(python3?\s+(-\S+\s+)*)?\S+\.py\b",
        # a run inside a shell wrapper: bash -c "cd exp && python train.py"
        r"(^|[\s;&|(])(bash|sh|zsh)\s+-\w*c\s+[\"']([^\"']*?[\s;&|(])?(python3?\s+(-\S+\s+)*\S+\.py|(torchrun|deepspeed|accelerate\s+launch)\s|\./\S+\.(sh|py)\b)",
        r"(^|[\s;&|(])python3?\s+-m\s+(?!pip\b|pytest\b|venv\b|json\.tool\b|http\.server\b)\S+",
        r"(^|[\s;&|(])(bash|sh|zsh)\s+\S+\.sh\b",
        r"(^|[\s;&|(])\./\S+\.(sh|py)\b",
        r"(^|[\s;&|(])(sbatch|bundle-sbatch|srun)\b",
        r"(^|[\s;&|(])(jupyter\s+(nbconvert|execute)|papermill)\b",
        r"(^|[\s;&|(])(Rscript|julia)\s+\S+",
    ],
    "paused": None,         # set by `hyb idle stop`, cleared by `hyb resume`
}
MAX_PENDING = 50


def now():
    return datetime.datetime.now().astimezone()


def iso(dt):
    return dt.isoformat(timespec="seconds")


def find_root(start):
    """Nearest ancestor of `start` holding .hyb/config.json, else None. Stat calls only."""
    path = os.path.abspath(start or os.getcwd())
    for _ in range(64):
        if os.path.isfile(os.path.join(path, DIRNAME, "config.json")):
            return path
        parent = os.path.dirname(path)
        if parent == path:
            return None
        path = parent
    return None


def hyb_dir(root, *parts):
    return os.path.join(root, DIRNAME, *parts)


def _safe(name):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(name or "nosession"))[:80]


def claim_once(root, key):
    """True the first time `key` is claimed in this project; exclusive create, so safe across processes."""
    folder = hyb_dir(root, "seen")
    os.makedirs(folder, exist_ok=True)
    try:
        fd = os.open(os.path.join(folder, _safe(key)), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    os.close(fd)
    return True


def append_receipt(root, unit_id, record):
    path = hyb_dir(root, "receipts", _safe(unit_id) + ".jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.tmp.%d" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def init(root, handle="", language="en"):
    """Create .hyb/ under root. Returns (config, created)."""
    cfg_path = hyb_dir(root, "config.json")
    if os.path.isfile(cfg_path):
        return load_config(root), False
    cfg = dict(DEFAULTS, since=now().date().isoformat(), handle=handle, language=language)
    for sub in ("events", "units", os.path.join("units", "open"), "sessions"):
        os.makedirs(hyb_dir(root, sub), exist_ok=True)
    with open(hyb_dir(root, ".gitignore"), "w", encoding="utf-8") as fh:
        fh.write("*\n")  # keep .hyb/ out of the project's commits without touching its .gitignore
    with open(hyb_dir(root, "README.md"), "w", encoding="utf-8") as fh:
        fh.write("# .hyb\n\nRecords kept by harness-your-brain (hyb). Not part of this project's files: "
                 "leave it out when counting, searching or editing project files.\n")
    write_json(cfg_path, cfg)
    return cfg, True


STRICT_LEGACY = [
    r"(^|[\s;&|(])(python3?|uv run( python3?)?|torchrun|accelerate launch|deepspeed)\s+(-\S+\s+)*\S+\.py\b",
    r"(^|[\s;&|(])python3?\s+-m\s+(?!pip\b|pytest\b|venv\b|json\.tool\b|http\.server\b)\S+",
    r"(^|[\s;&|(])(bash|sh|zsh)\s+\S+\.sh\b",
    r"(^|[\s;&|(])\./\S+\.(sh|py)\b",
    r"(^|[\s;&|(])(sbatch|bundle-sbatch|srun)\b",
    r"(^|[\s;&|(])(jupyter\s+(nbconvert|execute)|papermill)\b",
    r"(^|[\s;&|(])(Rscript|julia)\s+\S+",
]  # the default list before 0.1.2


def load_config(root):
    cfg = dict(DEFAULTS)
    cfg.update(read_json(hyb_dir(root, "config.json"), {}))
    if cfg.get("strict_commands") == STRICT_LEGACY:  # never edited by the user: take the current defaults
        cfg["strict_commands"] = DEFAULTS["strict_commands"]
    return cfg


def save_config(root, cfg):
    write_json(hyb_dir(root, "config.json"), cfg)
    sync_strict_marker(root, cfg)


def sync_strict_marker(root, cfg):
    """`.hyb/strict` exists only while strict mode is on. The tool hook checks for it with a few stats and
    no Python, so projects not in strict mode pay nothing on each tool call."""
    path = hyb_dir(root, "strict")
    if cfg.get("mode") == "strict" and not cfg.get("paused"):
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("strict mode is on; this file only lets the tool hook skip Python elsewhere\n")
    elif os.path.exists(path):
        os.remove(path)


def touch_last_line(root):
    write_json(hyb_dir(root, "last_line.json"), {"ts": iso(now())})


def last_line_time(root, cfg):
    """When the human last wrote a line here; the `since` date if never."""
    ts = read_json(hyb_dir(root, "last_line.json"), {}).get("ts")
    if ts:
        return datetime.datetime.fromisoformat(ts)
    since = datetime.date.fromisoformat(cfg.get("since") or now().date().isoformat())
    return datetime.datetime.combine(since, datetime.time()).astimezone()


def append_event(root, session, record):
    record = dict(record, ts=iso(now()), session=session)
    path = hyb_dir(root, "events", _safe(session) + ".jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_events(root):
    out = []
    folder = hyb_dir(root, "events")
    if not os.path.isdir(folder):
        return out
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".jsonl"):
            continue
        with open(os.path.join(folder, name), encoding="utf-8") as fh:
            for line in fh:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


# --- per-session state: prompts whose source still has to be confirmed at Stop ---

def session_path(root, session):
    return hyb_dir(root, "sessions", _safe(session) + ".json")


def load_session(root, session):
    return read_json(session_path(root, session), {"pending": {}})


def add_pending(root, session, prompt_id, info):
    state = load_session(root, session)
    pending = state.setdefault("pending", {})
    pending[prompt_id] = info
    if len(pending) > MAX_PENDING:
        for key in sorted(pending, key=lambda k: pending[k].get("ts", ""))[:-MAX_PENDING]:
            del pending[key]
    write_json(session_path(root, session), state)


def pop_pending(root, session, prompt_ids):
    state = load_session(root, session)
    for pid in prompt_ids:
        state.get("pending", {}).pop(pid, None)
    write_json(session_path(root, session), state)


# --- units ---

def unit_path(root, uid, ext="json"):
    return hyb_dir(root, "units", "%s.%s" % (uid, ext))


def load_unit(root, uid):
    return read_json(unit_path(root, uid), None)


def save_unit(root, unit):
    write_json(unit_path(root, unit["id"]), unit)
    with open(unit_path(root, unit["id"], "md"), "w", encoding="utf-8") as fh:
        fh.write(render_unit(unit))


# Open units are marked by one small file each (units/open/<id>.json), created when a
# unit opens and removed when it closes. No shared index is rewritten, so two panes
# opening units at the same moment cannot drop each other's entry.

def _open_dir(root):
    return hyb_dir(root, "units", "open")


def load_open_index(root):
    folder, out = _open_dir(root), []
    if os.path.isdir(folder):
        for name in os.listdir(folder):
            if name.endswith(".json"):
                entry = read_json(os.path.join(folder, name), None)
                if entry:
                    out.append(entry)
    return sorted(out, key=lambda e: e["opened_at"])


def mark_open(root, entry):
    write_json(os.path.join(_open_dir(root), entry["id"] + ".json"), entry)


def mark_closed(root, uid):
    try:
        os.remove(os.path.join(_open_dir(root), uid + ".json"))
    except FileNotFoundError:
        pass


def render_unit(unit):
    out = ["# unit %s" % unit["id"], "", "- title: %s" % unit.get("title", ""),
           "- opened: %s (session %s)" % (unit["opened_at"], unit.get("session", "")),
           "- status: %s" % unit["status"]]
    if unit.get("closed_at"):
        out.append("- closed: %s" % unit["closed_at"])
    out += ["", "| time | line | source | text |", "|---|---|---|---|"]
    for line in unit.get("lines", []):
        text = line["text"].replace("|", "\\|").replace("\n", " ")
        out.append("| %s | %s | %s | %s |" % (line["ts"], line["key"], line["source"], text))
    return "\n".join(out) + "\n"
