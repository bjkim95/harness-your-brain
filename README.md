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
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-green?style=flat-square"></a>
  <img alt="Status: early" src="https://img.shields.io/badge/status-early-orange?style=flat-square">
</p>

hyb is a small plugin for coding agents (Claude Code, Codex, Antigravity), made for researchers. Before the agent runs, you write one line: what you expect. After you read the result, you write one more: the limit you accept. hyb keeps both, word for word, and asks the agent to report in a receipt you can check.

<p align="center">
  <img src="assets/demo.gif" alt="A chat in a terminal. The user writes p: at 100 epochs each, aug gains under 1 point, and asks to compare three runs. hyb saves the prediction. The agent replies with a receipt: verdict +0.7, evidence, decided for you (the last epoch, not the best), unchecked (one seed per run). hyb shows the line to finish with. The user writes u: one seed per run; +0.7 may be seed noise. hyb report shows the prediction, the verdict and the limit side by side." width="720">
  <br/>
  <sub>Reenacted with synthetic data. hyb's lines are its real output; the agent's reply is shortened from a real Claude Code run on the same data (<a href="assets/demo/README.md">how it is made</a>).</sub>
</p>

<p align="center">
  <a href="#how-it-works">How it works</a> ·
  <a href="#install">Install</a> ·
  <a href="#why">Why</a> ·
  <a href="#your-lines">Your lines</a> ·
  <a href="#each-line-and-command">Each line and command</a> ·
  <a href="#what-hyb-does">What hyb does</a> ·
  <a href="#commands">Commands</a> ·
  <a href="#other-agents">Other agents</a> ·
  <a href="#your-data">Your data</a>
</p>

---

## How it works

Say your new augmentation scored about 3 points above the baseline, but that run also trained twice as long (200 epochs against 100). A 100-epoch run with the augmentation has just finished. Before asking the agent to compare them, you write what you expect at the top of the message:

```text
p: at 100 epochs each, the augmentation beats the baseline by under 1 point; most of the +3 is the longer schedule
o: if it still gains 1 point or more, credit the augmentation and compare at 100 epochs only
Compare final val accuracy across base_100ep, aug_100ep and aug_200ep in runs/.
```

- **`p:`** your **p**rediction, stated so the result can show it right or wrong
- **`o:`** (optional) what you will do **o**therwise

Above the reply you see `hyb: prediction, otherwise saved -> unit 261201-c1bf "Compare final val accuracy across base_…"`. A *unit* is one piece of work you hand over; its id lets you point at it later. The agent is asked to report in a receipt, for example:

```text
Verdict: final val acc base_100ep 76.1, aug_100ep 76.8 (+0.7), aug_200ep 79.0
Evidence:
- [path] runs/base_100ep/metrics.csv, runs/aug_100ep/metrics.csv, runs/aug_200ep/metrics.csv (ran it)
- command: python3 compare_runs.py (ran it)
Decided for you: "final" means the last epoch, not the best epoch
Unchecked: one run per setting, so seed-to-seed noise is unmeasured; no 200-epoch baseline, so what augmentation adds at 200 epochs is not shown; no config files, so I could not confirm the runs share their other settings
hyb unit 261201-c1bf
```

The verdict states the result only; comparing it with your prediction is your part. Look also at what the agent decided for you, and at what it did not check.

After reading it, write **`u:`** (**u**nchecked): the one limit of this result you accept, in your own words. This finishes the unit. In the same window, `u:` and your words are enough; hyb shows the line to start from:

```text
u: one seed per run, so +0.7 may be within seed-to-seed noise
```

`hyb report` then shows your prediction, the agent's verdict and your limit side by side.

<details>
<summary>More examples</summary>

An evaluation:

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

</details>

## Install

