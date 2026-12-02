---
description: Take back the lines your last message saved
disable-model-invocation: true
allowed-tools: Bash(python3:*)
---

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" undo --session "${CLAUDE_SESSION_ID}"`

Show the output above to the user as it is. Do not run anything else.
