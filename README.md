<p align="right">
  <strong>English</strong> | <a href="README.ko.md">한국어</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.ja.md">日本語</a>
</p>

<p align="center">
  <img src="assets/teaser.png" alt="Pixel-art banner: a cartoon brain in a climbing harness, holding a pencil and a sticky note, is roped to a small robot climbing ahead. The agent goes first; the brain holds the line." width="100%" />
</p>

<h1 align="center">harness-your-brain</h1>

<p align="center">
  <strong>Keep your own judgement when agents do the work.</strong>
  <br/>
  Based on <a href="https://x.com/addyosmani/article/2117512471930167377"><em>Critical thinking when agents do the work</em></a>, an X article by <a href="https://x.com/addyosmani">Addy Osmani</a>.
  <br/><br/>
  <sub>A small plugin for coding agents, made for researchers. You write one line before the agent runs and one after.</sub>
  <br/>
  <sub>hyb keeps them, word for word, and asks the agent for a report you can check.</sub>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-green?style=flat-square"></a>
  <img alt="Status: early" src="https://img.shields.io/badge/status-early-orange?style=flat-square">
</p>

<p align="center">
  <a href="#why">Why</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#your-lines">Your lines</a> ·
  <a href="#what-hyb-does">What hyb does</a> ·
  <a href="#commands">Commands</a> ·
  <a href="#other-agents">Other agents</a> ·
  <a href="#your-data">Your data</a>
</p>

---

## Why

When an agent does the work, the result usually looks reasonable, and it is easy to accept it without ever having formed your own expectation. Then you cannot tell whether the result was surprising, whether you learned anything, or what was never checked. hyb does not think for you: it asks for one line in your own words at the two moments that matter, and keeps it.

| Problem | What happens | What hyb does |
| :--- | :--- | :--- |
| You hand work over without a prediction | Whatever comes back looks fine | `p:` saves your prediction, word for word, before the agent runs |
| The agent says "done" | You cannot tell what was run, opened, or assumed | hyb asks for a receipt: a verdict, evidence you can open, decisions it made for you, and what it did not check |

## Quick start

hyb works through short lines you type at the top of a message:

- **`p:`** your **p**rediction, before the agent runs: what you expect, stated so the result can show it right or wrong
- **`o:`** (optional) what you will do **o**therwise, if the prediction fails
- **`u:`** after reading the result: one limit of this result you accept, left **u**nchecked, in your own words (it closes the unit)

