---
description: A few deferred items at a time, each with the line to answer it
disable-model-invocation: true
allowed-tools: Bash(python3:*)
argument-hint: "[drop ID]"
---

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" revisit $ARGUMENTS`

Show the output above to the user as it is. Do not answer the items for the user.
