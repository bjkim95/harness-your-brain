"""Confirm who wrote a prompt by reading the agent's transcript after the turn.

Claude Code writes the prompt entry to the transcript after UserPromptSubmit has
run, so the lookup happens at Stop. The entry carries `origin.kind` ("human" for
typed prompts, "peer" for messages from other sessions or agents). We remember the
transcript size at submit time and scan forward from there, because a long turn
can push the entry far from the end of the file.
"""

import json

BACKTRACK = 65536  # in case the entry was written slightly before the size was taken


def lookup_origin(path, prompt_id, offset=0):
    """Return the `origin` dict of the prompt entry, {} if it has none, None if not found."""
    if not path or not prompt_id:
        return None
    try:
        fh = open(path, "rb")
    except OSError:
        return None
    with fh:
        fh.seek(max(0, int(offset or 0) - BACKTRACK))
        if fh.tell():
            fh.readline()  # drop the partial line
        needle = prompt_id.encode()
        for raw in fh:
            if needle not in raw:
                continue
            try:
                rec = json.loads(raw)
            except ValueError:
                continue
            content = (rec.get("message") or {}).get("content")
            # the prompt itself has string content; tool results share promptId but are lists
            if rec.get("type") == "user" and rec.get("promptId") == prompt_id and isinstance(content, str):
                return rec.get("origin") or {}
    return None


def source_from_origin(origin):
    """human / relayed only when the transcript says so; anything else is unknown.

    Headless runs (`claude -p`, entrypoint sdk-cli) write prompt entries without an
    `origin` field: that means "cannot confirm", not "came from someone else".
    """
    kind = (origin or {}).get("kind")
    if not kind:
        return "unknown"
    return "human" if kind == "human" else "relayed"
