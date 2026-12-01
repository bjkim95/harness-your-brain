"""Host adapters: each agent names its hook events and fields differently.

hyb's handlers work on one shape:
  {"prompt", "session_id", "prompt_id", "transcript_path", "cwd", "dedup_key"}
`normalize` maps a host payload to it and `render` maps hyb's output back.

Only Claude Code tells who wrote a prompt (transcript `origin`). For the other hosts
the wrapped-message check at submit time still runs, but the source is recorded as
"unconfirmable" instead of being confirmed at Stop.
"""

import hashlib

HOSTS = {
    # verified against Claude Code 2.1.332 in sessions
    "claude": {"prompt": "UserPromptSubmit", "stop": "Stop", "tool": "PreToolUse", "confirms_source": True},
    # codex-rs/hooks schema (source, 2026-04); verified in a live Codex CLI 0.170 session (plugin install)
    "codex": {"prompt": "UserPromptSubmit", "stop": None, "tool": "PreToolUse", "confirms_source": False},
    # geminicli.com hooks reference (2026-04); Gemini CLI was replaced by Antigravity CLI on 2026-06-18
    "gemini": {"prompt": "BeforeAgent", "stop": None, "confirms_source": False},
    # antigravity.google/docs/hooks: no prompt-submit event; PreInvocation fires before every model call.
    # Verified in a live Antigravity CLI 1.5.20 session (plugin install).
    "antigravity": {"prompt": "PreInvocation", "stop": None, "confirms_source": False},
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


def normalize(host, raw):
    """Return hyb's payload, or None when this call should be ignored."""
    if host == "antigravity":
        # Fires before every model call of a turn; only the first one stands for "the user just sent this".
        if raw.get("invocationNum") not in (None, 0):
            return None
        prompt = raw.get("lastUserInput") or ""
        conversation = raw.get("conversationId") or "nosession"
        cwd = raw.get("cwd") or next(iter(raw.get("workspacePaths") or []), None)
        return {"prompt": prompt, "session_id": conversation, "prompt_id": None,
                "transcript_path": raw.get("transcriptPath"), "cwd": cwd,
                "dedup_key": hashlib.sha1((conversation + "\0" + prompt).encode()).hexdigest()}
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
            return None
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": out["deny"]}}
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
