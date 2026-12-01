"""hyb promote and hyb revisit. Fixtures are synthetic."""

import datetime

from hyb import flow, hooks, probe, report, store
from tests.helpers import TempProject

RECEIPT = ("판정: 13% overlap; 0.79 without it\n증거:\n- [path] analysis/overlap.csv (직접 실행)\n"
           "미확인: same person under two IDs; whether v1 overlaps too\nhyb unit UID")


class Base(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def say(self, text, pid, session="sess-a"):
        return hooks.user_prompt_submit(self.payload(text, prompt_id=pid, session=session))

    def finished(self, pid="a"):
        """A unit with a prediction, a receipt and a u:, as after a normal day."""
        self.say("p: overlap above 5%\ncount it", pid)
        uid = store.load_open_index(self.proj)[-1]["id"]
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": RECEIPT.replace("UID", uid)})
        self.say("u: one val split only", pid + "u")
        return uid


class Promote(Base):
    def test_first_look_lists_every_limit_and_hands_over_the_line_to_copy(self):
        uid = self.finished()
        text, context = flow.promote(self.proj)
        self.assertIsNone(context)  # nothing is written until the user has decided
        for piece in ("p: overlap above 5%", "판정: 13% overlap", "analysis/overlap.csv",
                      "1. same person under two IDs", "2. whether v1 overlaps too", "3. one val split only",
                      "hyb promote %s 1:명시 2:명시 3:명시" % uid[-4:]):
            self.assertIn(piece, text)

    def test_every_limit_needs_a_decision_and_an_omission_needs_a_reason(self):
        uid = self.finished()
        for choices in (["1:명시", "2:명시"], ["1:명시", "2:생략", "3:명시"]):
            text, context = flow.promote(self.proj, uid, choices)
            self.assertIsNone(context)
            self.assertIn("결정이 없거나", text)
        self.assertNotIn("promotions", store.load_unit(self.proj, uid))

    def test_the_agent_is_asked_to_state_only_what_the_user_chose_to_state(self):
        uid = self.finished()
        text, context = flow.promote(self.proj, uid, ["1:state", "2:omit:v2 only", "3:명시"])  # any language's words
        self.assertIn("리뷰어가", text)  # one question about the omission, no block
        self.assertIn("same person under two IDs", context)
        self.assertIn("one val split only", context)
        body, _, below = context.partition("글 아래에")  # left out of the text, listed below it for reviewers
        self.assertNotIn("whether v1 overlaps too", body)
        self.assertIn("whether v1 overlaps too (v2 only)", below)
        [record] = store.load_unit(self.proj, uid)["promotions"]
        self.assertEqual([l["decision"] for l in record["limits"]], ["state", "omit", "state"])

    def test_a_hold_means_nothing_goes_out(self):
        uid = self.finished()
        text, context = flow.promote(self.proj, uid, ["1:명시", "2:보류", "3:명시"])
        self.assertIsNone(context)
        self.assertIn("보류", text)
        self.assertTrue(store.load_unit(self.proj, uid)["promotions"][0]["held"])

    def test_by_default_it_takes_the_latest_finished_work_with_a_prediction(self):
        uid = self.finished()
        self.say("s: deadline\nredraw", "s")
        skip = store.load_session(self.proj, "sess-a")["last_unit"]
        self.say("u: #%s axis range unchecked" % skip[-4:], "su")  # a skip closed later is not a result
        self.assertIn(uid, flow.promote(self.proj)[0])

    def test_from_the_chat_the_decision_turns_into_an_instruction_for_the_agent(self):
        uid = self.finished()
        self.assertIn("1:명시", self.say("hyb promote", "c")["_output"])
        out = self.say("hyb promote %s 1:명시 2:명시 3:명시" % uid[-4:], "d")
        self.assertIn("붙여 넣을", out["hookSpecificOutput"]["additionalContext"])


class Revisit(Base):
    def test_a_few_deferred_items_each_with_its_own_answer_line(self):
        uid = self.finished()
        flow.promote(self.proj, uid, ["1:명시", "2:생략:v2 only", "3:명시"])
        self.say("s: deadline\nredraw", "s1", session="sess-b")
        self.say("s: no time\nrerun", "s2", session="sess-c")
        self.say("p: old guess\nold work", "o1", session="sess-d")
        old = next(e["id"] for e in store.load_open_index(self.proj)  # by its line: same-second ids sort freely
                   if store.load_unit(self.proj, e["id"])["lines"][0]["text"] == "old guess")
        unit = store.load_unit(self.proj, old)
        unit["opened_at"] = store.iso(store.now() - datetime.timedelta(days=30))
        store.save_unit(self.proj, unit)
        text = flow.revisit(self.proj)
        self.assertIn("4개 중 3개", text)  # never the whole pile at once
        self.assertEqual(text.count("답하기: u: #"), 3)

    def test_drop_stops_showing_an_item(self):
        self.say("s: deadline\nredraw", "s1")
        uid = store.load_session(self.proj, "sess-a")["last_unit"]
        self.assertIn(uid, flow.revisit(self.proj))
        flow.revisit(self.proj, drop=uid[-4:])
        self.assertEqual(flow.revisit(self.proj), "미뤄 둔 것이 없습니다.")

    def test_a_prediction_cannot_be_written_after_the_result_but_a_limit_can(self):
        self.say("s: deadline\nredraw", "s1")
        uid = store.load_session(self.proj, "sess-a")["last_unit"]
        out = self.say("p: #%s it would change" % uid[-4:], "late-p")
        self.assertIn("결과 전에만", out["systemMessage"])
        self.say("u: #%s axis range unchecked" % uid[-4:], "late-u")
        lines = store.load_unit(self.proj, uid)["lines"]
        self.assertEqual([l["key"] for l in lines], ["skip", "unchecked"])
        self.assertTrue(lines[1]["retro"])  # written afterwards, and marked so


class Plumbing(Base):
    def test_unchecked_is_read_inline_or_as_a_list_in_any_language(self):
        self.assertEqual(probe.unchecked_of("Verdict: x\nUnchecked: a; b\n"), "a; b")
        self.assertEqual(probe.unchecked_of("**未確認：**\n- a\n- b\n\nhyb unit x"), "a; b")
        self.assertIsNone(probe.unchecked_of("Verdict: x"))

    def test_the_report_hands_over_the_lines_to_type(self):
        uid = self.finished()
        self.say("s: deadline\nredraw", "s1")
        out = report.build(self.proj)
        self.assertIn("hyb promote " + uid[-4:], out)
        self.assertIn("hyb revisit", out)


class PromoteFixes(Base):
    def test_without_a_receipt_the_prediction_is_never_passed_off_as_the_result(self):
        self.say("p: overlap above 5%\ncount it", "a")
        uid = store.load_open_index(self.proj)[-1]["id"]
        self.say("u: one val split only", "au")
        text, context = flow.promote(self.proj, uid, ["1:명시"])
        self.assertIn("기록된 판정 없음", text)
        self.assertNotIn("overlap above 5%", context)  # the agent checks the source first
        self.assertIn("원천에서 결과를 다시 확인", context)

    def test_a_missing_decision_hands_back_the_line_with_what_was_decided(self):
        uid = self.finished()
        text, context = flow.promote(self.proj, uid, ["1:생략:부록에", "둠"])  # a reason typed without quotes
        self.assertIsNone(context)
        self.assertIn('hyb promote %s 1:생략:"부록에 둠" 2:명시 3:명시' % uid[-4:], text)

    def test_an_unknown_word_records_nothing(self):
        uid = self.finished()
        text, context = flow.promote(self.proj, uid, ["1:넣기", "2:명시", "3:명시"])
        self.assertIn("넣기", text)
        self.assertNotIn("promotions", store.load_unit(self.proj, uid))

    def test_with_nothing_to_decide_the_line_goes_through(self):
        self.say("p: overlap above 5%\ncount it", "a")
        uid = store.load_open_index(self.proj)[-1]["id"]
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": "판정: 13%\nhyb unit " + uid})
        self.say("u: #%s 없음" % uid[-4:], "au")
        unit = store.load_unit(self.proj, uid)
        unit["lines"] = unit["lines"][:1]  # no u:, no Unchecked: nothing on record to decide
        store.save_unit(self.proj, unit)
        first, _ = flow.promote(self.proj, uid)
        self.assertIn("hyb promote %s 진행" % uid[-4:], first)
        self.assertIsNotNone(flow.promote(self.proj, uid, ["진행"])[1])  # it used to loop on the first view
