---
description: Update the hyb plugin (runs Claude Code's own plugin updater)
disable-model-invocation: true
allowed-tools: Bash(python3:*)
---

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" update`

Show the output above to the user as it is, and remind them to restart their agent sessions if it says the plugin was updated. Do not run anything else.
