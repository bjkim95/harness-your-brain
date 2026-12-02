"""Receipts and the strict hold reach Codex and Antigravity too, so promote and report do not run on an
empty record there. Payload shapes follow each host's schema (Codex 0.170 binary, Antigravity's hooks.md).
Fixtures are synthetic."""

import json
import os
import subprocess
import sys

from hyb import hooks, probe, store
from tests.helpers import REPO, TempProject

RECEIPT = "판정: 0.81\n증거:\n- [path] results.csv (직접 실행)\n미확인: seed 3개뿐\nhyb unit %s"


class Base(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def open_unit(self, session="sess-a"):
        hooks.user_prompt_submit(self.payload("p: 0.8 이상\n평균 내줘", session=session))
        return store.load_open_index(self.proj)[-1]["id"]

    def receipts(self, uid):
        path = store.hyb_dir(self.proj, "receipts", uid + ".jsonl")
        return open(path, encoding="utf-8").read().splitlines() if os.path.exists(path) else []


class Codex(Base):
    def test_a_receipt_is_recorded_and_the_user_is_told_what_to_write_next(self):
        uid = self.open_unit()
        raw = {"cwd": self.proj, "session_id": "sess-a", "turn_id": "t1", "hook_event_name": "Stop",
               "model": "m", "permission_mode": "default", "stop_hook_active": False, "transcript_path": None,
               "last_assistant_message": RECEIPT % uid}
        out = hooks.handle("auto", "Stop", raw)
        self.assertEqual(len(self.receipts(uid)), 1)
        self.assertEqual(list(out), ["systemMessage"])  # Codex's Stop output allows nothing unknown
        self.assertIn("u: (이번에 확인 안 한 것 하나)", out["systemMessage"])  # this window's only work: no #id to type


class Antigravity(Base):
    def agy(self, event, transcript=None, **extra):
        raw = {"conversationId": "conv-1", "workspacePaths": [self.proj], "cwd": self.proj, "modelName": "m",
               "hookEventName": event, "lastUserInput": "평균 내줘", "transcriptPath": transcript}
        raw.update(extra)
        return hooks.handle("antigravity", event, raw)

    def transcript_with(self, reply):
        # transcript.jsonl cuts long entries in the middle; the full one sits next to it
        short = self.transcript([{"source": "MODEL", "type": "PLANNER_RESPONSE", "content": "<truncated>"}])
        self.transcript([{"source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "평균 내줘"},
                         {"source": "MODEL", "type": "PLANNER_RESPONSE", "tool_calls": [{"name": "run_command"}]},
                         {"source": "MODEL", "type": "PLANNER_RESPONSE", "content": reply}],
                        name="transcript_full.jsonl")
        return short

    def test_stop_reads_the_reply_from_the_full_transcript(self):
        uid = self.open_unit(session="conv-1")
        out = self.agy("Stop", self.transcript_with(RECEIPT % uid), terminationReason="NO_TOOL_CALL")
        self.assertEqual(len(self.receipts(uid)), 1)
        self.assertIsNone(out)  # nothing printed back to Antigravity at Stop

    def test_the_next_message_catches_a_reply_stop_missed_but_never_records_it_twice(self):
        uid = self.open_unit(session="conv-1")
        path = self.transcript_with(RECEIPT % uid)
        self.agy("PreInvocation", path, invocationNum=0, lastUserInput="다음 일")
        self.assertEqual(len(self.receipts(uid)), 1)
        self.agy("Stop", path)
        self.agy("PreInvocation", path, invocationNum=0, lastUserInput="그다음 일")
        self.assertEqual(len(self.receipts(uid)), 1)

    def test_strict_holds_a_run_command_and_never_answers_allow(self):
        self.run_cli("mode", "strict")
        call = {"name": "run_command", "args": {"CommandLine": "python train.py"}}
        out = self.agy("PreToolUse", toolCall=call, stepIdx=3)
        self.assertEqual(out["decision"], "deny")
        self.assertIn("p: (예상)", out["reason"])
        self.assertIsNone(self.agy("PreToolUse", toolCall={"name": "run_command", "args": {"CommandLine": "ls"}}))

    def test_the_hook_file_reads_the_project_from_the_payload_and_skips_python_elsewhere(self):
        with open(os.path.join(REPO, "hooks.json")) as fh:
            cmd = json.load(fh)["hyb"]["PreToolUse"][0]["hooks"][0]["command"]
        self.run_cli("mode", "strict")
        raw = {"conversationId": "conv-1", "cwd": self.proj, "hookEventName": "PreToolUse",
               "toolCall": {"name": "run_command", "args": {"CommandLine": "python train.py"}}}
        env = dict(os.environ, PATH=os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", ""))
        held = subprocess.run(["sh", "-c", cmd], input=json.dumps(raw), cwd=REPO, env=env,
                              capture_output=True, text=True)  # Antigravity runs hooks in the plugin folder
        self.assertEqual(json.loads(held.stdout)["decision"], "deny")
        fake = os.path.join(self.dir, "fakeplugin")  # a hyb that leaves a trace if it is ever started
        os.makedirs(os.path.join(fake, "bin"))
        trace = os.path.join(self.dir, "started")
        with open(os.path.join(fake, "bin", "hyb"), "w") as fh:
            fh.write("open(%r, 'w').close()\n" % trace)
        elsewhere = dict(raw, cwd=self.dir)  # no .hyb/strict above it
        free = subprocess.run(["sh", "-c", cmd], input=json.dumps(elsewhere), cwd=fake, env=env,
                              capture_output=True, text=True)
        self.assertEqual((free.returncode, free.stdout), (0, ""))
        self.assertFalse(os.path.exists(trace))


class RemotePaths(TempProject):
    def test_files_on_another_machine_are_not_checked_here(self):
        text = "- [remote] gpu01:/data/runs/r1/log.txt (직접 실행)\n- [path] results/table.csv\n"
        self.assertEqual([p for p, _ in probe.paths_in(text)], ["results/table.csv"])
        self.assertEqual(probe.paths_in("see gpu01:/data/x/log.txt"), [])
