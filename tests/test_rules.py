"""The rules users asked for after the 0.0.11 review: strict counts messages, a unclear u: is never
guessed, a skip needs no u:, and the last message can be taken back. Fixtures are synthetic."""

import os

from hyb import flow, hooks, hosts, store
from tests.helpers import TempProject


class Base(TempProject):
    def setUp(self):
        super().setUp()
        self.init()
        self.n = 0

    def say(self, text, session="sess-a", pid=None):
        self.n += 1
        return hooks.user_prompt_submit(self.payload(text, prompt_id=pid or "m%d" % self.n, session=session))

    def run_tool(self, command, session="sess-a"):
        raw = {"session_id": session, "cwd": self.proj, "tool_name": "Bash", "tool_input": {"command": command}}
        return hosts.render("claude", "tool", hooks.pre_tool_use(raw))


class StrictCountsMessages(Base):
    def setUp(self):
        super().setUp()
        self.run_cli("mode", "strict")

    def test_a_line_covers_its_message_and_one_answer_to_the_agent_then_a_new_line_is_needed(self):
        self.say("p: 3e-4 converges faster\ncompare the two")
        uid = store.load_open_index(self.proj)[0]["id"]
        self.assertIsNone(self.run_tool("python train.py"))
        self.say("seed 0 only")  # the agent asked which seed
        self.assertIsNone(self.run_tool("python train.py"))
        self.say("u: one seed")  # finished
        self.say("now two more seeds")  # so this is new work: a skip used to open the gate for 14 days
        self.assertIsNotNone(self.run_tool("python train.py"))

    def test_a_skip_is_no_longer_a_pass_for_the_whole_session(self):
        self.say("s: smoke run\nrun it")
        self.say("ok")
        self.say("run the ablation")
        self.assertIsNotNone(self.run_tool("python ablation.py"))

    def test_the_same_message_delivered_twice_does_not_close_the_window(self):
        self.say("p: x\nrun it", pid="same")
        self.say("p: x\nrun it", pid="same")  # e.g. hyb installed two ways
        self.say("go")
        self.assertIsNone(self.run_tool("python train.py"))

    def test_undo_takes_the_pass_back_and_the_agent_cannot_undo(self):
        self.say("p: x\nrun it")
        hooks.user_prompt_submit(self.payload("hyb undo", prompt_id="u1"))
        self.assertIsNotNone(self.run_tool("python train.py"))
        self.assertIn("사용자만", str(self.run_tool("python3 bin/hyb undo")))


class UnclearU(Base):
    def test_two_open_works_in_this_window_get_lines_to_pick_from(self):
        self.say("p: A\nwork A")
        self.say("p: B\nwork B")
        out = self.say("u: one split only")
        self.assertEqual(out["systemMessage"].count("u: #"), 2)
        self.assertEqual(len(store.load_open_index(self.proj)), 2)  # nothing closed by guess

    def test_after_a_skip_a_plain_u_does_not_land_on_the_older_prediction(self):
        self.say("p: A\nwork A")
        self.say("s: deadline\nwork B")
        self.say("u: axis unchecked")
        self.assertEqual(len(store.load_open_index(self.proj)), 1)

    def test_an_unclear_u_next_to_a_p_still_saves_the_p(self):
        self.say("p: A\nwork A", session="other")
        out = self.say("u: one split only\np: B\nwork B")
        self.assertIn("u: #", out["systemMessage"])
        self.assertIn("hyb unit", out["hookSpecificOutput"]["additionalContext"])  # the receipt layout too
        self.assertEqual(len(store.load_open_index(self.proj)), 2)

    def test_the_one_open_work_of_this_window_is_obvious(self):
        self.say("p: A\nwork A")
        self.say("u: one split only")
        self.assertEqual(store.load_open_index(self.proj), [])


class Skips(Base):
    def test_a_skip_never_waits_for_u_but_comes_back_in_revisit(self):
        self.say("s: deadline\nredraw")
        uid = store.load_session(self.proj, "sess-a")["last_unit"]
        self.assertNotIn("systemMessage", self.say("hello", session="next-day") or {})  # no "open work" notice
        self.assertIn(uid, flow.revisit(self.proj))
        self.say("u: #%s axis range unchecked" % uid[-4:])
        self.assertNotIn(uid, flow.revisit(self.proj))


