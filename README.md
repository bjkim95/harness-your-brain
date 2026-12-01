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
  <a href="#quick-start">Quick start</a> ·
  <a href="#why">Why</a> ·
  <a href="#your-lines">Your lines</a> ·
  <a href="#what-hyb-does">What hyb does</a> ·
  <a href="#commands">Commands</a> ·
  <a href="#other-agents">Other agents</a> ·
  <a href="#your-data">Your data</a>
</p>

---

## Quick start

In Claude Code:

```text
/plugin marketplace add bjkim95/harness-your-brain
/plugin install hyb@harness-your-brain
```

Restart Claude Code, open your project, and run:

```text
/hyb:init
```

Then start a task with your prediction:

```text
p: lowering the learning rate converges within 2k steps
o: if not by 3k steps, go back to the old schedule
lower the lr and run it
```

Above the reply you should see a line like `hyb: prediction, otherwise saved -> unit 261201-33e2 "lower the lr and run it"`. When you have read the result, close the unit with one thing the check did not cover:

```text
u: only seed 0; other seeds not run
```

`/hyb:report` shows what was recorded. `/hyb:help` lists the lines, and `/hyb:tutorial <your topic>` walks through example lines for a task next to your own topic.

Needs `python3` on PATH (tested with 3.10). No other packages.

## Why

The idea comes from Addy Osmani's essay [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377). When an agent does the work, the result usually looks reasonable, and it is easy to accept it without ever having formed your own expectation. Then you cannot tell whether the result was surprising, whether you learned anything, or what was never checked.

hyb does not try to think for you. It asks for a line in your own words at the two moments that matter and keeps it.

| Problem | What happens | What hyb does |
| :--- | :--- | :--- |
| You hand work over without a prediction | Whatever comes back looks fine | `p:` saves your prediction, word for word, before the agent runs |
| The agent says "done" | You cannot tell what was run, opened, or assumed | hyb asks for a receipt: a verdict, evidence you can open, decisions it made for you, and what it did not check |
| Another agent writes `p:` for you | Your record fills with lines you did not write | Messages relayed from another session or agent are not saved as yours, and in Claude Code each line's source is checked after the turn |
| You quietly stop using it | Nobody notices | After 14 days without a line, hyb asks once per session whether that was deliberate |

## Your lines

Write them at the top of a message, one per line.

| Short | Long | When |
| :--- | :--- | :--- |
| `p:` | `Prediction:` | Before handing work over: what you expect to happen |
| `o:` | `Otherwise:` | (Optional) Before: what you will do if the prediction fails |
| `i:` | `My understanding:` | Before accepting an important proposal: the proposal, in your own words |
| `u:` | `Unchecked:` | After reading the result: one thing this check did not cover. This closes the unit |
| `s:` | `Skip:` | When you go on without a line: say why |
| `c:` | `Challenge:` | Ask the agent for the other side of your `p:`/`o:`. This is a request, not one of your lines |

- `p:` and `s:` open a unit. `o:`, `i:` and `u:` attach to the open one. `#id` after the colon names a unit explicitly, for example `u: #a3f2 …`. Open units expire after 14 days.
- The long forms also work in Korean, Chinese and Japanese (`예측:`, `预测：`, `予測：` and so on). Run `hyb help --lang ko|zh|ja` to see them.
- `c: p` or `c: o` challenges just that line, and `c: <angle>` asks from that angle. If you revise a line after a challenge, the first version stays as the original.

## What hyb does

- **Keeps your lines** in `.hyb/` inside your project, with a timestamp, grouped into units.
- **Checks where a line came from.** At the end of the turn it reads the Claude Code transcript to tell lines you typed from lines relayed by another session or a sub-agent.
- **Adds short instructions to the agent's context**:
  - report in receipt form (a verdict, then each piece of evidence tagged `[path]`, `[cell]`, `[cite]`, `[run]`, `[remote]` or `[step]`, then the decisions it made for you, then what it did not check)
  - point out only factual problems in your `p:`/`o:`
  - do not offer its own prediction first
  - do not pass your prediction lines to other agents
- **Notes receipts.** When a reply ends with `hyb unit <id>`, hyb keeps the reply's text and checks whether each path it names exists at that moment. This is a record only. `hyb report` lists the paths that were missing so you can open them yourself.
- **Asks after a quiet stretch.** After 14 days without a line it asks once per session. Answer with `hyb idle stop "reason"` (pauses hyb in this project; `hyb resume` turns it back on) or `hyb idle slipped "reason"`, or just write a `p:` again.

Limits: text that another program types into your terminal (a terminal multiplexer sending keys, for example) looks the same as your own typing, and hyb cannot tell them apart.

It does **not**:

- Block your prompt or the agent. Every hook exits 0; if something fails, hyb says so and gets out of the way.
- Write your lines for you, or grade them.
- Send anything anywhere. hyb makes no network calls. `hyb update` runs Claude Code's own plugin updater.

## Commands

| In Claude Code | In a terminal | What it does |
| :--- | :--- | :--- |
| `/hyb:init` | `hyb init` | Start in this project. Creates `.hyb/`, which ignores itself in git |
| `/hyb:report` | `hyb report [--days N]` | What was recorded |
| `/hyb:help` | `hyb help` | The lines at a glance |
| `/hyb:tutorial [topic]` | `hyb tutorial [name] [--sandbox]` | Example lines for a task |
| `/hyb:challenge [p\|o\|angle]` | `hyb challenge` | Same as `c:` |
| `/hyb:update` | `hyb update` | Update the Claude Code plugin, then restart your sessions |
| | `hyb idle stop\|slipped "reason"`, `hyb resume` | Answer the quiet-stretch question |
| | `hyb p\|o\|i\|u\|s "…"` | Record a line without hooks |
| | `hyb install codex\|gemini\|antigravity` | Add the hook to another agent's config (dry run unless `--write`) |

In a terminal, `hyb` is `bin/hyb` in this repository (`python3 -I bin/hyb …`). It is not put on your PATH.

## Other agents

| Agent | Install | Status |
| :--- | :--- | :--- |
| Claude Code | Plugin (above) | Tested |
| Codex CLI | `codex plugin marketplace add bjkim95/harness-your-brain`, then `codex plugin add hyb@harness-your-brain` | Tested (Codex CLI 0.170). hyb's notes appear as `↳ Hook · hyb: …` |
| Antigravity | `agy plugin install <path to this repository>` | Tested (Antigravity CLI 1.5.20). Antigravity has no channel for messages to you, so hyb's notes reach only the model |
| Gemini CLI | `hyb install gemini --write` | Not tested yet |

Use one install route per agent. Checking where a line came from, and the receipt record, work only in Claude Code; elsewhere, lines are marked as coming from a host that gives no source information. The `/hyb:…` commands exist only in Claude Code. On other agents, clone this repository and run its terminal commands in your project, for example `python3 -I ~/harness-your-brain/bin/hyb init`.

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
- the quiet-stretch question
- the receipt record

A check that blocks the agent when its receipt points at something that does not exist is deliberately not built yet. hyb records receipts first and will add the check only if misses show it is needed. `promote:` and `revisit:` are planned.

## Credits

The idea comes from Addy Osmani, [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377). hyb is an independent project and is not affiliated with the author.

## License

[MIT](LICENSE)
