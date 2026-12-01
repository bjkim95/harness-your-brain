"""Make the script (asciicast v2) of assets/demo.gif from hyb's real output. Synthetic data only.

The project, its three run logs and compare_runs.py are made here in a temporary folder. Every `hyb` line
comes from calling hyb itself (its prompt hook, Stop hook and report) on that project. The agent's reply is
assets/demo/receipt.txt: a real Claude Code reply on the same synthetic project, shortened to fit.

    python3 assets/demo/make_demo.py --project DIR   # only the synthetic project (to get a real reply)
    python3 assets/demo/make_demo.py demo.cast       # the cast; then render it with agg (see README.md here)
"""

import datetime
import json
import math
import os
import sys
import tempfile
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

from hyb import hooks, report, store, units  # noqa: E402

COLS = 78
PROMPT = ("p: at 100 epochs each, aug beats the baseline by under 1 point\n"
          "Compare final val acc of base_100ep, aug_100ep, aug_200ep in runs/.")
U_LINE = "u: one seed per run, so +0.7 may be within seed noise"
UNIT = "261201-c1bf"  # the README's example unit
WHEN = datetime.datetime(2026, 12, 1, 10, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=9)))

# run: (epochs, last val acc, best val acc, epoch of the best). Best and last differ on purpose:
# which one to report is a decision the agent makes for you.
RUNS = {"base_100ep": (100, 76.1, 76.3, 93), "aug_100ep": (100, 76.8, 77.0, 96), "aug_200ep": (200, 79.0, 79.2, 188)}
FLOOR = {"base_100ep": 0.21, "aug_100ep": 0.38, "aug_200ep": 0.31}  # augmentation keeps the train loss higher

COMPARE = '''"""Final and best val accuracy of each run under runs/."""
import csv, glob, os

for path in sorted(glob.glob("runs/*/metrics.csv")):
    rows = list(csv.DictReader(open(path)))
    best = max(rows, key=lambda r: float(r["val_acc"]))
    print("%-11s epochs %3s  final %.1f  best %.1f (epoch %s)" % (
        os.path.basename(os.path.dirname(path)), rows[-1]["epoch"], float(rows[-1]["val_acc"]),
        float(best["val_acc"]), best["epoch"]))
'''


def make_project(root):
    """runs/<name>/metrics.csv with a smooth curve that ends at `last` and peaks at `best`."""
    for name, (epochs, last, best, peak) in RUNS.items():
        folder = os.path.join(root, "runs", name)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "metrics.csv"), "w") as fh:
            fh.write("epoch,train_loss,val_acc\n")
            for e in range(1, epochs + 1):
                # a cosine-like schedule: accuracy keeps climbing until the end of each run's own schedule
                rise = last - 30 * math.exp(-e / (epochs / 8)) - 12 * (1 - e / epochs) ** 2
                acc = best if e == peak else min(rise + 0.05 * math.sin(e), best - 0.1)
                acc = last if e == epochs else acc
                loss = (2.0 + FLOOR[name]) * math.exp(-e / (epochs / 5)) + FLOOR[name] + 0.01 * math.cos(e)
                fh.write("%d,%.4f,%.1f\n" % (e, loss, acc))
    with open(os.path.join(root, "compare_runs.py"), "w") as fh:
        fh.write(COMPARE)


def hyb_lines(root):
    """What hyb itself says at each step, from its own code, at a fixed time and unit id."""
    store.now = lambda: WHEN
    units._new_id = lambda _root: UNIT
    store.init(root, handle="", language="en")
    say = lambda text, pid: hooks.user_prompt_submit(
        {"session_id": "demo", "cwd": root, "prompt": text, "prompt_id": pid})
    saved = say(PROMPT, "m1")["systemMessage"]
    with open(os.path.join(HERE, "receipt.txt"), encoding="utf-8") as fh:
        receipt = fh.read().strip().replace("UNIT", UNIT)
    noticed = hooks.stop({"session_id": "demo", "cwd": root, "last_assistant_message": receipt})["systemMessage"]
    finished = say(U_LINE, "m2")["systemMessage"]
    return saved, receipt, noticed, finished, report.build(root)


class Cast:
    """asciicast v2 events, with a chat look: `you ›`, `hyb ›`, `agent ›` labels."""
    LABELS = {"you": "\x1b[1;36myou   ›\x1b[0m ", "hyb": "\x1b[33mhyb   ›\x1b[0m ", "agent": "\x1b[32magent ›\x1b[0m "}

    def __init__(self):
        self.t, self.events = 0.0, []

    def out(self, text, wait=0.0):
        self.t += wait
        self.events.append([round(self.t, 3), "o", text.replace("\n", "\r\n")])

    def block(self, who, text, typed=False, wait=0.6):
        rows = []
        for line in text.splitlines() or [""]:
            rows += textwrap.wrap(line, COLS - 8, subsequent_indent="  ") or [""]
        for i, row in enumerate(rows):
            self.out((self.LABELS[who] if i == 0 else " " * 8), wait if i == 0 else 0.0)
            if typed:
                for ch in row:
                    self.out(ch, 0.035)
                self.out("\n", 0.25)
            else:
                self.out(row + "\n", 0.05)

    def write(self, path, rows):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"version": 2, "width": COLS, "height": rows,
                                 "env": {"TERM": "xterm-256color", "SHELL": "/bin/sh"}}) + "\n")
            for event in self.events:
                fh.write(json.dumps(event, ensure_ascii=False) + "\n")


def main(argv):
    if argv[:1] == ["--project"]:
        make_project(argv[1])
        return 0
    root = os.path.join(tempfile.mkdtemp(prefix="hyb-demo-"), "aug-study")
    make_project(root)
    saved, receipt, noticed, finished, rep = hyb_lines(root)
    cast = Cast()
    cast.block("you", PROMPT, typed=True, wait=0.8)
    cast.block("hyb", saved.removeprefix("hyb: "), wait=0.5)
    cast.block("agent", receipt, wait=1.2)
    cast.block("hyb", noticed.removeprefix("hyb: "), wait=4.0)
    cast.block("you", U_LINE, typed=True, wait=1.5)
    cast.block("hyb", finished.removeprefix("hyb: "), wait=0.4)
    cast.out("\x1b[2J\x1b[H", 2.5)  # a new screen for the record
    cast.block("you", "hyb report", typed=True, wait=0.3)
    rows = []
    for line in rep.splitlines():  # fold long report lines under their own indent; the words are hyb's
        pad = " " * (len(line) - len(line.lstrip()))
        rows += textwrap.wrap(line, COLS, subsequent_indent=pad + "  ") or [""]
    cast.out("\n" + "\n".join(rows) + "\n", 0.6)
    cast.out("", 6.0)  # hold the last frame
    cast.write(argv[0], rows=19)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
