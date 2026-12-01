"""Host adapters: each agent names its hook events and fields differently.

hyb's handlers work on one shape:
  {"prompt", "session_id", "prompt_id", "transcript_path", "cwd", "dedup_key"}
`normalize` maps a host payload to it and `render` maps hyb's output back.

Only Claude Code tells who wrote a prompt (transcript `origin`). For the other hosts
the wrapped-message check at submit time still runs, but the source is recorded as
"unconfirmable" instead of being confirmed at Stop.
"""

import hashlib
import json
import os
import re

HOSTS = {
    # verified against Claude Code 2.1.332 in sessions
    "claude": {"prompt": "UserPromptSubmit", "stop": "Stop", "tool": "PreToolUse", "confirms_source": True},
    # codex-rs/hooks schema (source, 2026-04); verified in a live Codex CLI 0.170 session (plugin install)
    # Stop carries last_assistant_message (schema in the 0.170 binary), so receipts are recorded there too.
    "codex": {"prompt": "UserPromptSubmit", "stop": "Stop", "tool": "PreToolUse", "confirms_source": False},
    # geminicli.com hooks reference (2026-04); Gemini CLI was replaced by Antigravity CLI on 2026-06-18
    "gemini": {"prompt": "BeforeAgent", "stop": None, "confirms_source": False},
    # antigravity.google/docs/hooks (and the copy agy ships): no prompt-submit event; PreInvocation fires
    # before every model call. Stop has no reply text, only transcriptPath; PreToolUse takes {"decision"}.
    "antigravity": {"prompt": "PreInvocation", "stop": "Stop", "tool": "PreToolUse", "confirms_source": False},
}


def detect(event, raw):
    """For the hook file shared by several hosts (`hook auto ...`): tell them apart by payload shape."""
    if "lastUserInput" in raw or "conversationId" in raw:
        return "antigravity"
    if "turn_id" in raw:
        return "codex"
    if event in ("BeforeAgent", "AfterAgent"):
        return "gemini"
    return "claude"


def kind_of(host, event):
    spec = HOSTS.get(host)
    if not spec:
        return None
    if event == spec["prompt"]:
        return "prompt"
    if spec["stop"] and event == spec["stop"]:
        return "stop"
    if spec.get("tool") and event == spec["tool"]:
        return "tool"
    return None


TAIL_BYTES = 1 << 20  # the transcript grows for days and lives on shared storage: read only its end


def antigravity_last_reply(transcript_path):
    """The agent's latest finished reply in an Antigravity transcript, or None. transcript.jsonl cuts long
    entries in the middle, so the untruncated transcript_full.jsonl next to it is read when it exists."""
    if not transcript_path:
        return None
    full = os.path.join(os.path.dirname(transcript_path), "transcript_full.jsonl")
    path = full if os.path.exists(full) else transcript_path
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - TAIL_BYTES))
            tail = fh.read().decode("utf-8", "replace")
    except OSError:
        return None
    rows = tail.splitlines()[1:] if size > TAIL_BYTES else tail.splitlines()  # the first may be cut
    for row in reversed(rows):
        try:
            step = json.loads(row)
        except ValueError:
            continue
        if step.get("source") == "MODEL" and step.get("type") == "PLANNER_RESPONSE" and step.get("content"):
            return step["content"]
    return None


def normalize(host, raw, kind="prompt"):
    """Return hyb's payload, or None when this call should be ignored."""
    if host == "antigravity":
        conversation = raw.get("conversationId") or "nosession"
        cwd = raw.get("cwd") or next(iter(raw.get("workspacePaths") or []), None)
        base = {"session_id": conversation, "cwd": cwd, "transcript_path": raw.get("transcriptPath")}
        if kind == "stop":  # the reply is read later, once hooks know this is a hyb project
            return dict(base, reply_transcript=raw.get("transcriptPath"))
        if kind == "tool":
            call = raw.get("toolCall") or {}
            args = call.get("args") if isinstance(call.get("args"), dict) else {}
            path = next((v for k, v in args.items() if isinstance(v, str) and
                         re.search(r"(file|path)$", k, re.I)), "")
            return dict(base, tool_name=call.get("name"),
                        tool_input={"command": args.get("CommandLine") or args.get("command") or "",
                                    "file_path": path})
        # Fires before every model call of a turn; only the first one stands for "the user just sent this".
        if raw.get("invocationNum") not in (None, 0):
            return None
        prompt = raw.get("lastUserInput") or ""
        return dict(base, prompt=prompt, prompt_id=None,
                    dedup_key=hashlib.sha1((conversation + "\0" + prompt).encode()).hexdigest(),
                    # the reply to the previous message, in case Stop ran before it reached the file
                    reply_transcript=raw.get("transcriptPath"))
    payload = dict(raw)
    if host == "codex" and not payload.get("prompt_id"):
        payload["prompt_id"] = raw.get("turn_id")
    return payload


RELAY_SHOWN = ("hyb: the user typed `{cmd}` to run a hyb command. hyb ran it and already showed the output "
               "below to the user. Do not repeat it and do not run anything; reply with one short line.\n\n{text}")
RELAY_NOTICE = "hyb: begin your reply with this line, as it is, so the user sees it: {text}"
RELAY_NO_CHANNEL = ("hyb: the user typed `{cmd}` to run a hyb command, and hyb ran it. This agent has no other way "
                    "to show hyb's output, so show the output below to the user exactly as it is, in a code block, "
                    "and do nothing else.\n\n{text}")


def render(host, kind, out):
    """hyb output -> what this host accepts on stdout (None = print nothing)."""
    if kind == "tool":
        if not out or "deny" not in out:
            return None  # never "allow": that would also skip the user's own permission prompt
        if host == "antigravity":
            return {"decision": "deny", "reason": out["deny"]}
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": out["deny"]}}
    if kind == "stop":  # a line for the user after a receipt; Antigravity has no channel for it at Stop
        return out if out and host != "antigravity" else None
    if out and "_output" in out:  # a typed `hyb <command>`. Not a blocked prompt: Claude shows a block
        # as "operation blocked by hook" and puts the command back in the input box (checked 2026-12-01).
        text, cmd = out["_output"] or "(no output)", out["_command"]
        if host == "antigravity":
            return {"injectSteps": [{"systemMessage": {"systemMessage": RELAY_NO_CHANNEL.format(cmd=cmd, text=text)}}]}
        return {"systemMessage": text, "hookSpecificOutput": {
            "hookEventName": HOSTS[host]["prompt"], "additionalContext": RELAY_SHOWN.format(cmd=cmd, text=text)}}
    if host == "antigravity":
        # No user-only message channel: errorMessage would show as an error. Instructions go in injectSteps,
        # and hyb's notice to the user is passed on through the agent's reply.
        context = ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext")
        notice = (out or {}).get("systemMessage")
        if notice:
            context = RELAY_NOTICE.format(text=notice) + ("\n\n" + context if context else "")
        return {"injectSteps": [{"systemMessage": {"systemMessage": context}}]} if context else {}
    if not out:
        return None
    out = dict(out)
    specific = out.get("hookSpecificOutput")
    if specific:
        out["hookSpecificOutput"] = dict(specific, hookEventName=HOSTS[host]["prompt"])
    return out
