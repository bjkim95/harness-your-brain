"""hyb show, revising after a challenge, typos in the chat, and Antigravity's repeated calls."""

import datetime

from hyb import hooks, hosts, report, store
from tests.helpers import TempProject


class Show(TempProject):
    def setUp(self):
        super().setUp()
        self.init()
        hooks.user_prompt_submit(self.payload("p: overlap above 5%\ncount it"))
        self.uid = store.load_open_index(self.proj)[-1]["id"]
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message":
                    "판정: 13% overlap\n증거:\n- [path] gone.csv (직접 실행)\nhyb unit " + self.uid})

    def test_one_unit_in_full_without_opening_files(self):
        out = report.show(self.proj, self.uid[-4:])
        for piece in ("p: overlap above 5%", "판정: 13% overlap", "gone.csv", "--full"):
            self.assertIn(piece, out)
        self.assertIn("- [path] gone.csv", report.show(self.proj, self.uid, full=True))

    def test_without_an_id_it_shows_the_latest_and_a_wrong_id_says_so(self):
        self.assertIn(self.uid, report.show(self.proj))
        self.assertIn("없습니다", report.show(self.proj, "zzzz"))

    def test_from_the_chat(self):
        out = hooks.user_prompt_submit(self.payload("hyb show", prompt_id="pid-2"))
        self.assertIn("overlap above 5%", out["_output"])


class ReviseAfterChallenge(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def say(self, text, pid):
        return hooks.user_prompt_submit(self.payload(text, prompt_id=pid))

    def test_a_plain_p_after_a_challenge_revises_that_work(self):
        self.say("p: first guess\nrun it", "1")
        self.say("c:", "2")
        self.say("p: second guess", "3")  # no #id to remember
        [entry] = store.load_open_index(self.proj)
        lines = store.load_unit(self.proj, entry["id"])["lines"]
        self.assertEqual([l["text"] for l in lines], ["first guess", "second guess"])
        self.assertTrue(lines[1]["revision"])

    def test_a_p_written_later_is_new_work(self):
        # Counted in messages, not by receipts: Codex and Antigravity did not record receipts, and a p:
        # days later landed on the challenged work as a "revision".
        self.say("p: first guess\nrun it", "1")
        self.say("c:", "2")
        self.say("thanks, go on", "3")
        self.say("p: next thing\ndo it", "4")
        self.assertEqual(len(store.load_open_index(self.proj)), 2)


class ChatHints(TempProject):
    def run_cmd(self, text):
        return hooks.user_prompt_submit(self.payload(text))

    def test_a_typo_gets_the_command_it_meant(self):
        self.init()
        self.assertIn("`hyb report`", self.run_cmd("hyb repot")["_output"])

    def test_a_terminal_only_command_says_where_it_runs(self):
        self.init()
        out = self.run_cmd("hyb update")["_output"]
        self.assertIn("bin/hyb update", out)
        self.assertIn("/hyb:update", out)

    def test_a_question_about_hyb_still_goes_to_the_agent(self):
        self.init()
        for text in ("hyb 이거 뭐야", "hyb report why is it empty today"):
            self.assertNotIn("_output", self.run_cmd(text) or {}, text)


class AntigravityRepeats(TempProject):
    def call(self):
        raw = {"conversationId": "conv-1", "invocationNum": 0, "lastUserInput": "c:", "cwd": self.proj}
        return hooks.handle("antigravity", "PreInvocation", raw)

    def test_the_hosts_double_call_is_ignored_but_the_same_input_later_is_new(self):
        self.init()
        hooks.user_prompt_submit(self.payload("p: x\ny", session="conv-1"), host="antigravity")
        self.call()
        self.call()  # the host calling twice for one input
        events = [e for e in store.read_events(self.proj) if e["type"] == "challenge"]
        self.assertEqual(len(events), 1)
        state = store.load_session(self.proj, "conv-1")
        state["last_dedup_at"] = store.iso(store.now() - datetime.timedelta(seconds=60))
        store.write_json(store.session_path(self.proj, "conv-1"), state)
        self.call()  # the user typing the same short line again a minute later
        events = [e for e in store.read_events(self.proj) if e["type"] == "challenge"]
        self.assertEqual(len(events), 2)
