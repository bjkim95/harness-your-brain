---
description: Before a result goes into a paper or slides: decide each limit, then get text to paste
disable-model-invocation: true
allowed-tools: Bash(python3:*)
argument-hint: "[id] [1:state 2:omit:\"why\" ...]"
---

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" promote $ARGUMENTS`

Show the output above to the user as it is, up to the line in parentheses. If an instruction for the agent follows that line, do what it asks.
