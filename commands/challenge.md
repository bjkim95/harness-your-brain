---
description: Ask the agent for the other side of your latest p:/o: (same as typing `c:`)
disable-model-invocation: true
allowed-tools: Bash(python3:*)
argument-hint: "[p|o|angle] [--unit ID]"
---

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" challenge --session "${CLAUDE_SESSION_ID}" $ARGUMENTS`

If the output above is a challenge request from hyb, do what it asks. If it says there is nothing to challenge, show that line to the user and stop.
