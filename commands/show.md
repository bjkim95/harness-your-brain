---
description: Show one unit in full: your lines with their source, and the agent's receipts
disable-model-invocation: true
allowed-tools: Bash(python3:*)
argument-hint: "[id] [--full]"
---

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" show $ARGUMENTS`

Show the output above to the user as it is. Do not summarise it or add advice.
