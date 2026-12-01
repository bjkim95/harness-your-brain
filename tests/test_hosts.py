"""Adapters for hosts other than Claude Code. Payload shapes follow each host's
published hook docs or source (synthetic values only). None of these hosts has been
run live yet, so these tests pin the contract as documented, not observed."""

import json
import os
import unittest

from hyb import hooks, report, store
from tests.helpers import TempProject

CODEX_OUTPUT_KEYS = {"continue", "stopReason", "suppressOutput", "systemMessage",
                     "decision", "reason", "hookSpecificOutput"}  # Codex rejects unknown fields


def lines_of(test):
    out = []
    for name in os.listdir(store.hyb_dir(test.proj, "units")):
        if name.endswith(".json"):
            out += store.read_json(os.path.join(store.hyb_dir(test.proj, "units"), name), {})["lines"]
    return out


class ClaudeThroughHandle(TempProject):
    def test_save_then_stop_confirms_human_through_the_dispatcher(self):
        # The path the plugin actually runs: hook claude UserPromptSubmit, then hook claude Stop.
        import json as _json
        self.init()
        path = self.transcript([{"type": "summary"}])
        out = hooks.handle("claude", "UserPromptSubmit",
                           self.payload("p: x\ny", prompt_id="pid-1", transcript_path=path))
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")
        with open(path, "a") as fh:
            fh.write(_json.dumps({"type": "user", "promptId": "pid-1", "origin": {"kind": "human"},
                                  "message": {"role": "user", "content": "p: x\ny"}}) + "\n")
        self.assertIsNone(hooks.handle("claude", "Stop", {"session_id": "sess-a", "cwd": self.proj,
                                                          "transcript_path": path}))
        line, = lines_of(self)
        self.assertEqual((line["source"], line["host"]), ("human", "claude"))


class Codex(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def payload(self, prompt):
        return {"session_id": "c-1", "turn_id": "t-1", "transcript_path": None, "cwd": self.proj,
                "hook_event_name": "UserPromptSubmit", "model": "m", "permission_mode": "default",
                "prompt": prompt}

    def test_saves_lines_and_answers_with_fields_codex_accepts(self):
        out = hooks.handle("codex", "UserPromptSubmit", self.payload("p: x\ny"))
        self.assertLessEqual(set(out), CODEX_OUTPUT_KEYS)
        self.assertEqual(set(out["hookSpecificOutput"]), {"hookEventName", "additionalContext"})
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")
        line, = lines_of(self)
        # Codex does not say who wrote a prompt: recorded as such, not as "not confirmed yet".
        self.assertEqual((line["source"], line["host"], line["prompt_id"]), ("unconfirmable", "codex", "t-1"))
        self.assertEqual(store.load_session(self.proj, "c-1").get("pending", {}), {})

    def test_wrapped_message_is_still_refused(self):
        hooks.handle("codex", "UserPromptSubmit", self.payload("<agent-message>\np: x\n</agent-message>"))
        self.assertEqual(lines_of(self), [])

    def test_report_counts_hosts_without_source_info_separately(self):
        hooks.handle("codex", "UserPromptSubmit", self.payload("p: x\ny"))
        out = report.build(self.proj, detail=True)
        self.assertIn("출처 정보를 주지 않는 호스트 1", out)
        self.assertIn("확인 못 함 0", out)


class Gemini(TempProject):
    def test_before_agent_maps_to_prompt_submit(self):
        self.init()
        raw = {"session_id": "g-1", "transcript_path": "/x", "cwd": self.proj, "hook_event_name": "BeforeAgent",
               "timestamp": "2026-12-01T00:00:00Z", "prompt": "p: x\ny"}
        out = hooks.handle("gemini", "BeforeAgent", raw)
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "BeforeAgent")
        self.assertIn("additionalContext", out["hookSpecificOutput"])
        self.assertEqual(lines_of(self)[0]["host"], "gemini")


class Antigravity(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def payload(self, prompt, n=0):
        return {"conversationId": "a-1", "workspacePaths": [self.proj], "transcriptPath": "/x/transcript.jsonl",
                "modelName": "m", "lastUserInput": prompt, "hookEventName": "PreInvocation", "cwd": self.proj,
                "invocationNum": n, "initialNumSteps": 0}

    def test_instruction_goes_in_inject_steps(self):
        out = hooks.handle("antigravity", "PreInvocation", self.payload("p: x\ny"))
        step, = out["injectSteps"]
        self.assertIn("hyb unit", step["systemMessage"]["systemMessage"])
        self.assertNotIn("systemMessage", out)  # no user-only channel: nothing pretends to be one

    def test_only_the_first_model_call_of_a_turn_saves(self):
        # PreInvocation fires before every model call; later calls carry the same lastUserInput.
        hooks.handle("antigravity", "PreInvocation", self.payload("p: x\ny", n=0))
        self.assertEqual(hooks.handle("antigravity", "PreInvocation", self.payload("p: x\ny", n=1)), {})
        hooks.handle("antigravity", "PreInvocation", self.payload("p: x\ny", n=0))  # repeated call, same input
        self.assertEqual(len(lines_of(self)), 1)

    def test_always_prints_json(self):
        r = self.run_cli("hook", "antigravity", "PreInvocation", stdin=json.dumps(self.payload("그냥 질문")))
        self.assertIsInstance(json.loads(r.stdout), dict)  # nudge or notice, but always valid JSON
        cfg = store.load_config(self.proj)
        cfg["mode"] = "quiet"
        store.save_config(self.proj, cfg)
        r = self.run_cli("hook", "antigravity", "PreInvocation", stdin=json.dumps(self.payload("또 질문")))
        self.assertEqual(json.loads(r.stdout), {})  # nothing to say: an empty object, not nothing


class UnknownHost(TempProject):
    def test_prints_nothing_and_exits_zero(self):
        r = self.run_cli("hook", "nope", "X", stdin="{}")
        self.assertEqual((r.returncode, r.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
