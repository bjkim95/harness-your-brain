"""The default `hyb report`: what needs you first, your own lines next to the agent's verdict."""

import unittest

from hyb import hooks, probe, report, store
from tests.helpers import TempProject


class Default(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def say(self, text, pid, session="sess-a"):
        hooks.user_prompt_submit(self.payload(text, prompt_id=pid, session=session))

    def uid(self):
        return store.load_open_index(self.proj)[-1]["id"]

    def test_an_open_prediction_is_shown_by_its_words_not_a_count(self):
        self.say("p: recall at 0.3 beats 0.5 by 5 points\ncompute recall", "a")
        out = report.build(self.proj)
        self.assertIn("p: recall at 0.3 beats 0.5 by 5 points", out)
        self.assertLess(out.index("할 일"), out.index("최근 7일:"))  # what needs you comes first

    def test_a_closed_unit_puts_your_prediction_next_to_the_verdict_and_your_u(self):
        self.say("p: overlap above 5%\ncount it", "a")
        uid = self.uid()
        hooks.stop({"session_id": "sess-a", "cwd": self.proj,
                    "last_assistant_message": "1) **판정:** 13%% 겹침\n증거:\n- [path] x.csv (직접 실행)\nhyb unit %s" % uid})
        self.say("u: one val split only", "b")
        out = report.build(self.proj)
        block = out[out.index("마무리한 일"):]
        for piece in ("p: overlap above 5%", "판정: 13% 겹침", "u: one val split only"):
            self.assertIn(piece, block)

    def test_nothing_to_report_is_not_spelled_out_as_zeros(self):
        self.say("p: x\ny", "a")
        out = report.build(self.proj)
        for quiet in ("hook 오류", "전달된 메시지", "마무리한 일", "건너뜀\n"):
            self.assertNotIn(quiet, out)

    def test_a_skip_is_listed_apart_from_open_predictions(self):
        self.say("s: deadline, no prediction\nredraw the plot", "a")
        out = report.build(self.proj)
        self.assertNotIn("할 일", out)
        self.assertIn("s: deadline, no prediction", out[out.index("건너뜀"):])


class Verdict(unittest.TestCase):
    def test_found_whatever_the_numbering_markup_or_language(self):
        for text in ("Verdict: 13% overlap", "1) **판정:** 13% overlap", "2. 结论：13% overlap", "### 判定：13% overlap"):
            self.assertEqual(probe.verdict_of("intro\n" + text + "\nmore"), "13% overlap", text)
        self.assertIsNone(probe.verdict_of("no heading here"))


if __name__ == "__main__":
    unittest.main()
