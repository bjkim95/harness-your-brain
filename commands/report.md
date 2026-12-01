---
description: Show what hyb recorded and what it could not confirm
disable-model-invocation: true
allowed-tools: Bash(python3:*)
argument-hint: "[--days N]"
---

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" report $ARGUMENTS`

Show the output above to the user as it is. Do not summarise it or add advice.