There are three more (`m:`, `s:`, `c:`) in [Your lines](#your-lines).

**1. Install.** In Claude Code (for Codex or Antigravity, see [Other agents](#other-agents)):

```text
/plugin marketplace add bjkim95/harness-your-brain
/plugin install hyb@harness-your-brain
```

Restart Claude Code, open your project, and type this in the chat:

```text
hyb init
```

hyb's own messages are in English. `hyb init --lang ko` (or `zh`, `ja`) puts them in that language; run it again later to switch.

**2. Before handing work over, write your prediction.** Say v2 of your model scored suspiciously higher than v1:

```text
p: more than 5% of val user_ids also appear in train, and without them val accuracy drops by at least 0.05
o: if the overlap is under 5%, diff the v1 and v2 preprocessing instead
Count the val user_ids that also appear in train in data/v2/, and recompute val accuracy without them.
```

Above the reply you see `hyb: prediction, otherwise saved -> unit 261201-c1bf "Count the val user_ids that also appear…"`. The agent is asked to answer with a receipt, for example:

```text
Verdict: 1,284 of 9,870 val user_ids (13%) also appear in train; without them val accuracy is 0.79 (0.91 with them)
Evidence:
- [path] analysis/overlap.csv (ran it)
- [path] data/v2/val.parquet, data/v2/train.parquet (ran it)
- command: python check_overlap.py --split v2 (ran it)
Decided for you: matched exact user_id only; kept val rows with a missing ID
Unchecked: the same person under two IDs; whether v1 has the same overlap
hyb unit 261201-c1bf
```

The verdict states only the result. Comparing it with your prediction is your part.

**3. After reading it, close the unit** with one limit of this result you accept, in your own words. It may come from the agent's Unchecked list or not; what matters is which limit you carry forward:

```text
u: 0.79 comes from a single val split; whether it holds on another split is unknown
```

Type `hyb report` in the chat to see what was recorded, `hyb help` for all the lines, and `hyb tutorial <your research topic>` for a walkthrough next to your own topic.

Needs `python3` on PATH (tested with 3.10). No other packages.

### More examples

An ML evaluation:

```text
p: at threshold 0.3, validation recall is at least 5 points higher than at 0.5
o: if the gain is smaller, report the confusion matrices at both thresholds
Use the saved validation scores and labels to compute recall at both thresholds.
```

A literature check:

```text
p: Table 2 in Smith et al. (2024) is zero-shot, with no prompt tuning
o: if the prompts were tuned on the dev set, drop it from our baseline table
Check the evaluation protocol behind Table 2 in papers/smith2024.pdf.
```

## Your lines

Write them at the top of a message, one per line.

| Short | Long | When |
| :--- | :--- | :--- |
| `p:` | `Prediction:` | Before handing work over: what you expect, stated so the result can show it right or wrong |
| `o:` | `Otherwise:` | (Optional) Before: what you will do if the prediction fails |
| `m:` | `My understanding:` | Before accepting an important proposal: the proposal, in your own words |
| `u:` | `Unchecked:` | After reading the result: one limit of this result you accept, in your own words. This closes the unit |
| `s:` | `Skip:` | When you go on without a line: say why |
| `c:` | `Challenge:` | Ask the agent for the other side of your `p:`/`o:`. This is a request, not one of your lines |

- `p:` and `s:` open a unit. `o:`, `m:` and `u:` attach to the open one. `#id` after the colon names a unit explicitly, for example `u: #a3f2 …`. Open units expire after 14 days.
- The long forms also work in Korean, Chinese and Japanese (`예측:`, `预测：`, `予測：` and so on). Type `hyb help --lang ko|zh|ja` to see them.
- `c: p` or `c: o` challenges just that line, and `c: <angle>` asks from that angle. If you revise a line after a challenge, the first version stays as the original.
- A `u:` and a new `p:` can share a message: the `u:` closes the work you just read, and the `p:` opens the next.
- You do not need a line on every message. Plain edits and questions need none. Write `p:` when you hand over work whose result you will judge, and `s:` when you skip that on purpose.
- Lines are read only at the very top of a message. If a message has to start with something like `p: 0.05 or lower` (a p-value, not a prediction), put a word in front of it, or set `"short_aliases": false` in `.hyb/config.json` and use the long forms. The saved line is shown above the reply, so a slip is easy to spot.

## What hyb does

- **Keeps your lines** in `.hyb/` inside your project, with a timestamp, grouped into units.
- **Keeps out lines you did not write.** A message relayed from another session or agent is not saved as yours. In Claude Code, hyb also reads the transcript after each turn to confirm where each line came from.
- **Adds short instructions to the agent's context**:
  - report in a fixed receipt layout (Verdict; Evidence, each tagged `[path]`, `[cell]`, `[cite]`, `[run]`, `[remote]` or `[step]` with its source; Decided for you; Unchecked), without saying whether your prediction was right
  - point out only factual problems in your `p:`/`o:`
  - do not offer its own prediction first
  - do not pass your prediction lines to other agents
  - while your prediction is still open, use that layout on later turns too (until a receipt arrives, at most three turns)
- **Notes receipts.** When a reply ends with `hyb unit <id>`, hyb keeps the reply's text and checks whether each path it names exists at that moment. This is a record only. `hyb report` lists the paths that were missing so you can open them yourself.
- **Helps you take a result out (`hyb promote`).** Before a number or claim goes into a paper, a report or slides, hyb lists the verdict, the sources and every limit on record (the receipt's Unchecked and your `u:`), and hands you a ready line to decide each one: state it in the text, omit it with a reason, or hold. Only when every limit is decided does the agent write text to paste, saying the limits you chose to state. `hyb report` shows the line to start from.
- **Brings back what you put off (`hyb revisit`).** Skips, work that closed without `u:`, and limits you left out come back three at a time, each with the exact line to answer it (`u: #id …`) or to drop it. A late `u:` or `m:` is marked as written afterwards; a `p:` cannot be written after the result.
- **Asks before work you will judge** (the default `nudge` mode). When a message without `p:` hands the agent an experiment, an analysis, a comparison, a check of a source or a proof, the agent first asks once, in a line starting with `hyb:`, and shows the exact text to type (`p: (what you expect)`, or `s: (why)` to skip), so there is nothing to remember. You can also tell it to go ahead. It does not suggest a prediction, and simple edits and questions go straight through. `hyb mode quiet` turns this off; `hyb report` counts the asks.
- **`hyb mode strict`, a pact you make with yourself.** "Go ahead" alone is no longer enough, and a command that runs an experiment or an analysis (a Python script, `sbatch`, `srun`, a shell script, a notebook run, …) waits until you have written a `p:` or an `s:` for the work. Reading, editing and tests are never held. The agent cannot loosen it: only a `hyb` command you type yourself changes the mode. Holding commands works in Claude Code; in Codex it is not tested yet.
- **Reminds you once a day per session**, on its first message: the work still open, or, with nothing open, how long since your last line (from 3 days). `hyb off` turns hyb off in this project, and `hyb on` brings it back in the mode it had.

Limits: text that another program types into your terminal (a terminal multiplexer sending keys, for example) looks the same as your own typing, and hyb cannot tell them apart.

It does **not**:

- Block your prompt, or the agent outside `strict` mode. Every hook exits 0; if something fails, hyb says so and gets out of the way.
- Write your lines for you, or grade them.
- Send anything anywhere. hyb makes no network calls. `hyb update` runs Claude Code's own plugin updater.

## Commands

In any agent's chat, type the command as the whole message. hyb runs it and shows the output, and the agent replies in one line. In a terminal, run `bin/hyb` from a clone of this repository, for example `python3 -I ~/harness-your-brain/bin/hyb report`.

| In the agent chat | In a terminal | What it does |
| :--- | :--- | :--- |
| `hyb init` | `hyb init` | Start in this project. Creates `.hyb/`, which ignores itself in git |
| `hyb report` | `hyb report [--days N] [--detail]` | What needs you, and your lines next to the agent's verdict. `--detail` adds counts by source |
| `hyb help` | `hyb help` | The lines at a glance |
| `hyb tutorial [topic]` | `hyb tutorial [name] [--sandbox]` | Example lines; in the chat, a walkthrough next to your topic |
| `hyb challenge [p\|o\|angle]` | `hyb challenge` | Same as `c:` |
| `hyb show [id]` | `hyb show [id] [--full]` | One unit in full: your lines with their source, the agent's receipts |
| `hyb promote [id]` | same | Before a result goes into a paper or slides: decide each limit, then the agent writes text to paste |
| `hyb revisit` | same | A few deferred items at a time, each with the line to answer it |
| `hyb mode [quiet\|nudge\|strict]` | same | quiet: no asks · nudge (default): ask before work you will judge · strict: also hold experiment commands until you write a line |
| `hyb off ["reason"]`, `hyb on` | same | Turn hyb off in this project, and back on in the mode it had |
| `hyb idle slipped "reason"` | same | Note that you slipped |
| | `hyb update` | Update the Claude Code plugin, then restart your sessions |
| | `hyb p\|o\|m\|u\|s "…"` | Record a line without hooks |
| | `hyb install codex\|gemini\|antigravity` | Add the hook to another agent's config (dry run unless `--write`) |

A message that only starts with `hyb` (a question about it, say) goes to the agent as usual. In Claude Code, `/hyb:init`, `/hyb:report`, `/hyb:help`, `/hyb:tutorial`, `/hyb:challenge` and `/hyb:update` work too.

## Other agents

| Agent | Install | Status |
| :--- | :--- | :--- |
| Claude Code | Plugin (above) | Tested |
| Codex CLI | `codex plugin marketplace add bjkim95/harness-your-brain`, then `codex plugin add hyb@harness-your-brain` | Tested (Codex CLI 0.170). hyb's notes appear as `↳ Hook · hyb: …` |
| Antigravity | `agy plugin install <path to this repository>` | Tested (Antigravity CLI 1.5.20). Antigravity has no channel for messages to you, so the agent shows hyb's output for it |
| Gemini CLI | `hyb install gemini --write` | Not tested yet |

Use one install route per agent. To update: in Claude Code, `/hyb:update`; in Codex, `codex plugin marketplace upgrade harness-your-brain`, then `codex plugin add hyb@harness-your-brain` (when Codex then says "Hooks need review", trust the hyb hooks; until you do, hyb does nothing in Codex); in Antigravity, pull this repository and run `agy plugin install` again. Commands typed in the chat work in all three tested agents. Checking where a line came from, and the receipt record, work only in Claude Code; elsewhere, lines are marked as coming from a host that gives no source information.

## Your data

Everything stays in `.hyb/` in your project:

- your configuration
- your lines, per unit (JSON and Markdown)
- an event log
- the text of agent replies that carried a receipt
- small state files

The folder holds its own `.gitignore` (`*`), so none of it is committed. Delete the folder to remove all of it.

## Status

Early (v0.0.x). What is in:

- saving your lines and checking where they came from
- challenges and factual flags
- `hyb promote` and `hyb revisit`
- commands typed in the agent chat
- the ask before work you will judge (`quiet`, `nudge`, `strict`), and the daily reminder
- the receipt record

A check that blocks the agent when its receipt points at something that does not exist is deliberately not built yet. hyb records receipts first and will add the check only if misses show it is needed.

## Credits

The idea comes from Addy Osmani, [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377). hyb is an independent project and is not affiliated with the author.

## License

[MIT](LICENSE)