class Undo(Base):
    def test_a_u_taken_back_reopens_the_work(self):
        self.say("p: A\nwork A")
        uid = store.load_open_index(self.proj)[0]["id"]
        self.say("u: one split only")
        self.assertIn("되돌렸습니다", hooks.user_prompt_submit(self.payload("hyb undo", prompt_id="u1"))["_output"])
        unit = store.load_unit(self.proj, uid)
        self.assertEqual((unit["status"], [l["key"] for l in unit["lines"]]), ("open", ["predict"]))

    def test_a_p_taken_back_removes_the_work_it_started_and_only_once(self):
        self.say("p: typo\nwork")
        self.assertIn("지움", self.run_cli("undo").stdout)
        self.assertEqual(store.load_open_index(self.proj), [])
        self.assertIn("되돌릴 줄이 없습니다", self.run_cli("undo").stdout)


class RevisitPaging(Base):
    def test_each_call_shows_the_next_few(self):
        for i in range(5):
            self.say("s: reason %d\nwork %d" % (i, i), session="s%d" % i)
        first, second = flow.revisit(self.proj), flow.revisit(self.proj)
        ids = lambda text: {l.split()[0] for l in text.splitlines() if l.startswith("  2")}
        self.assertEqual(len(ids(first) | ids(second)), 5)

    def test_answering_a_limit_left_out_takes_it_off_the_list(self):
        self.say("p: A\nwork A")
        uid = store.load_open_index(self.proj)[0]["id"]
        self.say("u: one split only")
        flow.promote(self.proj, uid, ["1:생략:v2 only"])
        self.assertIn(uid + "#1", flow.revisit(self.proj))
        self.say("u: #%s the other splits come next paper" % uid[-4:])  # the line revisit hands over
        self.assertEqual(flow.revisit(self.proj), "미뤄 둔 것이 없습니다.")


class ChatCommands(Base):
    def test_a_question_does_not_change_anything(self):
        out = self.say("hyb off 이거 끄면 어떻게 돼?")
        self.assertFalse(store.load_config(self.proj).get("paused"))  # it used to turn hyb off
        self.assertNotIn("_output", out or {})  # an ordinary prompt: the agent answers it

    def test_a_typo_in_the_arguments_shows_how_to_write_it(self):
        out = self.say("hyb mode strcit")
        self.assertIn("usage: hyb mode", out["_output"])
        self.assertNotEqual(store.load_config(self.proj)["mode"], "strcit")

    def test_hyb_alone_points_to_help(self):
        self.assertIn("hyb help", self.say("hyb")["_output"])

    def test_off_shows_in_mode(self):
        self.run_cli("off")
        self.assertIn("hyb on", self.run_cli("mode").stdout)


class Terminal(Base):
    def test_a_line_while_off_opens_nothing(self):
        self.run_cli("off")
        self.run_cli("p", "x")
        self.assertEqual(store.load_open_index(self.proj), [])  # it used to leave an empty open unit

    def test_a_terminal_u_is_not_guessed_either(self):
        self.say("p: A\nwork A", session="w1")
        self.say("p: B\nwork B", session="w2")
        r = self.run_cli("u", "one split only")
        self.assertIn("u: #", r.stderr)
        self.assertEqual(len(store.load_open_index(self.proj)), 2)


class UnderstandingFirst(Base):
    def test_m_then_p_then_u_finishes_the_predicted_work(self):
        self.say("m: so we drop the v1 ids before scoring\nok")  # README: m: before accepting a proposal
        self.say("p: accuracy falls below 0.8\ngo")
        self.say("u: one split only")
        uid = store.load_session(self.proj, "sess-a")["last_unit"]
        self.assertEqual(store.load_unit(self.proj, uid)["status"], "closed")


class Cost(TempProject):
    """Hooks run on every message in every project: outside a hyb project nothing is read."""

    def test_no_transcript_or_config_is_read_outside_a_hyb_project(self):
        from unittest import mock
        raw = {"conversationId": "c", "cwd": self.proj, "hookEventName": "Stop", "transcriptPath": "/x/t.jsonl"}
        with mock.patch.object(hosts, "antigravity_last_reply", return_value=None) as read:  # handle() swallows errors
            hooks.handle("antigravity", "Stop", raw)
            hooks.handle("antigravity", "PreInvocation", dict(raw, hookEventName="PreInvocation",
                                                              invocationNum=0, lastUserInput="hi"))
        self.assertFalse(read.called)
        with mock.patch.object(store, "load_config") as config:
            self.assertIsNone(hooks._chat_hint("hello there", {"cwd": self.proj}))
        self.assertFalse(config.called)


