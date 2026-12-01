import json
import os
import unittest

from hyb import hooks, store, units
from tests.helpers import TempProject, prompt_entry, tool_result_entry


def unit_lines(root, uid):
    return store.load_unit(root, uid)["lines"]


def saved_unit(test):
    index = store.load_open_index(test.proj)
    return index[-1]["id"] if index else None


class NoHybFolder(TempProject):
    def test_nothing_is_written_anywhere(self):
        # Hooks fire in every project; without .hyb/ they must leave no trace.
        before = self.all_files()
        out = hooks.user_prompt_submit(self.payload("p: x\n일 해줘"))
        hooks.stop({"session_id": "sess-a", "cwd": self.proj})
        self.assertEqual(self.all_files(), before)
        # ...but the user is told the line was not kept, instead of a silent drop.
        self.assertIn(".hyb/", out["systemMessage"])

    def test_no_message_for_ordinary_prompts(self):
        self.assertIsNone(hooks.user_prompt_submit(self.payload("그냥 질문")))


class Capture(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def test_prediction_is_saved_unverified_and_receipt_injected(self):
        out = hooks.user_prompt_submit(self.payload("p: 2k 안에 수렴\no: 안 되면 되돌림\nlr 낮춰 돌려줘"))
        uid = saved_unit(self)
        lines = unit_lines(self.proj, uid)
        self.assertEqual([(l["key"], l["text"], l["source"]) for l in lines],
                         [("predict", "2k 안에 수렴", "unverified"), ("otherwise", "안 되면 되돌림", "unverified")])
        self.assertIn(uid, out["systemMessage"])
        ctx = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("hyb unit " + uid, ctx)  # the receipt can be traced back to the unit

    def test_wrapped_message_with_prefix_on_line_two_is_not_captured_nor_injected(self):
        # The failure seen in the spike: another session's `p:` was saved as the user's.
        prompt = '<cross-session-message from="uds:x">\np: 남이 보낸 줄\n</cross-session-message>'
        out = hooks.user_prompt_submit(self.payload(prompt))
        self.assertEqual(store.load_open_index(self.proj), [])
        self.assertNotIn("hookSpecificOutput", out)
        types = [e["type"] for e in store.read_events(self.proj)]
        self.assertEqual(types, ["relayed_skipped"])

    def test_human_pane_mode_treats_other_panes_as_relayed(self):
        cfg = store.load_config(self.proj)
        cfg["prompt_source"] = "human-pane"
        store.write_json(store.hyb_dir(self.proj, "config.json"), cfg)
        hooks.user_prompt_submit(self.payload("p: x\ny"), env={})
        self.assertEqual(store.load_open_index(self.proj), [])
        hooks.user_prompt_submit(self.payload("p: x\ny"), env={"HYB_HUMAN_PANE": "1"})
        self.assertEqual(len(store.load_open_index(self.proj)), 1)

    def test_understanding_injects_diff_only_instruction(self):
        hooks.user_prompt_submit(self.payload("p: x\ny"))
        out = hooks.user_prompt_submit(self.payload("m: 판독기만 바꾼다는 거지", prompt_id="pid-2"))
        ctx = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("틀린 점과 빠진 결정만", ctx)
        self.assertNotIn("판정 한 줄", ctx)  # no receipt instruction for an understanding line


class UnitLifecycle(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def test_unchecked_attaches_to_this_sessions_unit_and_closes_it(self):
        hooks.user_prompt_submit(self.payload("p: A\n작업 A", session="pane-1"))
        hooks.user_prompt_submit(self.payload("p: B\n작업 B", prompt_id="pid-2", session="pane-2"))
        a = [e["id"] for e in store.load_open_index(self.proj) if e["session"] == "pane-1"][0]
        # Many panes share one project: pane-1's `u:` must not land on pane-2's newer unit.
        hooks.user_prompt_submit(self.payload("u: seed 하나만", prompt_id="pid-3", session="pane-1"))
        unit = store.load_unit(self.proj, a)
        self.assertEqual(unit["status"], "closed")
        self.assertEqual([l["key"] for l in unit["lines"]], ["predict", "unchecked"])

    def test_a_u_from_another_window_is_not_guessed(self):
        # It used to close the other window's work. Now nothing is saved and the user gets the line to send.
        hooks.user_prompt_submit(self.payload("p: A\n작업", session="old"))
        uid = saved_unit(self)
        out = hooks.user_prompt_submit(self.payload("u: x", prompt_id="pid-2", session="new"))
        self.assertIn("u: #%s x" % uid[-4:], out["systemMessage"])
        self.assertEqual(store.load_unit(self.proj, uid)["status"], "open")
        self.assertIn("한 줄로만", out["hookSpecificOutput"]["additionalContext"])  # no new work for the agent

    def test_explicit_unit_reference(self):
        hooks.user_prompt_submit(self.payload("p: A\n작업 A"))
        first = saved_unit(self)
        hooks.user_prompt_submit(self.payload("p: B\n작업 B", prompt_id="pid-2"))
        hooks.user_prompt_submit(self.payload("u: #%s 확인 안 함" % first[-4:], prompt_id="pid-3"))
        self.assertEqual(store.load_unit(self.proj, first)["status"], "closed")

    def test_skip_starts_a_new_unit_unless_one_is_named(self):
        # `s:` is mostly "starting this task without a prediction", so it opens a unit, which is finished
        # at once: there is no prediction to compare, so it never waits for a u:.
        # Skipping a line of an already open unit needs `s: #id`.
        hooks.user_prompt_submit(self.payload("p: A\n작업 A"))
        first = saved_unit(self)
        hooks.user_prompt_submit(self.payload("s: 마감이라 예측 없이\n작업 B", prompt_id="pid-2"))
        self.assertEqual([e["id"] for e in store.load_open_index(self.proj)], [first])
        hooks.user_prompt_submit(self.payload("s: #%s 결과 못 봄" % first[-4:], prompt_id="pid-3"))
        self.assertEqual([l["key"] for l in store.load_unit(self.proj, first)["lines"]], ["predict", "skip"])

    def test_lone_otherwise_joins_the_open_unit(self):
        hooks.user_prompt_submit(self.payload("p: A\n작업 A"))
        uid = saved_unit(self)
        hooks.user_prompt_submit(self.payload("o: 안 되면 되돌림", prompt_id="pid-2"))
        self.assertEqual(len(store.load_open_index(self.proj)), 1)
        self.assertEqual([l["key"] for l in store.load_unit(self.proj, uid)["lines"]], ["predict", "otherwise"])

    def test_unknown_reference_saves_nothing(self):
        out = hooks.user_prompt_submit(self.payload("u: #zzzz x"))
        self.assertIn("zzzz", out["systemMessage"])
        self.assertEqual(store.load_open_index(self.proj), [])


class StopConfirmsSource(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def capture(self, transcript_entries_after):
        path = self.transcript([{"type": "summary"}])
        hooks.user_prompt_submit(self.payload("p: x\ny", transcript_path=path))
        with open(path, "a", encoding="utf-8") as fh:  # the host writes the entry after the hook
            for e in transcript_entries_after:
                fh.write(json.dumps(e) + "\n")
        return saved_unit(self), path

    def stop(self, path, **extra):
        p = {"hook_event_name": "Stop", "session_id": "sess-a", "cwd": self.proj, "transcript_path": path}
        p.update(extra)
        return hooks.stop(p)

    def source(self, uid):
        return unit_lines(self.proj, uid)[0]["source"]

    def test_typed_prompt_becomes_human(self):
        uid, path = self.capture([prompt_entry("pid-1", "p: x\ny", {"kind": "human"}), tool_result_entry("pid-1")])
        self.assertIsNone(self.stop(path))
        self.assertEqual(self.source(uid), "human")

    def test_peer_prompt_is_downgraded_to_relayed(self):
        uid, path = self.capture([prompt_entry("pid-1", "p: x\ny", {"kind": "peer", "from": "uds:x"})])
        self.stop(path)
        self.assertEqual(self.source(uid), "relayed")
        self.assertIn("source_relayed", [e["type"] for e in store.read_events(self.proj)])

    def test_missing_origin_is_unknown_not_relayed(self):
        # Headless runs write no origin; that means "cannot confirm", not "someone else".
        uid, path = self.capture([prompt_entry("pid-1", "p: x\ny")])
        self.stop(path)
        self.assertEqual(self.source(uid), "unknown")

    def test_entry_never_found_becomes_unknown_after_two_stops(self):
        uid, path = self.capture([])
        self.stop(path)
        self.assertEqual(self.source(uid), "unverified")  # maybe written later: try once more
        self.stop(path)
        self.assertEqual(self.source(uid), "unknown")

    def test_entry_far_from_the_end_is_still_found(self):
        # A long turn pushes the prompt entry far back; the lookup starts from the
        # size recorded at submit time, not from the tail.
        filler = [{"type": "assistant", "pad": "x" * 2000}] * 400
        uid, path = self.capture([prompt_entry("pid-1", "p: x\ny", {"kind": "human"})] + filler)
        self.stop(path)
        self.assertEqual(self.source(uid), "human")

    def test_stop_hook_active_still_confirms_and_never_blocks(self):
        uid, path = self.capture([prompt_entry("pid-1", "p: x\ny", {"kind": "human"})])
        self.assertIsNone(self.stop(path, stop_hook_active=True))
        self.assertEqual(self.source(uid), "human")


class FailOpen(TempProject):
    def test_garbage_stdin_exits_zero(self):
        for stdin in ("not json", "[1,2]", ""):
            r = self.run_cli("hook", "claude", "UserPromptSubmit", stdin=stdin)
            self.assertEqual(r.returncode, 0, stdin)

    def test_unwritable_hyb_exits_zero_and_says_it_did_not_save(self):
        self.init()
        os.chmod(store.hyb_dir(self.proj, "units"), 0o555)
        r = self.run_cli("hook", "claude", "UserPromptSubmit",
                         stdin=json.dumps(self.payload("p: x\ny")))
        self.assertEqual(r.returncode, 0)
        self.assertIn("저장하지 못했습니다", json.loads(r.stdout)["systemMessage"])

    def test_stop_with_corrupt_session_state_exits_zero(self):
        self.init()
        with open(store.session_path(self.proj, "sess-a"), "w") as fh:
            fh.write("{broken")
        r = self.run_cli("hook", "claude", "Stop",
                         stdin=json.dumps({"session_id": "sess-a", "cwd": self.proj}))
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")


if __name__ == "__main__":
    unittest.main()
