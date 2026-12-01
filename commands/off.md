---
description: Turn hyb off in this project (the mode is kept for /hyb:on)
disable-model-invocation: true
allowed-tools: Bash(python3:*)
argument-hint: "[reason]"
---

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" off $ARGUMENTS`

Show the output above to the user as it is. Do not run anything else.