class ULineToCopy(Base):
    """The u: line hyb hands over carries its meaning, and an #id only where a plain u: would not land."""

    def receipt(self, uid, session="sess-a"):
        return hooks.stop({"session_id": session, "cwd": self.proj,
                           "last_assistant_message": "판정: 0.81\nhyb unit " + uid})["systemMessage"]

    def test_two_works_open_in_this_window_need_the_id(self):
        self.say("p: A\nwork A")
        first = store.load_open_index(self.proj)[0]["id"]
        self.say("p: B\nwork B")
        self.assertIn("u: #%s (이번에 확인 안 한 것 하나)" % first[-4:], self.receipt(first))

    def test_the_daily_notice_in_another_window_names_the_work(self):
        self.say("p: A\nwork A")
        uid = store.load_open_index(self.proj)[0]["id"]
        notice = self.say("hello", session="other")["systemMessage"]
        self.assertIn("u: #%s (이번에 확인 안 한 것 하나)" % uid[-4:], notice)

    def test_the_report_lists_each_line_with_its_id_and_meaning(self):
        self.say("p: A\nwork A")
        uid = store.load_open_index(self.proj)[0]["id"]
        from hyb import report
        self.assertIn("u: #%s (이번에 확인 안 한 것 하나)" % uid[-4:], report.build(self.proj))


class StrictWhileDebugging(Base):
    """Getting one run to start can take several tries; that is still the work the p: was written for."""

    def setUp(self):
        super().setUp()
        self.run_cli("mode", "strict")

    def test_a_p_covers_retries_until_it_is_finished_or_a_cap(self):
        from hyb import lines as L
        strict_nudge = L.locale("ko")["messages"]["inject_nudge_strict"]
        ctx = lambda out: ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")
        self.say("p: 3e-4 converges faster\nrun it")
        uid = store.load_open_index(self.proj)[0]["id"]
        # Agents report a failed run in the receipt layout too (seen live): that is not the end of the work.
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": "판정: 실행 실패 (OOM)\nhyb unit " + uid})
        for fix in ("path is wrong", "OOM, batch 32", "add --amp"):
            out = self.say(fix)
            self.assertNotIn(strict_nudge, ctx(out))  # no "do not start" here
        self.assertIsNone(self.run_tool("python train.py --batch 32"))  # four messages on: still the same work
        self.say("u: one seed")
        out = self.say("now try 1e-4")
        self.assertIn(strict_nudge, ctx(out))
        self.assertIsNotNone(self.run_tool("python train.py --lr 1e-4"))  # finished: new work needs a line

    def test_the_cap_still_closes_the_gate(self):
        self.say("p: 3e-4 converges faster\nrun it")
        for i in range(7):
            self.say("try again %d" % i)
        self.assertIsNotNone(self.run_tool("python train.py"))

    def test_wrapped_and_optioned_runs_are_held_too(self):
        for cmd in ('bash -c "python train.py"', "bash -lc 'cd exp && python train.py'", "uv run --with torch train.py",
                    "torchrun --nproc_per_node 4 train.py"):
            self.assertIsNotNone(self.run_tool(cmd), cmd)
        for cmd in ('python -c "import torch; print(torch.cuda.is_available())"', "make lint", "python -m pytest tests/test_train.py",
                    "uv run pytest tests/test_train.py", "uv run --with torch ruff check train.py",
                    'grep -n "sbatch" job.sh', "git commit -m 'bash run.sh fix'"):  # tests, linters, searches
            self.assertIsNone(self.run_tool(cmd), cmd)

    def test_a_project_set_up_before_keeps_its_own_list_unless_it_was_the_old_default(self):
        import json
        path = store.hyb_dir(self.proj, "config.json")
        cfg = json.load(open(path))
        cfg["strict_commands"] = store.STRICT_LEGACY
        json.dump(cfg, open(path, "w"))
        self.assertEqual(store.load_config(self.proj)["strict_commands"], store.DEFAULTS["strict_commands"])
        cfg["strict_commands"] = [r"\bmytrain\b"]
        json.dump(cfg, open(path, "w"))
        self.assertEqual(store.load_config(self.proj)["strict_commands"], [r"\bmytrain\b"])


