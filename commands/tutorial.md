---
description: Walk through one task with example hyb lines; give a research topic to get examples next to it
disable-model-invocation: true
allowed-tools: Bash(python3:*)
argument-hint: "[your research topic | a tutorial name | --sandbox]"
---

!`python3 -I "${CLAUDE_PLUGIN_ROOT}/bin/hyb" tutorial --chat $ARGUMENTS`

If the output above ends with instructions for writing a walkthrough, follow them. Otherwise show the output to the user as it is.
