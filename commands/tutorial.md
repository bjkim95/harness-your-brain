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

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" tutorial --walkthrough`
