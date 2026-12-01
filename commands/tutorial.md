---
description: Walk through one task with example hyb lines; give a research topic to get examples next to it
disable-model-invocation: true
allowed-tools: Bash(python3:*)
argument-hint: "[your research topic]"
---

The hyb lines in the user's language, and the built-in tutorials:

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" help`

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" tutorial`

Research topic from the user (may be empty): $ARGUMENTS

If the topic is empty, show the list of built-in tutorials above and say the user can read one with `hyb tutorial <name>` in a terminal, or run this command again with a research topic. Stop there.

If there is a topic, write a short walkthrough of one small task in that area, in the user's language:
- Pick a small, realistic task next to the topic, not the user's actual next task. The point is to show the shape of the lines, not to write the user's real prediction for them.
- Go in this order. (1) Before handing over: a `p:` line and an optional `o:` line. Show one weak example and one better example, and say in one sentence why the better one can be compared with the result. (2) When the agent makes a proposal: an `i:` line, and what the agent should answer (only what is wrong or missing). (3) When the result arrives: a short sample report in hyb's order (verdict; evidence with where to open it and its source; decisions made for the user; unchecked), then a `u:` line. (4) In a hurry: an `s:` line with a reason.
- Mark every sample line as an example. Say plainly that real lines are written by the user, and that nothing in this answer is recorded.
- End with how to try it for real: put `p:` on the first line of the next real task, or practise in a throwaway folder made by `hyb tutorial --sandbox`.
- Keep it under 40 lines. Do not run any other command.
