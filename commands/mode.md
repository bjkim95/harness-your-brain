---
description: Show or change how hyb asks: quiet, nudge or strict
disable-model-invocation: true
allowed-tools: Bash(python3:*)
argument-hint: "[quiet|nudge|strict]"
---

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" mode $ARGUMENTS`

Show the output above to the user as it is. Do not run anything else.