In Claude Code, type these in the chat (for Codex or Antigravity, see [Other agents](#other-agents)):

```text
/plugin marketplace add bjkim95/harness-your-brain
/plugin install hyb@harness-your-brain
```

Restart Claude Code, open your project, and type `hyb init` in the chat. `hyb init --lang ko` (or `zh`, `ja`) puts hyb's messages in that language. hyb needs `python3` on PATH (tested with 3.10) and nothing else.

- **Your data stays local.** Everything goes into `.hyb/` in your project, which keeps itself out of git. hyb makes no network calls and never blocks your prompt.
- **What you will see first.** When you hand the agent an experiment or an analysis without a `p:`, it asks once for your expectation and shows the line to type. You can also just tell it to go ahead. `hyb mode quiet` turns this off.
- **To update**, type `/hyb:update` in Claude Code and restart it. For Codex and Antigravity, see [Other agents](#other-agents).
- **To practise first**, `hyb tutorial --sandbox` makes a throwaway practice folder, and `hyb tutorial <your research topic>` in the chat walks through an example next to your own topic.

## Why

> *"You may offload the work and much of the auditing, but not the accountability."* (Addy Osmani)

When an agent does the work, the result usually looks reasonable, and it is easy to accept it without ever having formed your own expectation. Then you cannot tell whether the result was surprising, whether you learned anything, or what was never checked. hyb does not think for you: it asks for one line in your own words at the two moments that matter, and keeps it.

| Problem | What happens | What hyb does |
| :--- | :--- | :--- |
| You hand work over without a prediction | Whatever comes back looks fine | `p:` saves your prediction, word for word, before the agent runs |
| The agent says "done" | You cannot tell what was run, opened, or decided for you | The agent reports in a receipt: verdict, evidence you can open, what it decided for you, what it did not check |
| You move on to the next result | Its limits are forgotten by the time it reaches a paper | `u:` keeps the limit you accept, and `hyb promote` brings it back before the result goes out |

## Your lines

Write them at the top of a message, one per line. You do not need one on every message: plain edits and questions need none.

| Short | Long | When |
| :--- | :--- | :--- |
| `p:` | `Prediction:` | Before handing work over: what you expect, stated so the result can show it right or wrong |
| `o:` | `Otherwise:` | (Optional) Before: what you will do if the prediction fails |
| `u:` | `Unchecked:` | After reading the result: one limit you accept, in your own words. This finishes the unit |
| `m:` | `My understanding:` | Before accepting an important proposal: the proposal, in your own words |
| `s:` | `Skip:` | When you hand work over without a prediction: say why. It is finished when written |
| `c:` | `Challenge:` | Ask the agent for the other side of your `p:`/`o:`. A request, not one of your lines |

- A `u:` without `#id` goes to the work waiting in this window only when there is no doubt: it is the only one, and the last this window opened. Otherwise nothing is saved and you get lines to pick from (`u: #id …`). `#id` after the colon names a unit explicitly.
- A `u:` and a new `p:` can share a message: the `u:` finishes the work you just read, and the `p:` opens the next.
- The saved line is shown above the reply, so a slip is easy to spot; `hyb undo` takes back that message's lines.

<details>
<summary>More on lines</summary>

- The long forms also work in Korean, Chinese and Japanese (`예측:`, `预测：`, `予測：` and so on): `hyb help --lang ko|zh|ja`.
- `c: p` or `c: o` challenges just that line, and `c: <angle>` asks from that angle. If you revise a line after a challenge, the first version stays as the original.
- Lines are read only at the very top of a message. If a message has to start with something like `p: 0.05 or lower` (a p-value, not a prediction), put a word in front of it, or set `"short_aliases": false` in `.hyb/config.json` and use the long forms.
- Work left 14 days without `u:`, and skips, come back in [`hyb revisit`](#what-hyb-does).

</details>

## Each line and command

Each quote is from Addy Osmani's article, where the line below it comes from.

<details>
<summary><b><code>p:</code></b> before handing over work whose result you will judge</summary>

> *"Once you've read a well-written response, though, it's hard to imagine any other possibility."*

```text
p: at 100 epochs each, the augmentation beats the baseline by under 1 point
```

hyb keeps it word for word, and the agent is asked to answer with a receipt. Comparing the verdict with your prediction is up to you.

</details>

<details>
<summary><b><code>o:</code></b> (optional) to decide now what you will do if the prediction fails</summary>

> *"Define 'verified' upfront, because post-facto, you'll rationalize any outcome."*

```text
o: if it still gains 1 point or more, credit the augmentation and compare at 100 epochs only
```

Once the number is in, there is no moving the bar.

</details>

<details>
<summary><b><code>u:</code></b> after reading the receipt</summary>

> *"When a check goes green, ask what it proved. Then ask what it didn't."*

```text
u: one seed per run, so +0.7 may be within seed-to-seed noise
```

This finishes the unit, and `hyb report` shows your prediction, the verdict and this limit side by side. In the window where the receipt came, `u:` and your words are enough; the line hyb shows you has an `#id` only when one is needed.

</details>

<details>
<summary><b><code>m:</code></b> before accepting an important proposal from the agent</summary>

> *"When you can't explain the answer to a question, even by way of your agent, you've ceded ownership."*

The agent proposes: *"The loss spikes are bf16 overflow. I'll add gradient clipping at 1.0 and keep the learning rate."* Before you say go, you put it in your own words:

```text
m: so the spikes are a numeric-range problem, not the learning rate; clipping stops them, and the lr and schedule stay as they are
```

The agent is asked to say only what you got wrong and which decisions are missing, for example *"Right. One thing is undecided: 1.0 was picked without a reason."* If you cannot write the line, ask before you accept. In `nudge` mode the agent invites this line itself when it stops for your go-ahead on a proposal; you can also just approve.

</details>

<details>
<summary><b><code>s:</code></b> when you hand work over without a prediction</summary>

> *"Where the stakes are low, feel free to delegate entirely."*

```text
s: rerun of yesterday's job with another seed; nothing to predict
```

The skip is finished when written. It comes back in `hyb revisit` in case you want to add a limit later.

</details>

<details>
<summary><b><code>c:</code></b> to hear the other side of your prediction</summary>

> *"Have I heard the counter argument from a different angle?"*

```text
c:
```

`c: p` or `c: o` aims at one line, and `c: <angle>` (say `c: data`) asks from that angle. The agent argues concrete ways your line could fail, and does not write a better plan for you. A `p:` you write in the next message revises the work; the first one stays as the original.

</details>

<details>
<summary><b><code>hyb promote</code></b> before a result goes into a paper or slides</summary>

> *"Understand what you're shipping well enough to defend it. Because at some point, someone could ask."*

`hyb promote c1bf` lists every limit on record:

```text
Limits to decide before this goes out:
  1. one run per setting, so seed-to-seed noise is unmeasured  (receipt)
  2. no 200-epoch baseline, so what augmentation adds at 200 epochs is not shown  (receipt)
  3. no config files, so I could not confirm the runs share their other settings  (receipt)
  4. one seed per run, so +0.7 may be within seed-to-seed noise  (your u:)
```

It hands you a line with every limit set to `state`. Edit it and send it back:

```text
hyb promote c1bf 1:state 2:omit:"covered in the appendix" 3:state 4:state
```

The agent then writes a sentence to paste that states 1, 3 and 4, and lists 2 below it for when a reviewer asks.

</details>

<details>
<summary><b><code>hyb revisit</code></b> when you have a quiet moment</summary>

> *"I'm OK with letting some of that go, but I want it to be intentional."*

It shows three things you put off (a skip, work left 14 days without `u:`, a limit you left out), each with the line to answer it (`u: #id …`) or to stop seeing it (`hyb revisit drop <id>`). Run it again for the next three.

</details>

<details>
<summary><b><code>hyb mode strict</code></b> when you want to hold yourself to it, say in a deadline week</summary>

> *"You have to build critical thinking into your day, because by default nothing will do it for you."*

Ask for a run without a line, and the agent's `python train.py` is held. The agent passes on:

```text
hyb: Before I run it, write what you expect in one line: p: (your expectation). To skip: s: (why). That one line is enough; I will carry on with the task.
```

`hyb mode nudge` goes back to asking without holding.

</details>

<details>
<summary><b><code>hyb undo</code></b> when a line was saved by mistake</summary>

You meant a p-value, but the message started with `p: keep only rows with p under 0.05`, and hyb saved it as a prediction. `hyb undo` takes back that message's lines, and the unit it opened.

</details>

<details>
<summary><b><code>hyb report</code></b> once a day</summary>

What waits for your `u:`, any path a receipt named that did not exist, and your predictions, the verdicts and your limits side by side, over the last 7 days. `hyb report --days 30` looks back a month; what waits for you is always shown, whatever the period.

</details>

## What hyb does

Every day:

- **Keeps your lines** in `.hyb/` inside your project, with a timestamp, grouped into units. A message relayed from another session or agent is not saved as yours.
- **Asks the agent for a receipt** (the layout above) and records it: the reply's text, and whether each path it names exists at that moment. `hyb report` lists any that were missing so you can open them. After a receipt, hyb shows the line to finish with (`u: #id …`).
- **Asks before work you will judge** (the default `nudge` mode): the agent asks once for a `p:` and never suggests one. When it stops for your go-ahead on an important proposal, it invites an `m:`.
- **Reminds you once a day** per session: the work waiting for your `u:`, or how long since your last line.

When you need it:

- **`hyb promote`**, before a result goes into a paper, a report or slides: hyb lists every limit on record (the receipt's Unchecked and your `u:`) and you decide each one: state it in the text, omit it with a reason, or hold. Then the agent writes text to paste.
- **`hyb revisit`**: skips, work left without `u:`, and limits you left out come back a few at a time, each with the line to answer it.
- **`hyb mode strict`**, a pact you make with yourself: commands that run an experiment or an analysis wait until you write a `p:` or an `s:`, and the agent cannot loosen it.
- **`hyb off` / `hyb on`**, and **`hyb undo`** for a line saved by mistake.

<details>
<summary>Details</summary>

- What hyb adds to the agent's context: report in the receipt layout (evidence tagged `[path]`, `[cell]`, `[cite]`, `[run]`, `[remote]` or `[step]`, with its source) without saying whether your prediction was right; point out only factual problems in your `p:`/`o:`; do not offer its own prediction first; do not pass your prediction lines to other agents; use the layout on later turns while your prediction is open (at most three turns).
- In Claude Code, hyb reads the transcript after each turn to confirm where each line came from. Text that another program types into your terminal (a terminal multiplexer sending keys, for example) looks the same as your own typing, and hyb cannot tell them apart.
- Files on another machine (`[remote]`, `host:/path`) are not checked.
- `hyb promote`: for work with no receipt, the agent first checks the result at its source; your `p:` is never used as the result. Omitted limits are listed below the text, not in it.
- `hyb revisit`: running it again shows the next few; answered items drop off. A late `u:` or `m:` is marked as written afterwards; a `p:` cannot be written after the result.
- `strict`: a `p:` or `s:` covers its own message and the next one (when the agent asks you something back); a new request needs a new line. Reading, editing and tests are never held. Background work that runs long after your line (subagents, say) can be held too. The commands it holds are the regular expressions in `strict_commands` in `.hyb/config.json`.

</details>

## Commands

Type a command as the whole message in the agent chat. hyb runs it and shows the output, and the agent replies in one line. In Claude Code, `/hyb:<command>` works too.

| Command | What it does |
| :--- | :--- |
| `hyb report` | What needs you, and your lines next to the agent's verdict (last 7 days; `--days 30` for a month) |
| `hyb show [id]` | One unit in full, with the agent's receipts |
| `hyb undo` | Take back the lines your last message saved |
| `hyb help` | The lines at a glance |
| `hyb tutorial [topic]` | Example lines (`--sandbox`: a practice folder) |
| `hyb mode quiet\|nudge\|strict` | How much hyb asks |
| `hyb off` / `hyb on` | Turn hyb off in this project, and back on in the mode it had |

<details>
<summary>All commands, and the terminal</summary>

| Command | What it does |
| :--- | :--- |
| `hyb init [--lang en\|ko\|zh\|ja]` | Start in this project, or switch hyb's language |
| `hyb promote [id]` | Before a result goes out: decide each limit, then get text to paste |
| `hyb revisit [drop ID]` | A few deferred items at a time |
| `hyb challenge [p\|o\|angle]` | Same as `c:` |
| `hyb report --days N --detail` | Look back N days instead of 7 (what waits for your `u:` is always shown); counts by source |
| `hyb show [id] --full` | Also the receipts' text |
| `hyb version` | Which hyb is running |

In a terminal, run `bin/hyb` from a clone of this repository, for example `python3 -I ~/harness-your-brain/bin/hyb report`. Only there: `hyb update` (updates the Claude Code plugin only, and prints the steps for Codex and Antigravity; `/hyb:update` in Claude Code does the same, since an update takes longer than a chat command may run), `hyb p|o|m|u|s "…"` (record a line without hooks) and `hyb install codex|gemini|antigravity` (add the hook to another agent's config; dry run unless `--write`).

A message that only starts with `hyb` (a question about it, say) goes to the agent as usual. A command that changes something (`hyb off`, `hyb mode`, …) ending in a question mark is passed on as a question, not run. A known command with a wrong argument (`hyb mode strcit`) shows its usage.

</details>

## Other agents

| | Claude Code | Codex CLI | Antigravity CLI |
| :--- | :--- | :--- | :--- |
| Lines, chat commands, nudge | Yes | Yes | Yes |
| Receipts | Yes | Yes | Yes |
| `strict` holds commands | Yes | Yes | Yes |
| Where a line came from | Checked | Not available | Not available |
| hyb's notes appear | Above the reply | As `↳ Hook · hyb: …` | In the agent's reply (no other channel) |
| Tested version | 2.1 | 0.170 | 1.5.21 |

**Codex CLI**

```text
codex plugin marketplace add bjkim95/harness-your-brain
codex plugin add hyb@harness-your-brain
```

On the first start, Codex shows "Hooks need review": trust the hyb hooks, or nothing runs. To update, run `codex plugin marketplace upgrade harness-your-brain` and then `codex plugin add hyb@harness-your-brain`, and trust the hyb hooks again (needed after every update).

**Antigravity CLI**

```text
git clone https://github.com/bjkim95/harness-your-brain
agy plugin install ./harness-your-brain
```

To update, pull the repository and run `agy plugin install` again.

Use one install route per agent. Gemini CLI (replaced by Antigravity CLI) can take the hook with `hyb install gemini --write`, but this is not tested.

## Your data

Everything stays in `.hyb/` in your project: your configuration, your lines per unit (JSON and Markdown), an event log, the text of agent replies that carried a receipt, and small state files. The folder holds its own `.gitignore` (`*`), so none of it is committed. Delete the folder to remove all of it.

hyb does **not**:

- block your prompt, or the agent outside `strict` mode. Every hook exits 0; if something fails, hyb says so and gets out of the way.
- write your lines for you, or grade them.
- send anything anywhere. hyb makes no network calls; `hyb update` runs Claude Code's own plugin updater.

## Status

Early (v0.1). Deliberately not built yet: a check that blocks the agent when its receipt points at something that does not exist. hyb records receipts first and will add the check only if misses show it is needed.

## Credits

The idea comes from Addy Osmani, [*Critical thinking when agents do the work*](https://x.com/addyosmani/article/2117512471930167377). hyb is an independent project and is not affiliated with the author.

## License

[MIT](LICENSE)