class ReportShowsWhatStands(Base):
    def test_a_revised_prediction_and_an_old_receipt_show_in_the_report(self):
        import datetime
        from hyb import report
        real_now = store.now
        store.now = lambda: real_now() - datetime.timedelta(days=8)
        try:
            self.say("p: first guess\nrun")
            uid = store.load_open_index(self.proj)[0]["id"]
            self.say("c:")
            self.say("p: revised guess")
            hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": "판정: 0.81\nhyb unit " + uid})
        finally:
            store.now = real_now
        self.say("u: one split")  # finished today, the receipt is eight days old
        out = report.build(self.proj)
        self.assertIn("p: revised guess (수정됨)", out)
        self.assertNotIn("first guess", out)  # hyb show keeps the original
        self.assertIn("판정: 0.81", out)
        self.assertIn("revised guess (수정됨)", flow.promote(self.proj, uid)[0])


class HowLinesAreWritten(Base):
    def test_an_indented_line_continues_the_prediction_and_the_user_is_told(self):
        out = self.say("p: at 100 epochs the gap is under 1 point\n   and most of the +3 is the schedule\nCompare the runs.")
        uid = store.load_open_index(self.proj)[0]["id"]
        text = store.load_unit(self.proj, uid)["lines"][0]["text"]
        self.assertEqual(text, "at 100 epochs the gap is under 1 point and most of the +3 is the schedule")
        self.assertIn("1줄", out["systemMessage"])
        self.assertEqual(store.load_unit(self.proj, uid)["title"], "Compare the runs.")

    def test_a_bulleted_line_counts(self):
        self.say("- p: the gap is under 1 point\n* o: if not, compare at 100 epochs only\nCompare the runs.")
        keys = [l["key"] for l in store.load_unit(self.proj, store.load_open_index(self.proj)[0]["id"])["lines"]]
        self.assertEqual(keys, ["predict", "otherwise"])

    def test_an_unindented_next_line_is_still_the_request(self):
        self.say("p: the gap is under 1 point\nCompare the runs.")
        unit = store.load_unit(self.proj, store.load_open_index(self.proj)[0]["id"])
        self.assertEqual((unit["lines"][0]["text"], unit["title"]), ("the gap is under 1 point", "Compare the runs."))


class PromoteForm(Base):
    def test_the_lines_under_the_command_say_how_to_write_it(self):
        self.say("p: A\nwork A")
        uid = store.load_open_index(self.proj)[0]["id"]
        self.say("u: one split")
        out = self.say("hyb promote %s 1:명시\n슬라이드 불릿 2개로" % uid[-4:])
        context = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("사용자가 원하는 형식: 슬라이드 불릿 2개로", context)
        self.assertEqual(store.load_unit(self.proj, uid)["promotions"][0]["limits"][0]["decision"], "state")


class SlashCommandsMatchTheChat(Base):
    """Slash commands run hyb outside the hook, so they pass the session and say what they mean."""

    def test_undo_with_a_session_takes_back_only_that_windows_message(self):
        self.say("p: A\nwork A", session="w1")
        self.say("p: B\nwork B", session="w2")
        self.run_cli("undo", "--session", "w1")
        titles = sorted(store.load_unit(self.proj, e["id"])["title"] for e in store.load_open_index(self.proj))
        self.assertEqual(titles, ["work B"])

    def test_a_challenge_from_a_slash_command_lets_the_next_p_revise(self):
        self.say("p: first guess\nrun it")
        self.run_cli("challenge", "--session", "sess-a")
        self.say("p: second guess")
        [entry] = store.load_open_index(self.proj)
        self.assertEqual([l["text"] for l in store.load_unit(self.proj, entry["id"])["lines"]],
                         ["first guess", "second guess"])

    def test_the_tutorial_topic_never_goes_into_a_shell(self):
        # A topic is free text ("what's mixup (ViT)"): inside a !`…` block it would break the command or run
        # as shell. It stays in the text; --sandbox and tutorial names are left to the agent to run.
        import re
        from tests.helpers import REPO
        text = open(os.path.join(REPO, "commands", "tutorial.md"), encoding="utf-8").read()
        self.assertTrue(all("$ARGUMENTS" not in b for b in re.findall(r"!`([^`]*)`", text)))
        self.assertIn("tutorial --sandbox", text)

class NudgeTextDoesNotPileUp(Base):
    """Every message without a line carries the nudge; a long session should not carry the paragraph each time."""

    def test_full_once_then_a_pointer_then_full_again_or_on_a_mode_change(self):
        from hyb import lines as L
        msgs = L.locale("ko")["messages"]
        context = lambda out: out["hookSpecificOutput"]["additionalContext"]
        self.assertIn(msgs["inject_nudge"], context(self.say("look at this")))
        second = context(self.say("and this"))
        self.assertIn(msgs["inject_nudge_short"], second)
        self.assertIn(msgs["inject_nudge_m_short"], second)
        self.assertNotIn(msgs["inject_nudge"], second)
        for i in range(8):
            self.say("more %d" % i)
        self.assertIn(msgs["inject_nudge"], context(self.say("tenth after the first")))
        self.run_cli("mode", "strict")
        self.assertIn(msgs["inject_nudge_strict"], context(self.say("now strict")))


