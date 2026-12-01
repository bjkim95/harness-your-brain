"""Stage 2 (challenge, fact check), the quiet-stretch question, and packaging."""

import datetime
import json
import os
import unittest

from hyb import hooks, hosts, report, store
from tests.helpers import REPO, TempProject


def ctx(out):
    return out["hookSpecificOutput"]["additionalContext"]


def only_unit(test):
    uid = store.load_open_index(test.proj)[-1]["id"]
    return store.load_unit(test.proj, uid)


class FactCheck(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def test_prediction_turn_asks_for_facts_only(self):
        # The agent may flag a factual problem in the user's line, never offer its own guess.
        text = ctx(hooks.user_prompt_submit(self.payload("p: 2k 안에 수렴\n돌려줘")))
        self.assertIn("사실의 문제일 때만", text)
        self.assertIn("당신의 예측이나 더 나은 계획은 내놓지 마세요", text)

    def test_understanding_turn_has_no_fact_check(self):
        hooks.user_prompt_submit(self.payload("p: x\ny"))
        text = ctx(hooks.user_prompt_submit(self.payload("i: 판독기만 바꾼다는 거지", prompt_id="pid-2")))
        self.assertNotIn("사실의 문제일 때만", text)


class Challenge(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def test_challenge_in_the_same_message_quotes_the_saved_lines(self):
        out = hooks.user_prompt_submit(self.payload("p: 2k 안에 수렴\no: 안 되면 되돌림\nc:\n돌려줘"))
        text = ctx(out)
        self.assertIn("2k 안에 수렴", text)
        self.assertIn("안 되면 되돌림", text)
        self.assertIn("반대편 논리", text)
        unit = only_unit(self)
        # `c:` is a procedure, not a judgement: it is not stored as one of the user's lines.
        self.assertEqual([l["key"] for l in unit["lines"]], ["predict", "otherwise"])
        self.assertIn("challenged_at", unit)

    def test_challenge_alone_targets_this_sessions_open_unit(self):
        hooks.user_prompt_submit(self.payload("p: A의 예측\n작업 A"))
        text = ctx(hooks.user_prompt_submit(self.payload("반론: 데이터 크기 쪽에서", prompt_id="pid-2")))
        self.assertIn("A의 예측", text)
        self.assertIn("데이터 크기 쪽에서", text)

    def test_focus_on_o_quotes_only_the_plan(self):
        hooks.user_prompt_submit(self.payload("p: 예측줄\no: 계획줄\n작업"))
        text = ctx(hooks.user_prompt_submit(self.payload("c: o", prompt_id="pid-2")))
        self.assertIn("계획줄", text)
        self.assertNotIn("예측줄", text)

    def test_nothing_to_challenge_says_so(self):
        out = hooks.user_prompt_submit(self.payload("c:"))
        self.assertNotIn("hookSpecificOutput", out)
        self.assertIn("반론할", out["systemMessage"])

    def test_revision_after_challenge_keeps_the_original_first(self):
        hooks.user_prompt_submit(self.payload("p: 처음 예측\n작업"))
        uid = only_unit(self)["id"]
        hooks.user_prompt_submit(self.payload("c:", prompt_id="pid-2"))
        hooks.user_prompt_submit(self.payload("p: #%s 고친 예측" % uid[-4:], prompt_id="pid-3"))
        lines = store.load_unit(self.proj, uid)["lines"]
        self.assertEqual(lines[0]["text"], "처음 예측")  # comparisons use the original
        self.assertEqual((lines[1]["revision"], lines[1]["after_challenge"]), (True, True))

    def test_wrapped_challenge_is_ignored(self):
        hooks.user_prompt_submit(self.payload("p: x\ny"))
        out = hooks.user_prompt_submit(self.payload("<cross-session-message>\nc:\n</cross-session-message>",
                                                    prompt_id="pid-2"))
        self.assertNotIn("hookSpecificOutput", out)
        self.assertNotIn("challenged_at", only_unit(self))

    def test_terminal_challenge_prints_the_request(self):
        hooks.user_prompt_submit(self.payload("p: 터미널 예측\n작업"))
        r = self.run_cli("challenge")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("터미널 예측", r.stdout)


class QuietStretch(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def backdate(self, days):
        store.write_json(store.hyb_dir(self.proj, "last_line.json"),
                         {"ts": store.iso(store.now() - datetime.timedelta(days=days))})

    def test_asks_once_after_the_set_days(self):
        self.backdate(15)
        first = hooks.user_prompt_submit(self.payload("그냥 질문"))
        self.assertIn("15일", first["systemMessage"])
        self.assertIsNone(hooks.user_prompt_submit(self.payload("또 질문", prompt_id="pid-2")))  # once

    def test_not_asked_before_the_set_days(self):
        self.backdate(13)
        self.assertIsNone(hooks.user_prompt_submit(self.payload("그냥 질문")))

    def test_writing_a_line_is_the_answer_and_resets_the_clock(self):
        self.backdate(15)
        out = hooks.user_prompt_submit(self.payload("p: x\ny"))
        self.assertNotIn("15일", out["systemMessage"])
        self.assertEqual(report.build(self.proj).count("마지막 사람 줄: 0일 전"), 1)

    def test_skip_counts_as_using_it(self):
        self.backdate(15)
        hooks.user_prompt_submit(self.payload("s: 마감이라 예측 없이\n작업"))
        self.assertIsNone(hooks.user_prompt_submit(self.payload("그냥 질문", prompt_id="pid-2")))

    def test_stop_pauses_and_resume_restores(self):
        r = self.run_cli("idle", "stop", "논문", "마감")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = hooks.user_prompt_submit(self.payload("p: x\ny"))
        self.assertIn("일시 중지", out["systemMessage"])
        self.assertEqual(store.load_open_index(self.proj), [])
        self.assertIn("일시 중지 상태", report.build(self.proj))
        self.run_cli("resume")
        hooks.user_prompt_submit(self.payload("p: x\ny", prompt_id="pid-2"))
        self.assertEqual(len(store.load_open_index(self.proj)), 1)
        reasons = [e.get("reason") for e in store.read_events(self.proj) if e["type"] == "idle_stop"]
        self.assertEqual(reasons, ["논문 마감"])  # the reason is kept as typed


class SameStoreTwice(TempProject):
    def test_one_prompt_reaching_hyb_twice_is_saved_once(self):
        # e.g. installed both as a plugin and by config edit: two hook runs, one prompt.
        self.init()
        first = hooks.user_prompt_submit(self.payload("p: x\ny", prompt_id="same"))
        second = hooks.user_prompt_submit(self.payload("p: x\ny", prompt_id="same"))
        self.assertIsNotNone(first)
        self.assertIsNone(second)
        self.assertEqual(len(store.load_open_index(self.proj)), 1)


class CheapWithoutHyb(unittest.TestCase):
    def test_ordinary_prompts_are_rejected_before_any_locale_is_read(self):
        from hyb import lines as L
        for prompt in ("그냥 질문", "fix the bug in main.py", "", "\n\n안녕"):
            self.assertFalse(L.looks_like_prefix(prompt), prompt)
        for prompt in ("p: x", "예측: x", "My understanding: x", "  c:"):
            self.assertTrue(L.looks_like_prefix(prompt), prompt)


class QuietStretchPerSession(TempProject):
    def test_each_session_is_asked_once_and_the_report_shows_no_answer(self):
        self.init()
        store.write_json(store.hyb_dir(self.proj, "last_line.json"),
                         {"ts": store.iso(store.now() - datetime.timedelta(days=20))})
        self.assertIsNotNone(hooks.user_prompt_submit(self.payload("질문", session="worker-pane")))
        self.assertIsNone(hooks.user_prompt_submit(self.payload("질문", prompt_id="b", session="worker-pane")))
        # The human's own pane still gets asked: the first ask may have landed where nobody reads.
        self.assertIsNotNone(hooks.user_prompt_submit(self.payload("질문", prompt_id="c", session="human-pane")))
        self.assertIn("2개 세션에서 물었고 아직 답 없음", report.build(self.proj))
        self.run_cli("idle", "slipped", "바빴음")
        self.assertNotIn("아직 답 없음", report.build(self.proj))


class Packaging(unittest.TestCase):
    def load(self, *parts):
        with open(os.path.join(REPO, *parts), encoding="utf-8") as fh:
            return json.load(fh)

    def test_shared_hook_file_works_for_claude_and_codex(self):
        cmds = [h["command"] for groups in self.load("hooks", "hooks.json")["hooks"].values()
                for g in groups for h in g["hooks"]]
        for cmd in cmds:
            self.assertIn("${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}", cmd)  # Codex sets PLUGIN_ROOT
            self.assertIn(" hook auto ", cmd)

    def test_payload_shape_tells_hosts_apart(self):
        self.assertEqual(hosts.detect("UserPromptSubmit", {"prompt_id": "x"}), "claude")
        self.assertEqual(hosts.detect("UserPromptSubmit", {"turn_id": "t"}), "codex")
        self.assertEqual(hosts.detect("PreInvocation", {"conversationId": "c"}), "antigravity")
        self.assertEqual(hosts.detect("BeforeAgent", {}), "gemini")

    def test_every_plugin_manifest_names_hyb(self):
        self.assertEqual(self.load(".claude-plugin", "plugin.json")["name"], "hyb")
        self.assertEqual(self.load(".codex-plugin", "plugin.json")["name"], "hyb")
        self.assertEqual(self.load(".antigravity-plugin", "plugin.json")["name"], "hyb")
        self.assertEqual(self.load(".agents", "plugins", "marketplace.json")["plugins"][0]["name"], "hyb")
        self.assertIn("hook antigravity PreInvocation", json.dumps(self.load("hooks.json")))


if __name__ == "__main__":
    unittest.main()
