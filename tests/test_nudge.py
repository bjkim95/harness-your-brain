"""nudge mode: before work the user will judge, the agent asks for a p: once. Fixtures are synthetic."""

from hyb import hooks, probe, report, store
from tests.helpers import TempProject


def ctx(out):
    return ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext") or ""


class Nudge(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def say(self, text, pid="pid-1", session="sess-a"):
        return hooks.user_prompt_submit(self.payload(text, prompt_id=pid, session=session))

    def test_by_default_a_message_without_a_line_carries_the_ask(self):
        text = ctx(self.say("compare lr 1e-4 and 3e-4"))
        self.assertIn("`hyb:`", text)  # the marker that lets hyb count the asks
        self.assertIn("단순 수정", text)  # and the agent is told when not to ask

    def test_quiet_mode_says_nothing_to_the_agent(self):
        r = self.run_cli("mode", "quiet")
        self.assertIn("quiet", r.stdout)
        self.assertEqual(ctx(self.say("compare lr 1e-4 and 3e-4")), "")

    def test_while_a_prediction_is_under_way_the_receipt_reminder_goes_instead(self):
        self.say("p: 3e-4 converges faster\ncompare them")
        text = ctx(self.say("go ahead", "pid-2"))
        self.assertIn("hyb unit", text)
        self.assertNotIn("`p: (예상)`", text)  # no ask for a prediction while one is under way
        self.assertIn("`m: (이 제안을 내 말로)`", text)  # an m: can still be invited for a proposal

    def test_an_m_is_invited_only_when_the_agent_waits_on_a_proposal_and_not_when_quiet(self):
        text = ctx(self.say("why does the loss spike after epoch 30?"))
        self.assertIn("`m: (이 제안을 내 말로)`", text)
        self.assertIn("승인을 기다릴 때만", text)  # the agent decides; plain edits and answers are left alone
        self.run_cli("mode", "quiet")
        self.assertEqual(ctx(self.say("why does the loss spike after epoch 30?", "pid-q")), "")

    def test_the_agents_m_invitation_is_counted_apart_from_p(self):
        ask = "hyb: 진행하기 전에 이 제안을 내 말로 한 줄 적어 보세요: `m: (이 제안을 내 말로)`. 그냥 승인해도 됩니다."
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": ask})
        self.say("p: x\ny")
        out = report.build(self.proj)
        self.assertIn("m:을 권한 횟수 1", out)
        self.assertNotIn("p:를 물어본 횟수", out)

    def test_mode_from_the_chat(self):
        out = self.say("hyb mode quiet")
        self.assertIn("quiet", out["_output"])
        self.assertEqual(store.load_config(self.proj)["mode"], "quiet")

    def test_the_agents_ask_is_counted_and_shown(self):
        ask = "hyb: 돌리기 전에 예상(p:)을 한 줄 남기실래요? s:로 답하거나 그냥 진행하라고 하셔도 됩니다."
        self.assertTrue(probe.asked_for_p("**" + ask + "**"))
        self.assertFalse(probe.asked_for_p("판정: done\nhyb unit 261201-abcd"))
        # Antigravity passes hyb's own notice on as the reply's first line: not a question
        self.assertFalse(probe.asked_for_p('hyb: 예측 저장 → unit 261202-7a7a "평균"\n\n판정: 0.81'))
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": ask})
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": ask})  # same Stop twice
        self.say("p: x\ny")  # something to report
        self.assertIn("p:를 물어본 횟수 1", report.build(self.proj))
