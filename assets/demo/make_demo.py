"""Make the script (asciicast v2) of assets/demo.gif from hyb's real output. Synthetic data only.

The project, its three run logs and compare_runs.py are made here in a temporary folder. Every `hyb` line
comes from calling hyb itself (its prompt hook, Stop hook and report) on that project; only where a line
breaks, its colour, and the report's last lines folded into "…" are chosen here. The agent's reply is
assets/demo/receipt.txt: a real Claude Code reply on the same synthetic project, shortened to fit.

    python3 assets/demo/make_demo.py --project DIR   # only the synthetic project (to get a real reply)
    python3 assets/demo/make_demo.py demo.cast       # the cast; then render it with agg (see README.md here)
"""

import datetime
import json
import math
import os
import re
import sys
import tempfile
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

from hyb import hooks, report, store, units  # noqa: E402

COLS, ROWS = 64, 22
LABEL = 7                     # "agent  ": the label column
WIDTH = COLS - LABEL          # what a line may hold after the label
PROMPT = ("p: at 100 epochs each, aug gains under 1 point\n"
          "Compare final val acc of the three runs in runs/.")
U_LINE = "u: one seed per run; +0.7 may be seed noise"
UNIT = "261201-c1bf"  # the README's example unit
WHEN = datetime.datetime(2026, 12, 1, 10, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=9)))

# Three layers: your lines bright and bold, hyb's in yellow, the rest of the receipt plain, the clutter grey.
RESET, BOLD = "\x1b[0m", "\x1b[1m"
MINE = "\x1b[1;97m"
HYB = "\x1b[33m"
GREY = "\x1b[38;2;139;148;158m"
LABELS = {"you": "\x1b[1;38;2;121;192;255myou\x1b[0m    ", "hyb": HYB + "hyb" + RESET + "    ",
          "agent": "\x1b[32magent\x1b[0m  "}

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


def pack(parts, width):
    """Join phrases into lines no wider than `width`, breaking only between phrases."""
    lines = [""]
    for part in parts:
        joined = (lines[-1] + " " + part).strip()
        if len(joined) <= width or not lines[-1]:
            lines[-1] = joined
        else:
            lines.append(part)
    return lines


def phrases(text, sep):
    """'a, b, c' -> ['a,', 'b,', 'c']: the separator stays with the phrase before it."""
    bits = text.split(sep)
    return [b.strip() + (sep.strip() if i < len(bits) - 1 else "") for i, b in enumerate(bits)]


def hyb_rows(message):
    """hyb's line in yellow; a quoted title on its own grey line; a u: line to copy on its own line."""
    text = message.removeprefix("hyb: ")
    if ' "' in text:
        head, quote = text.split(' "', 1)
        return [HYB + r + RESET for r in textwrap.wrap(head, WIDTH)] + \
               [GREY + r + RESET for r in textwrap.wrap('"' + quote, WIDTH)]
    if " u: " in text:
        head, line = text.rsplit(" u: ", 1)
        return [HYB + r + RESET for r in textwrap.wrap(head, WIDTH)] + [HYB + "u: " + line + RESET]
    return [HYB + r + RESET for r in textwrap.wrap(text, WIDTH)]


def receipt_rows(text):
    """Headings and the gain in bold; evidence and the unit line in grey; long values broken at ',' or ';'."""
    rows = []
    for line in text.splitlines():
        head, _, value = line.partition(": ")
        if head in ("Verdict", "Decided for you", "Unchecked") and value:
            sep = "; " if head == "Unchecked" else ", "
            lead = head + ": "
            for i, row in enumerate(pack(phrases(value, sep), WIDTH - len(lead))):
                row = re.sub(r"(\(\+[\d.]+\))", BOLD + r"\1" + RESET, row)
                rows.append((BOLD + lead + RESET if i == 0 else " " * len(lead)) + row)
        else:
            rows.append(GREY + line + RESET)
    return rows


def report_rows(text):
    """The header and the Done block; the summary and hints after it folded into one grey '…'."""
    lines = text.splitlines()
    rows = [lines[0], ""]
    done = lines.index("Done")
    for line in lines[done:]:
        if not line.strip():
            break
        body = line.strip()
        pad = line[:len(line) - len(line.lstrip())]
        if body.startswith(UNIT):
            body = body[len(UNIT):].strip()
            pad += UNIT + "  "
        key, _, value = body.partition(": ")
        if key in ("p", "u"):
            rows.append(pad + MINE + body + RESET)
        elif key == "verdict":
            lead = "verdict: "
            for i, row in enumerate(pack(phrases(value, ", "), COLS - len(pad) - len(lead))):
                rows.append((pad + "\x1b[32m" + lead + RESET if i == 0 else " " * (len(pad) + len(lead))) + row)
        else:
            rows.append(pad + BOLD + body + RESET)
    rows += ["", GREY + "…" + RESET]
    return rows


class Cast:
    def __init__(self):
        self.t, self.events = 0.0, []

    def out(self, text, wait=0.0):
        self.t += wait
        self.events.append([round(self.t, 3), "o", text.replace("\n", "\r\n")])

    def turn(self, who, rows, typed=False, wait=0.6, last=False, blank=True):
        for i, row in enumerate(rows):
            self.out(LABELS[who] if i == 0 else " " * LABEL, wait if i == 0 else 0.0)
            if typed:
                self.out(MINE)
                for ch in row:
                    self.out(ch, 0.02)
                self.out(RESET, 0.0)
                self.t += 0.25
            else:
                self.out(row, 0.05)
            if not (last and i == len(rows) - 1):
                self.out("\n")
        if blank and not last:
            self.out("\n")  # a blank line between turns

    def write(self, path):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"version": 2, "width": COLS, "height": ROWS,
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
    cast.out("\x1b[?25l")  # no cursor
    # The prompt is on screen from the first frame: it is the still image when animation is turned off.
    cast.out("\n".join((LABELS["you"] if i == 0 else " " * LABEL) + MINE + row + RESET
                       for i, row in enumerate(PROMPT.splitlines())) + "\n\n")
    cast.turn("hyb", hyb_rows(saved), wait=2.5)  # time to read the prompt
    cast.turn("agent", receipt_rows(receipt), wait=1.2)
    cast.turn("hyb", hyb_rows(noticed), wait=6.0)  # time to read the receipt
    cast.turn("you", [U_LINE], typed=True, wait=2.0, blank=False)
    cast.turn("hyb", hyb_rows(finished), wait=0.4, last=True)
    cast.out("\x1b[2J\x1b[H" + GREY + "— later —" + RESET + "\n\n", 3.5)  # a new screen, said so
    cast.turn("you", ["hyb report"], typed=True, wait=0.8)
    cast.out("\n".join(report_rows(rep)), 0.6)
    cast.out("", 6.0)  # hold the last frame
    cast.write(argv[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
