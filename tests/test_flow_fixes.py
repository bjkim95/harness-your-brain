"""Day-to-day flow: closing and opening in one message, empty lines, challenge first, reminders,
language, and Antigravity's missing message channel. Fixtures are synthetic."""

import glob
import json

from hyb import hooks, hosts, store
from tests.helpers import TempProject


def ctx(out):
    return ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext") or ""


class Flow(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def say(self, text, pid, session="sess-a", **extra):
        return hooks.user_prompt_submit(self.payload(text, prompt_id=pid, session=session, **extra))

    def units(self):
        out = {}
        for f in glob.glob(self.proj + "/.hyb/units/*.json"):
            with open(f, encoding="utf-8") as fh:
                unit = json.load(fh)
            out[unit["id"]] = unit
        return out

    def test_u_and_the_next_p_in_one_message_close_the_old_unit_and_open_a_new_one(self):
        # The common move after reading a result: note its limit and ask the next question.
        self.say("p: A happens\ndo A", "1")
        self.say("u: only seed 0\np: B happens\ndo B", "2")
        by_first = {u["lines"][0]["text"]: u for u in self.units().values()}
        self.assertEqual(by_first["A happens"]["status"], "closed")
        self.assertEqual([l["text"] for l in by_first["A happens"]["lines"]], ["A happens", "only seed 0"])
        self.assertEqual(by_first["B happens"]["status"], "open")

    def test_both_units_get_their_source_confirmed(self):
        path = self.transcript([{"type": "user", "promptId": "2", "origin": {"kind": "human"},
                                 "message": {"role": "user", "content": "u: x\np: y\nz"}}])
        self.say("p: A\ndo A", "1", transcript_path=path)
        self.say("u: x\np: y\nz", "2", transcript_path=path)
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "transcript_path": path})
        sources = {l["text"]: l["source"] for u in self.units().values() for l in u["lines"] if l["prompt_id"] == "2"}
        self.assertEqual(sources, {"x": "human", "y": "human"})

    def test_a_prefix_with_nothing_after_it_is_not_saved_as_an_empty_line(self):
        out = self.say("p:\nthe accuracy drop is leakage\ncheck it", "1")
        self.assertEqual(self.units(), {})
        self.assertIn("같은 줄에 내용이 없어", out["systemMessage"])

    def test_closing_alone_asks_the_agent_not_to_start_work(self):
        self.say("p: A\ndo A", "1")
        out = self.say("u: only seed 0", "2")
        self.assertIn("새 작업을 시작하지 말고", ctx(out))
        out = self.say("p: B\ndo B", "3")
        self.assertNotIn("새 작업을 시작하지 말고", ctx(self.say("u: x\nnow do C", "4")))

    def test_with_a_challenge_in_the_same_message_the_task_waits(self):
        out = self.say("p: A\nc:\ndo A", "1")
        self.assertNotIn("영수증", ctx(out).split("반론")[0])  # no receipt instruction this turn
        self.assertIn("반론을 먼저", ctx(out))

    def test_later_turns_repeat_the_receipt_layout_until_a_receipt_or_three_turns(self):
        self.say("p: A\ndo A", "1")
        uid = next(iter(self.units()))
        self.assertIn("hyb unit %s" % uid, ctx(self.say("go ahead", "2")))
        hooks.stop({"session_id": "sess-a", "cwd": self.proj,
                    "last_assistant_message": "판정: done\nhyb unit %s" % uid})
        self.assertNotIn("hyb unit", ctx(self.say("thanks", "3")))  # the receipt came: no more reminders

    def test_reminders_stop_after_three_turns_and_stay_in_their_session(self):
        self.say("p: A\ndo A", "1")
        self.assertNotIn("hyb unit", ctx(self.say("other session", "x", session="sess-b")))
        seen = ["hyb unit" in ctx(self.say("turn %d" % i, "t%d" % i)) for i in range(5)]
        self.assertEqual(seen, [True, True, True, False, False])

    def test_init_again_with_lang_switches_the_language(self):
        r = self.run_cli("init", "--lang", "ja")
        self.assertEqual(store.load_config(self.proj)["language"], "ja")
        self.assertIn("日本語", r.stdout)

    def test_init_says_what_to_do_next(self):
        r = self.run_cli("init", cwd=self.dir)
        self.assertIn("hyb tutorial", r.stdout)


class AntigravityNotice(TempProject):
    def test_the_save_notice_reaches_the_user_through_the_agent(self):
        self.init()
        out = hooks.user_prompt_submit(self.payload("p: A\ndo A"), host="antigravity")
        step = hosts.render("antigravity", "prompt", out)["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("begin your reply with this line", step)
        self.assertIn("예측 저장", step)
