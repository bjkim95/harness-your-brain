"""strict mode and hyb off/on. strict is a pact the user makes: an experiment command waits for the user's
line, and only the user can loosen it. Fixtures are synthetic."""

import json
import os
import subprocess
import sys

from hyb import hooks, hosts, store
from tests.helpers import REPO, TempProject


def tool(proj, command=None, session="sess-a", **tool_input):
    if command is not None:
        tool_input["command"] = command
    raw = {"hook_event_name": "PreToolUse", "session_id": session, "cwd": proj,
           "tool_name": "Bash" if command is not None else "Edit", "tool_input": tool_input}
    return hosts.render("claude", "tool", hooks.pre_tool_use(raw))


def reason(out):
    return (out or {}).get("hookSpecificOutput", {}).get("permissionDecisionReason", "")


class Strict(TempProject):
    def setUp(self):
        super().setUp()
        self.init()
        self.run_cli("mode", "strict")

    def say(self, text, pid="pid-1", session="sess-a"):
        return hooks.user_prompt_submit(self.payload(text, prompt_id=pid, session=session))

    def test_an_experiment_command_waits_and_the_user_is_shown_what_to_type(self):
        out = tool(self.proj, "python train.py --lr 3e-4")
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("`p: (예상)`", reason(out))  # the exact text to copy: nothing to remember

    def test_after_the_users_line_it_runs(self):
        self.say("p: 3e-4 converges faster\ncompare them")
        self.assertIsNone(tool(self.proj, "python train.py --lr 3e-4"))
        self.assertIn("`p: (예상)`", reason(tool(self.proj, "python train.py", session="sess-b")))  # its own line

    def test_a_skip_line_is_enough(self):
        self.say("s: rerun of yesterday's job\nrun it")
        self.assertIsNone(tool(self.proj, "sbatch job.sbatch"))

    def test_reading_editing_and_tests_are_never_held(self):
        for cmd in ("ls -la", "cat train.py", "python -m pytest -q", "git status", "pip install numpy"):
            self.assertIsNone(tool(self.proj, cmd), cmd)
        self.assertIsNone(tool(self.proj, file_path=os.path.join(self.proj, "train.py")))

    def test_only_the_user_loosens_it(self):
        for cmd in ("python3 -I ~/hyb/bin/hyb off", "hyb mode quiet", "rm -rf .hyb", "sed -i s/strict/quiet/ .hyb/config.json"):
            self.assertIn("사용자만", reason(tool(self.proj, cmd)), cmd)
        self.assertIn("사용자만", reason(tool(self.proj, file_path=os.path.join(self.proj, ".hyb", "config.json"))))

    def test_reading_or_leaving_out_hyb_records_is_not_loosening(self):
        # Codex follows the receipt layout ("leave .hyb/ out") and searched with -g '!.hyb/**': it was held.
        for cmd in ("rg --files --hidden -g 'results.csv' -g '!.hyb/**' -g '!.git/**'",
                    "grep -r loss . --exclude-dir=.hyb", "find . -not -path './.hyb/*' -name '*.csv'",
                    "cat .hyb/config.json", "ls -la .hyb"):
            self.assertIsNone(tool(self.proj, cmd), cmd)
        for cmd in ("echo '{}' > .hyb/config.json", "mv .hyb /tmp/x", "cp /tmp/c.json .hyb/config.json",
                    "python3 -c \"open('.hyb/strict','w')\"", "rg -g '!.hyb/**' x && rm -rf .hyb"):
            self.assertIn("사용자만", reason(tool(self.proj, cmd)), cmd)

    def test_the_ask_is_firmer_in_strict(self):
        text = self.say("compare lr 1e-4 and 3e-4")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("그냥 진행해", text)  # "go ahead" alone is not enough

    def test_codex_sends_the_command_as_a_list(self):
        raw = {"hook_event_name": "PreToolUse", "session_id": "c", "turn_id": "t", "cwd": self.proj,
               "tool_name": "shell", "tool_input": {"command": ["bash", "-lc", "python train.py"]}}
        out = hooks.handle("auto", "PreToolUse", raw)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")


class NotStrict(TempProject):
    def test_nudge_mode_never_holds_a_command(self):
        self.init()
        self.assertIsNone(tool(self.proj, "python train.py"))


class OffOn(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def test_off_keeps_the_mode_and_on_brings_it_back(self):
        self.run_cli("mode", "strict")
        self.assertTrue(os.path.exists(store.hyb_dir(self.proj, "strict")))
        r = self.run_cli("off", "deadline")
        self.assertIn("strict", r.stdout)
        self.assertIsNone(tool(self.proj, "python train.py"))  # off: nothing is held
        self.assertFalse(os.path.exists(store.hyb_dir(self.proj, "strict")))
        r = self.run_cli("on")
        self.assertIn("모드 strict", r.stdout)
        self.assertIn("hyb mode quiet", r.stdout)  # how to move to another mode
        self.assertTrue(os.path.exists(store.hyb_dir(self.proj, "strict")))

    def test_off_and_on_from_the_chat(self):
        hooks.user_prompt_submit(self.payload("hyb off"))
        self.assertTrue(store.load_config(self.proj).get("paused"))
        out = hooks.user_prompt_submit(self.payload("p: x\ny", prompt_id="pid-2"))
        self.assertIn("hyb on", out["systemMessage"])
        hooks.user_prompt_submit(self.payload("hyb on", prompt_id="pid-3"))
        self.assertFalse(store.load_config(self.proj).get("paused"))


class FastPath(TempProject):
    """The tool hook runs on every tool call in every session; without strict it must not start Python."""

    def command(self):
        with open(os.path.join(REPO, "hooks", "hooks.json"), encoding="utf-8") as fh:
            return json.load(fh)["hooks"]["PreToolUse"][0]["hooks"][0]["command"]

    def run_hook(self, cwd, payload, root=REPO):
        env = dict(os.environ, CLAUDE_PLUGIN_ROOT=root)
        env.pop("PLUGIN_ROOT", None)
        env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")
        return subprocess.run(["sh", "-c", self.command()], cwd=cwd, input=json.dumps(payload), env=env,
                              capture_output=True, text=True, timeout=30)

    def test_no_marker_means_a_silent_exit_before_python(self):
        self.init()
        fake = os.path.join(self.dir, "fakeplugin")  # a plugin whose hyb leaves a trace if it is ever started
        os.makedirs(os.path.join(fake, "bin"))
        trace = os.path.join(self.dir, "started")
        with open(os.path.join(fake, "bin", "hyb"), "w") as fh:
            fh.write("open(%r, 'w').close()\n" % trace)
        r = self.run_hook(self.proj, {"cwd": self.proj, "tool_input": {"command": "python train.py"}}, root=fake)
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertFalse(os.path.exists(trace))

    def test_the_project_comes_from_the_payload_not_the_hooks_own_folder(self):
        # The hook's own working folder need not be the project; the payload's cwd is.
        self.init()
        self.run_cli("mode", "strict")
        r = self.run_hook(REPO, {"cwd": self.proj, "session_id": "s", "tool_name": "Bash",
                                 "tool_input": {"command": "python train.py"}})
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_with_the_marker_the_hook_holds_the_command(self):
        self.init()
        self.run_cli("mode", "strict")
        sub = os.path.join(self.proj, "src")
        os.makedirs(sub)
        r = self.run_hook(sub, {"cwd": self.proj, "session_id": "s", "tool_name": "Bash",
                                "tool_input": {"command": "python train.py"}})
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