class BeforeInit(TempProject):
    """No config before `hyb init`: the first message should still be in the user's language."""

    def test_messages_before_init_follow_the_locale(self):
        import os
        from unittest import mock
        from hyb import lines as L
        for env, lang in (({"LANG": "ko_KR.UTF-8"}, "ko"), ({"LANG": "ja_JP.UTF-8"}, "ja"),
                          ({"LANG": "ko_KR.UTF-8", "LC_ALL": "C.UTF-8"}, "en"), ({}, "en")):
            clean = {k: v for k, v in os.environ.items() if k not in ("LANG", "LC_ALL", "LC_MESSAGES")}
            with mock.patch.dict(os.environ, dict(clean, **env), clear=True):
                self.assertEqual(L.env_lang(), lang, env)
                out = hooks.user_prompt_submit(self.payload("p: the gap is under 1 point\nCompare the runs."))
                self.assertEqual(out["systemMessage"], L.locale(lang)["messages"]["no_hyb"], env)


class NudgeAfterAReminder(Base):
    def test_a_reminder_turn_does_not_count_as_the_full_p_nudge(self):
        # The turn after work is handed over often carries the receipt reminder instead of the p: nudge;
        # the next p: nudge must then be the full one, not a pointer to a note never sent.
        from hyb import lines as L
        msgs = L.locale("ko")["messages"]
        self.say("p: A\nwork A")
        first = self.say("how is it going")["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn(msgs["inject_nudge"], first)  # the reminder took its place
        uid = store.load_open_index(self.proj)[0]["id"]
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": "판정: x\nhyb unit " + uid})
        self.assertIn(msgs["inject_nudge"], self.say("look at this")["hookSpecificOutput"]["additionalContext"])


class VerdictOfTheLastReceipt(Base):
    def test_a_later_reply_with_only_the_unit_line_keeps_the_verdict(self):
        from hyb import report
        self.say("p: A\nwork A")
        uid = store.load_open_index(self.proj)[0]["id"]
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": "판정: 0.81\nhyb unit " + uid})
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": "see above\nhyb unit " + uid})
        self.say("u: one split")
        self.assertIn("판정: 0.81", report.build(self.proj))


class UnoneAndRidingOnTheNextRequest(Base):
    """u: costs no extra turn, and "nothing to add" is a real answer, not a limit to publish."""

    def finished_with(self, u_text):
        from hyb import report
        self.say("p: the table matches page 3 of the paper\ncheck it")
        uid = store.load_open_index(self.proj)[0]["id"]
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": "판정: 같음\nhyb unit " + uid})
        self.say(u_text)
        return uid, report.build(self.proj), flow.promote(self.proj, uid)[0]

    def test_u_none_finishes_the_work_without_becoming_a_limit(self):
        for text in ("u: 없음", "u: none", "u: -"):
            with self.subTest(text=text):
                self.tearDown()  # a fresh project for each spelling
                self.setUp()
                uid, rep, promoted = self.finished_with(text)
                self.assertEqual(store.load_unit(self.proj, uid)["status"], "closed")
                self.assertIn(text, rep)  # the record says it was let go on purpose
                self.assertNotIn("(내 u:)", promoted)  # used to be "1. 없음 (내 u:)"

    def test_a_real_u_is_still_a_limit(self):
        _, _, promoted = self.finished_with("u: 그림 2의 수치는 보지 않았다")
        self.assertIn("그림 2의 수치는 보지 않았다  (내 u:)", promoted)

    def test_u_on_the_first_line_of_the_next_request_finishes_the_last_work(self):
        self.say("p: real test +2 or more\ncompare on the real test set")
        first = store.load_open_index(self.proj)[0]["id"]
        hooks.stop({"session_id": "sess-a", "cwd": self.proj, "last_assistant_message": "판정: +2.4\nhyb unit " + first})
        self.say("u: night data not looked at\np: night test +1 or more\nrun the night test set too")
        self.assertEqual(store.load_unit(self.proj, first)["status"], "closed")
        [now_open] = store.load_open_index(self.proj)
        self.assertEqual(store.load_unit(self.proj, now_open["id"])["title"], "run the night test set too")
