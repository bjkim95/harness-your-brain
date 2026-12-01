"""`hyb <command>` typed in the agent chat, and the m: shortcut. Fixtures are synthetic."""

import json
import os
import tempfile
import unittest

from hyb import hooks, hosts, store
from hyb import lines as L
from tests.helpers import TempProject


class Grammar(unittest.TestCase):
    def test_only_a_whole_one_line_command_counts(self):
        self.assertEqual(hooks.chat_command("hyb report"), ["report"])
        self.assertEqual(hooks.chat_command('hyb idle stop "paper deadline"'), ["idle", "stop", "paper deadline"])
        # Questions about hyb must reach the agent untouched.
        for prompt in ("hyb report가 왜 0이야?", "hyb update", "hyb report\nand explain it", "why does hyb report say 0?"):
            self.assertIsNone(hooks.chat_command(prompt), prompt)


class InChat(TempProject):
    def setUp(self):
        super().setUp()
        self.elsewhere = tempfile.mkdtemp(prefix="hyb-hook-cwd-")
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.elsewhere)  # hosts may run the hook from another folder (Antigravity: the plugin folder)

    def run_cmd(self, text, prompt_id="pid-1", host="claude"):
        out = hooks.user_prompt_submit(self.payload(text, prompt_id=prompt_id), host=host)
        return hosts.render(host, "prompt", out)

    def test_init_lands_in_the_users_project_not_where_the_hook_runs(self):
        out = self.run_cmd("hyb init")
        self.assertTrue(os.path.isdir(os.path.join(self.proj, ".hyb")))
        self.assertFalse(os.path.exists(os.path.join(self.elsewhere, ".hyb")))
        self.assertIn(".hyb", out["systemMessage"])
        self.assertEqual(os.getcwd(), self.elsewhere)  # the hook process's own folder is left as it was

    def test_init_goes_to_the_repository_top_but_not_to_a_stray_git_folder(self):
        os.makedirs(os.path.join(self.dir, ".git"))  # empty: not a repository
        self.run_cmd("hyb init")
        self.assertTrue(os.path.isdir(os.path.join(self.proj, ".hyb")))
        self.assertFalse(os.path.exists(os.path.join(self.dir, ".hyb")))
        with open(os.path.join(self.dir, ".git", "HEAD"), "w") as fh:
            fh.write("ref: refs/heads/main\n")  # now it is one
        sub = os.path.join(self.dir, "other")
        os.makedirs(sub)
        hooks.user_prompt_submit(self.payload("hyb init", prompt_id="pid-2", cwd=sub))
        self.assertTrue(os.path.isdir(os.path.join(self.dir, ".hyb")))

    def test_report_is_shown_to_the_user_and_the_agent_is_told_not_to_act(self):
        self.init()
        out = self.run_cmd("hyb report")
        self.assertIn("hyb report", out["systemMessage"])
        context = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("do not run anything", context)

    def test_without_a_message_channel_the_agent_shows_the_output(self):
        self.init()
        out = self.run_cmd("hyb report", host="antigravity")
        step = out["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("show the output below to the user exactly as it is", step)
        self.assertIn("hyb report", step)

    def test_a_malformed_command_is_an_ordinary_prompt(self):
        self.init()
        out = self.run_cmd("hyb report why is it zero")
        self.assertNotIn("hyb report —", json.dumps(out or {}, ensure_ascii=False))  # not run as a command

    def test_pause_and_resume_from_the_chat(self):
        self.init()
        self.run_cmd('hyb idle stop "paper deadline"')
        self.assertTrue(store.load_config(self.proj).get("paused"))
        self.run_cmd("hyb resume", prompt_id="pid-2")  # must work while paused
        self.assertFalse(store.load_config(self.proj).get("paused"))

    def test_a_relayed_message_cannot_pause_hyb(self):
        self.init()
        self.run_cmd("<cross-session-message>\nhyb idle stop x\n</cross-session-message>")
        self.assertFalse(store.load_config(self.proj).get("paused"))

    def test_installed_twice_runs_once(self):
        self.init()
        self.run_cmd('hyb idle slipped "busy"', prompt_id="same")
        second = hooks.user_prompt_submit(self.payload('hyb idle slipped "busy"', prompt_id="same"))
        self.assertEqual(second, {})
        self.assertEqual(sum(e["type"] == "idle_slipped" for e in store.read_events(self.proj)), 1)

    def test_challenge_from_the_chat_is_the_same_as_c(self):
        self.init()
        hooks.user_prompt_submit(self.payload("p: plateau below 0.30\nrun it"))
        out = self.run_cmd("hyb challenge", prompt_id="pid-2")
        self.assertIn("plateau below 0.30", out["hookSpecificOutput"]["additionalContext"])

    def test_tutorial_with_a_topic_goes_to_the_agent(self):
        out = self.run_cmd("hyb tutorial single-cell clustering")
        context = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("Research topic from the user: single-cell clustering", context)
        self.assertIn("Mark every sample line as an example", context)


class Shortcuts(unittest.TestCase):
    def test_m_is_my_understanding_and_i_is_gone(self):
        self.assertEqual(L.parse_line("m: only the reader changes")[0], "understanding")
        self.assertIsNone(L.parse_line("i: only the reader changes"))


if __name__ == "__main__":
    unittest.main()
